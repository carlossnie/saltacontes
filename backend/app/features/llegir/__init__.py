"""Llegir: the child reads a tale aloud, sentence by sentence; a recognised sentence makes its scene move.

Whisper hears, `domain.alineacio` compares with the expected sentence (tolerant), Matxa reads it first if asked
(`/api/tts`), SalamandraTA gives a limited number of hints, only after an attempt. API: docs/API.md#llegir.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from ...core.api import asr_unavailable, read_audio
from ...core.audio_conv import transcriu as transcriu_robust
from ...core.context import Context
from ...core.models import ModelError
from ...core.security import heavy
from ...domain import contes
from ...domain.alineacio import alinea
from ...domain.progres import PROGRES
from ...domain.text import tokens

PISTES_PER_CONTE = 5


class Pista(BaseModel):
    conte: str
    frase: int
    text: str  # the word or phrase the child touched
    llengua: str
    alumne: str = "anonim"
    classe: str = "DEMO"


def _frase(conte_id: str, i: int) -> tuple[dict, dict]:
    c = contes.conte(conte_id)
    if not c:
        raise HTTPException(404, "No trobo aquest conte.")
    if not 0 <= i < len(c["frases"]):
        raise HTTPException(404, "Aquesta frase no existeix.")
    return c, c["frases"][i]


def pista(mt, c: dict, text: str, llengua: str) -> dict:
    """Translation of a word or phrase: SalamandraTA, else the tale's pinned glossary, else nothing."""
    try:
        return {"traduccio": mt.translate(text, "ca", llengua), "via": "model"}
    except ModelError:
        g = c["glossari"].get(" ".join(tokens(text)), {}).get(llengua)
        return {"traduccio": g, "via": "glossari" if g else "cap"}


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/llegir/")

    @r.get("/api/llegir/contes")
    def llista():
        return {"contes": contes.llista(), "llengues": contes.LLENGUES}

    @r.get("/api/llegir/biblioteca")
    def biblioteca(alumne: str = "anonim", classe: str = "DEMO"):
        """The child's library: every tale with pages read so far, the teacher's assigned ones first."""
        a = PROGRES.busca(classe, alumne)
        llegides = a.pagines_per_conte() if a else {}
        assignats = PROGRES.assignats(classe)
        cs = [{**c, "pagines_llegides": llegides.get(c["id"], 0), "assignat": c["id"] in assignats}
              for c in contes.llista()]
        cs.sort(key=lambda c: (not c["assignat"], assignats.index(c["id"]) if c["assignat"] else 0, c["nivell"]))
        return {"contes": cs}

    @r.get("/api/llegir/contes/{conte_id}")
    def un_conte(conte_id: str):
        c = contes.conte(conte_id)
        if not c:
            raise HTTPException(404, "No trobo aquest conte.")
        return {k: c[k] for k in ("id", "titol", "nivell", "frases", "pagines")}

    @r.post("/api/llegir/intent")
    async def intent(conte: str = Form(...), frase: int = Form(...), audio: Optional[UploadFile] = File(None),
                     text: str = Form(""), durada_ms: int = Form(0), alumne: str = Form("anonim"),
                     classe: str = Form("DEMO")):
        _, f = _frase(conte, frase)
        if audio is not None:
            data = await read_audio(audio)
            try:
                sentit = transcriu_robust(ctx.models.asr, data, audio.content_type or "audio/webm")
            except ModelError:
                return asr_unavailable()
        elif text.strip():
            sentit = text.strip()[:500]  # typed reading: tests and the no-microphone mode
        else:
            raise HTTPException(400, "Llegeix la frase en veu alta.")
        res = alinea(f["text"], sentit)
        ppm = PROGRES.alumne(classe, alumne).registra_lectura(conte, frase, res, durada_ms / 1000 or None)
        return {**res, "sentit": sentit, "ppm": ppm, "escena": f["escena"] if res["llegida"] else None}

    @r.post("/api/llegir/pista")
    def demana_pista(p: Pista):
        c, f = _frase(p.conte, p.frase)
        if p.llengua not in contes.LLENGUES:
            raise HTTPException(400, "Aquesta llengua no hi és.")
        if not tokens(p.text) or " ".join(tokens(p.text)) not in " ".join(tokens(f["text"])):
            raise HTTPException(400, "Toca una paraula de la frase.")
        a = PROGRES.alumne(p.classe, p.alumne)
        if (p.conte, p.frase) not in a.intents:
            raise HTTPException(409, "Primer prova de llegir-la en català.")
        restants = PISTES_PER_CONTE - a.pistes[p.conte]
        if restants <= 0:
            raise HTTPException(409, "Ja has fet servir totes les pistes d'aquest conte.")
        res = pista(ctx.models.mt, c, p.text.strip()[:120], p.llengua)
        if res["traduccio"]:
            a.pistes[p.conte] += 1
            a.consulta(p.text.strip().lower())
            restants -= 1
        return {**res, "pistes_restants": restants}

    return r
