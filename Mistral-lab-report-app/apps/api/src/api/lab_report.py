"""Lab report analysis: OCR a PDF, extract key parameters, and write a plain-language summary."""

import base64
import contextlib
import json
from typing import Any

from mistralai.client import Mistral
from pydantic import BaseModel, Field

OCR_MODEL = "mistral-ocr-latest"
CHAT_MODEL = "mistral-large-latest"

MAX_PDF_BYTES = 20 * 1024 * 1024
# The Gmail connector caps one attachment's base64 payload; stay under it when attaching the report.
MAX_ATTACHMENT_BASE64_CHARS = 4_000_000


class LabParameter(BaseModel):
    name: str
    value: str
    unit: str | None = None
    reference_range: str | None = None
    status: str = Field(description="normal, high, low, borderline, or unknown")


class LabReportAnalysis(BaseModel):
    report_title: str | None = None
    patient_name: str | None = None
    parameters: list[LabParameter]
    summary: str = Field(description="Plain-language summary written for an elderly reader")


_ANALYSIS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "report_title": {"type": ["string", "null"]},
        "patient_name": {"type": ["string", "null"]},
        "parameters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "value": {"type": "string"},
                    "unit": {"type": ["string", "null"]},
                    "reference_range": {"type": ["string", "null"]},
                    "status": {"type": "string", "enum": ["normal", "high", "low", "borderline", "unknown"]},
                },
                "required": ["name", "value", "status"],
                "additionalProperties": False,
            },
        },
        "summary": {"type": "string"},
    },
    "required": ["parameters", "summary"],
    "additionalProperties": False,
}

_SYSTEM_PROMPT = """You extract results from a medical laboratory report and write a summary for an elderly \
reader.

Rules:
- List every measured parameter you can find, with its value, unit, and reference range when printed.
- Set status to high, low, or borderline when the value is clearly outside the printed reference range; \
normal when inside; unknown when no range is printed or the value is unclear. Never interpret beyond the \
printed range.
- Write the summary in {language}: short sentences, everyday words, no abbreviations, no medical advice. \
Say plainly which values are outside the normal range, in words like "higher than normal". End with one \
sentence suggesting the reader discuss the results with their doctor. Do not recommend treatments, doses, or \
further tests.
"""


async def analyze_lab_report_pdf(
    client: Mistral, filename: str, content: bytes, language: str = "English"
) -> LabReportAnalysis:
    if not content:
        raise ValueError("The uploaded file is empty.")
    if len(content) > MAX_PDF_BYTES:
        raise ValueError("The uploaded file is larger than 20 MB.")

    uploaded = await client.files.upload_async(
        file={"file_name": filename, "content": content}, purpose="ocr"
    )
    try:
        ocr_response = await client.ocr.process_async(
            model=OCR_MODEL, document={"type": "file", "file_id": uploaded.id}
        )
    finally:
        # Best effort cleanup: a leftover OCR file costs nothing, a failed analysis must not mask it.
        with contextlib.suppress(Exception):
            await client.files.delete_async(uploaded.id)

    report_text = "\n\n".join(page.markdown for page in ocr_response.pages if page.markdown)
    if not report_text.strip():
        raise ValueError("No readable text was found in the PDF. It may be a scan of images only.")

    completion = await client.chat.complete_async(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT.format(language=language)},
            {
                "role": "user",
                "content": "Extract the parameters and write the summary from this lab report:\n\n" + report_text,
            },
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "lab_report_analysis",
                "strict": True,
                "schema": _ANALYSIS_SCHEMA,
            },
        },
        temperature=0.0,
    )
    raw = completion.choices[0].message.content
    payload = json.loads(raw) if isinstance(raw, str) else raw
    return LabReportAnalysis.model_validate(payload)


def format_summary_email(analysis: LabReportAnalysis) -> str:
    lines = [analysis.summary, "", "Key parameters:"]
    for parameter in analysis.parameters:
        line = f"- {parameter.name}: {parameter.value}"
        if parameter.unit:
            line += f" {parameter.unit}"
        if parameter.reference_range:
            line += f" (normal range: {parameter.reference_range})"
        line += f" — {parameter.status}"
        lines.append(line)
    lines += [
        "",
        (
            "This summary was generated automatically from your lab report PDF. "
            "Please discuss the results with your doctor."
        ),
    ]
    return "\n".join(lines)


async def send_analysis_email(
    client: Mistral,
    to: str,
    analysis: LabReportAnalysis,
    pdf_filename: str | None = None,
    pdf_base64: str | None = None,
) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "to": [to],
        "subject": "Your lab report summary",
        "body": format_summary_email(analysis),
    }
    if pdf_base64 and pdf_filename and len(pdf_base64) <= MAX_ATTACHMENT_BASE64_CHARS:
        arguments["attachments"] = [
            {
                "filename": pdf_filename,
                "mimeType": "application/pdf",
                "content": pdf_base64,
                "contentEncoding": "base64",
            }
        ]
    result = await client.beta.connectors.call_tool_async(
        connector_id_or_name="gmail", tool_name="send_email", arguments=arguments
    )
    return {"content": [getattr(block, "text", str(block)) for block in result.content]}


def pdf_to_base64(content: bytes) -> str:
    return base64.b64encode(content).decode("ascii")
