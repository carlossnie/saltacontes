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
from ...domain.cataleg import formes, resum
from ...domain.atributs import atributs, entesos
from ...domain.dibuixos import extres, id_extra, lliga, neteja_svg, no_dibuixable
from ...domain.escena import ancora, continua, regles, valida
from ...domain.text import frases, normalitza, tokens

MAX_FRASES = 12
# Words a children's story never animates (extend with the teachers). Normalised, no accents.
INADEQUADES = {"merda", "puta", "collons", "cabro", "fotut", "imbecil", "idiota", "gilipolles"}


class Historia(BaseModel):
    text: str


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
        e, es_model = ancora(valida(model[i], f) if i < len(model) else None, r, f, anterior)
        dibuixades |= set((e or {}).pop("mapejades", []))
        e = sense_extres_orfes(atributs(f, amb_extres(e, f, anterior) or buida(f)))
        if e and not (e["lloc"] or e["personatges"] or e.get("extres") or e.get("ambient")):
            e = None  # nothing to draw («I llavors...»)
        dibuixades |= {normalitza(w) for x in (e or {}).get("extres", []) for w in x["paraula"].split()}
        out.append(e)
        del_model += es_model
        anterior = continua(anterior, e)
    no_entes = [w for w in no_entes if normalitza(w) not in dibuixades and not no_dibuixable(w)]
    return {"escenes": [e for e in out if e], "via": "model" if del_model else "regles", "no_entes": no_entes}


def buida(frase: str) -> dict:
    """A scene with nothing yet: what the sentence says about the sky («Era de nit.») may still fill it."""
    return {"text": frase[:300], "lloc": None, "personatges": [], "accions": []}


def sense_extres_orfes(e: Optional[dict]) -> Optional[dict]:
    """Drop actions whose `extra:` subject or target has no sticker in the scene (a model naming a word the sticker
    finder did not take as a thing)."""
    if not e:
        return e
    hi_son = {id_extra(x) for x in e.get("extres") or []}
    ok = lambda x: not (isinstance(x, str) and x.startswith("extra:")) or x in hi_son
    accions = [a if ok(a["desti"]) else {**a, "desti": None, "relacio": None} for a in e["accions"] if ok(a["qui"])]
    return {**e, "accions": accions}


def amb_extres(e: Optional[dict], frase: str, anterior: Optional[dict]) -> Optional[dict]:
    """Add what the sentence names beyond the catalogue (`domain.dibuixos.extres`): worn, held or on its own.
    A sentence with only such things still gets a scene; a worn thing's implicit wearer comes from the previous
    scene («Portava un barret.»)."""
    _, no = regles(frase)
    if not no:
        return e
    pers = [p["id"] for p in (e or {}).get("personatges", [])] or [p["id"] for p in (anterior or {}).get("personatges", [])]
    formes_pers = {k[0]: c[1] for k, cs in formes().items() if len(k) == 1 for c in cs if c[0] == "personatges"}
    ex = extres(frase, no, pers, formes_pers)
    if not ex:
        return e
    e = dict(e) if e else {"text": frase[:300], "lloc": None, "personatges": [], "accions": []}
    ids = [p["id"] for p in e["personatges"]]
    for x in ex:
        if x["qui"] and x["qui"] not in ids:
            e["personatges"] = [*e["personatges"], {"id": x["qui"], "emocio": None}]
            ids.append(x["qui"])
    e["extres"] = ex
    return lliga(frase, e)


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
