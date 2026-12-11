"""Browser audio -> something the event Whisper accepts.

Browsers record webm/Opus; the gateway documents WAV, MP3 and OGG/Opus. We first send what the browser gave us;
only if the model refuses it do we remux webm -> ogg (`-c:a copy`, no re-encode) and try once more.
"""

from __future__ import annotations

import io
import logging
import shutil
import subprocess
import tempfile
import wave
from array import array
from pathlib import Path

from .models import ModelError
from .perf import fase

log = logging.getLogger(__name__)


def webm_a_ogg(data: bytes, timeout: float = 30) -> bytes:
    if not shutil.which("ffmpeg"):
        raise ModelError("ffmpeg no disponible")
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d, "in.webm"), Path(d, "out.ogg")
        src.write_bytes(data)
        try:
            with fase("audio_conv"):
                p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-c:a", "copy", str(dst)],
                                   capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise ModelError("ffmpeg: temps esgotat") from e
        if p.returncode != 0 or not dst.exists():
            raise ModelError("ffmpeg: no he pogut convertir l'àudio")
        return dst.read_bytes()


def transcriu(asr, data: bytes, content_type: str) -> str:
    """`asr.transcribe`, retrying once as OGG when a webm upload is refused."""
    try:
        return asr.transcribe(data, content_type)
    except ModelError as e:
        if "webm" not in (content_type or "").lower():
            raise
        log.info("ASR ha refusat webm (%s); provo amb ogg", e)
        return asr.transcribe(webm_a_ogg(data), "audio/ogg")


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
