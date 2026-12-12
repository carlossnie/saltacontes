"""Escriure: the child writes a story and sees it animated exactly as written.

ALIA turns each sentence into a scene over our catalogue (`escriure_escenes` prompt); `domain.escena.valida` and
`ancora` keep only catalogue ids the sentence names; the rule parser answers when the model does not or misses more. API: docs/API.md#escriure.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...core.llm import ask, ask_json
from ...core.security import heavy
from ...domain.cataleg import resum
from ...domain.atributs import entesos
from ...domain.dibuixos import neteja_svg, no_dibuixable
from ...domain.rica import amb_extres, buida, enriqueix, sense_extres_orfes  # noqa: F401 (re-exported for tests)
from ...domain.escena import ancora, continua, regles, valida
from ...domain.metriques import mesures_escrit
from ...domain.progres import PROGRES
from ...domain.text import frases, normalitza, tokens

MAX_FRASES = 12
# Words a children's story never animates (extend with the teachers). Normalised, no accents.
INADEQUADES = {"merda", "puta", "collons", "cabro", "fotut", "imbecil", "idiota", "gilipolles"}


class Historia(BaseModel):
    text: str
    # who writes (nickname + class code, as everywhere) and which page: the teacher report counts words and sentences
    # per page (#181), never keeps the text
    alumne: str = ""
    classe: str = ""
    pagina: str = ""


class Paraula(BaseModel):
    paraula: str


# Stickers the model drew this session (word -> SVG fragment or None): a word is drawn once.
DIBUIXOS: dict[str, Optional[str]] = {}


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
    entesos_ = entesos(no_entes)  # size, colour, numbers, weather: code reads them (domain.atributs)
    out, del_model, anterior, dibuixades = [], 0, None, set(entesos_)
    for i, (f, r) in enumerate(zip(fr, per_regles)):
        proposta = model[i] if i < len(model) else None
        if isinstance(proposta, dict) and any(
            proposta.get(camp) is not None and not isinstance(proposta[camp], list)
            for camp in ("personatges", "accions")
        ):
            proposta = None
        e, es_model = ancora(valida(proposta, f), r, f, anterior)
        dibuixades |= set((e or {}).pop("mapejades", []))
        e = enriqueix(e, f, anterior)
        dibuixades |= {normalitza(w) for x in (e or {}).get("extres", []) for w in x["paraula"].split()}
        out.append(e)
        del_model += es_model
        anterior = continua(anterior, e)
    no_entes = [w for w in no_entes if normalitza(w) not in dibuixades and not no_dibuixable(w)]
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
        out = escenes(ctx.models.llm, h.text[:2000])
        if h.alumne.strip() and h.pagina.strip():
            PROGRES.alumne(h.classe or "DEMO", h.alumne).registra_escrit(
                h.pagina, mesures_escrit(h.text[:2000], len(out["escenes"]), len(out["no_entes"])))
        return out

    @r.post("/api/escriure/dibuix")
    def dibuix(p: Paraula):
        """A sticker for a word with no emoji, drawn by the model and reduced to plain shapes (None: keep the sign)."""
        paraula = " ".join(p.paraula.split())[:40]
        if not paraula or inadequat(paraula):
            raise HTTPException(400, "Paraula buida.")
        clau = normalitza(paraula)
        if clau not in DIBUIXOS:
            DIBUIXOS[clau] = neteja_svg(ask(ctx.models.llm, "escriure_dibuix", paraula, max_tokens=1500, temperature=0.4))
        return {"paraula": paraula, "svg": DIBUIXOS[clau]}

    return r
