"""Escriure: the child writes a story and sees it animated exactly as written.

ALIA turns each sentence into a scene over our catalogue (`escriure_escenes` prompt); `domain.escena.valida` and
`ancora` keep only catalogue ids the sentence names; the rule parser answers when the model does not or misses more. API: docs/API.md#escriure.
"""

from __future__ import annotations

import threading
import time
import weakref
from collections import OrderedDict
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...core.interactive import deadline
from ...core.llm import ask, ask_json
from ...core.security import heavy
from ...domain.cataleg import resum
from ...domain.atributs import entesos
from ...domain.dibuixos import neteja_svg, no_dibuixable, violentes
from ...domain.rica import amb_extres, buida, enriqueix, sense_extres_orfes  # noqa: F401 (re-exported for tests)
from ...domain.escena import ancora, continua, regles, valida
from ...domain.metriques import mesures_escrit
from ...domain.ortografia import corregeix, lexic
from ...domain.progres import PROGRES
from ...domain.text import frases, normalitza, tokens

MAX_FRASES = 12
# The child is waiting in front of «Dibuixant la teva frase…»: ALIA gets this long, then the rules draw (12 Dec audit:
# without it a page waited up to 30 s). A typed sentence takes ALIA ~2 s.
LLM_S = 10.0
# The page resends every finished sentence each time (to keep scenes continuous); ALIA only sees sentences it has not
# answered yet, at most this many per call (a pasted story: older ones are drawn by the rules at once).
NOVES_MAX = 4
# ALIA's proposal per (previous sentence, sentence), normalised, one table per model object; None = the model had
# nothing usable. Process memory, no names or pages: the same sentence after the same one gets the same scene.
PROPOSTES: "weakref.WeakKeyDictionary[object, OrderedDict[tuple[str, str], Optional[dict]]]" = weakref.WeakKeyDictionary()
PROPOSTES_MAX = 4000
_PROPOSTES_LOCK = threading.Lock()
# Words a children's story never animates (extend with the teachers). Normalised, no accents.
INADEQUADES = {"merda", "puta", "collons", "cabro", "fotut", "imbecil", "idiota", "gilipolles", "cony", "polla",
               "subnormal", "retrasat", "retrassat", "marica", "fillputa",
               # newcomer classes mix in Spanish (12 Dec audit: these went straight to the model and the scene)
               "mierda", "joder", "jodido", "cono", "gilipollas", "cabron", "maricon", "retrasado", "putada", "hostia"}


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
    originals = frases(text)[:MAX_FRASES]
    fr = [corregeix(f)[0] for f in originals]  # «el dra bola» is drawn as «el drac vola» (domain.ortografia)
    text = "\n".join(fr)
    per_regles, no_entes = regles(text)
    model = propostes(llm, fr)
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
        if e:
            e["text"] = originals[i][:300]  # the page finds each scene by the sentence as the child wrote it
        dibuixades |= {normalitza(w) for x in (e or {}).get("extres", []) for w in x["paraula"].split()}
        out.append(e)
        del_model += es_model
        anterior = continua(anterior, e)
    callades = set().union(*(violentes(f) for f in fr)) if fr else set()  # never invite drawing a hurt or a weapon
    no_entes = [w for w in no_entes if normalitza(w) not in dibuixades | callades and not no_dibuixable(w)]
    return {"escenes": [e for e in out if e], "via": "model" if del_model else "regles", "no_entes": no_entes}


def te_paraules(frase: str) -> bool:
    """A sentence with at least one word of two letters or more: «a» or «...» never reach the model."""
    return any(len(t) >= 2 and t.isalpha() for t in tokens(frase))


def propostes(llm, fr: list[str]) -> list[Optional[dict]]:
    """ALIA's scene proposal for each sentence (None where it had none), asking only for the ones not answered yet,
    with the sentences just before as context, within `LLM_S`."""
    claus = [(normalitza(fr[i - 1]) if i else "", normalitza(f)) for i, f in enumerate(fr)]
    with _PROPOSTES_LOCK:
        taula = PROPOSTES.setdefault(llm, OrderedDict())
        falten = [i for i, k in enumerate(claus) if k not in taula]
    massa, falten = falten[:-NOVES_MAX], [i for i in falten[-NOVES_MAX:] if te_paraules(fr[i])]
    respostes: dict[int, Optional[dict]] = {i: None for i in massa}
    if falten:
        abans = fr[max(0, falten[0] - 3):falten[0]]
        peticio = (f"Catàleg:\n{resum()}\n\n" + ("Abans:\n" + "\n".join(abans) + "\n\n" if abans else "")
                   + "Frases:\n" + "\n".join(f"{n + 1}. {fr[i]}" for n, i in enumerate(falten)))
        token = deadline.set(time.monotonic() + LLM_S)
        try:
            data = ask_json(llm, "escriure_escenes", peticio, required=("escenes",), max_tokens=300 * len(falten))
        finally:
            deadline.reset(token)
        if data and isinstance(data["escenes"], list):  # an outage is not remembered: the next sentence asks again
            respostes |= {i: (data["escenes"][n] if n < len(data["escenes"]) else None) for n, i in enumerate(falten)}
    with _PROPOSTES_LOCK:
        for i, p in respostes.items():
            taula[claus[i]] = p if isinstance(p, dict) else None
        while len(taula) > PROPOSTES_MAX:
            taula.popitem(last=False)
        return [taula.get(k) for k in claus]


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/escriure/")
    # the spelling lexicon reads every pinned tale (~0.5 s): load it now, not during the first child's sentence
    threading.Thread(target=lexic, daemon=True).start()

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
