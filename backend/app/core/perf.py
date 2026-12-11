"""Developer profiling: per-request phase timings sent as a `Server-Timing` header (browser DevTools → Network → Timing).

`main.py` opens a request scope (`inicia`) and writes the header (`capcalera`); code marks phases with `fase("nom")`,
and `instrumenta(models)` times every model call (llm.chat, mt.translate, tts.synthesize…) with no change to callers.
A phase run several times in one request is summed and counted. Nothing is recorded outside a request scope.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from typing import Optional

_fases: ContextVar[Optional[dict]] = ContextVar("perf_fases", default=None)

# model piece -> methods to time
METODES = {
    "asr": ("transcribe", "transcribe_segments"),
    "llm": ("chat",),
    "mt": ("translate",),
    "tts": ("synthesize",),
    "decisor": ("pregunta", "tria", "si_no"),
}


def inicia() -> dict:
    """Start collecting phases for the current request; returns the dict the phases are added to."""
    d: dict = {}
    _fases.set(d)
    return d


def registra(nom: str, ms: float) -> None:
    d = _fases.get()
    if d is None:
        return
    tot, n = d.get(nom, (0.0, 0))
    d[nom] = (tot + ms, n + 1)


@contextmanager
def fase(nom: str):
    t0 = time.perf_counter()
    try:
        yield
    finally:
        registra(nom, (time.perf_counter() - t0) * 1000)


def _token(nom: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in nom) or "x"


def capcalera(d: dict, total_ms: float) -> str:
    """`Server-Timing` value: the total first, then each phase (`desc` = original name and call count)."""
    parts = [f"total;dur={total_ms:.1f}"]
    for nom, (ms, n) in d.items():
        desc = nom + (f" x{n}" if n > 1 else "")
        parts.append(f'{_token(nom)};dur={ms:.1f};desc="{desc}"')
    return ", ".join(parts)


def _envolta(obj, peca: str, metode: str) -> None:
    original = getattr(obj, metode, None)
    if not callable(original) or getattr(original, "_perf", False):
        return
    nom = f"{peca}.{metode}"

    @wraps(original)
    def amb_temps(*a, **k):
        with fase(nom):
            return original(*a, **k)

    amb_temps._perf = True
    try:
        setattr(obj, metode, amb_temps)
    except (AttributeError, TypeError):  # slots or frozen objects: left untimed
        pass


def instrumenta(models) -> None:
    """Time every model call of `models` (core.models.Models). Idempotent."""
    for peca, metodes in METODES.items():
        obj = getattr(models, peca, None)
        if obj is None:
            continue
        for m in metodes:
            _envolta(obj, peca, m)
