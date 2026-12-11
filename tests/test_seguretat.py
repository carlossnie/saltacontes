"""Public-deploy protections: rate limit, access code, body caps, headers."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core import security
from app.core.security import COOKIE, SecurityMiddleware, SlidingWindow, check_service_url, heavy, token_for, upload


def mini(**kw) -> TestClient:
    heavy("/api/model/")
    upload("/api/puja")
    app = FastAPI()

    @app.get("/api/x")
    def x():
        return {"ok": True}

    @app.post("/api/puja")
    async def up(request: Request):
        return {"n": len(await request.body())}

    @app.post("/api/model/text")
    async def heavy_call(request: Request):
        return {"n": len(await request.body())}

    @app.get("/api/salut")
    def salut():
        return {"ok": True}

    @app.get("/")
    def home():
        return {"home": True}

    app.add_middleware(SecurityMiddleware, settings=Settings(**kw))
    return TestClient(app, follow_redirects=False)


def test_security_headers_everywhere():
    r = mini().get("/api/x")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "SAMEORIGIN"  # framed only by our own start page
    assert "frame-ancestors 'self'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"


def test_sliding_window_expires():
    w = SlidingWindow()
    assert all(w.allow("a", 2, now=t)[0] for t in (0, 1))
    ok, retry = w.allow("a", 2, now=2)
    assert not ok and 1 <= retry <= 60
    assert w.allow("a", 2, now=62)[0]
    assert w.allow("a", 0, now=0)[0]  # 0 = unlimited


def test_heavy_rate_limit_is_per_ip_and_separate_from_general():
    c = mini(rate_heavy_per_min=2, rate_per_min=100)
    assert [c.post("/api/model/text", content=b"x").status_code for _ in range(3)] == [200, 200, 429]
    assert c.get("/api/x").status_code == 200  # general tier untouched
    r = c.post("/api/model/text", content=b"x")
    assert r.status_code == 429 and int(r.headers["retry-after"]) >= 1


def test_forwarded_ip_only_trusted_when_configured():
    spoof = {"X-Forwarded-For": "6.6.6.6, 1.1.1.1"}
    c = mini(rate_per_min=2, trust_proxy=False)  # the header is ignored: every call is the same client
    assert [c.get("/api/x", headers={"X-Forwarded-For": f"9.9.9.{i}"}).status_code for i in range(3)] == [200, 200, 429]
    c = mini(rate_per_min=1, trust_proxy=True)
    assert c.get("/api/x", headers=spoof).status_code == 200
    assert c.get("/api/x", headers={"X-Forwarded-For": "6.6.6.6, 2.2.2.2"}).status_code == 200  # last hop differs
    assert c.get("/api/x", headers=spoof).status_code == 429


def test_access_code_flow():
    c = mini(access_code="obert")
    assert c.get("/api/x").status_code == 401
    assert c.get("/api/salut").status_code == 200  # health check stays open
    assert c.get("/").status_code == 303 and c.get("/").headers["location"] == "/acces"
    assert c.get("/acces").status_code == 200
    assert c.post("/acces", data={"codi": "fals"}).status_code == 401
    assert c.get("/api/x", headers={"X-Access-Code": "fals"}).status_code == 401
    assert c.get("/api/x", headers={"X-Access-Code": "obert"}).status_code == 200
    r = c.post("/acces", data={"codi": "obert"})
    assert r.status_code == 303
    cookie = r.headers["set-cookie"]
    assert "HttpOnly" in cookie and "obert" not in cookie  # the cookie holds an HMAC, never the code
    assert c.get("/api/x", headers={"Cookie": f"{COOKIE}={token_for('obert')}"}).status_code == 200
    assert c.get("/api/x", headers={"Cookie": f"{COOKIE}=forjat"}).status_code == 401


def test_access_code_guessing_is_throttled():
    c = mini(access_code="obert")
    codes = [c.post("/acces", data={"codi": f"x{i}"}).status_code for i in range(10)]
    assert codes[-1] == 429


def test_body_caps():
    c = mini(max_upload_mb=1)
    assert c.post("/api/model/text", content=b"a" * (3 << 20)).status_code == 413  # JSON cap 2 MB
    assert c.post("/api/model/text", content=b"a" * 1000).status_code == 200
    big = {"file": ("a.bin", b"a" * (3 << 20))}
    assert c.post("/api/puja", files=big).status_code == 413  # upload cap is MAX_UPLOAD_MB + 1 MB
    assert c.post("/api/puja", files={"file": ("a.bin", b"a" * (1 << 19))}).status_code == 200


def test_chunked_body_is_capped_without_content_length():
    c = mini()

    def gen():
        for _ in range(40):
            yield b"a" * (100 * 1024)

    assert c.post("/api/model/text", content=gen()).status_code == 413


def test_service_url_validation():
    assert check_service_url("https://d.example/diar")
    for bad in ("file:///etc/passwd", "ftp://x/y", "http://u:p@x/", "//x", "javascript:1"):
        with pytest.raises(ValueError):
            check_service_url(bad)


def test_public_mode_hides_docs():
    code = ("from fastapi.testclient import TestClient; from app.main import app; c=TestClient(app);"
            "print(c.get('/docs').status_code, c.get('/openapi.json').status_code, c.get('/api/salut').status_code)")
    env = {**os.environ, "PUBLIC": "1", "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "backend")}
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=60)
    assert out.stdout.split()[-3:] == ["404", "404", "200"], out.stderr[-500:]


def test_features_register_heavy_and_upload_prefixes():
    heavy("/api/nova/")
    heavy("/api/nova/")
    assert security.HEAVY_PREFIXES.count("/api/nova/") == 1
    assert "/api/transcriu" in security.HEAVY_PREFIXES and "/api/tts" in security.HEAVY_PREFIXES
    upload("/api/puja")
    assert security.UPLOAD_PREFIXES.count("/api/puja") == 1
