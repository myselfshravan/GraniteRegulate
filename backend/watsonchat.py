"""GDPR / HIPAA violation analysis with IBM Granite on watsonx.ai."""
import re
from functools import lru_cache

from ibm_watsonx_ai import Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

from config import DEFAULT_MODEL_ID, DEFAULT_WATSONX_URL, env, require

PARAMS = {
    GenParams.DECODING_METHOD: "greedy",
    GenParams.MAX_NEW_TOKENS: 768,
    GenParams.REPETITION_PENALTY: 1.05,
}

PROMPT_TEMPLATE = """You are a privacy compliance auditor. Review the text below for GDPR and HIPAA exposures.
Look for Personally Identifiable Information (names, emails, phone numbers, postal addresses,
national IDs, account numbers) and Protected Health Information (diagnoses, conditions,
treatments, prescriptions, medical record numbers, insurance details tied to a person).

Output rules:
- Write one finding per line.
- Start every line with "- " followed by the regulation in brackets, e.g.
  - [HIPAA] Patient diagnosis disclosed: John Doe has type 2 diabetes
  - [GDPR] Personal email address exposed: jane@example.com
- If there are no findings, reply with exactly: NONE
- Do not add any introduction, summary or closing text.

Text to analyze:
---
{text}
---
Findings:
"""

# Lines a model tends to add around its findings; never treated as violations.
_BOILERPLATE = re.compile(
    r"^(findings|analysis|output|here (are|is)|the following|summary|note)\b.*:?\s*$",
    re.IGNORECASE,
)
_BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+(.*\S)\s*$")
_NONE = re.compile(r"^\W*(none|no violations?( found| detected)?)\W*$", re.IGNORECASE)


@lru_cache(maxsize=1)
def get_model() -> ModelInference:
    api_key, project_id = require("IBM_API_KEY", "IBM_PROJECT_ID")
    return ModelInference(
        model_id=env("GRANITE_MODEL_ID", DEFAULT_MODEL_ID),
        credentials=Credentials(url=env("WATSONX_URL", DEFAULT_WATSONX_URL), api_key=api_key),
        project_id=project_id,
        params=PARAMS,
    )


def build_prompt(text: str) -> str:
    return PROMPT_TEMPLATE.format(text=text)


def parse_violations(output: str | None) -> list[str]:
    """Turn raw model output into a list of findings ([] means clean).

    Bullet lines win. If the model ignored the bullet format, fall back to the
    non-boilerplate lines so findings are never silently dropped.
    """
    if not output or not output.strip():
        return []
    lines = [ln.strip() for ln in output.strip().splitlines() if ln.strip()]
    if len(lines) == 1 and _NONE.match(lines[0]):
        return []
    bullets = [m.group(1) for ln in lines if (m := _BULLET.match(ln))]
    if bullets:
        return [b for b in bullets if not _NONE.match(b)]
    return [ln for ln in lines if not _BOILERPLATE.match(ln) and not _NONE.match(ln)]


def analyze_text_for_violations(text_to_analyze: str) -> str:
    """Return Granite's raw findings text for ``text_to_analyze``."""
    result = get_model().generate_text(prompt=build_prompt(text_to_analyze))
    return result if isinstance(result, str) else str(result)


if __name__ == "__main__":
    sample = (
        "Patient John Doe, email john.doe@email.com, called to report a fever. "
        "His address is 123 Main St. Dr. Smith prescribed him medicine."
    )
    raw = analyze_text_for_violations(sample)
    print(raw)
    print(parse_violations(raw))
