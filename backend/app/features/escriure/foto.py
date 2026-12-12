"""The phone's photo button: a page the child wrote by hand → its text, ready for «Fes-ho moure».

`core.ocr` reads the photo on this machine (Tesseract, image in memory only); ALIA then fixes only the reading
errors (`escriure_foto` prompt), never the child's spelling, and `valida_text` rejects an answer that drifts from what
was read. Rules tidy the raw text when ALIA does not answer. Nothing is stored or logged (a minor's handwriting).
"""

from __future__ import annotations

import asyncio
import re
from difflib import SequenceMatcher

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from ...core import ocr
from ...core.interactive import interactiu
from ...core.llm import ask_json
from ...core.models import ModelError
from ...domain.text import normalitza

LLM_S = 10.0
MAX_TEXT = 2000
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
# what a child's page can hold: letters (any script), digits, spaces and everyday punctuation
_SOROLL = re.compile(r"[^\w\s.,;:!?¿¡'’\"«»()\-·…]")
_GUIO_FI = re.compile(r"(\w)-\s*\n\s*(\w)")


def neteja(cru: str) -> str:
    """Rule cleanup of Tesseract's text: drop noise lines and stray symbols, join lines and cut words."""
    t = _CONTROL.sub("", cru)
    t = _GUIO_FI.sub(r"\1\2", t)
    linies = []
    for linia in t.splitlines():
        linia = _SOROLL.sub("", linia).lstrip(" -_.|").rstrip(" -_|")
        lletres = sum(c.isalpha() for c in linia)
        if lletres >= 2 and lletres >= 0.5 * len(linia.replace(" ", "")):
            linies.append(linia)
    t = " ".join(linies)
    t = re.sub(r"\s+([.,;:!?»)])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip()
    lletres = [c for c in t if c.isalpha()]
    if len(lletres) >= 4 and sum(c.isupper() for c in lletres) >= 0.8 * len(lletres):
        # children in the first years write in capitals: sentence case reads (and animates) like typed text
        t = re.sub(r"(^|[.!?]\s+)(\w)", lambda m: m.group(1) + m.group(2).upper(), t.lower())
    return t[:MAX_TEXT]


def valida_text(net: str, model: object) -> str | None:
    """ALIA's text when it stays the same text (only reading fixes), else None."""
    if not isinstance(model, str):
        return None
    m = re.sub(r"\s+", " ", _CONTROL.sub("", model)).strip()[:MAX_TEXT]
    if not m or not any(c.isalpha() for c in m):
        return None
    a, b = normalitza(net), normalitza(m)
    if not a:
        return None
    if not 0.6 <= len(b) / len(a) <= 1.4 or SequenceMatcher(None, a, b).ratio() < 0.7:
        return None
    return m


def arregla(llm, net: str) -> tuple[str, str]:
    data = ask_json(llm, "escriure_foto", net, required=("text",), max_tokens=700)
    bo = valida_text(net, data.get("text") if data else None)
    return (bo, "model") if bo else (net, "regles")


def registra(r: APIRouter, ctx) -> None:
    @r.post("/api/escriure/foto")
    async def foto(imatge: UploadFile = File(...)):
        data = await imatge.read(ocr.MAX_IMATGE + 1)
        if not data:
            raise HTTPException(400, "La foto és buida.")
        if len(data) > ocr.MAX_IMATGE:
            raise HTTPException(413, "La foto és massa gran.")
        if not ocr.es_imatge(data):
            raise HTTPException(400, "Això no és una foto.")
        if not ocr.disponible():
            return JSONResponse(status_code=503, content={"error": "Ara no puc llegir fotos. Escriu-ho o dicta-ho."})
        try:
            cru = await asyncio.to_thread(ocr.llegeix, data)
        except ocr.OcrError:
            return JSONResponse(status_code=503, content={"error": "Ara no puc llegir fotos. Escriu-ho o dicta-ho."})
        finally:
            del data
        net = neteja(cru)
        if not net:
            return {"text": "", "via": "regles"}
        try:
            text, via = await interactiu(LLM_S, arregla, ctx.models.llm, net)
        except ModelError:
            text, via = net, "regles"
        return {"text": text, "via": via}
