"""Mock models: no network, no weights, deterministic. Default provider (`*_PROVIDER=mock`).

The mock LLM never answers: every call raises `ModelError`, so with `mock` the whole app runs on
its rule-based paths (product rule 3). Tests of the model path use `ScriptedLLM` (tests/conftest.py),
which answers per prompt `task`.
"""

from __future__ import annotations

import io
import wave

from .base import ASR, LLM, MT, TTS, ASRSegment, ModelError


def wav_seconds(data: bytes) -> float | None:
    """Duration of a WAV, or None if it is not one (the mock then ignores it)."""
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError):
        return None


class MockASR(ASR):
    name = "mock"
    # What the mock ASR "hears": the first sentence of the demo tale (data/contes/drac-petit.json), so the reading
    # flow works end to end on mock.
    TEXT = "Hi havia una vegada un drac petit que vivia al bosc."

    def transcribe(self, data: bytes, mime: str = "audio/wav") -> str:
        if not data:
            raise ModelError("Àudio buit")
        return self.TEXT

    # A short fake recording with timestamps, for long-audio flows with no model.
    MEETING = [
        (0.0, 4.2, "Bon dia a tothom, comencem."),
        (4.2, 9.8, "Això és una gravació de prova."),
        (9.8, 15.5, "Té tres frases amb temps."),
    ]

    def transcribe_segments(self, data: bytes, mime: str = "audio/wav") -> list[ASRSegment]:
        if not data:
            raise ModelError("Àudio buit")
        d = wav_seconds(data)
        lines = self.MEETING if d is None or d < 5 else [m for m in self.MEETING if m[1] <= d + 0.01] or self.MEETING[:1]
        return [ASRSegment(t, a, b) for a, b, t in lines]


class MockLLM(LLM):
    name = "mock"

    def chat(self, messages, *, task=None, temperature=0.2, max_tokens=512) -> str:
        raise ModelError(f"mock: sense model per a {task or 'xat'}")


class MockMT(MT):
    name = "mock"

    def translate(self, text: str, src: str, tgt: str) -> str:
        return text if src == tgt else f"[{tgt}] {text}"


def silence_wav(seconds: float = 0.3, rate: int = 22050) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\0\0" * int(seconds * rate))
    return buf.getvalue()


class MockTTS(TTS):
    name = "mock"

    def synthesize(self, text: str, accent: str = "central", voice: str | None = None) -> bytes:
        return silence_wav()
