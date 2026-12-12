"""Endpoints every idea keeps: status, speech to text and text to speech."""

from __future__ import annotations

import logging
import re
import shutil
import threading
import time
from collections import OrderedDict
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from . import ocr
from .audio_conv import normalitza_veu, transcriu_async
from .context import Context
from .models import MATXA_VOICES

log = logging.getLogger("app")
# What Matxa can read: letters, digits, spaces and punctuation; everything else (emoji, pictographs, marks) is dropped.
_NO_PARLABLE = re.compile(r"[^\w\s.,;:!?¿¡'’\"«»()\-·…]")

MAX_AUDIO = 10 * 1024 * 1024
MAX_TEXT_TTS = 2000
# A voice id is a short token (Matxa speaker name or a "0".."7" index); anything else falls back to the default voice.
_VEU = re.compile(r"^[\w-]{1,32}$")

# The voice of sentences already said (the tales' sentences, Salta's lines): each one costs a Matxa call through the
# gateway (1-3 s), and every child and every opening of the app asks for the same ones. Kept in this process's memory
# only, never on disk, bounded in bytes, oldest out first; keyed by the voice provider too, so a new provider starts
# empty. A failure is never kept.
_VEU_CAU: "OrderedDict[tuple, bytes]" = OrderedDict()
_VEU_CAU_MAX = 48 * 1024 * 1024
_VEU_CAU_TEXT = 400  # longer texts (a child's whole page) are not kept
_veu_cau_mida = 0
_veu_cau_lock = threading.Lock()


def _veu_cau_llegeix(clau: tuple) -> Optional[bytes]:
    with _veu_cau_lock:
        audio = _VEU_CAU.get(clau)
        if audio is not None:
            _VEU_CAU.move_to_end(clau)
        return audio


def _veu_cau_desa(clau: tuple, audio: bytes) -> None:
    global _veu_cau_mida
    if len(clau[2]) > _VEU_CAU_TEXT or len(audio) > _VEU_CAU_MAX // 8:
        return
    with _veu_cau_lock:
        if clau in _VEU_CAU:
            return
        _VEU_CAU[clau] = audio
        _veu_cau_mida += len(audio)
        while _veu_cau_mida > _VEU_CAU_MAX and _VEU_CAU:
            _veu_cau_mida -= len(_VEU_CAU.popitem(last=False)[1])


def buida_cau_veu() -> None:
    global _veu_cau_mida
    with _veu_cau_lock:
        _VEU_CAU.clear()
        _veu_cau_mida = 0


class PeticioVeu(BaseModel):
    text: str
    accent: Optional[str] = None
    veu: Optional[str] = None


async def read_audio(audio: UploadFile) -> bytes:
    data = await audio.read(MAX_AUDIO + 1)
    if not data:
        raise HTTPException(400, "L'àudio és buit")
    if len(data) > MAX_AUDIO:
        raise HTTPException(413, "L'àudio és massa llarg")
    return data


def asr_unavailable() -> JSONResponse:
    return JSONResponse(status_code=503, content={"error": "No t'he pogut entendre ara mateix. Prova d'escriure-ho."})


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    models, settings = ctx.models, ctx.settings

    @r.get("/api/estat")
    def estat():
        """Which model answers each piece, which features are mounted and which local tools the server has."""
        return {
            "models": models.describe(),
            "eines": {"ffmpeg": bool(shutil.which("ffmpeg")), "ocr": ocr.disponible()},
            "accents": list(MATXA_VOICES),
            "features": list(settings.features),
        }

    @r.post("/api/transcriu")
    async def transcriu(audio: UploadFile = File(...)):
        """Speech -> text (AINA Whisper). Browser webm is retried as ogg if the model refuses it."""
        data = await read_audio(audio)
        try:
            t0 = time.perf_counter()
            text = await transcriu_async(models.asr, data, audio.content_type or "audio/webm")
        except Exception as e:  # ModelError, or a provider bug: the child gets the typed fallback, never a 500
            log.warning("ASR unavailable (%s)", type(e).__name__)
            return asr_unavailable()
        return {"text": text, "temps_asr_ms": round((time.perf_counter() - t0) * 1000)}

    @r.post("/api/tts")
    def tts(p: PeticioVeu):
        """Catalan text -> Matxa -> WAV."""
        # emoji and other symbols are not spoken (a child's «🐉🔥» made Matxa fail with a 503): drop them first
        text = " ".join(_NO_PARLABLE.sub(" ", p.text[:MAX_TEXT_TTS]).split())
        if not any(c.isalnum() for c in text):
            raise HTTPException(400, "Escriu el text que vols escoltar.")
        accent = p.accent if p.accent in MATXA_VOICES else settings.default_accent
        veu = p.veu if p.veu and _VEU.match(p.veu) else None
        sintesi = models.tts.synthesize
        clau = (id(models.tts), id(getattr(sintesi, "__func__", sintesi)), text, accent, veu)
        if (desat := _veu_cau_llegeix(clau)) is not None:
            return Response(content=desat, media_type="audio/wav")
        try:
            audio = models.tts.synthesize(text, accent=accent, voice=veu)
        except Exception as e:  # ModelError, or a provider bug: a clean 503, never a traceback
            log.warning("TTS unavailable (%s)", type(e).__name__)
            raise HTTPException(503, "La veu no està disponible ara mateix")
        # Matxa comes out quiet and uneven: one steady, bounded speech level for every sentence (#283)
        audio = normalitza_veu(audio)
        _veu_cau_desa(clau, audio)
        return Response(content=audio, media_type="audio/wav")

    return r
