from pathlib import Path

def res_text(body):
    return str(body)


SAMPLE_CSV = Path(__file__).resolve().parent.parent / "test_files" / "PII Data.csv"


def test_health_without_credentials(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {
        "status": "ok",
        "watsonx_configured": False,
        "stt_configured": False,
        "asana_configured": False,
    }


def test_health_reports_configured_services(client, monkeypatch):
    monkeypatch.setenv("IBM_API_KEY", "secret-key-value")
    monkeypatch.setenv("IBM_PROJECT_ID", "p")
    body = client.get("/api/health").json()
    assert body["watsonx_configured"] is True
    assert body["stt_configured"] is False
    assert "secret-key-value" not in res_text(body)  # never echoes values


def test_csv_with_violations_files_one_asana_task(client, model_output, asana_calls):
    model_output.value = (
        "- [GDPR] Email address exposed: jane@example.com\n"
        "- [HIPAA] Diagnosis disclosed: diabetes\n"
    )
    with SAMPLE_CSV.open("rb") as fh:
        res = client.post("/api/analyze", files={"file": ("PII Data.csv", fh, "text/csv")})
    assert res.status_code == 200
    body = res.json()
    assert body["violations"] == [
        "[GDPR] Email address exposed: jane@example.com",
        "[HIPAA] Diagnosis disclosed: diabetes",
    ]
    assert body["asana_task_created"] is True
    assert len(asana_calls) == 1
    name, notes = asana_calls[0]
    assert name == "Compliance Violation Detected in PII Data.csv"
    assert "diabetes" in notes
    # the CSV content actually reached the model
    assert model_output.prompts and model_output.prompts[0].strip()


def test_clean_file_files_no_asana_task(client, model_output, asana_calls):
    model_output.value = "NONE"
    res = client.post("/api/analyze", files={"file": ("notes.txt", b"Quarterly roadmap review.", "text/plain")})
    assert res.status_code == 200
    assert res.json()["violations"] == []
    assert res.json()["asana_task_created"] is False
    assert asana_calls == []


def test_empty_text_returns_note_without_calling_model(client, model_output, asana_calls):
    res = client.post("/api/analyze", files={"file": ("blank.txt", b"   \n\t ", "text/plain")})
    assert res.status_code == 200
    assert res.json() == {"filename": "blank.txt", "violations": [], "note": "No content found to analyze."}
    assert model_output.prompts == []
    assert asana_calls == []


def test_unsupported_type_is_rejected(client):
    res = client.post("/api/analyze", files={"file": ("photo.png", b"\x89PNG", "image/png")})
    assert res.status_code == 400
    assert "CSV, PDF, TXT, WAV or MP3" in res.json()["detail"]


def test_csv_with_generic_mime_is_accepted_by_extension(client, model_output, asana_calls):
    res = client.post(
        "/api/analyze",
        files={"file": ("export.csv", b"name,email\nJane,jane@example.com\n", "application/octet-stream")},
    )
    assert res.status_code == 200
    assert "jane@example.com" in model_output.prompts[0]


def test_pdf_text_is_extracted(client, model_output, asana_calls):
    import pymupdf as fitz

    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Patient Jane Roe, MRN 12345, has asthma.")
    pdf_bytes = doc.tobytes()
    res = client.post("/api/analyze", files={"file": ("chart.pdf", pdf_bytes, "application/pdf")})
    assert res.status_code == 200
    assert "MRN 12345" in model_output.prompts[0]


def test_audio_is_transcribed_then_analyzed(client, model_output, asana_calls, monkeypatch):
    import main

    seen = {}

    def fake_transcribe(path, content_type=None):
        seen["content_type"] = content_type
        return "The patient John Doe was diagnosed with hepatitis."

    monkeypatch.setattr(main, "transcribe_audio", fake_transcribe)
    model_output.value = "- [HIPAA] Diagnosis disclosed for John Doe"
    res = client.post("/api/analyze", files={"file": ("meeting.wav", b"RIFF....WAVE", "audio/wav")})
    assert res.status_code == 200
    assert res.json()["violations"] == ["[HIPAA] Diagnosis disclosed for John Doe"]
    assert "hepatitis" in model_output.prompts[0]
    assert len(asana_calls) == 1


def test_missing_credentials_returns_503(client, asana_calls):
    # No stub: the real lazy watsonx client raises because no env is set.
    res = client.post("/api/analyze", files={"file": ("notes.txt", b"Jane's phone is 555-0100", "text/plain")})
    assert res.status_code == 503
    assert "IBM_API_KEY" in res.json()["detail"]
    assert asana_calls == []


def test_generate_report_returns_multipage_pdf(client):
    import pymupdf as fitz

    violations = ["[GDPR] " + "x" * 500] + [f"[HIPAA] finding {i}" for i in range(80)]
    res = client.post("/api/generate-report", json=violations)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF")
    with fitz.open(stream=res.content, filetype="pdf") as doc:
        assert doc.page_count >= 2
        text = "".join(page.get_text() for page in doc)
    assert "finding 79" in text
    assert "x" * 90 in text  # the long line was wrapped, not truncated


def test_generate_report_with_no_violations(client):
    res = client.post("/api/generate-report", json=[])
    assert res.status_code == 200
    assert res.content.startswith(b"%PDF")
