"""Tests for the lab report routes and analysis flow, with the Mistral client faked."""

import json
from types import SimpleNamespace

from api.lab_report import LabParameter, LabReportAnalysis, format_summary_email
from api.routers.api.v1 import lab_report as lab_report_routes
from api.routers.api.v1 import require_caller
from conftest import build_app
from fastapi.testclient import TestClient

ANALYSIS_PAYLOAD = {
    "report_title": "Blood test",
    "patient_name": "Test Patient",
    "parameters": [
        {"name": "Hemoglobin", "value": "11.2", "unit": "g/dL", "reference_range": "11.5-15.5", "status": "low"}
    ],
    "summary": "Your hemoglobin is slightly lower than normal. Please discuss this with your doctor.",
}


def _fake_client() -> SimpleNamespace:
    completion = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(ANALYSIS_PAYLOAD)))]
    )

    class _Files:
        async def upload_async(self, file, purpose=None):
            return SimpleNamespace(id="file-1")

        async def delete_async(self, file_id):
            return None

    class _Ocr:
        async def process_async(self, model, document):
            return SimpleNamespace(pages=[SimpleNamespace(markdown="Hemoglobin 11.2 g/dL (11.5-15.5)")])

    class _Chat:
        async def complete_async(self, model, messages, response_format=None, temperature=None):
            return completion

    class _Connectors:
        def __init__(self):
            self.calls = []

        async def call_tool_async(self, connector_id_or_name, tool_name, arguments):
            self.calls.append((connector_id_or_name, tool_name, arguments))
            return SimpleNamespace(content=[SimpleNamespace(text="ok")])

    client = SimpleNamespace(files=_Files(), ocr=_Ocr(), chat=_Chat())
    client.beta = SimpleNamespace(connectors=_Connectors())
    return client


def _test_client(monkeypatch, fake):
    monkeypatch.setattr(lab_report_routes, "caller_mistral_client", lambda require_caller=False: fake)
    app = build_app()
    app.dependency_overrides[require_caller] = lambda: None
    return TestClient(app)


def test_analyze_endpoint_returns_structured_analysis(monkeypatch):
    client = _test_client(monkeypatch, _fake_client())

    response = client.post(
        "/api/v1/lab_report/analyze",
        files={"file": ("report.pdf", b"%PDF-1.4 fake", "application/pdf")},
        data={"language": "English"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["parameters"][0]["name"] == "Hemoglobin"
    assert body["parameters"][0]["status"] == "low"
    assert "doctor" in body["summary"]


def test_email_endpoint_sends_via_gmail_connector(monkeypatch):
    fake = _fake_client()
    client = _test_client(monkeypatch, fake)

    response = client.post(
        "/api/v1/lab_report/email",
        json={
            "to": "me@example.com",
            "analysis": ANALYSIS_PAYLOAD,
            "pdf_filename": "report.pdf",
            "pdf_base64": "JVBERi0xLjQ=",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json() == {"sent": True, "attachment_included": True}
    connector, tool, arguments = fake.beta.connectors.calls[0]
    assert connector == "gmail"
    assert tool == "send_email"
    assert arguments["to"] == ["me@example.com"]
    assert arguments["attachments"][0]["filename"] == "report.pdf"
    assert "Hemoglobin: 11.2 g/dL" in arguments["body"]


def test_email_endpoint_omits_oversized_attachment(monkeypatch):
    fake = _fake_client()
    client = _test_client(monkeypatch, fake)

    response = client.post(
        "/api/v1/lab_report/email",
        json={
            "to": "me@example.com",
            "analysis": ANALYSIS_PAYLOAD,
            "pdf_filename": "report.pdf",
            "pdf_base64": "A" * 5_000_000,
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["attachment_included"] is False
    assert "attachments" not in fake.beta.connectors.calls[0][2]


def test_analyze_endpoint_rejects_empty_upload(monkeypatch):
    client = _test_client(monkeypatch, _fake_client())

    response = client.post("/api/v1/lab_report/analyze", files={"file": ("empty.pdf", b"", "application/pdf")})

    assert response.status_code == 400


def test_v1_routes_require_a_caller(monkeypatch):
    from api.routers.api import v1

    monkeypatch.setattr(v1, "caller_credentials", lambda: None)
    client = TestClient(build_app())

    response = client.post(
        "/api/v1/lab_report/analyze", files={"file": ("report.pdf", b"%PDF-1.4", "application/pdf")}
    )

    assert response.status_code == 401


def test_format_summary_email_lists_parameters():
    analysis = LabReportAnalysis.model_validate(ANALYSIS_PAYLOAD)
    body = format_summary_email(analysis)

    assert "Hemoglobin: 11.2 g/dL" in body
    assert "normal range: 11.5-15.5" in body
    assert "— low" in body
    assert isinstance(analysis.parameters[0], LabParameter)
