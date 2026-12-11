"""Família: a parent's read-only view of one child's reading, with the child's nickname + class code.

Same report as the teacher sees for one child (domain.progres), plus the tales read. GET only: never creates a
pupil, never shows another child or the class. API: docs/API.md#familia.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ...core.context import Context
from ...domain import contes
from ...domain.progres import PROGRES


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/familia/informe")
    def informe(alumne: str, classe: str):
        a = PROGRES.busca(classe, alumne) if alumne.strip() and classe.strip() else None
        if a is None:
            raise HTTPException(404, "Encara no hi ha cap lectura amb aquest nom i codi de classe.")
        llegits = []
        for id_, n in sorted(a.pagines_per_conte().items()):
            t = contes.conte(id_)
            if t:
                llegits.append({"id": id_, "titol": t["titol"], "pagines_llegides": n, "pagines": len(t["pagines"])})
        return {"alumne": alumne.strip()[:40], "classe": classe.strip().upper()[:20], **a.resum(), "contes": llegits}

    return r
