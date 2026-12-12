import json

import httpx
import pytest

from app.core.models import http_models
from app.core.models.base import ModelError
from app.core.models.http_models import HFEndpointASR, HTTPMatxaTTS, OpenAICompatLLM, SalamandraTA


class FakePost:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, url, timeout=None, **kw):
        self.requests.append((url, kw))
        status, body, ctype = self.responses.pop(0)
        content = body if isinstance(body, bytes) else json.dumps(body).encode()
        return httpx.Response(status, content=content, headers={"content-type": ctype}, request=httpx.Request("POST", url))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http_models.time, "sleep", lambda s: None)


def test_llm_parses_and_retries_503(monkeypatch):
    fake = FakePost([
        (503, {"error": "loading"}, "application/json"),
        (200, {"choices": [{"message": {"content": " Hola "}}]}, "application/json"),
    ])
    monkeypatch.setattr(http_models.httpx, "post", fake)
    llm = OpenAICompatLLM("http://x/v1", "salamandra", token="t")
    assert llm.chat([{"role": "user", "content": "hi"}]) == "Hola"
    url, kw = fake.requests[-1]
    assert url == "http://x/v1/chat/completions"
    assert kw["headers"]["Authorization"] == "Bearer t"


def test_llm_error_raises_model_error(monkeypatch):
    monkeypatch.setattr(http_models.httpx, "post", FakePost([(500, {"error": "x"}, "application/json")]))
    with pytest.raises(ModelError):
        OpenAICompatLLM("http://x/v1", "m").chat([{"role": "user", "content": "hi"}])


def test_salamandra_ta_prompt(monkeypatch):
    fake = FakePost([(200, {"choices": [{"message": {"content": "Hola, ¿qué tal?"}}]}, "application/json")])
    monkeypatch.setattr(http_models.httpx, "post", fake)
    out = SalamandraTA("http://x/v1", "ta").translate("Hola, què tal?", "ca", "es")
    assert out == "Hola, ¿qué tal?"
    sent = json.loads(fake.requests[0][1]["content"])
    assert "from Catalan into Spanish" in sent["messages"][0]["content"]


def test_asr_and_tts(monkeypatch):
    monkeypatch.setattr(http_models.httpx, "post", FakePost([
        (200, {"text": " bon dia "}, "application/json"),
        (200, b"RIFF....WAVE", "audio/wav"),
    ]))
    assert HFEndpointASR("http://asr").transcribe(b"x") == "bon dia"
    assert HTTPMatxaTTS("http://tts").synthesize("hola", accent="balear").startswith(b"RIFF")


def test_unreachable_gateway_fails_fast_for_a_while(monkeypatch):
    """A gateway that cannot be reached costs its retries once; the next calls answer on rules at once."""
    calls = []

    def down(url, **kw):
        calls.append(url)
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(http_models.httpx, "post", down)
    llm = http_models.OpenAICompatLLM("https://gw.test/v1", "m")
    for _ in range(3):
        with pytest.raises(ModelError):
            llm.chat([{"role": "user", "content": "x"}])
    assert len(calls) == 3  # 1 call + 2 retries, then the breaker is open
    monkeypatch.setattr(http_models.time, "monotonic", lambda: 10**9)  # cooldown over: tried again
    with pytest.raises(ModelError):
        llm.chat([{"role": "user", "content": "x"}])
    assert len(calls) == 6


def test_http_client_reused_across_requests(monkeypatch):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"text": "hola"})

    pooled = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(http_models, "_client", pooled)
    try:
        asr = http_models.GatewayASR("https://gw.test/v1", "whisper-large-v3-ca", token="t")
        assert asr.transcribe(b"abc", "audio/ogg") == "hola"
        assert asr.transcribe(b"def", "audio/ogg") == "hola"
        assert http_models._http_client() is pooled
        assert seen == ["https://gw.test/v1/audio/transcriptions", "https://gw.test/v1/audio/transcriptions"]
    finally:
        pooled.close()
