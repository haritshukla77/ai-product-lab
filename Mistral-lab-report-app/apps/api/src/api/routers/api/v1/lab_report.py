"""Lab report upload, analysis, and email endpoints, served to the signed-in caller."""

from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, EmailStr
from utils.mistral import caller_mistral_client

from api.lab_report import (
    MAX_ATTACHMENT_BASE64_CHARS,
    LabReportAnalysis,
    analyze_lab_report_pdf,
    pdf_to_base64,
    send_analysis_email,
)

router = APIRouter()


class EmailLabReportRequest(BaseModel):
    to: EmailStr
    analysis: LabReportAnalysis
    pdf_filename: str | None = None
    pdf_base64: str | None = None


class EmailLabReportResponse(BaseModel):
    sent: bool
    attachment_included: bool


@router.post(
    "/analyze",
    operation_id="analyze_lab_report",
    summary="Upload a lab report PDF and get its key parameters plus a plain-language summary",
)
async def analyze_lab_report(
    file: Annotated[UploadFile, File(description="The lab report PDF")],
    language: str = "English",
) -> LabReportAnalysis:
    content = await file.read()
    try:
        return await analyze_lab_report_pdf(
            caller_mistral_client(require_caller=True),
            file.filename or "lab-report.pdf",
            content,
            language,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post(
    "/email",
    operation_id="email_lab_report",
    summary="Email the summary (and the report PDF when it fits) to the given address via Gmail",
)
async def email_lab_report(request: EmailLabReportRequest) -> EmailLabReportResponse:
    attachment_included = bool(
        request.pdf_base64
        and request.pdf_filename
        and len(request.pdf_base64) <= MAX_ATTACHMENT_BASE64_CHARS
    )
    await send_analysis_email(
        caller_mistral_client(require_caller=True),
        str(request.to),
        request.analysis,
        request.pdf_filename,
        request.pdf_base64,
    )
    return EmailLabReportResponse(sent=True, attachment_included=attachment_included)


__all__ = ["analyze_lab_report", "email_lab_report", "pdf_to_base64"]
