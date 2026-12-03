# Mistral Lab Report App

**Upload a medical lab report PDF, get its key numbers and a plain-language summary, and have both emailed to you.**

Built as a [Mistral App](https://docs.mistral.ai/studio/apps/overview): a TanStack Start web UI in front of a FastAPI backend, deployed on Mistral's managed infrastructure behind the Studio gateway.

## What it does

1. You upload a lab report PDF in the browser and pick the summary language.
2. The backend runs [Mistral OCR](https://docs.mistral.ai/capabilities/OCR/ocr_overview) on the PDF to extract its text.
3. A structured-output chat call (`mistral-large-latest`) extracts every measured parameter — name, value, unit, printed reference range, and a `normal` / `high` / `low` / `borderline` flag — and writes a short, everyday-words summary meant for an elderly reader. It flags out-of-range values in plain words and never gives medical advice; it ends by suggesting the reader discuss the results with their doctor.
4. One click emails you the summary plus the original PDF, using your own Gmail through the `gmail` connector — no WhatsApp Business account needed.

## Why it is built this way

- **Caller-scoped credentials.** The app is served behind the Studio gateway, which scopes a short-lived token to the signed-in requester. Every Mistral API call and the Gmail send therefore run **as you**, so your personal Gmail OAuth credential is enough — no workspace secrets, no service-account setup.
- **Authenticated API surface.** Routes live under `/api/v1/` and return `401` when there is no signed-in caller; only the unversioned `/api/health` probes are anonymous.
- **Attachment safety.** The PDF is attached to the email only when it fits the Gmail connector's ~3 MB per-attachment cap; otherwise the summary goes alone.
- **No database.** The app is stateless (capabilities: `tanstack-start`, `fastapi`, `apps`), so there is nothing to migrate and nothing to leak.

## API

| Endpoint | Description |
| --- | --- |
| `POST /api/v1/lab_report/analyze` | Multipart upload of the PDF (`file`, optional `language`); returns the parameters and summary as JSON. |
| `POST /api/v1/lab_report/email` | JSON body `{ to, analysis, pdf_filename?, pdf_base64? }`; sends the summary email via the `gmail` connector. |

## Run locally

```bash
mistral login            # or set MISTRAL_API_KEY in .env
mistral dev              # starts the gateway, API and web app
```

Open the printed URL (e.g. `http://lab-report-app.apps.localhost:8080`), sign in, upload a PDF.

## Deploy

```bash
git remote add origin https://github.com/haritshukla77/ai-product-lab.git   # if not set
mistral deploy --organization <your-org> --workspace "Default Workspace"
```

`mistral deploy` builds the **pushed commit**, so commit and push first. The Mistral GitHub app must have access to this repository. Set `MISTRAL_API_KEY` in the app's **Secrets** tab in Studio only if the health endpoint reports Mistral as not configured — the caller-scoped flow itself does not need it.

## Tests

```bash
bash tools/uv.sh run --all-packages --with pytest python -m pytest apps/api/tests -q   # API tests
cd apps/web && bun test --preload ./src/test/setup.js && bunx tsc --noEmit -p tsconfig.json
```

## Layout

- `apps/web/src/routes/index.tsx` — the upload / summary / email UI
- `apps/api/src/api/routers/api/v1/lab_report.py` — the two endpoints
- `apps/api/src/api/lab_report.py` — OCR + extraction + email logic
- `apps/api/tests/test_lab_report.py` — endpoint tests with a faked Mistral client
