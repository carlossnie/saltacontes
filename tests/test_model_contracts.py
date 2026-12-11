"""Contract tests: the same interfaces for mock and gateway models, and the env-only switch to AINA."""
import json

import httpx
import pytest

from app.core.config import Settings
from app.core.models import MATXA_VOICES, ModelError, build_models, http_models
from app.core.models.base import ASRSegment  # noqa: F401
from app.core.models.http_models import GatewayASR, GatewayTTS, HTTPMatxaTTS, OpenAICompatLLM
from app.core.models.mock import MockTTS

from test_http_models import FakePost  # noqa: E402


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http_models.time, "sleep", lambda s: None)


def settings(**kw) -> Settings:
    base = dict(asr_provider="aina", llm_provider="aina", mt_provider="aina", tts_provider="aina",
                helmcode_api_key="KEY", helmcode_base_url="https://gw.test/v1", aina_asr_url="", aina_llm_url="",
                aina_mt_url="", aina_tts_url="")
    base.update(kw)
    return Settings(**base)


def test_aina_switch_is_env_only():
    m = build_models(settings())
    assert m.asr.name == "whisper-large-v3-ca" and isinstance(m.asr, GatewayASR)
    assert m.llm.name == "alia-40b" and m.llm.extra == {"chat_template_kwargs": {"enable_thinking": False}}
    assert m.mt.name == "salamandra-ta-7b" and isinstance(m.tts, GatewayTTS) and m.tts.name == "matxa-tts-ca"
    assert m.describe()["asr"] == "whisper-large-v3-ca"
    # no key -> every piece falls back to mock (never crashes)
    m = build_models(settings(helmcode_api_key=""))
    assert {m.asr.name, m.llm.name, m.mt.name, m.tts.name} == {"mock"}
    # model ids come from env too
    m = build_models(settings(gateway_llm_model="prelude-9b"))
    assert m.llm.name == "prelude-9b"
    # an explicit per-piece URL (older endpoints) wins over the gateway
    m = build_models(settings(aina_asr_url="https://old/asr"))
    assert m.asr.name == "asr-http"


def test_gateway_asr_is_multipart_with_language(monkeypatch):
    fake = FakePost([(200, {"text": " Bon dia. "}, "application/json")])
    monkeypatch.setattr(http_models.httpx, "post", fake)
    out = GatewayASR("https://gw.test/v1/", "whisper-large-v3-ca", "KEY").transcribe(b"RIFFxx", "audio/ogg; codecs=opus")
    assert out == "Bon dia."
    url, kw = fake.requests[0]
    assert url == "https://gw.test/v1/audio/transcriptions"
    assert kw["data"] == {"model": "whisper-large-v3-ca", "language": "ca"}
    assert kw["files"]["file"][0] == "audio.ogg" and kw["headers"]["Authorization"] == "Bearer KEY"
    segs = GatewayASR("https://gw.test/v1", "w").transcribe_segments  # default: one segment with no times
    monkeypatch.setattr(http_models.httpx, "post", FakePost([(200, {"text": "Hola"}, "application/json")]))
    r = segs(b"x")
    assert r == [ASRSegment("Hola")]


def test_gateway_tts_request_and_voice(monkeypatch):
    fake = FakePost([(200, b"RIFF....WAVE", "audio/wav"), (200, b"RIFF....WAVE", "audio/wav")])
    monkeypatch.setattr(http_models.httpx, "post", fake)
    tts = GatewayTTS("https://gw.test/v1", "matxa-tts-ca", "3", "KEY")
    assert tts.synthesize("Hola", accent="valencia").startswith(b"RIFF")
    body = json.loads(fake.requests[0][1]["content"])
    assert fake.requests[0][0].endswith("/audio/speech")
    assert body == {"model": "matxa-tts-ca", "input": "Hola", "voice": "3", "response_format": "wav"}
    tts.synthesize("Hola", voice="grau")  # a Matxa local voice name is not valid here: use the configured one
    assert json.loads(fake.requests[1][1]["content"])["voice"] == "3"


def test_llm_sends_no_thinking_flag(monkeypatch):
    fake = FakePost([(200, {"choices": [{"message": {"content": "{}"}}]}, "application/json")])
    monkeypatch.setattr(http_models.httpx, "post", fake)
    build_models(settings()).llm.chat([{"role": "user", "content": "x"}], task="t")
    body = json.loads(fake.requests[0][1]["content"])
    assert body["model"] == "alia-40b" and body["chat_template_kwargs"] == {"enable_thinking": False}


BAD = [(500, {"error": "x"}, "application/json"), (200, b"not json", "text/plain"), (200, {"nope": 1}, "application/json"),
       (200, {"choices": []}, "application/json"), (200, {"text": None}, "application/json")]


@pytest.mark.parametrize("bad", BAD)
def test_every_piece_raises_only_model_error(monkeypatch, bad):
    """Callers catch ModelError and fall back to rules (product rule 3): nothing else may escape."""
    m = build_models(settings())
    calls = [lambda: m.asr.transcribe(b"x"), lambda: m.asr.transcribe_segments(b"x"),
             lambda: m.llm.chat([{"role": "user", "content": "x"}]), lambda: m.mt.translate("hola", "ca", "es"),
             lambda: m.tts.synthesize("hola")]
    for call in calls:
        monkeypatch.setattr(http_models.httpx, "post", FakePost([bad] * 3))
        try:
            call()
        except ModelError:
            pass  # expected
        # (a `{"text": None}` reply is the only one a piece may "answer": it must not raise anything else)


def test_mock_pieces_follow_same_contract():
    m = build_models(settings(helmcode_api_key=""))
    assert isinstance(m.asr.transcribe(b"x"), str) and m.asr.transcribe_segments(b"x")
    with pytest.raises(ModelError):
        m.llm.chat([{"role": "user", "content": "x"}])
    assert m.tts.synthesize("hola").startswith(b"RIFF") and isinstance(m.mt.translate("hola", "ca", "es"), str)
    assert m.describe()["decisor"] == "regles"


def test_tts_provider_env_switch_mock_local_aina(monkeypatch):
    """TTS_PROVIDER selects mock, local multi-accent Matxa, or central-only gateway."""
    monkeypatch.setenv("TTS_PROVIDER", "mock")
    assert isinstance(build_models(Settings()).tts, MockTTS)

    monkeypatch.setenv("TTS_PROVIDER", "local")
    monkeypatch.setenv("LOCAL_TTS_URL", "http://matxa.local:8082/tts")
    local_tts = build_models(Settings()).tts
    assert isinstance(local_tts, HTTPMatxaTTS) and local_tts.url == "http://matxa.local:8082/tts"
    fake = FakePost([(200, b"RIFF....WAVE", "audio/wav")] * len(MATXA_VOICES))
    monkeypatch.setattr(http_models.httpx, "post", fake)
    for accent, voice in MATXA_VOICES.items():
        assert local_tts.synthesize("Bon dia", accent=accent).startswith(b"RIFF")
        body = json.loads(fake.requests[-1][1]["content"])
        assert body == {"text": "Bon dia", "voice": voice, "accent": accent, "type": "text"}

    monkeypatch.setenv("LOCAL_TTS_URL", "")
    assert isinstance(build_models(Settings()).tts, MockTTS)

    monkeypatch.setenv("TTS_PROVIDER", "aina")
    monkeypatch.setenv("HELMCODE_API_KEY", "KEY")
    monkeypatch.setenv("AINA_TTS_URL", "")
    assert isinstance(build_models(Settings()).tts, GatewayTTS)
