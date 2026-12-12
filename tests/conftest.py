import os
import sys
from pathlib import Path

import pytest

# A developer's real .env (with the AINA key) must never change what the tests see: everything runs on mock.
os.environ["DOTENV"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.models import Models  # noqa: E402
from app.core.models.base import LLM  # noqa: E402
from app.core.models.mock import MockASR, MockLLM, MockMT, MockTTS  # noqa: E402


class ScriptedLLM(LLM):
    """Fake LLM that answers per prompt task, to test the model path (the mock LLM never answers)."""

    name = "scripted"

    def __init__(self, answers: dict[str, str]):
        self.answers = answers
        self.calls: list[str] = []

    def chat(self, messages, *, task=None, temperature=0.2, max_tokens=512):
        self.calls.append(task)
        if task in self.answers:
            return self.answers[task]
        return MockLLM().chat(messages, task=task)


@pytest.fixture
def mock_models():
    return Models(asr=MockASR(), llm=MockLLM(), mt=MockMT(), tts=MockTTS())


@pytest.fixture(autouse=True)
def _reset_gateway_circuit():
    """The gateway circuit breaker is module state: never let one test's 'down' host leak into another."""
    from app.core import api as core_api
    from app.core.models import http_models
    http_models.reset_circuit()
    core_api.buida_cau_veu()  # the voice cache is module state too
    yield
    http_models.reset_circuit()
