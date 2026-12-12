"""Jocs: general vocabulary games (#203) and review of the words the child looked up or missed.

The page plays four games on `vocabulari` (everyday words with an emoji and translations: pinned, else SalamandraTA):
find the word in an animated scene, match Catalan with the home language, a talking memory, and complete a sentence
(parsed and animated like Escriure). The per-tale comprehension questions stay in the API (pinned in each tale,
human-reviewed) but the page no longer shows them. API: docs/API.md#jocs.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.context import Context
from ...core.models import ModelError
from ...domain import contes, vocabulari
from ...domain.contes import LLENGUES
from ...domain.progres import PROGRES

JOCS = ("troba", "pont", "memory", "completa")
TRADUIDES: dict[tuple[str, str], str] = {}  # (word, language) -> successful SalamandraTA translation


class Partida(BaseModel):
    joc: str
    encerts: int = 0
    intents: int = 0
    paraules: list[str] = []  # words practised (Catalan, from the game vocabulary only)
    alumne: str = "anonim"
    classe: str = "DEMO"


class Resposta(BaseModel):
    conte: str
    pregunta: int
    opcio: int
    alumne: str = "anonim"
    classe: str = "DEMO"


def _preguntes(conte_id: str) -> list[dict]:
    c = contes.conte(conte_id)
    if not c:
        raise HTTPException(404, "No trobo aquest conte.")
    return c["preguntes"]


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/jocs/preguntes/{conte_id}")
    def preguntes(conte_id: str):
        return {"preguntes": [{k: q[k] for k in ("tipus", "pregunta", "opcions")} for q in _preguntes(conte_id)]}

    @r.post("/api/jocs/resposta")
    def resposta(p: Resposta):
        qs = _preguntes(p.conte)
        if not 0 <= p.pregunta < len(qs):
            raise HTTPException(404, "Aquesta pregunta no existeix.")
        ok = p.opcio == qs[p.pregunta]["correcta"]
        PROGRES.alumne(p.classe, p.alumne).registra_resposta(qs[p.pregunta].get("tipus", "literal"), ok)
        return {"correcta": ok, "solucio": qs[p.pregunta]["correcta"]}

    @r.get("/api/jocs/vocabulari")
    def vocab(llengua: str = "es", alumne: str = "anonim", classe: str = "DEMO"):
        a = PROGRES.busca(classe, alumne)
        repassar = set(a.consultades) | set(a.encallades) if a else set()
        llengua = llengua if llengua in LLENGUES else "es"
        mt = ctx.models.mt
        consulta_model = llengua != "ca" and mt.name != "mock"
        paraules = []
        for p in vocabulari.paraules():
            paraula = p["paraula"]
            clau = (paraula, llengua)
            traduccio = vocabulari.traduccio(p, llengua) or TRADUIDES.get(clau)
            if not traduccio and consulta_model:
                try:
                    resposta = mt.translate(paraula, "ca", llengua)
                    if isinstance(resposta, str) and (traduccio := resposta.strip()[:60]):
                        TRADUIDES[clau] = traduccio
                except ModelError:
                    consulta_model = False  # keep every pinned/cached word and retry on the next request
            paraules.append({"paraula": paraula, "tipus": p["tipus"], "emoji": p["emoji"],
                             "traduccio": traduccio or None, "repassar": paraula in repassar})
        return {"llengua": llengua, "nom_llengua": LLENGUES[llengua], "paraules": paraules}

    @r.post("/api/jocs/partida")
    def partida(p: Partida):
        if p.joc not in JOCS:
            raise HTTPException(422, "Aquest joc no existeix.")
        conegudes = {x["paraula"] for x in vocabulari.paraules()}
        PROGRES.alumne(p.classe, p.alumne).registra_joc(
            p.joc, max(0, min(p.encerts, 50)), max(0, min(p.intents, 100)), [w for w in p.paraules if w in conegudes][:20])
        return {"ok": True}

    @r.get("/api/jocs/repas")
    def repas(alumne: str = "anonim", classe: str = "DEMO"):
        a = PROGRES.alumne(classe, alumne)
        return {"consultades": list(a.consultades), "encallades": [w for w, _ in a.encallades.most_common(10)]}

    return r
