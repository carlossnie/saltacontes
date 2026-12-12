"""Llegir: the child reads a tale aloud, sentence by sentence; a recognised sentence makes its scene move.

Whisper hears, `domain.alineacio` compares with the expected sentence (tolerant), Matxa reads it first if asked
(`/api/tts`), SalamandraTA translates any touched word, any time, no limit. API: docs/API.md#llegir.
"""

from __future__ import annotations

import logging
import re
import threading
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ...core.api import asr_unavailable, read_audio
from ...core.audio_conv import transcriu_async
from ...core.context import Context
from ...core.models import MATXA_VOICES, ModelBusy, ModelError
from ...core.perf import fase
from ...core.security import heavy
from ...domain import contes, vocabulari
from ...domain.alineacio import alinea, avalua_paraula, segueix
from ...domain.progres import PROGRES
from ...domain.text import normalitza, tokens
from .limiter import desde_entorn

log = logging.getLogger(__name__)

# One lock for every progress write made by Llegir (#420): the async endpoints run on the event loop, the sync ones
# (hints, profile) in FastAPI's thread pool, and a child's preview, final reading and hint can overlap.
_ESCRIU = threading.Lock()
_ID_CONTE = re.compile(r"[A-Za-z0-9_.-]{1,80}")
MAX_DURADA_MS = 10 * 60 * 1000  # longer than any sentence; above it the client sent garbage, not a reading


def _durada_s(durada_ms: int) -> Optional[float]:
    """Reading duration in seconds; None when missing or negative (no speed, the reading still counts); 400 when
    absurdly long, before any ASR quota is spent."""
    if durada_ms > MAX_DURADA_MS:
        raise HTTPException(400, "La durada de la lectura és massa llarga.")
    return durada_ms / 1000 if durada_ms > 0 else None


def _lector(classe: str, alumne: str) -> str:
    """Preview-limiter key: class + nickname (any case, bounded like the progress keys); "" for anonymous readers."""
    nom = " ".join((alumne or "").split())[:40].casefold()
    return f"{(classe or '').strip().upper()[:20]}\x00{nom}" if nom and nom != "anonim" else ""


async def _escolta(asr, audio: UploadFile, *, preview: bool = False):
    """Upload -> transcript, or a clean response: 400/413 from `read_audio`, 429/503 when the ASR is busy or down.
    Whatever the bytes are (empty, truncated, corrupt, not 16-bit, any type), the child never meets a 500 and the
    audio stays in memory only."""
    data = await read_audio(audio)
    try:
        return await transcriu_async(asr, data, audio.content_type or "audio/webm", preview=preview)
    except ModelBusy as e:
        if preview:
            return ocupat(e.retry_after or 3, 429 if e.status == 429 else 503)
        return asr_unavailable()
    except ModelError:
        return asr_unavailable()
    except Exception as e:  # noqa: BLE001 - an unexpected decoder/transport failure is still «ASR unavailable»
        log.warning("ASR failed unexpectedly (%s)", type(e).__name__)
        return asr_unavailable()

class Pista(BaseModel):
    conte: str
    frase: int
    text: str  # the word or phrase the child touched
    llengua: Optional[str] = None  # default: the home language in the profile
    alumne: str = "anonim"
    classe: str = "DEMO"
    lliure: bool = False  # free reading: the touch is answered but nothing is recorded


class Perfil(BaseModel):
    llengua: Optional[str] = None
    accent: Optional[str] = None
    alumne: str = "anonim"
    classe: str = "DEMO"


def _parse_fetes(raw: str) -> set[int]:
    """Parse optional comma-separated already-confirmed word indices (targeted retry of missed words)."""
    out: set[int] = set()
    if not raw:
        return out
    for part in raw.split(",")[:128]:
        part = part.strip()
        if part.isdigit():
            out.add(int(part))
    return out


def _frase(conte_id: str, i: int) -> tuple[dict, dict]:
    c = contes.conte(conte_id) if _ID_CONTE.fullmatch(conte_id or "") else None
    if not c:
        raise HTTPException(404, "No trobo aquest conte.")
    if not 0 <= i < len(c["frases"]):
        raise HTTPException(404, "Aquesta frase no existeix.")
    return c, c["frases"][i]


def _fixada(c: dict, text: str, llengua: str) -> Optional[str]:
    """A reviewed translation: the tale's glossary, else the game vocabulary (both pinned in the repo)."""
    clau = " ".join(tokens(text))
    if g := c["glossari"].get(clau, {}).get(llengua):
        return g
    n = normalitza(clau)
    for p in vocabulari.paraules():
        if normalitza(p["paraula"]) == n:
            return vocabulari.traduccio(p, llengua)
    return None


