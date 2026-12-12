"""Real-world gateway failures (#392): every AINA client turns them into ModelError/ModelBusy, never a crash or a
leaked key. All on `httpx.MockTransport`, no network."""

import json

import httpx
import pytest

from app.core import llm as core_llm
from app.core.models import http_models
from app.core.models.base import ModelBusy, ModelError
from app.core.models.catdecide import CatDecide
from app.core.models.http_models import (GatewayASR, GatewayTTS, HFEndpointASR, HTTPMatxaTTS, OpenAICompatLLM,
                                         SalamandraTA)

KEY = "sk-SECRET-helmcode-0123456789"
HTML_502 = b"<html><head><title>502 Bad Gateway</title></head><body><center><h1>502 Bad Gateway</h1></center></body></html>"
CHAT_OK = {"choices": [{"message": {"content": "Hola"}}]}
WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 24


@pytest.fixture(autouse=True)
def _isolated(monkeypatch):
    monkeypatch.setattr(http_models.time, "sleep", lambda s: None)
    http_models.reset_circuit()
    yield
    http_models.close_http_client()
    http_models.reset_circuit()


def transport(handler):
    """Route every gateway call through `handler(request) -> httpx.Response` (or raise)."""
    calls = []

    def wrapped(request):
        calls.append(request)
        return handler(request)

    http_models.close_http_client()
    http_models._client = httpx.Client(transport=httpx.MockTransport(wrapped))
    return calls


def reply(status=200, body=b"", ctype="application/json", headers=None):
    content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return lambda request: httpx.Response(status, content=content, headers={"content-type": ctype, **(headers or {})})


# One call per client. `ok` is a well-formed body for that client.
CLIENTS = {
    "llm": (lambda: OpenAICompatLLM("https://gw.test/v1", "alia", KEY).chat([{"role": "user", "content": "hi"}]), CHAT_OK),
    "mt": (lambda: SalamandraTA("https://gw.test/v1", "ta", KEY).translate("Hola", "ca", "es"), CHAT_OK),
    "asr": (lambda: GatewayASR("https://gw.test/v1", "whisper", KEY).transcribe(b"RIFF", "audio/wav"), {"text": "hola"}),
    "asr-hf": (lambda: HFEndpointASR("https://asr.test", KEY).transcribe(b"RIFF"), {"text": "hola"}),
    "asr-seg": (lambda: HFEndpointASR("https://asr.test", KEY).transcribe_segments(b"RIFF"), {"text": "hola"}),
    "tts": (lambda: GatewayTTS("https://gw.test/v1", "matxa", "0", KEY).synthesize("Hola"), WAV),
    "tts-matxa": (lambda: HTTPMatxaTTS("https://tts.test", KEY).synthesize("Hola"), WAV),
    "catdecide": (lambda: CatDecide("https://gw.test/v1", "catdecide", KEY).si_no("El drac vola", "Vola?"),
                  {"answers": {"q": {"choice": "true", "confidence": 0.9, "decided": True}}}),
}
NAMES = list(CLIENTS)


def no_leak(err: BaseException):
    text = f"{err} {err!r} {err.args}"
    assert KEY not in text and "SECRET" not in text and "Bearer sk" not in text, text


@pytest.mark.parametrize("name", NAMES)
def test_well_formed_reply_works(name):
    call, ok = CLIENTS[name]
    transport(reply(body=ok, ctype="audio/wav" if isinstance(ok, bytes) else "application/json"))
    assert call()


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("status", [502, 503])
def test_html_error_page_is_busy_without_html_or_key(name, status):
    calls = transport(reply(status, HTML_502, "text/html"))
    with pytest.raises(ModelBusy) as e:
        CLIENTS[name][0]()
    assert e.value.status == status and "<" not in str(e.value)
    assert calls[0].headers["Authorization"] == f"Bearer {KEY}"  # the key is sent, never echoed back
    no_leak(e.value)


@pytest.mark.parametrize("name", NAMES)
def test_429_keeps_numeric_retry_after(name):
    calls = transport(reply(429, {"error": "rate limited"}, headers={"Retry-After": "7"}))
    with pytest.raises(ModelBusy) as e:
        CLIENTS[name][0]()
    assert (e.value.status, e.value.retry_after) == (429, 7.0)
    assert len(calls) == 1  # 429 is not retried in a loop
    no_leak(e.value)


@pytest.mark.parametrize("name", NAMES)
def test_429_with_http_date_retry_after_has_none(name):
    transport(reply(429, b"", headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}))
    with pytest.raises(ModelBusy) as e:
        CLIENTS[name][0]()
    assert e.value.retry_after is None


@pytest.mark.parametrize("name", NAMES)
def test_timeout_is_model_error(name):
    def slow(request):
        raise httpx.ReadTimeout("timed out", request=request)

    calls = transport(slow)
    with pytest.raises(ModelError) as e:
        CLIENTS[name][0]()
    assert not isinstance(e.value, ModelBusy) and len(calls) >= 1
    no_leak(e.value)


