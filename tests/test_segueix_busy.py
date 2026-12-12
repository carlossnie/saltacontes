"""#218: live previews back off under gateway load; the final intent is never throttled."""
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.models import http_models
from app.core.models.base import ASR, ModelBusy, ModelError
from app.core.models.http_models import HFEndpointASR
from app.features import llegir
from app.features.llegir.limiter import PreviewLimiter
from app.main import ctx

C = "drac-petit"
AUDIO = {"audio": ("a.wav", b"RIFF....", "audio/wav")}


class BusyASR(ASR):
    name = "busy"

    def __init__(self, err):
        self.err = err

    def transcribe(self, audio, content_type="audio/wav", **kw):
        raise self.err


def _app():
    app = FastAPI()
    app.include_router(llegir.router(ctx))
    return TestClient(app)


def _seguiex(c):
    return c.post("/api/llegir/segueix", data={"conte": C, "frase": "0"}, files=AUDIO)


def test_gateway_429_becomes_429_with_retry_after(monkeypatch):
    monkeypatch.setattr(ctx.models, "asr", BusyASR(ModelBusy("x", 429, 7)))
    r = _seguiex(_app())
    assert r.status_code == 429 and r.headers["Retry-After"] == "7"
    assert r.json()["ocupat"] is True


def test_gateway_5xx_is_503_with_retry_after_and_other_errors_stay_plain(monkeypatch):
    c = _app()
    monkeypatch.setattr(ctx.models, "asr", BusyASR(ModelBusy("x", 502)))
    r = _seguiex(c)
    assert r.status_code == 503 and r.json()["ocupat"] is True and int(r.headers["Retry-After"]) >= 1
    monkeypatch.setattr(ctx.models, "asr", BusyASR(ModelError("boom")))
    r = _seguiex(c)
    assert r.status_code == 503 and "Retry-After" not in r.headers and "ocupat" not in r.json()


def test_final_intent_keeps_the_plain_503_and_is_not_limited(monkeypatch):
    monkeypatch.setenv("LLEGIR_PREVIEWS_PER_MIN", "0.001")
    c = _app()
    for _ in range(12):  # exhausts the preview bucket
        _seguiex(c)
    r = c.post("/api/llegir/intent", data={"conte": C, "frase": "0", "alumne": "t-busy"}, files=AUDIO)
    assert r.status_code == 200 and r.json()["llegida"]


def test_local_limiter_drops_previews_first(monkeypatch):
    monkeypatch.setenv("LLEGIR_PREVIEWS_PER_MIN", "0.001")
    c = _app()
    codes = [_seguiex(c).status_code for _ in range(10)]
    assert codes[:8] == [200] * 8 and codes[8:] == [429, 429]
    assert _seguiex(c).headers["Retry-After"]


def test_token_bucket_refills_and_zero_disables():
    t = [0.0]
    lim = PreviewLimiter(60, burst=2, clock=lambda: t[0])
    assert lim.take() == 0 and lim.take() == 0
    assert lim.take() == pytest.approx(1.0)
    t[0] += 1.0
    assert lim.take() == 0
    off = PreviewLimiter(0, burst=1)
    assert all(off.take() == 0 for _ in range(50))


@pytest.mark.parametrize("status,header,expected", [(429, "4", 4.0), (429, None, None), (503, "bad", None)])
def test_http_layer_raises_model_busy(monkeypatch, status, header, expected):
    monkeypatch.setattr(http_models.time, "sleep", lambda s: None)
    headers = {"Retry-After": header} if header else {}
    n = []

    def post(url, timeout=None, **kw):
        n.append(1)
        return httpx.Response(status, content=b"{}", headers=headers, request=httpx.Request("POST", url))

    monkeypatch.setattr(http_models.httpx, "post", post)
    with pytest.raises(ModelBusy) as e:
        HFEndpointASR("http://x/asr", token="t").transcribe(b"RIFF....", "audio/wav")
    assert e.value.status == status and e.value.retry_after == expected
    assert len(n) == (1 if status == 429 else 3)  # 429 is not retried in-process; 5xx is
