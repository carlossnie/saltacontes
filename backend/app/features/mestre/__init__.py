"""Mestre: the teacher's view of a class, with no one-by-one assessment.

Per child: sentences and pages read, words correct per minute, accuracy, time, comprehension, words looked up, where they get stuck.
In memory only (domain.progres). API: docs/API.md#mestre.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...domain.progres import PROGRES


def _agrega(rs: list[dict]) -> dict:
    """Class totals: sums, and the mean of the children's non-empty rates."""
    def mitjana(k):
        v = [x[k] for x in rs if x[k] is not None]
        return round(sum(v) / len(v), 2) if v else None
    return {"alumnes": len(rs), "pagines_llegides": sum(x["pagines_llegides"] for x in rs),
            "temps_s": round(sum(x["temps_s"] for x in rs), 1),
            "paraules_consultades": sum(len(x["paraules_consultades"]) for x in rs),
            "ppm_global": mitjana("ppm_global"), "precisio": mitjana("precisio")}


class Assignacio(BaseModel):
    classe: str = "DEMO"
    contes: list[str]


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/mestre/assignats")
    def assignats(classe: str = "DEMO"):
        return {"contes": PROGRES.assignats(classe)}

    @r.post("/api/mestre/assignats")
    def assigna(a: Assignacio):
        return {"contes": PROGRES.assigna(a.classe, a.contes[:50])}

    @r.get("/api/mestre/informe")
    def informe(classe: str = "DEMO"):
        alumnes = PROGRES.classe(classe)
        rs = [{"alumne": nom, **a.resum()} for nom, a in sorted(alumnes.items())]
        return {"classe": classe.strip().upper() or "DEMO", "alumnes": rs, "classe_resum": _agrega(rs)}

    @r.get("/api/mestre/alumne")
    def alumne(alumne: str, classe: str = "DEMO"):
        a = PROGRES.classe(classe).get(alumne.strip()[:40])
        if a is None:
            raise HTTPException(404, "No hi ha cap lectura d'aquest nom.")
        return {"alumne": alumne.strip()[:40], **a.resum()}

    return r