@pytest.mark.parametrize("name", NAMES)
def test_odd_transport_exception_is_model_error(name):
    def broken(request):
        raise httpx.StreamError(f"stream closed for Bearer {KEY}")  # not an httpx.HTTPError subclass

    transport(broken)
    with pytest.raises(ModelError) as e:
        CLIENTS[name][0]()
    no_leak(e.value)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("body", [b"{not json", b"", HTML_502, b"null", b"[]", b'"text"', b"{}"])
def test_malformed_200_is_model_error(name, body):
    transport(reply(200, body))
    with pytest.raises(ModelError) as e:
        CLIENTS[name][0]()
    no_leak(e.value)


@pytest.mark.parametrize("name", ["llm", "mt"])
@pytest.mark.parametrize("body", [{"choices": []}, {"choices": [{}]}, {"choices": [{"message": {"content": None}}]},
                                  {"choices": [{"message": {"content": "   "}}]}, {"choices": [{"message": {"content": 3}}]}])
def test_empty_or_missing_choices(name, body):
    transport(reply(200, body))
    with pytest.raises(ModelError):
        CLIENTS[name][0]()


@pytest.mark.parametrize("name", ["asr", "asr-hf", "asr-seg"])
@pytest.mark.parametrize("body", [{"text": None}, {"text": 5}, {"segments": [{"start": 0}]}, {"chunks": [{"text": "a", "timestamp": [0]}]}])
def test_missing_or_bad_text(name, body):
    transport(reply(200, body))
    if name == "asr-seg" and body == {"segments": [{"start": 0}]}:
        assert CLIENTS[name][0]() == []  # no text in any segment: nothing heard, not an error
        return
    with pytest.raises(ModelError):
        CLIENTS[name][0]()


@pytest.mark.parametrize("name", ["tts", "tts-matxa"])
@pytest.mark.parametrize("body", [b"", b"RIFF", b"RIFF....AVI LIST", b"ID3\x03mp3", b'{"error": "voice"}', HTML_502])
def test_invalid_tts_payload(name, body):
    transport(reply(200, body, "audio/wav"))
    with pytest.raises(ModelError, match="WAV"):
        CLIENTS[name][0]()


@pytest.mark.parametrize("content", [None, 7, "→ **Sí** (1.2.3 %)", "→ **Sí** (250 %)", "cap taula"])
def test_catdecide_chat_form_bad_tables(content):
    def handler(request):
        if request.url.path.endswith("/systemone"):
            return httpx.Response(404, content=b"not found")
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    transport(handler)
    with pytest.raises(ModelError) as e:
        CatDecide("https://gw.test/v1", "catdecide", KEY).si_no("El drac vola", "Vola?")
    no_leak(e.value)


def test_catdecide_systemone_bad_answers():
    transport(reply(200, {"answers": {"q": {"choice": "a", "confidence": "molt"}}}))
    with pytest.raises(ModelError):
        CatDecide("https://gw.test/v1", "catdecide", KEY).si_no("x", "y")


def test_gateway_echoing_the_key_is_redacted():
    echo = f'{{"error": "invalid api_key: {KEY}", "headers": {{"Authorization": "Bearer {KEY}"}}}}'.encode()
    transport(reply(401, echo))
    with pytest.raises(ModelError) as e:
        OpenAICompatLLM("https://gw.test/v1", "alia", KEY).chat([{"role": "user", "content": "hi"}])
    assert "HTTP 401" in str(e.value)
    no_leak(e.value)


# core/llm.py: every failure becomes None so the caller takes its rule path.

class Raising:
    name = "raising"

    def __init__(self, exc):
        self.exc = exc

    def chat(self, *a, **kw):
        raise self.exc


@pytest.mark.parametrize("exc", [ModelError("x"), ModelBusy("x", 429, 3.0), KeyError("choices"), ValueError("bad"),
                                 httpx.ReadTimeout("slow")])
def test_ask_returns_none_on_any_client_failure(exc):
    llm = Raising(exc)
    assert core_llm.ask(llm, "escriure_escenes", "Un drac") is None
    assert core_llm.ask_json(llm, "escriure_escenes", "Un drac") is None


@pytest.mark.parametrize("body", [{"choices": []}, HTML_502, {"choices": [{"message": {"content": "no és JSON"}}]}])
def test_ask_json_over_a_real_client(body):
    transport(reply(200, body))
    llm = OpenAICompatLLM("https://gw.test/v1", "alia", KEY)
    assert core_llm.ask_json(llm, "escriure_escenes", "Un drac", required=("escenes",)) is None


def test_ask_json_survives_html_503_with_key():
    transport(reply(503, HTML_502 + KEY.encode(), "text/html"))
    assert core_llm.ask(OpenAICompatLLM("https://gw.test/v1", "alia", KEY), "escriure_escenes", "Un drac") is None
