"""HTTP clients for real models. No weights here: they call a server.

- `OpenAICompatLLM`: any OpenAI-compatible `/chat/completions` (event gateway, llama.cpp, Ollama, vLLM).
- `SalamandraTA`: translation through the same API with SalamandraTA's fixed prompt.
- `HFEndpointASR`: raw-body ASR endpoint that answers `{"text": ...}`.
- `GatewayASR` / `GatewayTTS`: the event gateway's multipart `/audio/transcriptions` and `/audio/speech`.
- `HTTPMatxaTTS`: TTS server that takes `{"text", "voice", "accent", "type": "text"}` and returns WAV:
  the `/api/tts` contract of projecte-aina/matxa-tts-cat-multiaccent's server (run locally).
"""

from __future__ import annotations

import atexit
import json
import math
import re
import time

import httpx

from ..interactive import deadline

from .base import ASR, LLM, MATXA_VOICES, MT, TTS, ASRSegment, ModelBusy, ModelError

RETRY_STATUS = {502, 503, 504}
LANG_NAMES = {"ca": "Catalan", "es": "Spanish", "en": "English", "fr": "French", "ar": "Arabic", "ro": "Romanian", "uk": "Ukrainian", "zh": "Chinese", "ur": "Urdu", "pt": "Portuguese", "de": "German", "it": "Italian",
              "oc": "Aranese", "ru": "Russian", "bg": "Bulgarian", "pl": "Polish", "hi": "Hindi", "am": "Amharic"}
# Targets SalamandraTA cannot write (12 Dec audit, any prompt wording): Urdu comes back in Hindi (Devanagari) and
# Amharic in Arabic. Asking would hand a child a word in a script they cannot read, so these go to pinned glossaries.
MT_NO_SUPORTA = {"ur", "am"}
# Script each target must be written in: letters of any other script mean the model answered in another language.
_LLATI = r"A-Za-z\u00C0-\u024F"
ESCRIPTURA = {"ar": r"\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF", "ur": r"\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF",
              "uk": r"\u0400-\u04FF", "ru": r"\u0400-\u04FF", "bg": r"\u0400-\u04FF",
              "zh": r"\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF", "hi": r"\u0900-\u097F", "am": r"\u1200-\u139F\u2D80-\u2DDF"}


def escriptura_correcta(text: str, llengua: str) -> bool:
    """Whether at least 80 % of the letters of `text` are in `llengua`'s script (Latin for languages not listed)."""
    lletres = [c for c in text if c.isalpha()]
    if not lletres:
        return False
    bloc = re.compile(f"[{ESCRIPTURA.get(llengua, _LLATI)}]")
    return sum(1 for c in lletres if bloc.match(c)) >= 0.8 * len(lletres)

# Persistent HTTP client for TCP/TLS keep-alive connection reuse across gateway calls.
# Tests that monkeypatch `httpx.post` still bypass the pool automatically.
_ORIGINAL_HTTPX_POST = httpx.post
_client: httpx.Client | None = None


def _http_client() -> httpx.Client:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.Client(
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20, keepalive_expiry=30.0),
        )
    return _client


def close_http_client() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        _client.close()
    _client = None


atexit.register(close_http_client)


# Host-level circuit breaker: when a gateway cannot even be reached (DNS, refused, proxy, connect timeout), every
# other call of the same request would wait for the same retries. For DOWN_SECONDS calls to that host fail at once
# with ModelError and the app answers on rules (product rule 3), instead of adding ~6 s per call.
DOWN_SECONDS = 30.0
_down_until: dict[str, float] = {}


def _host(url: str) -> str:
    return httpx.URL(url).host or url


def reset_circuit() -> None:
    _down_until.clear()


_RE_BEARER = re.compile(r"(?i)(bearer|authorization|api[-_ ]?key|token)([\"']?\s*[:=]?\s*[\"']?)[A-Za-z0-9._~+/=-]{6,}")
_RE_TAGS = re.compile(r"<[^>]*>")


def _redact(text: str, token: str | None) -> str:
    """An error detail safe to log or show: the token and anything that looks like a credential are masked, and an
    HTML error page (proxy 502/503) is reduced to its words."""
    text = str(text)
    if token:
        text = text.replace(token, "***")
    text = _RE_BEARER.sub(lambda m: m.group(1) + m.group(2) + "***", text)
    return " ".join(_RE_TAGS.sub(" ", text).split())


