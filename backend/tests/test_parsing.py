from speech import audio_content_type, join_transcript
from watsonchat import build_prompt, parse_violations


def test_none_means_clean():
    assert parse_violations("NONE") == []
    assert parse_violations("  none.\n") == []
    assert parse_violations("No violations found.") == []
    assert parse_violations("") == []
    assert parse_violations(None) == []


def test_bullets_are_extracted():
    out = "Findings:\n- [GDPR] Email exposed: a@b.com\n* [HIPAA] Diagnosis: flu\n1. [GDPR] Phone: 555-0100"
    assert parse_violations(out) == [
        "[GDPR] Email exposed: a@b.com",
        "[HIPAA] Diagnosis: flu",
        "[GDPR] Phone: 555-0100",
    ]


def test_fallback_keeps_unformatted_findings():
    out = "Here are the findings:\nThe text contains the email john@x.com.\nIt also names a diagnosis."
    assert parse_violations(out) == [
        "The text contains the email john@x.com.",
        "It also names a diagnosis.",
    ]


def test_prompt_contains_text_and_format_rules():
    prompt = build_prompt("Patient Jane")
    assert "Patient Jane" in prompt
    assert "NONE" in prompt and "- [HIPAA]" in prompt


def test_transcript_joins_every_segment():
    response = {
        "results": [
            {"alternatives": [{"transcript": "first sentence "}]},
            {"alternatives": [{"transcript": "second sentence"}]},
            {"alternatives": []},
        ]
    }
    assert join_transcript(response) == "first sentence second sentence"
    assert join_transcript({"results": []}) == ""


def test_audio_content_type_never_raw_l16():
    assert audio_content_type("a.wav", "audio/x-wav") == "audio/wav"
    assert audio_content_type("a.mp3", "application/octet-stream") == "audio/mp3"
    assert audio_content_type("a.flac", "audio/flac") == "audio/flac"
