"""Calling the LLM the one safe way: prompt from `prompts/<task>.txt`, `None` on any model failure, JSON checked.

Every caller must have a rule-based answer for `None` (product rule: rule-based fallback), so the app works on
`mock` and survives a gateway outage.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from typing import Any, Optional

from .config import PROMPTS_DIR
from .models import LLM, ModelError

log = logging.getLogger(__name__)


@lru_cache(maxsize=None)
def prompt(task: str) -> str:
    """The system prompt of a task: `backend/app/prompts/<task>.txt` (Catalan). Feature-only tasks are prefixed
    with the feature name (`escriure_escenes`)."""
    return (PROMPTS_DIR / f"{task}.txt").read_text(encoding="utf-8").strip()


def ask(llm: LLM, task: str, user: str, *, max_tokens: int = 256, temperature: float = 0.1) -> Optional[str]:
    """The model's answer, or None when it cannot answer (mock, network, timeout, empty reply)."""
    messages = [{"role": "system", "content": prompt(task)}, {"role": "user", "content": user}]
    try:
        text = llm.chat(messages, task=task, temperature=temperature, max_tokens=max_tokens)
    except ModelError as e:
        log.info("LLM unavailable for %s (%s)", task, type(e).__name__)
        return None
    except Exception as e:  # noqa: BLE001 - a client bug or odd reply must not leave the child without an answer
        log.warning("LLM client failed for %s (%s)", task, type(e).__name__)
        return None
    return text if isinstance(text, str) and text.strip() else None


def _objecte(text: str) -> Any:
    """The first JSON value starting at the first "{" (prose and ```json fences around it are ignored).

    ALIA sometimes stops before the last closing brackets (seen on 11 Dec: `{"escenes": [...]` with no final "}"):
    if parsing fails, close what is still open outside strings and try once more."""
    i = text.find("{")
    if i < 0:
        return None
    s, dec = text[i:], json.JSONDecoder()
    try:
        return dec.raw_decode(s)[0]
    except RecursionError:
        return None
    except ValueError:
        pass
    obert: list[str] = []
    cadena = escapat = False
    for ch in s:
        if cadena:
            escapat, cadena = (False, cadena) if escapat else (ch == "\\", ch != '"')
        elif ch == '"':
            cadena = True
        elif ch in "{[":
            obert.append("}" if ch == "{" else "]")
        elif ch in "}]" and obert:
            obert.pop()
    if cadena or not obert:
        return None
    try:
        return dec.raw_decode(s.rstrip().rstrip(",") + "".join(reversed(obert)))[0]
    except (ValueError, RecursionError):
        return None


def ask_json(llm: LLM, task: str, user: str, *, required: tuple[str, ...] = (), max_tokens: int = 256) -> Optional[dict[str, Any]]:
    """`ask`, then the first JSON object in the answer (models wrap it in prose or ```json fences, or leave the last
    brackets open). None when the model failed, the JSON is invalid, or a `required` key is missing: the caller then
    takes its rule path."""
    text = ask(llm, task, user, max_tokens=max_tokens)
    if not text:
        return None
    data = _objecte(text)
    if not isinstance(data, dict) or any(k not in data for k in required):
        return None
    return data
