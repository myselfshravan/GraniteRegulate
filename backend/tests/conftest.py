import pytest
from fastapi.testclient import TestClient

import main
import speech
import watsonchat

ENV_VARS = (
    "IBM_API_KEY",
    "IBM_PROJECT_ID",
    "IBM_SPEECH_TO_TEXT_URL",
    "ASANA_PAT",
    "ASANA_PROJECT_GID",
)


@pytest.fixture(autouse=True)
def no_credentials(monkeypatch):
    """Every test starts with no IBM / Asana credentials and fresh clients."""
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    watsonchat.get_model.cache_clear()
    speech.get_stt.cache_clear()
    yield
    watsonchat.get_model.cache_clear()
    speech.get_stt.cache_clear()


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def asana_calls(monkeypatch):
    calls = []

    def fake_create(name, notes):
        calls.append((name, notes))
        return True

    monkeypatch.setattr(main, "create_asana_task", fake_create)
    return calls


@pytest.fixture
def model_output(monkeypatch):
    """Stub Granite: set ``model_output.value`` to what the model should return."""

    class Stub:
        value = "NONE"
        prompts: list[str] = []

    def fake_analyze(text):
        Stub.prompts.append(text)
        return Stub.value

    monkeypatch.setattr(main, "analyze_text_for_violations", fake_analyze)
    return Stub