def _post(url: str, *, token: str | None, timeout: float, retries: int = 2, **kw) -> httpx.Response:
    end = deadline.get()
    if end is not None:
        timeout = min(timeout, end - time.monotonic())
        if timeout <= 0:
            raise ModelError("Temps d'espera esgotat")
        retries = 0
    host = _host(url)
    if _down_until.get(host, 0.0) > time.monotonic():
        raise ModelError(f"{url}: el servidor no respon (es torna a provar d'aquí a uns segons)")
    headers = dict(kw.pop("headers", {}) or {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last = ""
    unreachable = False
    busy: tuple[int, float | None] | None = None  # (status, Retry-After seconds) of the last 429/5xx answer
    post = _http_client().post if httpx.post is _ORIGINAL_HTTPX_POST else httpx.post
    for attempt in range(retries + 1):
        try:
            r = post(url, timeout=timeout, headers=headers, **kw)
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ProxyError) as e:
            last, unreachable, busy = str(e), True, None
        except httpx.HTTPError as e:
            last, unreachable, busy = str(e) or type(e).__name__, False, None
        except Exception as e:  # noqa: BLE001 - InvalidURL, StreamError, h11/ssl oddities: never a 500 for the child
            last, unreachable, busy = type(e).__name__, False, None
        else:
            unreachable = False
            if r.status_code < 400:
                return r
            try:
                body = r.text[:400]
            except Exception:  # noqa: BLE001 - undecodable body
                body = ""
            last = f"HTTP {r.status_code}: {_redact(body, token)[:200]}"
            busy = (r.status_code, _retry_after(r)) if r.status_code == 429 or r.status_code >= 500 else None
            if r.status_code not in RETRY_STATUS:
                break
        if attempt < retries:
            time.sleep(2 * (attempt + 1))
    if unreachable and end is None:
        _down_until[host] = time.monotonic() + DOWN_SECONDS
    last = _redact(last, token)
    if busy:
        raise ModelBusy(f"{url}: {last}", *busy)
    raise ModelError(f"{url}: {last}")


def _retry_after(r: httpx.Response) -> float | None:
    """Seconds from a numeric `Retry-After` header (HTTP dates are ignored), clamped to 0..120."""
    try:
        seconds = float(r.headers.get("Retry-After", ""))
    except (TypeError, ValueError):
        return None
    return min(max(seconds, 0.0), 120.0) if math.isfinite(seconds) else None


def _response_text(value: object) -> str:
    if not isinstance(value, str):
        raise ModelError("Resposta inesperada: el text no és una cadena")
    try:
        value.encode("utf-8")  # JSON escapes can decode into invalid Unicode.
    except UnicodeEncodeError as e:
        raise ModelError("Resposta inesperada: text invàlid") from e
    return value.strip()


def _transcript(r: httpx.Response) -> str:
    try:
        text = r.json()["text"]
    except (ValueError, KeyError, TypeError, RecursionError) as e:
        raise ModelError("Resposta inesperada") from e
    return _response_text(text)


def _wav(r: httpx.Response) -> bytes:
    """The TTS reply only if it is a RIFF/WAVE file: an HTML error page, JSON error or empty 200 is a ModelError."""
    data = r.content
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ModelError("La veu no ha retornat WAV")
    return data


class OpenAICompatLLM(LLM):
    def __init__(self, base_url: str, model: str, token: str | None = None, timeout: float = 60,
                 extra: dict | None = None):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.token, self.timeout = model, token, timeout
        self.extra = extra or {}  # merged into the request body, e.g. {"chat_template_kwargs": {"enable_thinking": False}}
        self.name = model

    def chat(self, messages, *, task=None, temperature=0.2, max_tokens=512) -> str:
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens,
                **self.extra}
        r = _post(self.url, token=self.token, timeout=self.timeout, content=json.dumps(body),
                  headers={"Content-Type": "application/json"})
        try:
            text = r.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError, RecursionError) as e:
            raise ModelError("Resposta inesperada") from e
        text = _response_text(text)
        if not text:
            raise ModelError("Resposta buida")
        return text


class SalamandraTA(MT):
    def __init__(self, base_url: str, model: str, token: str | None = None, timeout: float = 60):
        self.llm = OpenAICompatLLM(base_url, model, token, timeout)
        self.name = model

    def translate(self, text: str, src: str, tgt: str) -> str:
        if src == tgt or not text.strip():
            return text
        if tgt in MT_NO_SUPORTA:
            raise ModelError(f"SalamandraTA no escriu {tgt}")
        s, t = LANG_NAMES.get(src, src), LANG_NAMES.get(tgt, tgt)
        prompt = f"Translate the following text from {s} into {t}.\n{s}: {text} \n{t}: "
        out = self.llm.chat([{"role": "user", "content": prompt}], task="traduccio", temperature=0, max_tokens=1024)
        if not escriptura_correcta(out, tgt):
            raise ModelError(f"Traducció en una altra escriptura ({tgt})")
        return out


