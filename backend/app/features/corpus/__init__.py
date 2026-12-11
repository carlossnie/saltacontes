"""Corpus: read-only explorer endpoints for the scraped Catalan children's tales (ages 3-8).

API: docs/API.md#corpus. Serves the pinned corpus built offline by `scripts/scrape_corpus_contes.py`.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ...core.context import Context
from ...domain import corpus


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/corpus/contes")
    def llista(
        q: str = "",
        edat: Optional[int] = Query(default=None, ge=3, le=8),
        edat_min: Optional[int] = Query(default=None, ge=3, le=8),
        edat_max: Optional[int] = Query(default=None, ge=3, le=8),
        tipus: str = "",
        genere: str = "",
        epoca: str = "",
        font: str = "",
        ordena: str = "edat",
    ):
        return corpus.cerca(
            q=q,
            edat=edat,
            edat_min=edat_min,
            edat_max=edat_max,
            tipus=tipus,
            genere=genere,
            epoca=epoca,
            font=font,
            ordena=ordena,
        )

    @r.get("/api/corpus/contes/{id_}")
    def detall(id_: str):
        c = corpus.conte(id_)
        if c is None:
            raise HTTPException(404, "No s'ha trobat cap conte amb aquest identificador.")
        return c

    return r
