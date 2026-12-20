# GraniteRegulate

**Drop in a meeting recording, CSV, PDF or text file. IBM Granite flags every GDPR and HIPAA exposure, writes the PDF report, and files the Asana ticket before you've closed the tab.**

[![CI](https://github.com/myselfshravan/GraniteRegulate/actions/workflows/ci.yml/badge.svg)](https://github.com/myselfshravan/GraniteRegulate/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![IBM Granite 4](https://img.shields.io/badge/IBM-Granite%204%20on%20watsonx.ai-0f62fe)
![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.12-009688)
![React](https://img.shields.io/badge/React-Vite%20%2B%20shadcn-61dafb)

## Why it matters

- A GDPR breach can cost **€20 million or 4% of global annual turnover**, whichever is higher (GDPR Art. 83(5)).
- PHI rarely leaks from the database. It leaks from the stand-up where someone reads out a patient's diagnosis, and from the spreadsheet someone exported "just for today".
- GraniteRegulate reads those files and recordings for you, the moment they land.

## What it does

- **Hears meetings.** WAV and MP3 recordings go through IBM Watson Speech to Text, and every segment of the transcript gets analyzed.
- **Reads everything else.** CSV through pandas, PDF through PyMuPDF, plain text as-is.
- **Flags each exposure.** IBM Granite on watsonx.ai returns one finding per line, tagged `[GDPR]` or `[HIPAA]`: names, emails, phone numbers, addresses, diagnoses, treatments, record numbers.
- **Files the ticket.** If a file has findings, an Asana task with the full list lands in your compliance project. If the file is clean, no ticket.
- **Writes the report.** One click turns the findings into a downloadable PDF that runs as many pages as it needs.

## How it works

```mermaid
flowchart LR
    U["Upload<br/>CSV · PDF · TXT · WAV · MP3"] --> X{Extract text}
    X -->|CSV| P[pandas]
    X -->|PDF| M[PyMuPDF]
    X -->|TXT| T[UTF-8 decode]
    X -->|Audio| S[Watson Speech to Text]
    P & M & T & S --> G["IBM Granite on watsonx.ai<br/>structured compliance prompt"]
    G --> R["parse_violations()<br/>- [GDPR] … or NONE"]
    R --> V[Violations view in the UI]
    R -->|findings| A[Asana task]
    V --> D[PDF report]
```

1. `POST /api/analyze` picks an extractor by MIME type, with the file extension as a fallback.
2. The text goes to Granite with a strict output contract: a `- [REG] …` bullet per finding, or exactly `NONE`.
3. `parse_violations()` turns the reply into a list. An empty list means a clean file, so no Asana task.
4. The React app shows each finding with its regulation, PII/PHI type and severity, and `POST /api/generate-report` renders the PDF.

## Quickstart

**Backend** (Python 3.12):

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your watsonx.ai, Speech to Text and Asana credentials
uvicorn main:app --reload     # http://localhost:8000
curl localhost:8000/api/health
```

**Frontend** (Node 24):

```bash
cd frontend
cp .env.example .env.local    # VITE_API_URL, defaults to http://localhost:8000
npm ci
npm run dev                   # http://localhost:8080
```

Open **Upload**, then drop in `backend/test_files/HIPAA Violation Meeting.wav` or `backend/test_files/PII Data.csv`.

From the terminal:

```bash
curl -F "file=@backend/test_files/PII Data.csv" localhost:8000/api/analyze
```

The API boots without any credentials. `/api/health` shows which services are configured, and `/api/analyze` answers `503` with the exact variable that is missing.

## Configuration

All settings live in `backend/.env`. See `backend/.env.example`.

| Variable | Purpose |
|---|---|
| `IBM_API_KEY` | IBM Cloud API key, used by watsonx.ai and Speech to Text |
| `IBM_PROJECT_ID` | watsonx.ai project that runs Granite |
| `GRANITE_MODEL_ID` | Granite model, default `ibm/granite-4-h-small` |
| `WATSONX_URL` | watsonx.ai region endpoint, default `https://us-south.ml.cloud.ibm.com` |
| `IBM_SPEECH_TO_TEXT_URL` | Your Watson Speech to Text instance URL (needed for audio) |
| `ASANA_PAT` | Asana personal access token (optional; without it, tickets are skipped) |
| `ASANA_PROJECT_GID` | Asana project that receives the tickets |
| `ALLOWED_ORIGINS` | Comma-separated frontend origins allowed by CORS, default `http://localhost:8080` |

Frontend: `VITE_API_URL` in `frontend/.env.local` sets the API base URL.

## API

| Method | Path | What it does |
|---|---|---|
| `GET` | `/api/health` | `{"status":"ok","watsonx_configured":…,"stt_configured":…,"asana_configured":…}` |
| `POST` | `/api/analyze` | Multipart `file`. Returns `{"filename","violations":[…],"asana_task_created"}`. Empty files return `violations: []` plus a `note`. |
| `POST` | `/api/generate-report` | JSON array of finding strings in, `application/pdf` out |

Interactive docs: `http://localhost:8000/docs`.

## Tests and CI

```bash
cd backend && pip install -r requirements-dev.txt && pytest -q
cd frontend && npm ci && npm run lint && npm run typecheck && npm run build
```

The backend suite runs fully offline. watsonx.ai, Speech to Text and Asana are stubbed, so it needs no credentials. It covers every file type, the clean-file/no-ticket rule, the 503 for missing credentials, output parsing, and multi-page reports. GitHub Actions runs both jobs on every push and pull request.

## Project layout

```
backend/
  main.py            FastAPI app: extraction, analysis, Asana, PDF report
  watsonchat.py      Granite prompt, watsonx.ai client, parse_violations()
  speech.py          Watson Speech to Text client and transcript joining
  asana_client.py    Ticket creation
  config.py          Env-driven settings; credentials are read lazily
  tests/             pytest suite (offline)
  test_files/        Sample CSV and HIPAA meeting recording
  rules/             GDPR and HIPAA reference PDFs
  app.py             Original Streamlit prototype (requirements-prototype.txt)
frontend/            React + Vite + TypeScript + shadcn/ui
.github/workflows/   CI
```

## Credits

Built at an IBM hackathon by **Shravan Revanna** ([@myselfshravan](https://github.com/myselfshravan)) and **Shoury Pandya**.

## License

[MIT](LICENSE) © 2025 Shravan Revanna
