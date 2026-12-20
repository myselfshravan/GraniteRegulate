"""GraniteRegulate API: upload a file, get its GDPR / HIPAA exposures back."""
import io
import logging
import os
import tempfile
import textwrap
from typing import List

import pandas as pd
import pymupdf
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from asana_client import create_asana_task
from config import (
    ServiceNotConfigured,
    allowed_origins,
    asana_configured,
    stt_configured,
    watsonx_configured,
)
from speech import transcribe_audio
from watsonchat import analyze_text_for_violations, parse_violations

log = logging.getLogger("graniteregulate")

app = FastAPI(title="GraniteRegulate", description="GDPR and HIPAA exposure detection with IBM Granite.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MIME type -> kind, with the file extension as a fallback for browsers and
# clients that send generic types (application/octet-stream, vnd.ms-excel...).
MIME_KINDS = {
    "text/csv": "csv",
    "application/csv": "csv",
    "application/vnd.ms-excel": "csv",
    "application/pdf": "pdf",
    "text/plain": "txt",
    "audio/wav": "audio",
    "audio/x-wav": "audio",
    "audio/wave": "audio",
    "audio/vnd.wave": "audio",
    "audio/mpeg": "audio",
    "audio/mp3": "audio",
}
EXT_KINDS = {".csv": "csv", ".pdf": "pdf", ".txt": "txt", ".wav": "audio", ".mp3": "audio"}
NO_CONTENT_NOTE = "No content found to analyze."


def file_kind(filename: str | None, content_type: str | None) -> str | None:
    ext = os.path.splitext(filename or "")[1].lower()
    if ext in EXT_KINDS:
        return EXT_KINDS[ext]
    return MIME_KINDS.get((content_type or "").split(";")[0].strip().lower())


def extract_text_from_pdf(data: bytes) -> str:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return "".join(page.get_text() for page in doc)


def extract_text(kind: str, data: bytes, filename: str, content_type: str | None) -> str:
    if kind == "csv":
        if not data.strip():
            return ""
        return pd.read_csv(io.BytesIO(data)).to_string()
    if kind == "pdf":
        return extract_text_from_pdf(data)
    if kind == "txt":
        return data.decode("utf-8", errors="replace")
    # audio: Watson STT reads from a file path
    suffix = os.path.splitext(filename)[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        return transcribe_audio(path, content_type)
    finally:
        os.unlink(path)


@app.get("/")
def read_root():
    return {"message": "Welcome to the GraniteRegulate Compliance Checker API"}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "watsonx_configured": watsonx_configured(),
        "stt_configured": stt_configured(),
        "asana_configured": asana_configured(),
    }


@app.post("/api/analyze")
async def analyze_file(file: UploadFile = File(...)):
    filename = file.filename or "upload"
    kind = file_kind(filename, file.content_type)
    if kind is None:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type ({file.content_type}). Upload a CSV, PDF, TXT, WAV or MP3 file.",
        )

    data = await file.read()
    try:
        text = extract_text(kind, data, filename, file.content_type)
        if not text.strip():
            return {"filename": filename, "violations": [], "note": NO_CONTENT_NOTE}

        violations = parse_violations(analyze_text_for_violations(text))
    except ServiceNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # surface processing errors to the UI
        log.exception("Failed to analyze %s", filename)
        raise HTTPException(status_code=500, detail=f"An error occurred while processing the file: {exc}") from exc

    asana_task_created = False
    if violations:
        notes = "The following violations were detected:\n\n" + "\n".join(f"- {v}" for v in violations)
        asana_task_created = create_asana_task(f"Compliance Violation Detected in {filename}", notes)

    return {"filename": filename, "violations": violations, "asana_task_created": asana_task_created}


@app.post("/api/generate-report")
async def generate_report(violations: List[str]):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    margin, line_height = 72, 14

    c.setFont("Helvetica-Bold", 14)
    c.drawString(margin, height - margin, "Compliance Violation Report")
    y = height - margin - 30
    c.setFont("Helvetica", 10)

    entries = violations or ["No violations found."]
    for index, entry in enumerate(entries, start=1):
        prefix = f"{index}. " if violations else ""
        lines = textwrap.wrap(prefix + entry, 95, subsequent_indent="    ") or [prefix]
        for line in lines:
            if y < margin:
                c.showPage()
                c.setFont("Helvetica", 10)
                y = height - margin
            c.drawString(margin, y, line)
            y -= line_height
        y -= 5

    c.save()
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=violation_report.pdf"},
    )
