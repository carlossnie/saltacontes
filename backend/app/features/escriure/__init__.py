"""Escriure: the child writes a story and sees it animated exactly as written.

ALIA turns each sentence into a scene over our catalogue (`escriure_escenes` prompt); `domain.escena.valida` and
`ancora` keep only catalogue ids the sentence names; the rule parser answers when the model does not or misses more. API: docs/API.md#escriure.
"""

from __future__ import annotations

import json
import threading
import time
import weakref
from collections import Counter, OrderedDict
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from ...core.context import Context
from ...core.consens import ask_json_consens, consens
from ...core.interactive import deadline
from ...core.llm import ask, ask_json
from ...core.security import heavy
from ...domain.cataleg import resum
from ...domain.atributs import entesos
from ...domain.dibuixos import neteja_svg, no_dibuixable, violentes
from ...domain.rica import amb_extres, buida, enriqueix, sense_extres_orfes  # noqa: F401 (re-exported for tests)
from ...domain.escena import ancora, continua, estat_de, regles, valida
from ...domain.metriques import mesures_escrit
from ...domain.ortografia import corregeix, lexic, missatge, revisa_regles, valida_model
from ...domain.progres import PROGRES
from ...domain.text import frases, normalitza, per_al_model, tokens
from .foto import registra as registra_foto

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
    # the story so far (earlier pages), so the scenes keep its cast and place; read for this request only, never kept
    context: str = ""

    @field_validator("pagina", mode="before")
    @classmethod
    def _pagina_text(cls, v):
        # a page number (an older phone app sent `pagina: 1`) is a page id too, never «Entrada no vàlida»
        return str(v) if isinstance(v, int) and not isinstance(v, bool) else v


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
    originals = frases(text)[:MAX_FRASES]
    fr = [corregeix(f)[0] for f in originals]  # «el dra bola» is drawn as «el drac vola» (domain.ortografia)
    text = "\n".join(fr)
    context = " ".join(context.split())[-1500:]  # the most recent part is what matters
    inici = estat_de(context) if context else None
    per_regles, no_entes = regles(text, inici)
    model = propostes(llm, fr, context=context, inici=inici, per_regles=per_regles)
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


def propostes(llm, fr: list[str], context: str = "", inici: Optional[dict] = None,
              per_regles: Optional[list] = None) -> list[Optional[dict]]:
    """ALIA's scene proposal for each sentence (None where it had none), asking only for the ones not answered yet,
    with the sentences just before (and any earlier-page context) as context, within `LLM_S`."""
    ctx_key = normalitza(context[-200:]) if context else ""
    claus = [(normalitza(fr[i - 1]) if i else ctx_key, normalitza(f)) for i, f in enumerate(fr)]
    with _PROPOSTES_LOCK:
        taula = PROPOSTES.setdefault(llm, OrderedDict())
        falten = [i for i, k in enumerate(claus) if k not in taula]
    massa, falten = falten[:-NOVES_MAX], [i for i in falten[-NOVES_MAX:] if te_paraules(fr[i])]
    respostes: dict[int, Optional[dict]] = {i: None for i in massa}
    if falten:
        abans = fr[max(0, falten[0] - 3):falten[0]]
        peticio = f"Catàleg:\n{resum()}\n\n"
        if context:
            peticio += f"Història fins ara (no la dibuixis: només per saber qui és qui i on som):\n{context}\n\n"
        if abans:
            peticio += "Abans:\n" + "\n".join(abans) + "\n\n"
        # where the story is when the first new sentence starts (not where the page started): sentence 5 continues
        # from sentences 1-4, which the model no longer sees as numbered sentences
        estat = inici
        for r in (per_regles or [])[:falten[0]]:
            estat = continua(estat, r)
        if estat:
            peticio += f"On som ara: {_resum_estat(estat)}\n\n"
        fr_falten = [fr[i] for i in falten]
        peticio += "Frases:\n" + "\n".join(f"{n + 1}. {per_al_model(f)}" for n, f in enumerate(fr_falten))
        token = deadline.set(time.monotonic() + LLM_S)
        try:
            data = ask_json_consens(
                llm, "escriure_escenes", peticio, required=("escenes",), max_tokens=300 * len(falten),
                valid=lambda d: isinstance(d["escenes"], list), fusiona=lambda ds: vota_escenes(ds, fr_falten),
            )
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


REVISA_MAX = 2000


def _retalla(text: str) -> str:
    """At most REVISA_MAX characters, cut at the end of a sentence (never mid-sentence: the rules would ask for a full
    stop where the child has not finished writing)."""
    if len(text) <= REVISA_MAX:
        return text
    tall = text[:REVISA_MAX]
    fi = max(tall.rfind(c) for c in ".!?…\n")
    return tall[:fi + 1] if fi > 0 else tall


def revisa(llm, text: str) -> dict:
    """Kind corrections of what the child wrote: ALIA's (`escriure_revisa`, checked by `valida_model`) joined with the
    rules' (which add the exact place), the rules alone when the model does not answer or answers nonsense."""
    text = _retalla(text)
    regles_ = revisa_regles(text)
    data = ask_json(llm, "escriure_revisa", text, required=("correccions",), max_tokens=700)
    if data is None:
        return {"correccions": regles_, "missatge": missatge(regles_), "via": "regles"}
    # the rules know where each slip is: keep theirs and add the model's for the rest (never over the same words)
    model = valida_model(text, data["correccions"], [(c["inici"], c["inici"] + len(c["original"])) for c in regles_])
    junts = sorted(regles_ + model, key=lambda c: c["inici"])[:6]
    return {"correccions": junts, "missatge": missatge(junts), "via": "model"}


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
        out = escenes(ctx.models.llm, h.text[:2000], h.context[:4000])
        if h.alumne.strip() and h.pagina.strip():
            PROGRES.alumne(h.classe or "DEMO", h.alumne).registra_escrit(
                h.pagina, mesures_escrit(h.text[:2000], len(out["escenes"]), len(out["no_entes"])))
        return out

    @r.post("/api/escriure/revisa")
    def fes_revisio(rv: Revisio):
        """Spelling and grammar, said kindly by the boy (never stored)."""
        text = rv.text[:4000]  # whatever comes after is never reviewed (see `revisa`)
        if not any(ch.isalpha() for ch in text):
            raise HTTPException(400, "Escriu una història.")
        if inadequat(text):
            raise HTTPException(422, "Aquesta història té paraules que no fem servir. Prova d'explicar-ho d'una altra manera.")
        return revisa(ctx.models.llm, text)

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

    registra_foto(r, ctx)  # the phone's photo button (core.ocr + ALIA)
    return r
