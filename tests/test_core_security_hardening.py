"""#421: shared endpoints, core security and the Classroom router under malformed, oversized or hostile input.

Every case must end in a clean 4xx / fallback, never a 500, and no response may leak a key, an env value or a traceback.
"""
from __future__ import annotations

import os

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core import classroom as core_classroom
from app.core.models import MATXA_VOICES
from app.core.classroom import ClassroomError, GoogleClassroom, Sessio, data_valida
from app.core.security import install
from app.features import classroom as feat
from app.main import app, ctx

client = TestClient(app, raise_server_exceptions=False)
SECRET = "sk-super-secret-421"
LEAKS = ("Traceback", 'File "', "HELMCODE_API_KEY", "GOOGLE_CLIENT_SECRET", SECRET)


def net(r) -> None:
    """A clean answer: no 5xx except the documented 503 fallbacks, and nothing sensitive in the body."""
    assert r.status_code < 500 or r.status_code == 503, (r.status_code, r.text[:200])
    body = r.text if "audio" not in r.headers.get("content-type", "") else ""
    for leak in LEAKS:
        assert leak not in body


# --- /api/tts -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("payload", [
    {},
    {"text": None},
    {"text": 123},
    {"text": ["hola"]},
    {"text": {"a": "b"}},
    {"text": ""},
    {"text": "   "},
    {"text": "🐉🔥✨"},
    {"text": "hola", "accent": 7},
    {"text": "hola", "accent": ["central"]},
    {"text": "hola", "veu": {"x": 1}},
    {"text": "x" * 10001},
])
def test_tts_rejects_malformed_bodies_cleanly(payload):
    r = client.post("/api/tts", json=payload)
    net(r)
    assert 400 <= r.status_code < 500


@pytest.mark.parametrize("body,ctype", [
    (b"{not json", "application/json"),
    (b"\xff\xfe\x00garbage", "application/json"),
    (b"[" * 5000 + b"]" * 5000, "application/json"),
    (b"text=hola", "text/plain"),
])
def test_tts_survives_broken_json(body, ctype):
    r = client.post("/api/tts", content=body, headers={"content-type": ctype})
    net(r)
    assert 400 <= r.status_code < 500


def test_tts_unknown_accent_and_odd_voice_fall_back_to_defaults():
    seen = {}
    tts = ctx.models.tts
    real = tts.synthesize

    def spy(text, accent="central", voice=None):
        seen.update(accent=accent, voice=voice)
        return real(text, accent=accent, voice=voice)

    tts.synthesize = spy
    try:
        r = client.post("/api/tts", json={"text": "Hola, drac!", "accent": "../../etc", "veu": "a" * 500 + "; rm -rf"})
    finally:
        tts.synthesize = real
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert seen["accent"] in MATXA_VOICES
    assert seen["voice"] is None


def test_tts_long_text_is_capped_not_refused():
    r = client.post("/api/tts", json={"text": "Bon dia. " * 1000})  # 9000 chars, under the input cap
    assert r.status_code == 200


def test_tts_provider_crash_is_a_clean_503_without_details():
    tts = ctx.models.tts
    real = tts.synthesize

    def boom(*a, **k):
        raise RuntimeError(f"connection to gateway failed with key {SECRET} at {os.getcwd()}")

    tts.synthesize = boom
    try:
        r = client.post("/api/tts", json={"text": "Hola"})
    finally:
        tts.synthesize = real
    assert r.status_code == 503
    net(r)
    assert os.getcwd() not in r.text


# --- /api/transcriu -------------------------------------------------------------------------------------------

def test_transcriu_empty_missing_and_crashing_provider():
    net(r := client.post("/api/transcriu"))
    assert 400 <= r.status_code < 500
    net(r := client.post("/api/transcriu", files={"audio": ("a.webm", b"", "audio/webm")}))
    assert r.status_code == 400
    asr = ctx.models.asr
    real = asr.transcribe

    def boom(*a, **k):
        raise ValueError(f"bad key {SECRET}")

    asr.transcribe = boom
    try:
        r = client.post("/api/transcriu", files={"audio": ("a.webm", b"\x1aE\xdf\xa3" * 64, "audio/webm")})
    finally:
        asr.transcribe = real
    assert r.status_code == 503 and "error" in r.json()
    net(r)


def test_oversized_bodies_are_413():
    r = client.post("/api/tts", content=b"{" + b" " * (3 * 1024 * 1024) + b"}",
                    headers={"content-type": "application/json"})
    assert r.status_code == 413
    net(r)


# --- /api/estat, /api/salut, static ---------------------------------------------------------------------------

