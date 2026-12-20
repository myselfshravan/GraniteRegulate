"""Environment-driven configuration shared by the IBM and Asana clients.

Nothing here reads credentials at import time, so the API boots (and the test
suite runs) without any secrets. Missing settings surface as
``ServiceNotConfigured`` when a request actually needs the service.
"""
import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL_ID = "ibm/granite-4-h-small"
DEFAULT_WATSONX_URL = "https://us-south.ml.cloud.ibm.com"
DEFAULT_ALLOWED_ORIGINS = "http://localhost:8080"


class ServiceNotConfigured(RuntimeError):
    """A required environment variable for an external service is missing."""


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or default


def require(*names: str) -> list[str]:
    values = [env(n) for n in names]
    missing = [n for n, v in zip(names, values) if not v]
    if missing:
        raise ServiceNotConfigured(
            f"{' and '.join(names)} must be set (missing: {', '.join(missing)}). "
            "Copy backend/.env.example to backend/.env and fill it in."
        )
    return values  # type: ignore[return-value]


def watsonx_configured() -> bool:
    return bool(env("IBM_API_KEY") and env("IBM_PROJECT_ID"))


def stt_configured() -> bool:
    return bool(env("IBM_API_KEY") and env("IBM_SPEECH_TO_TEXT_URL"))


def asana_configured() -> bool:
    return bool(env("ASANA_PAT") and env("ASANA_PROJECT_GID"))


def allowed_origins() -> list[str]:
    raw = env("ALLOWED_ORIGINS", DEFAULT_ALLOWED_ORIGINS) or ""
    return [o.strip() for o in raw.split(",") if o.strip()]
