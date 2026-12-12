"""Endpoints every idea keeps: status, speech to text and text to speech."""

from __future__ import annotations

import logging
import re
import shutil
import time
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
        try:
            audio = models.tts.synthesize(text, accent=accent, voice=veu)
        except Exception as e:  # ModelError, or a provider bug: a clean 503, never a traceback
            log.warning("TTS unavailable (%s)", type(e).__name__)
            raise HTTPException(503, "La veu no està disponible ara mateix")
        # Matxa comes out quiet and uneven: one steady, bounded speech level for every sentence (#283)
        return Response(content=normalitza_veu(audio), media_type="audio/wav")

    return r
