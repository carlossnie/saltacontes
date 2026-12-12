"""Jocs: comprehension questions per tale and review of the words the child looked up or missed.

Questions are pinned in each tale (literal and inference, human-reviewed). API: docs/API.md#jocs.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...domain import contes
from ...domain.progres import PROGRES


class Resposta(BaseModel):
    conte: str
    pregunta: int
    opcio: int
    alumne: str = "anonim"
    classe: str = "DEMO"


def _preguntes(conte_id: str) -> list[dict]:
    c = contes.conte(conte_id)
    if not c:
        raise HTTPException(404, "No trobo aquest conte.")
    return c["preguntes"]


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/jocs/preguntes/{conte_id}")
    def preguntes(conte_id: str):
        return {"preguntes": [{k: q[k] for k in ("tipus", "pregunta", "opcions")} for q in _preguntes(conte_id)]}

    @r.post("/api/jocs/resposta")
    def resposta(p: Resposta):
        qs = _preguntes(p.conte)
        if not 0 <= p.pregunta < len(qs):
            raise HTTPException(404, "Aquesta pregunta no existeix.")
        ok = p.opcio == qs[p.pregunta]["correcta"]
        PROGRES.alumne(p.classe, p.alumne).registra_resposta(qs[p.pregunta].get("tipus", "literal"), ok)
        return {"correcta": ok, "solucio": qs[p.pregunta]["correcta"]}

    @r.get("/api/jocs/repas")
    def repas(alumne: str = "anonim", classe: str = "DEMO"):
        a = PROGRES.alumne(classe, alumne)
        return {"consultades": list(a.consultades), "encallades": [w for w, _ in a.encallades.most_common(10)]}

    return r
