"""Exercise overlapping requests on one event loop, with no gateway or recorded audio."""
import asyncio
import threading

import httpx
import pytest

from app.core import audio_conv
from app.core.interactive import interactiu
from app.core.models import ModelError
from app.core.models.http_models import GatewayASR
from app.domain.progres import PROGRES
from app.main import app, ctx


def test_slow_preview_does_not_block_navigation_or_final(monkeypatch):
    started, release = threading.Event(), threading.Event()

    def transcribe(data, mime):
        if data == b"preview":
            started.set()
            assert release.wait(3), "the event loop was blocked"
        return "El gat camina al bosc"

    monkeypatch.setattr(ctx.models.asr, "transcribe", transcribe)

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            def post(path, data):
                return client.post("/api/llegir/" + path, data={"conte": "el-gat-al-bosc", "frase": 0,
                                   "classe": "latency119"}, files={"audio": ("a.wav", data, "audio/wav")})

            preview = asyncio.create_task(post("segueix", b"preview"))
            try:
                assert await asyncio.to_thread(started.wait, 2)
                assert (await client.get("/api/estat")).status_code == 200
                assert (await post("intent", b"final")).json()["llegida"]
                assert not preview.done()
            finally:
                release.set()
            assert (await preview).status_code == 200

    asyncio.run(run())


def test_gateway_timeout_does_not_retry_or_remux(monkeypatch):
    calls = []

    def slow(url, **kwargs):
        calls.append(kwargs["timeout"])
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(httpx, "post", slow)
    monkeypatch.setattr(audio_conv, "webm_a_ogg", lambda data: pytest.fail("unexpected remux"))
    with pytest.raises(ModelError):
        asyncio.run(audio_conv.transcriu_async(GatewayASR("https://voice.test", "asr"), b"x", "audio/webm", preview=True))
    assert len(calls) == 1 and 0 < calls[0] <= 4


def test_expired_final_never_records_progress(monkeypatch):
    release = threading.Event()

    async def fast_timeout(seconds, fn, *args):
        assert seconds == 12
        return await interactiu(0.05, fn, *args)

    monkeypatch.setattr(audio_conv, "interactiu", fast_timeout)
    monkeypatch.setattr(ctx.models.asr, "transcribe", lambda *args: release.wait(2) and "El gat camina al bosc")

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            try:
                response = await client.post("/api/llegir/intent", data={"conte": "el-gat-al-bosc", "frase": 0,
                                             "classe": "timeout119"}, files={"audio": ("a.wav", b"x", "audio/wav")})
                assert response.status_code == 503
            finally:
                release.set()

    asyncio.run(run())
    assert PROGRES.busca("timeout119", "anonim") is None
