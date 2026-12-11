"""Browser audio -> something the event Whisper accepts.

Browsers record webm/Opus; the gateway documents WAV, MP3 and OGG/Opus. We first send what the browser gave us;
only if the model refuses it do we remux webm -> ogg (`-c:a copy`, no re-encode) and try once more.
"""

from __future__ import annotations

import io
import logging
import re
import shutil
import subprocess
import wave
import weakref
from array import array

from .interactive import interactiu
from .models import ModelError
from .perf import fase

log = logging.getLogger(__name__)
_prefer_ogg: weakref.WeakSet = weakref.WeakSet()


def webm_a_ogg(data: bytes, timeout: float = 30) -> bytes:
    if not shutil.which("ffmpeg"):
        raise ModelError("ffmpeg no disponible")
    try:
        with fase("audio_conv"):
            p = subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "webm", "-i", "pipe:0", "-vn", "-c:a", "copy", "-f", "ogg", "pipe:1"],
                input=data, capture_output=True, timeout=timeout,
            )
    except subprocess.TimeoutExpired as e:
        raise ModelError("ffmpeg: temps esgotat") from e
    except OSError as e:
        raise ModelError("ffmpeg no disponible") from e
    if p.returncode != 0 or not p.stdout.startswith(b"OggS"):
        raise ModelError("ffmpeg: no he pogut convertir l'àudio")
    return p.stdout


def _remux_preferred(asr) -> bool:
    try:
        return asr in _prefer_ogg
    except TypeError:
        return False


def _mark_prefer_ogg(asr) -> None:
    try:
        _prefer_ogg.add(asr)
    except TypeError:
        pass


def transcriu(asr, data: bytes, content_type: str) -> str:
    """`asr.transcribe`, retrying once as OGG when a webm upload is refused.

    Once an ASR client refuses webm with HTTP 400/415/422 and accepts the remuxed OGG,
    subsequent webm uploads to that same client remux directly to avoid a wasted round-trip.
    """
    is_webm = "webm" in (content_type or "").lower()
    if is_webm and _remux_preferred(asr):
        return asr.transcribe(webm_a_ogg(data), "audio/ogg")
    try:
        return asr.transcribe(data, content_type)
    except ModelError as e:
        if not is_webm or not re.search(r"\bHTTP (400|415|422)\b", str(e)):
            raise
        log.info("ASR ha refusat webm; provo amb ogg")
        out = asr.transcribe(webm_a_ogg(data), "audio/ogg")
        _mark_prefer_ogg(asr)
        return out


async def transcriu_async(asr, data: bytes, content_type: str, *, preview: bool = False) -> str:
    return await interactiu(4 if preview else 12, transcriu, asr, data, content_type)


def a_8k(wav_bytes: bytes, rate: int = 8000) -> bytes:
    """Any PCM WAV → mono 16-bit at `rate` (linear interpolation; enough for speech on a phone line)."""
    with wave.open(io.BytesIO(wav_bytes)) as w:
        ch, sw, fr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError("only 16-bit PCM")
    s = array("h", raw)
    if ch > 1:
        s = array("h", (sum(s[i:i + ch]) // ch for i in range(0, len(s), ch)))
    if fr != rate and len(s) > 1:
        m = max(1, int(len(s) * rate / fr))
        pas = (len(s) - 1) / max(1, m - 1)
        out = array("h")
        for i in range(m):
            x = i * pas
            j = int(x)
            f = x - j
            b = s[min(j + 1, len(s) - 1)]
            out.append(int(s[j] + (b - s[j]) * f))
        s = out
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(s.tobytes())
    return buf.getvalue()
