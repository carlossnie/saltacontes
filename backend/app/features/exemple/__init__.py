"""Example feature: the smallest idea that uses an AINA model with a rule-based fallback.

Copy this folder to start a new idea (see `features/README.md`), then drop `exemple` from FEATURES.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...core.llm import ask
from ...core.security import heavy

PAGE = "index.html"  # path under frontend/ served at / when this is the first mounted feature


class Pregunta(BaseModel):
    text: str


def respon(llm, text: str) -> dict:
    """The model's answer, or a fixed rule-based one when there is no model (mock, outage)."""
    model = ask(llm, "exemple_resposta", text[:1000])
    if model:
        return {"resposta": model, "via": "model"}
    return {"resposta": f"He rebut: «{text.strip()}». Ara mateix responc sense model.", "via": "regles"}


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/exemple/")  # calls the LLM: stricter rate limit on public deploys

    @r.post("/api/exemple/pregunta")
    def pregunta(p: Pregunta):
        if not p.text.strip():
            raise HTTPException(400, "Escriu alguna cosa.")
        return respon(ctx.models.llm, p.text)

    return r
