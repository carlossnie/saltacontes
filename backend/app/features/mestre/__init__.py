"""Mestre: the teacher's view of a class, with no one-by-one assessment.

Per child: sentences read, words correct per minute, comprehension, words looked up, where they get stuck.
In memory only (domain.progres). API: docs/API.md#mestre.
"""

from __future__ import annotations

from fastapi import APIRouter

from ...core.context import Context
from ...domain.progres import PROGRES


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/mestre/informe")
    def informe(classe: str = "DEMO"):
        alumnes = PROGRES.classe(classe)
        return {"classe": classe.strip().upper() or "DEMO",
                "alumnes": [{"alumne": nom, **a.resum()} for nom, a in sorted(alumnes.items())]}

    return r