def pista(mt, c: dict, text: str, llengua: str) -> dict:
    """Translation of a word or phrase: the pinned glossary first (reviewed, and the only source for languages the
    translator cannot write, such as Urdu or Amharic), else SalamandraTA (script-checked by the model layer), else
    nothing."""
    if g := _fixada(c, text, llengua):
        return {"traduccio": g, "via": "glossari"}
    try:
        traduccio = mt.translate(text, "ca", llengua)
    except ModelError:
        traduccio = None
    if isinstance(traduccio, str) and traduccio.strip():
        return {"traduccio": traduccio.strip(), "via": "model"}
    return {"traduccio": None, "via": "cap"}


def ocupat(espera: float, status: int = 429) -> JSONResponse:
    """Previews only: the gateway (or our own preview limiter) is saturated. Distinct from the generic 503 «ASR down»:
    it carries `Retry-After` so the page backs off instead of hammering. Never used by the final `intent`."""
    segons = max(1, round(espera))
    return JSONResponse(status_code=status, headers={"Retry-After": str(segons)},
                        content={"error": "Hi ha molta gent llegint. Segueixo d'aquí a un moment.", "ocupat": True,
                                 "retry_after": segons})


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    limitador = desde_entorn(ctx.models.asr)
    heavy("/api/llegir/")

    @r.get("/api/llegir/contes")
    def llista():
        return {"contes": contes.llista_tots(), "llengues": contes.LLENGUES,
                "catalegs": contes.catalegs(), "edats": [3, 4, 5, 6, 7, 8]}

    @r.get("/api/llegir/biblioteca")
    def biblioteca(alumne: str = "anonim", classe: str = "DEMO"):
        """The child's library: every tale (curated + corpus) with covers, metadata and pages read."""
        a = PROGRES.busca(classe, alumne)
        llegides = a.pagines_per_conte() if a else {}
        assignats = PROGRES.assignats(classe)
        modes = PROGRES.modes_assignats(classe)
        grup = PROGRES.grup(classe, alumne)
        dates: dict[str, str] = {}  # tale -> earliest due date of homework for this child (whole class or their group)
        for t in PROGRES.tasques(classe):
            if t["data"] and (not t["grup"] or t["grup"] == grup):
                dates[t["conte"]] = min(dates.get(t["conte"], t["data"]), t["data"])
        curs = PROGRES.curs(classe)
        nivell = contes.nivell_de_curs(curs)
        # the team's own demo tales stay out of the child's shelves unless the teacher assigns them (#289)
        cs = [{**c, "pagines_llegides": llegides.get(c["id"], 0), "assignat": c["id"] in assignats,
               "mode_assignat": modes.get(c["id"], "veu") if c["id"] in assignats else None,
               "data_lliurament": dates.get(c["id"])} for c in contes.llista_tots()
              if c["id"] in assignats or (not contes.es_de_l_equip(c) and c.get("nivell", 1) < 4)]
        cs.sort(key=lambda c: (not c["assignat"], assignats.index(c["id"]) if c["assignat"] else 0,
                               abs(c["nivell"] - nivell), not c.get("destacat", False), c["nivell"]))
        return {"contes": cs, "catalegs": contes.catalegs(), "edats": [3, 4, 5, 6, 7, 8],
                "curs": curs, "nivell_recomanat": nivell}

    @r.get("/api/llegir/contes/{conte_id}")
    def un_conte(conte_id: str):
        c = contes.conte(conte_id)
        if not c:
            raise HTTPException(404, "No trobo aquest conte.")
        return {k: c.get(k) for k in ("id", "titol", "autor", "nivell", "portada", "frases", "pagines")}

    @r.post("/api/llegir/intent")
    async def intent(conte: str = Form(...), frase: int = Form(...), audio: Optional[UploadFile] = File(None),
                     text: str = Form(""), durada_ms: int = Form(0), alumne: str = Form("anonim"),
                     classe: str = Form("DEMO"), suport: str = Form("estandard"), fetes: str = Form("")):
        _, f = _frase(conte, frase)
        durada_s = _durada_s(durada_ms)
        if audio is not None:
            sentit = await _escolta(ctx.models.asr, audio)
            if isinstance(sentit, JSONResponse):
                return sentit
        elif text.strip():
            sentit = text.strip()[:500]  # typed reading: tests and the no-microphone mode
        else:
            raise HTTPException(400, "Llegeix la frase en veu alta.")
        with fase("alineacio"):
            res = alinea(f["text"], sentit, suport=suport, fetes=_parse_fetes(fetes))
        with _ESCRIU:
            ppm = PROGRES.alumne(classe, alumne).registra_lectura(conte, frase, res, durada_s)
        return {**res, "sentit": sentit, "ppm": ppm, "escena": f["escena"] if res["llegida"] or res["assistida"] else None}

    @r.post("/api/llegir/segueix")
    async def segueix_veu(conte: str = Form(...), frase: int = Form(...), audio: Optional[UploadFile] = File(None),
                          text: str = Form(""), fetes: str = Form(""),
                          alumne: str = Form(""), classe: str = Form("")):
        """Live word-by-word follow: the audio recorded so far (or typed text) -> where the child is. Stores nothing."""
        _, f = _frase(conte, frase)
        if audio is not None:
            # fair share per named reader (nickname + class, any case); children without a nickname only meet the
            # shared bucket: one address is often a whole class behind the school router
            if espera := limitador.take(_lector(classe, alumne)):  # drop the preview before spending gateway quota
                return ocupat(espera)
            sentit = await _escolta(ctx.models.asr, audio, preview=True)
            if isinstance(sentit, JSONResponse):
                return sentit
        elif text.strip():
            sentit = text.strip()[:500]
        else:
            raise HTTPException(400, "Llegeix la frase en veu alta.")
        with fase("alineacio"):
            res = segueix(f["text"], sentit, fetes=_parse_fetes(fetes))
        return {**res, "sentit": sentit}

    @r.post("/api/llegir/practica")
    async def practica_paraula(conte: str = Form(...), frase: int = Form(...), paraula_idx: int = Form(...),
                               audio: Optional[UploadFile] = File(None), text: str = Form(""),
                               escoltada: bool = Form(False), alumne: str = Form("anonim"),
                               classe: str = Form("DEMO")):
        """Voluntary single-word practice retry: evaluates one word without restarting the whole sentence."""
        _, f = _frase(conte, frase)
        words = [w for w in f["text"].split() if normalitza(w)]
        if not 0 <= paraula_idx < len(words):
            raise HTTPException(400, "Aquesta paraula no existeix a la frase.")
        if audio is not None:
            sentit = await _escolta(ctx.models.asr, audio)
            if isinstance(sentit, JSONResponse):
                return sentit
        elif text.strip():
            sentit = text.strip()[:120]
        else:
            raise HTTPException(400, "Digues la paraula en veu alta.")
        res = avalua_paraula(words[paraula_idx], sentit)
        with _ESCRIU:
            PROGRES.alumne(classe, alumne).registra_practica(
                words[paraula_idx], corregida=res["corregida"], escoltada=escoltada, incert=res["incert"]
            )
        missatge = (
            "Molt bé, ho has aconseguit!" if res["corregida"]
            else "Anem a poc a poc." if res["incert"]
            else "Vols tornar-ho a provar?"
        )
        return {**res, "sentit": sentit, "missatge": missatge}

    @r.post("/api/llegir/pista")
    def demana_pista(p: Pista):
        c, f = _frase(p.conte, p.frase)
        a = PROGRES.alumne(p.classe, p.alumne)
        llengua = p.llengua or a.llengua
        if llengua not in contes.LLENGUES:
            raise HTTPException(400, "Aquesta llengua no hi és.")
        text = p.text.strip()[:120]
        if not tokens(text) or " ".join(tokens(text)) not in " ".join(tokens(f["text"])):
            raise HTTPException(400, "Toca una paraula de la frase.")
        res = pista(ctx.models.mt, c, text, llengua)
        if res["traduccio"] and not p.lliure:
            with _ESCRIU:
                a.pistes[p.conte] += 1
                a.consulta(text.lower())
        return res

    @r.post("/api/llegir/perfil")
    def desa_perfil(p: Perfil):
        if p.llengua is not None and p.llengua not in contes.LLENGUES:
            raise HTTPException(400, "Aquesta llengua no hi és.")
        if p.accent is not None and p.accent not in MATXA_VOICES:
            raise HTTPException(400, "Aquest accent no hi és.")
        a = PROGRES.alumne(p.classe, p.alumne)
        with _ESCRIU:
            if p.llengua is not None:
                a.llengua = p.llengua
            if p.accent is not None:
                a.accent = p.accent
        return {"llengua": a.llengua, "accent": a.accent}

    return r
