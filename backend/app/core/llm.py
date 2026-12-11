"""Calling the LLM the one safe way: prompt from `prompts/<task>.txt`, `None` on any model failure, JSON checked.

Every caller must have a rule-based answer for `None` (product rule: rule-based fallback), so the app works on
`mock` and survives a gateway outage.
"""

from __future__ import annotations

import json
import logging
import re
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
    try:
        return llm.chat([{"role": "system", "content": prompt(task)}, {"role": "user", "content": user}],
                        task=task, temperature=temperature, max_tokens=max_tokens)
    except ModelError as e:
        log.info("LLM unavailable for %s: %s", task, e)
        return None


_JSON = re.compile(r"\{.*\}", re.S)


def ask_json(llm: LLM, task: str, user: str, *, required: tuple[str, ...] = (), max_tokens: int = 256) -> Optional[dict[str, Any]]:
    """`ask`, then the first JSON object in the answer (models wrap it in prose or ```json fences). None when the
    model failed, the JSON is invalid, or a `required` key is missing: the caller then takes its rule path."""
    text = ask(llm, task, user, max_tokens=max_tokens)
    if not text:
        return None
    m = _JSON.search(text)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return None
    if not isinstance(data, dict) or any(k not in data for k in required):
        return None
    return data
