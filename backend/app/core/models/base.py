"""Interfaces of the four model pieces (ASR, LLM, MT, TTS) and the one error they raise.

Every implementation raises `ModelError` when the model cannot answer (network, timeout, bad reply).
Callers catch it and fall back to rules (product rule 3), so a failing model never breaks a flow.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

# Accent -> default speaker of projecte-aina/matxa-tts-cat-multiaccent
# (model card: balear quim/olga, central grau/elia, nord-occidental pere/emma, valencia lluc/gina).
# The event TTS (matxa-tts-ca) is central only; the other accents need a local Matxa server (TTS_PROVIDER=local).
MATXA_VOICES: dict[str, str] = {
    "central": "grau",
    "nord-occidental": "pere",
    "valencia": "lluc",
    "balear": "quim",
}


class ModelError(Exception):
    """The model could not answer; use the rule-based path."""


class ModelBusy(ModelError):
    """The gateway is overloaded (HTTP 429 or 5xx after retries). `status` is the upstream code, `retry_after` the
    seconds it asked us to wait (`Retry-After`), or None. Still a `ModelError`: every rule fallback keeps working."""

    def __init__(self, message: str, status: int = 429, retry_after: float | None = None):
        super().__init__(message)
        self.status, self.retry_after = status, retry_after


@dataclass
class ASRSegment:
    text: str
    start: Optional[float] = None  # seconds from the start of the audio
    end: Optional[float] = None
    speaker: Optional[str] = None  # when the ASR labels speakers itself


class ASR:
    name = "asr"

    def transcribe(self, data: bytes, mime: str = "audio/wav") -> str:
        raise NotImplementedError

    def transcribe_segments(self, data: bytes, mime: str = "audio/wav") -> list[ASRSegment]:
        """Text with timestamps. Default: the whole text as one segment with no times."""
        return [ASRSegment(self.transcribe(data, mime))]


class LLM:
    name = "llm"
    consens = 1  # parallel samples per child-facing call (core.consens); real models take LLM_CONSENS

    def chat(self, messages: list[dict], *, task: str | None = None, temperature: float = 0.2, max_tokens: int = 512) -> str:
        """`task` names the prompt (prompts/<task>.txt); mocks and logs use it."""
        raise NotImplementedError


class MT:
    name = "mt"

    def translate(self, text: str, src: str, tgt: str) -> str:
        raise NotImplementedError


class TTS:
    name = "tts"

    def synthesize(self, text: str, accent: str = "central", voice: str | None = None) -> bytes:
        """Return WAV bytes."""
        raise NotImplementedError