def test_status_and_health_reveal_no_secrets():
    for path in ("/api/salut", "/api/estat"):
        r = client.get(path)
        assert r.status_code == 200
        net(r)
        for name in ("api_key", "secret", "helmcode", "bearer"):
            assert name not in r.text.lower()


@pytest.mark.parametrize("path", [
    "/static/../backend/app/main.py",
    "/static/%2e%2e/backend/app/main.py",
    "/static/%2e%2e%2f%2e%2e%2f.env",
    "/static/..%5c..%5c.env",
    "/static/comu/../../.env",
    "/static/....//....//.env",
    "/static/%00",
])
def test_static_never_serves_outside_frontend(path):
    r = client.get(path)
    net(r)
    assert r.status_code in (400, 404, 405)
    assert "HELMCODE" not in r.text and "import " not in r.text


def test_home_page_setting_cannot_escape_frontend(monkeypatch):
    import dataclasses
    import app.main as main
    monkeypatch.setattr(main, "ctx", dataclasses.replace(ctx, settings=dataclasses.replace(
        ctx.settings, home_page="../backend/app/main.py")))
    r = client.get("/")
    assert r.status_code == 200 and "<html" in r.text.lower() and "FastAPI" not in r.text


# --- unhandled errors -----------------------------------------------------------------------------------------

def test_unhandled_exception_is_generic_json(caplog):
    from app.core.config import Settings
    mini = FastAPI()
    install(mini, Settings())

    @mini.get("/api/boom")
    def boom():
        raise RuntimeError(f"HELMCODE_API_KEY={SECRET}")

    with caplog.at_level("ERROR", logger="app.security"):
        r = TestClient(mini, raise_server_exceptions=False).get("/api/boom")
    assert r.status_code == 500 and r.json() == {"error": "Alguna cosa no ha anat bé. Torna-ho a provar."}
    for leak in LEAKS:
        assert leak not in r.text
    assert SECRET not in caplog.text and "RuntimeError" in caplog.text


def test_validation_errors_do_not_echo_the_input():
    r = client.post("/api/classroom/vincula", json={"classe": "A", "curs_id": {"k": SECRET}})
    assert r.status_code in (401, 422)
    assert SECRET not in r.text


# --- Classroom ------------------------------------------------------------------------------------------------

def signed_in(classe="HX1"):
    c = TestClient(app, raise_server_exceptions=False)
    r = c.get(f"/api/classroom/connecta?classe={classe}", follow_redirects=False)
    r = c.get(r.headers["location"], follow_redirects=False)
    assert r.status_code == 303
    return c


@pytest.mark.parametrize("method,path,kwargs", [
    ("post", "/api/classroom/vincula", {"json": {}}),
    ("post", "/api/classroom/vincula", {"json": {"classe": "HX2", "curs_id": ""}}),
    ("post", "/api/classroom/vincula", {"json": {"classe": "HX2", "curs_id": "x" * 500}}),
    ("post", "/api/classroom/vincula", {"json": {"classe": ["HX2"], "curs_id": "mock-5a"}}),
    ("post", "/api/classroom/tasca", {"json": {"classe": "HX2", "conte": "../../etc/passwd"}}),
    ("post", "/api/classroom/tasca", {"json": {"classe": "HX2", "tasca": "no-such-homework"}}),
    ("post", "/api/classroom/tasca", {"json": {"classe": "HX2", "conte": "drac-petit", "titol": "t" * 500}}),
    ("post", "/api/classroom/informe", {"json": {}}),
    ("post", "/api/classroom/informe", {"json": {"classe": "HX2"}}),  # not linked yet -> 409
    ("post", "/api/classroom/informe", {"content": b"nope", "headers": {"content-type": "application/json"}}),
    ("get", "/api/classroom/estat", {"params": {"classe": ""}}),
    ("get", "/api/classroom/callback", {}),
    ("get", "/api/classroom/callback", {"params": {"state": "x" * 120, "code": "mock-code"}}),
])
def test_classroom_bad_parameters_are_clean_4xx(method, path, kwargs):
    c = signed_in("HX2")
    r = getattr(c, method)(path, follow_redirects=False, **kwargs)
    net(r)
    assert 200 <= r.status_code < 500


@pytest.mark.parametrize("path,body", [
    ("/api/classroom/cursos", None), ("/api/classroom/vincula", {"classe": "A", "curs_id": "mock-5a"}),
    ("/api/classroom/tasca", {"classe": "A", "conte": "drac-petit"}), ("/api/classroom/informe", {"classe": "A"}),
])
def test_classroom_without_sign_in_is_401(path, body):
    c = TestClient(app, raise_server_exceptions=False)
    r = c.get(path) if body is None else c.post(path, json=body)
    assert r.status_code == 401
    net(r)


