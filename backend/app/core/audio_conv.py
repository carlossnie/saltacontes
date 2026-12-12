"""Browser audio -> something the event Whisper accepts.

Browsers record webm/Opus (iPhone Safari: mp4/AAC); the gateway documents WAV, MP3 and OGG/Opus. We first send what
the browser gave us; only if the model refuses it do we remux webm -> ogg (`-c:a copy`, no re-encode), or decode any
other container (mp4, m4a, 3gp…) to 16 kHz mono WAV, and try once more. Everything stays in memory (pipes).
"""

from __future__ import annotations

import io
import logging
import math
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


def a_wav(data: bytes, timeout: float = 30) -> bytes:
    """Any container ffmpeg can read (iPhone mp4/AAC, 3gp…) -> 16 kHz mono 16-bit WAV, through pipes only."""
    if not shutil.which("ffmpeg"):
        raise ModelError("ffmpeg no disponible")
    try:
        with fase("audio_conv"):
            p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-vn", "-ac", "1", "-ar", "16000", "-f", "wav", "pipe:1"],
                               input=data, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise ModelError("ffmpeg: temps esgotat") from e
    except OSError as e:
        raise ModelError("ffmpeg no disponible") from e
    if p.returncode != 0 or not p.stdout.startswith(b"RIFF"):
        raise ModelError("ffmpeg: no he pogut convertir l'àudio")
    return p.stdout


# formats the gateway documents: sent as they are, never converted
NATIUS = ("wav", "wave", "mpeg", "mp3", "ogg")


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


# What Whisper writes over room noise or silence: subtitle credits and channel sign-offs from its training data, words
# no tale contains («gràcies» or «música» alone are not here: a tale may say them; the alignment ignores them when
# they are not in the sentence). A transcript with one of these means the child said nothing.
_AL_LUCINACIO = re.compile(r"amara\.?\s*org|\bsubt[ií]tol|\bsubt[ií]tul|\bsubscriu|\bsuscr[ií]b", re.IGNORECASE)


def sense_al_lucinacio(text: str) -> str:
    """The transcript, or "" when it is one of Whisper's stock hallucinations."""
    return "" if text and _AL_LUCINACIO.search(text) else text


def transcriu(asr, data: bytes, content_type: str) -> str:
    """`asr.transcribe` without stock hallucinations (`sense_al_lucinacio`)."""
    return sense_al_lucinacio(_transcriu(asr, data, content_type))


def _transcriu(asr, data: bytes, content_type: str) -> str:
    """`asr.transcribe`, retrying once as OGG when a webm upload is refused.

    Once an ASR client refuses webm with HTTP 400/415/422 and accepts the remuxed OGG,
    subsequent webm uploads to that same client remux directly to avoid a wasted round-trip.
    """
    ct = (content_type or "").lower()
    is_webm = "webm" in ct
    if is_webm and _remux_preferred(asr):
        return asr.transcribe(webm_a_ogg(data), "audio/ogg")
    try:
        return asr.transcribe(data, content_type)
    except ModelError as e:
        if not re.search(r"\bHTTP (400|415|422)\b", str(e)):
            raise
        if is_webm:
            log.info("ASR ha refusat webm; provo amb ogg")
            out = asr.transcribe(webm_a_ogg(data), "audio/ogg")
            _mark_prefer_ogg(asr)
            return out
        if any(n in ct for n in NATIUS):
            raise
        log.info("ASR ha refusat %s; provo amb wav", ct.split(";")[0] or "l'àudio")
        return asr.transcribe(a_wav(data), "audio/wav")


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


# Matxa voice level (#283): the TTS WAVs come out quiet and uneven between sentences. Bring every sentence to the
# same speech level, within bounds: never more than +18 dB, never above -1 dBFS, silence left untouched.
VEU_RMS_OBJECTIU = 0.14   # active-speech RMS, ≈ -17 dBFS
VEU_TOSTRE = 0.89         # ceiling, ≈ -1 dBFS
VEU_GUANY = (0.25, 8.0)   # gain bounds (-12 dB … +18 dB)
_SILENCI = 0.003          # ≈ -50 dBFS: below this a 20 ms block is a pause, not speech


def nivell_veu(s: array) -> tuple[float, float]:
    """(active-speech RMS, peak) of 16-bit samples, both 0..1. Pauses do not count (a rough ITU-T P.56)."""
    if not s:
        return 0.0, 0.0
    bloc = 441  # ≈ 20 ms at 22.05 kHz; fine at any rate for a level estimate
    energia, mostres = 0.0, 0
    for i in range(0, len(s), bloc):
        b = s[i:i + bloc]
        e = sum(x * x for x in b)
        if e / len(b) >= (_SILENCI * 32768) ** 2:
            energia, mostres = energia + e, mostres + len(b)
    pic = max(max(s), -min(s)) / 32768
    return ((energia / mostres) ** 0.5 / 32768 if mostres else 0.0), pic


def normalitza_veu(wav: bytes) -> bytes:
    """Matxa WAV → the same WAV at a steady speech level (bounded gain, soft knee under -1 dBFS, no clipping).
    Anything that is not 16-bit PCM, cannot be parsed, or is silence is returned unchanged: the voice must never
    fail because of its level (#420)."""
    try:
        return _normalitza_veu(wav)
    except Exception as e:  # noqa: BLE001 - corrupt headers raise wave.Error, EOFError, struct.error, RuntimeError…
        log.info("normalitza_veu: WAV no normalitzable (%s)", type(e).__name__)
        return wav


def _normalitza_veu(wav: bytes) -> bytes:
    if not isinstance(wav, (bytes, bytearray)) or len(wav) < 44:
        return wav
    try:
        with wave.open(io.BytesIO(wav)) as w:
            params, raw = w.getparams(), w.readframes(w.getnframes())
    except (wave.Error, EOFError, ValueError):
        return wav
    if params.sampwidth != 2 or params.nchannels < 1 or params.framerate < 1 or len(raw) < 2:
        return wav
    s = array("h", raw[: len(raw) // 2 * 2])
    rms, pic = nivell_veu(s)
    if rms == 0.0:
        return wav
    guany = min(max(VEU_RMS_OBJECTIU / rms, VEU_GUANY[0]), VEU_GUANY[1])
    # a few stray peaks may go into the soft knee, the body of the speech may not: bound by the 99.9th percentile
    ordre = sorted(map(abs, s))
    p999 = ordre[min(len(s) - 1, int(len(s) * 0.999))] / 32768
    guany = min(guany, VEU_TOSTRE / max(p999, 1e-9))
    if abs(guany - 1) < 0.02:
        return wav
    sostre, genoll = VEU_TOSTRE * 32767, 0.75 * VEU_TOSTRE * 32767
    ample = sostre - genoll

    def mostra(x: int) -> int:
        y = x * guany
        a = abs(y)
        if a > genoll:  # smooth knee: approaches the ceiling, never crosses it
            a = genoll + ample * math.tanh((a - genoll) / ample)
            y = a if y > 0 else -a
        return int(round(y))

    out = array("h", map(mostra, s))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(params.nchannels)
        w.setsampwidth(2)
        w.setframerate(params.framerate)
        w.writeframes(out.tobytes())
    return buf.getvalue()
