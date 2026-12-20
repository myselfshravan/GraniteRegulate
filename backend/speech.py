"""Audio transcription with IBM Watson Speech to Text."""
import mimetypes
import os
from functools import lru_cache

from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibm_watson import SpeechToTextV1

from config import require

# Formats Watson STT decodes from the file header; anything else is auto-detected.
_AUDIO_TYPES = {".wav": "audio/wav", ".mp3": "audio/mp3", ".mpeg": "audio/mpeg"}


@lru_cache(maxsize=1)
def get_stt() -> SpeechToTextV1:
    api_key, service_url = require("IBM_API_KEY", "IBM_SPEECH_TO_TEXT_URL")
    stt = SpeechToTextV1(authenticator=IAMAuthenticator(api_key))
    stt.set_service_url(service_url)
    return stt


def audio_content_type(path: str, declared: str | None = None) -> str | None:
    ext = os.path.splitext(path)[1].lower()
    if ext in _AUDIO_TYPES:
        return _AUDIO_TYPES[ext]
    if declared and declared.startswith("audio/"):
        return declared
    return mimetypes.guess_type(path)[0]  # None lets Watson auto-detect


def join_transcript(response: dict) -> str:
    """Join every result segment; long recordings come back as many segments."""
    parts = []
    for result in response.get("results", []):
        alternatives = result.get("alternatives") or []
        if alternatives and alternatives[0].get("transcript"):
            parts.append(alternatives[0]["transcript"].strip())
    return " ".join(p for p in parts if p)


def transcribe_audio(audio_file_path: str, content_type: str | None = None) -> str:
    with open(audio_file_path, "rb") as audio_file:
        response = get_stt().recognize(
            audio=audio_file,
            content_type=audio_content_type(audio_file_path, content_type),
        ).get_result()
    return join_transcript(response)


if __name__ == "__main__":
    import sys

    print(transcribe_audio(sys.argv[1] if len(sys.argv) > 1 else "test_files/HIPAA Violation Meeting.wav"))