def test_classroom_callback_classe_is_url_encoded():
    c = TestClient(app, raise_server_exceptions=False)
    r = c.get("/api/classroom/connecta", params={"classe": "a&b=1#x"}, follow_redirects=False)
    r = c.get(r.headers["location"], follow_redirects=False)
    loc = r.headers["location"]
    assert r.status_code == 303 and "classe=A%26B%3D1%23X&classroom=1" in loc and "#" not in loc


def test_classroom_pending_sign_ins_are_bounded(monkeypatch):
    monkeypatch.setattr(feat, "MAX_ESTATS", 5)
    c = TestClient(app, raise_server_exceptions=False)
    for _ in range(12):
        assert c.get("/api/classroom/connecta", follow_redirects=False).status_code == 303
    assert len(feat.ESTATS) <= 5


def test_classroom_unconfigured_google_degrades_cleanly():
    from app.core.config import Settings
    import dataclasses
    s = dataclasses.replace(Settings(), classroom_provider="google", google_client_id="", google_client_secret="")
    mini = FastAPI()
    install(mini, s)
    mini.include_router(feat.router(type(ctx)(settings=s, models=ctx.models)))
    c = TestClient(mini, raise_server_exceptions=False)
    e = c.get("/api/classroom/estat").json()
    assert e["proveidor"] == "google" and e["configurat"] is False and e["connectat"] is False
    r = c.get("/api/classroom/connecta", follow_redirects=False)
    # names the missing setting for the operator, never a value or a traceback
    assert r.status_code == 503 and "GOOGLE_CLIENT_ID" in r.text and "Traceback" not in r.text
    assert c.get("/api/classroom/cursos").status_code == 401


# --- Google client against a broken Google (no network: httpx is faked) ---------------------------------------

class FakeResp:
    def __init__(self, status=200, body=b"{}", ctype="application/json"):
        self.status_code, self.content = status, body

    def json(self):
        import json
        return json.loads(self.content)


@pytest.mark.parametrize("resp", [
    FakeResp(200, b"<html>oops</html>"),
    FakeResp(200, b"[]"),
    FakeResp(200, b'{"refresh_token": "r"}'),
    FakeResp(200, b'{"access_token": "a", "expires_in": "soon"}'),
    FakeResp(400, b'{"error": "invalid_grant", "client_secret": "' + SECRET.encode() + b'"}'),
])
def test_google_token_exchange_bad_answers_are_classroom_errors(monkeypatch, resp):
    monkeypatch.setattr(core_classroom.httpx, "post", lambda *a, **k: resp)
    g = GoogleClassroom("id", SECRET)
    with pytest.raises(ClassroomError) as e:
        g.intercanvia("code", "http://x/cb")
    assert SECRET not in e.value.missatge


def test_google_token_network_error(monkeypatch):
    def down(*a, **k):
        raise httpx.ConnectError("boom")
    monkeypatch.setattr(core_classroom.httpx, "post", down)
    with pytest.raises(ClassroomError):
        GoogleClassroom("id", "s").intercanvia("code", "http://x/cb")


@pytest.mark.parametrize("body", [b"not json", b"[1,2]", b'{"courses": "nope"}', b'{"courses": [1, {"name": "x"}]}'])
def test_google_courses_malformed_answers(monkeypatch, body):
    monkeypatch.setattr(core_classroom.httpx, "request", lambda *a, **k: FakeResp(200, body))
    g = GoogleClassroom("id", "s")
    s = Sessio(access_token="t", caduca=1e12)
    try:
        assert g.cursos(s) == []
    except ClassroomError:
        pass


def test_google_coursework_malformed_due_date_is_dropped(monkeypatch):
    sent = {}

    def req(metode, url, **kw):
        sent.update(kw["json"])
        return FakeResp(200, b'{"id": "1", "state": "PUBLISHED"}')

    monkeypatch.setattr(core_classroom.httpx, "request", req)
    g = GoogleClassroom("id", "s")
    s = Sessio(access_token="t", caduca=1e12)
    res = g.crea_tasca(s, "c/1", titol="T", descripcio="D", enllac="http://x", data="2026-13-45")
    assert res["id"] == "1" and "dueDate" not in sent
    g.crea_tasca(s, "c", titol="T", descripcio="D", enllac="http://x", data="2026-12-18")
    assert sent["dueDate"] == {"year": 2026, "month": 12, "day": 18}


@pytest.mark.parametrize("data,ok", [("2026-12-18", True), ("2026-02-30", False), ("18/12/2026", False),
                                     ("", False), (None, False), ("2026-1-1", False), (20261218, False)])
def test_data_valida(data, ok):
    assert (data_valida(data) is not None) is ok
