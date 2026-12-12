"""Escriure: the child writes a story and sees it animated exactly as written.

ALIA turns each sentence into a scene over our catalogue (`escriure_escenes` prompt); `domain.escena.valida` and
`ancora` keep only catalogue ids the sentence names; the rule parser answers when the model does not or misses more. API: docs/API.md#escriure.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...core.consens import ask_json_consens, consens
from ...core.llm import ask_json
from ...core.security import heavy
from ...domain.cataleg import resum
from ...domain.atributs import entesos
from ...domain.dibuixos import neteja_svg, no_dibuixable
from ...domain.rica import amb_extres, buida, enriqueix, sense_extres_orfes  # noqa: F401 (re-exported for tests)
from ...domain.escena import ancora, continua, estat_de, regles, valida
from ...domain.metriques import mesures_escrit
from ...domain.ortografia import missatge, revisa_regles, valida_model
from ...domain.progres import PROGRES
from ...domain.text import frases, normalitza, per_al_model, tokens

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
    # the story so far (earlier pages), so the scenes keep its cast and place; read for this request only, never kept
    context: str = ""


class Revisio(BaseModel):
    text: str


class Paraula(BaseModel):
    paraula: str


# Stickers the model drew this session (word -> SVG fragment or None): a word is drawn once.
DIBUIXOS: dict[str, Optional[str]] = {}


def inadequat(text: str) -> bool:
    return bool(INADEQUADES & set(tokens(text)))


def vota_escenes(respostes: list[dict], fr: list[str]) -> dict:
    """Several parallel ALIA answers merged sentence by sentence: each sentence takes the scene most answers agree on
    once cleaned by `valida` (ties: the first answer, the coolest temperature). One answer alone passes through."""
    if len(respostes) == 1:
        return respostes[0]
    out = []
    for i, f in enumerate(fr):
        propostes = [r["escenes"][i] for r in respostes if i < len(r["escenes"])]
        claus = [json.dumps(valida(p, f), sort_keys=True, ensure_ascii=False) for p in propostes]
        vots = Counter(c for c in claus if c != "null")
        if not vots:
            out.append(propostes[0] if propostes else None)
            continue
        guanya = max(vots, key=lambda c: (vots[c], -claus.index(c)))
        out.append(propostes[claus.index(guanya)])
    return {"escenes": out}


def _resum_estat(e: Optional[dict]) -> str:
    """The scene the story is in, in words for the prompt: place and who is there (with their feeling)."""
    if not e:
        return "cap"
    qui = ", ".join(p["id"] + (f" ({p['emocio']})" if p.get("emocio") else "") for p in e.get("personatges", []))
    return f"lloc: {e.get('lloc') or 'cap'}; personatges: {qui or 'cap'}"


def escenes(llm, text: str, context: str = "") -> dict:
    """Scenes of a story. ALIA's scene per sentence when, grounded in the sentence (`ancora`: nothing the text does
    not name), it covers at least what the rules found; the rules' scene otherwise.

    `context` (earlier pages) keeps the thread: the rules start from where the story already is (`estat_de`), and the
    model reads the story so far and that state, so pronouns and implicit subjects («Llavors va volar.») stay with the
    right character and place across pages."""
    text = "\n".join(frases(text)[:MAX_FRASES])
    context = " ".join(context.split())[-1500:]  # the most recent part is what matters
    inici = estat_de(context) if context else None
    per_regles, no_entes = regles(text, inici)
    fr = frases(text)
    peticio = f"Catàleg:\n{resum()}\n\n"
    if context:
        peticio += f"Història fins ara (no la dibuixis: només per saber qui és qui i on som):\n{context}\n\n"
    peticio += f"On som ara: {_resum_estat(inici)}\n\nFrases:\n" + "\n".join(f"{i + 1}. {per_al_model(f)}" for i, f in enumerate(fr))
    data = ask_json_consens(llm, "escriure_escenes", peticio, required=("escenes",), max_tokens=1200,
                            valid=lambda d: isinstance(d["escenes"], list), fusiona=lambda ds: vota_escenes(ds, fr))
    model = data["escenes"] if data and isinstance(data["escenes"], list) else []
    entesos_ = entesos(no_entes)  # size, colour, numbers, weather: code reads them (domain.atributs)
    out, del_model, anterior, dibuixades = [], 0, inici, set(entesos_)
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


def revisa(llm, text: str) -> dict:
    """Kind corrections of what the child wrote: ALIA's (`escriure_revisa`, checked by `valida_model`) joined with the
    rules' (which add the exact place), the rules alone when the model does not answer."""
    regles_ = revisa_regles(text)
    data = ask_json(llm, "escriure_revisa", text, required=("correccions",), max_tokens=700)
    model = valida_model(text, data["correccions"]) if data else []
    if data is None:
        return {"correccions": regles_, "missatge": missatge(regles_), "via": "regles"}
    # the rules know where each slip is: keep theirs and add the model's for the rest
    ja = {c["original"].lower() for c in regles_}
    junts = regles_ + [c for c in model if c["original"].lower() not in ja]
    junts = junts[:6]
    return {"correccions": junts, "missatge": missatge(junts), "via": "model"}


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/escriure/")

    @r.post("/api/escriure/escenes")
    def fes_escenes(h: Historia):
        if not h.text.strip():
            raise HTTPException(400, "Escriu una història.")
        if inadequat(h.text):
            raise HTTPException(422, "Aquesta història té paraules que no fem servir. Prova d'explicar-ho d'una altra manera.")
        out = escenes(ctx.models.llm, h.text[:2000], h.context[:4000])
        if h.alumne.strip() and h.pagina.strip():
            PROGRES.alumne(h.classe or "DEMO", h.alumne).registra_escrit(
                h.pagina, mesures_escrit(h.text[:2000], len(out["escenes"]), len(out["no_entes"])))
        return out

    @r.post("/api/escriure/revisa")
    def fes_revisio(rv: Revisio):
        """Spelling and grammar, said kindly by the boy (never stored)."""
        if not rv.text.strip():
            raise HTTPException(400, "Escriu una història.")
        if inadequat(rv.text):
            raise HTTPException(422, "Aquesta història té paraules que no fem servir. Prova d'explicar-ho d'una altra manera.")
        return revisa(ctx.models.llm, rv.text[:2000])

    @r.post("/api/escriure/dibuix")
    def dibuix(p: Paraula):
        """A sticker for a word with no emoji, drawn by the model and reduced to plain shapes (None: keep the sign)."""
        paraula = " ".join(p.paraula.split())[:40]
        if not paraula or inadequat(paraula):
            raise HTTPException(400, "Paraula buida.")
        clau = normalitza(paraula)
        if clau not in DIBUIXOS:
            # race: parallel drawings, the first one that survives `neteja_svg` wins (core.consens)
            DIBUIXOS[clau] = consens(ctx.models.llm, "escriure_dibuix", paraula, analitza=neteja_svg,
                                     max_tokens=1500, temperatura=0.4)
        return {"paraula": paraula, "svg": DIBUIXOS[clau]}

    return r
