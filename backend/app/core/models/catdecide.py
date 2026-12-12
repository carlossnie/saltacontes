"""CatDecide-1 client: `POST /systemone` picks an option with a calibrated confidence and a `decided` flag.

It never writes text. `decided: false` means «do not act automatically»: callers fall back to rules or say they
could not decide. With no gateway the decider is `None` and everything runs on rules (product rule 3).

The event gateway (hackathon-api.applied-intelligence.bsc.es) has no `/systemone`: it serves CatDecide through
`/chat/completions` with a text form («Text: … / Pregunta: … / Opcions: a; b») and answers a markdown table of
probabilities without `decided`. On a 404 the client switches to that form for good and sets `decided` when the top
option reaches `DECIDED_MIN`.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Optional

from .base import ModelError
from .http_models import _post

log = logging.getLogger(__name__)

# Chat form only (no `decided` there): the top option must reach this probability to act on it automatically.
DECIDED_MIN = 0.8
_RE_TRIA = re.compile(r"→\s*\*\*(.+?)\*\*\s*\(([\d.,]+)\s*%\)")
_SI = {"sí", "si", "yes", "true"}
_NO = {"no", "false"}


@dataclass
class Decisio:
    choice: Optional[str]
    confidence: float
    decided: bool


class CatDecide:
    name = "catdecide-1"

    def __init__(self, base_url: str, model: str, token: str | None, timeout: float = 30):
        self.url = base_url.rstrip("/") + "/systemone"
        self.chat_url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.token, self.timeout = model, token, timeout
        self.mode = "systemone"  # becomes "chat" after the first 404 on /systemone

    def pregunta(self, state: str, questions: dict) -> dict[str, Decisio]:
        if self.mode == "systemone":
            try:
                return self._systemone(state, questions)
            except ModelError as e:
                if "HTTP 404" not in str(e):
                    raise
                log.info("catdecide: no /systemone on this gateway, using /chat/completions")
                self.mode = "chat"
        return self._chat(state, questions)

    def _systemone(self, state: str, questions: dict) -> dict[str, Decisio]:
        body = {"model": self.model, "state": state, "questions": questions}
        r = _post(self.url, token=self.token, timeout=self.timeout, retries=1, content=json.dumps(body),
                  headers={"Content-Type": "application/json"})
        try:
            answers = r.json()["answers"]
            return {k: Decisio(str(v.get("choice")) if v.get("choice") is not None else None,
                               float(v.get("confidence") or 0.0), bool(v.get("decided")))
                    for k, v in answers.items()}
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as e:
            raise ModelError(f"{self.url}: resposta inesperada ({type(e).__name__})") from e

    def _chat(self, state: str, questions: dict) -> dict[str, Decisio]:
        names = list(questions)
        r = _post(self.chat_url, token=self.token, timeout=self.timeout, retries=1,
                  content=json.dumps({"model": self.model, "messages": [
                      {"role": "user", "content": _chat_prompt(state, [questions[n] for n in names])}]}),
                  headers={"Content-Type": "application/json"})
        try:
            content = r.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, TypeError, IndexError, RecursionError) as e:
            raise ModelError(f"{self.chat_url}: resposta inesperada ({type(e).__name__})") from e
        if not isinstance(content, str):
            raise ModelError(f"{self.chat_url}: resposta inesperada (no és text)")
        found = _RE_TRIA.findall(content)
        if len(found) != len(names):
            raise ModelError(f"{self.chat_url}: resposta inesperada ({content[:120]!r})")
        out = {}
        for name, (label, pct) in zip(names, found):
            try:
                confidence = float(pct.replace(",", ".")) / 100
            except ValueError as e:
                raise ModelError(f"{self.chat_url}: percentatge invàlid") from e
            if not 0.0 <= confidence <= 1.0:
                raise ModelError(f"{self.chat_url}: percentatge fora de rang")
            choice = _back_to_id(questions[name], label)
            out[name] = Decisio(choice, confidence, choice is not None and confidence >= DECIDED_MIN)
        return out

    def tria(self, state: str, opcions: dict[str, str]) -> Decisio:
        """One `choice` question. `opcions` = {id: description in words}."""
        return self.pregunta(state, {"q": {"type": "choice", "criteria": opcions}})["q"]

    def si_no(self, state: str, pregunta: str) -> Decisio:
        """`noul` question: choice is «true»/«false»."""
        return self.pregunta(state, {"q": {"type": "noul", "question": pregunta}})["q"]


def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def _option(text: str) -> str:
    return _one_line(text).replace(";", ",")


def _chat_prompt(state: str, questions: list[dict]) -> str:
    """The gateway's text form. The state goes on one line so it cannot open a question of its own."""
    lines = [f"Text: {_one_line(state)}"]
    for q in questions:
        kind = q.get("type")
        lines.append(f"Pregunta: {_one_line(q.get('question') or 'Quina opció descriu millor el text?')}")
        if kind == "choice":
            lines.append("Opcions: " + "; ".join(_option(v) for v in q.get("criteria", {}).values()))
        elif kind == "score":
            lines.append("Nivells: " + "; ".join(_option(v) for v in q.get("criteria", [])))
    return "\n".join(lines)


def _back_to_id(q: dict, label: str) -> Optional[str]:
    """The chat answer names the option by its words; give back the id the /systemone form would have returned."""
    key = _option(label).casefold()
    kind = q.get("type")
    if kind == "noul":
        return "true" if key in _SI else "false" if key in _NO else None
    if kind == "score":
        levels = [_option(v).casefold() for v in q.get("criteria", [])]
        return str(levels.index(key)) if key in levels else None
    for k, v in q.get("criteria", {}).items():
        if _option(v).casefold() == key:
            return str(k)
    return None