class HFEndpointASR(ASR):
    def __init__(self, url: str, token: str | None = None, timeout: float = 60):
        self.url, self.token, self.timeout = url, token, timeout
        self.name = "asr-http"

    def transcribe(self, data: bytes, mime: str = "audio/wav") -> str:
        r = _post(self.url, token=self.token, timeout=self.timeout, content=data, headers={"Content-Type": mime})
        return _transcript(r)


    def transcribe_segments(self, data: bytes, mime: str = "audio/wav") -> list[ASRSegment]:
        """Segments with times when the endpoint returns them (OpenAI-style `segments` or HF `chunks`)."""
        r = _post(self.url, token=self.token, timeout=self.timeout, content=data, headers={"Content-Type": mime})
        try:
            j = r.json()
            if isinstance(j.get("segments"), list):
                return [ASRSegment(x["text"].strip(), x.get("start"), x.get("end"), x.get("speaker")) for x in j["segments"]
                        if x.get("text", "").strip()]
            if isinstance(j.get("chunks"), list):
                out = []
                for x in j["chunks"]:
                    ts = x.get("timestamp") or (None, None)
                    if x.get("text", "").strip():
                        out.append(ASRSegment(x["text"].strip(), ts[0], ts[1], x.get("speaker")))
                return out
            return [ASRSegment(j["text"].strip())]
        except (ValueError, KeyError, IndexError, AttributeError, TypeError, RecursionError) as e:
            raise ModelError(f"Resposta inesperada ({type(e).__name__})") from e


_EXT = {"audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav", "audio/mpeg": "mp3", "audio/mp3": "mp3",
        "audio/ogg": "ogg", "audio/webm": "webm", "video/webm": "webm", "audio/mp4": "m4a", "video/mp4": "mp4"}


class GatewayASR(ASR):
    """Event gateway Whisper: multipart `file` + `model` + `language`, answers `{"text": ...}`; max ~10 min per file
    (send long audio in chunks). `verbose_json` returns empty text there, so no timestamps:
    long-audio flows take them from the chunk boundaries."""

    def __init__(self, base_url: str, model: str, token: str | None = None, timeout: float = 60, language: str = "ca"):
        self.url = base_url.rstrip("/") + "/audio/transcriptions"
        self.model, self.token, self.timeout, self.language = model, token, timeout, language
        self.name = model

    def transcribe(self, data: bytes, mime: str = "audio/wav") -> str:
        ext = _EXT.get((mime or "").split(";")[0].strip().lower(), "wav")
        r = _post(self.url, token=self.token, timeout=self.timeout,
                  data={"model": self.model, "language": self.language},
                  files={"file": (f"audio.{ext}", data, mime.split(";")[0] or "audio/wav")})
        return _transcript(r)


class GatewayTTS(TTS):
    """Event gateway Matxa v2: JSON to `/audio/speech`, answers audio bytes (WAV). Central accent only; voices "0"-"7"."""

    def __init__(self, base_url: str, model: str, voice: str = "0", token: str | None = None, timeout: float = 60):
        self.url = base_url.rstrip("/") + "/audio/speech"
        self.model, self.voice, self.token, self.timeout = model, voice, token, timeout
        self.name = model

    def synthesize(self, text: str, accent: str = "central", voice: str | None = None) -> bytes:
        v = voice if voice in {"0", "1", "2", "3", "4", "5", "6", "7"} else self.voice
        body = {"model": self.model, "input": text, "voice": v, "response_format": "wav"}
        r = _post(self.url, token=self.token, timeout=self.timeout, content=json.dumps(body),
                  headers={"Content-Type": "application/json"})
        return _wav(r)


class HTTPMatxaTTS(TTS):
    def __init__(self, url: str, token: str | None = None, timeout: float = 60):
        self.url, self.token, self.timeout = url, token, timeout
        self.name = "matxa-http"

    def synthesize(self, text: str, accent: str = "central", voice: str | None = None) -> bytes:
        accent = accent if accent in MATXA_VOICES else "central"
        body = {"text": text, "voice": voice or MATXA_VOICES[accent], "accent": accent, "type": "text"}
        r = _post(self.url, token=self.token, timeout=self.timeout, content=json.dumps(body),
                  headers={"Content-Type": "application/json"})
        return _wav(r)
