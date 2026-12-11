"""Escriure: the child writes a story and sees it animated exactly as written.

ALIA turns each sentence into a scene over our catalogue (`escriure_escenes` prompt); `domain.escena.valida` and
`ancora` keep only catalogue ids the sentence names; the rule parser answers when the model does not or misses more. API: docs/API.md#escriure.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...core.llm import ask_json
from ...core.security import heavy
from ...domain.cataleg import resum
from ...domain.escena import ancora, continua, regles, valida
from ...domain.text import frases, tokens

MAX_FRASES = 12
# Words a children's story never animates (extend with the teachers). Normalised, no accents.
INADEQUADES = {"merda", "puta", "collons", "cabro", "fotut", "imbecil", "idiota", "gilipolles"}


class Historia(BaseModel):
    text: str


def inadequat(text: str) -> bool:
    return bool(INADEQUADES & set(tokens(text)))


def escenes(llm, text: str) -> dict:
    """Scenes of a story. ALIA's scene per sentence when, grounded in the sentence (`ancora`: nothing the text does
    not name), it covers at least what the rules found; the rules' scene otherwise."""
    text = "\n".join(frases(text)[:MAX_FRASES])
    per_regles, no_entes = regles(text)
    fr = frases(text)
    peticio = f"Catàleg:\n{resum()}\n\nFrases:\n" + "\n".join(f"{i + 1}. {f}" for i, f in enumerate(fr))
    data = ask_json(llm, "escriure_escenes", peticio, required=("escenes",), max_tokens=1200)
    model = data["escenes"] if data and isinstance(data["escenes"], list) else []
    out, del_model, anterior = [], 0, None
    for i, (f, r) in enumerate(zip(fr, per_regles)):
        e, es_model = ancora(valida(model[i], f) if i < len(model) else None, r, f, anterior)
        out.append(e)
        del_model += es_model
        anterior = continua(anterior, e)
    return {"escenes": [e for e in out if e], "via": "model" if del_model else "regles", "no_entes": no_entes}


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/escriure/")

    @r.post("/api/escriure/escenes")
    def fes_escenes(h: Historia):
        if not h.text.strip():
            raise HTTPException(400, "Escriu una història.")
        if inadequat(h.text):
            raise HTTPException(422, "Aquesta història té paraules que no fem servir. Prova d'explicar-ho d'una altra manera.")
        return escenes(ctx.models.llm, h.text[:2000])

    return r
