"""Untrusted API inputs must not be reflected or persisted as executable markup."""

import logging
import base64
from pathlib import Path
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.domain.progres import PROGRES

client = TestClient(app, raise_server_exceptions=False)
PAYLOAD = '<script>alert("security-probe")</script>'


@pytest.mark.parametrize("method,path,kwargs", [
    ("get", "/api/mestre/informe", {"params": {"classe": PAYLOAD}}),
    ("get", "/api/familia/informe", {"params": {"classe": "DEMO", "alumne": PAYLOAD}}),
    ("get", "/api/corpus/contes", {"params": {"edat": PAYLOAD}}),
    ("get", "/api/classroom/estat", {"params": {"classe": "x" * 129}}),
    ("post", "/api/mestre/llista", {"json": {"classe": "DEMO", "alumnes": [PAYLOAD]}}),
    ("post", "/api/escriure/escenes", {"json": {"text": PAYLOAD}}),
    ("post", "/api/jocs/partida", {"json": {"joc": "troba", "alumne": "a\x00b"}}),
    ("post", "/api/llegir/intent", {"data": {"conte": "drac-petit", "frase": PAYLOAD, "text": "hola"}}),
    ("post", "/api/parlar/explica", {"data": {"conte": "drac-petit", "text": PAYLOAD}}),
    ("post", "/api/tts", {"json": {"text": "x" * 10001}}),
])
def test_unsafe_inputs_are_rejected(method, path, kwargs):
    response = getattr(client, method)(path, **kwargs)
    assert 400 <= response.status_code < 500
    assert PAYLOAD not in response.text


def test_malformed_bodies_and_validation_errors_do_not_echo_data(caplog):
    secret = "private-key-security-probe"
    with caplog.at_level(logging.INFO, logger="app"):
        responses = [
            client.post("/api/tts", json={"text": {"secret": secret}}),
            client.post("/api/tts", content='{"text":', headers={"content-type": "application/json"}),
            client.post("/api/transcriu", content=b"bad multipart", headers={"content-type": "multipart/form-data"}),
            client.post("/api/tts", content=b"x" * (2 * 1024 * 1024 + 1), headers={"content-type": "application/json"}),
        ]
    assert all(400 <= r.status_code < 500 for r in responses)
    assert all(secret not in r.text for r in responses)
    assert secret not in caplog.text


def test_audio_is_not_added_to_progress_or_written_to_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    before = repr(PROGRES.__dict__)
    audio = b"RIFF-audio-security-probe"
    response = client.post("/api/transcriu", files={"audio": ("probe.wav", audio, "audio/wav")})
    assert response.status_code == 200
    assert repr(PROGRES.__dict__) == before
    assert not list(tmp_path.iterdir())
    assert audio.decode() not in response.text


def test_large_audio_never_rolls_to_a_temporary_file(monkeypatch):
    import starlette.formparsers as forms

    original = forms.SpooledTemporaryFile
    files = []

    def track(*args, **kwargs):
        file = original(*args, **kwargs)
        files.append(file)
        return file

    monkeypatch.setattr(forms, "SpooledTemporaryFile", track)
    response = client.post("/api/transcriu", files={"audio": ("probe.wav", b"a" * (1024 * 1024 + 1), "audio/wav")})
    assert response.status_code == 200
    assert files and all(not file._rolled and file.closed for file in files)


@pytest.mark.skipif(not shutil.which("node"), reason="Node is optional")
def test_classroom_links_stay_on_origin_and_encode_story():
    source = (Path(__file__).resolve().parents[1] / "frontend/comu/classroom.js").read_bytes()
    module = base64.b64encode(source).decode("ascii")
    script = f'''
globalThis.location = {{ origin: "https://saltacontes.example" }};
const m = await import("data:text/javascript;base64,{module}");
const u = new URL(m.enllacSaltacontes("/static/escriure/", {{pagina: "<script>&", classe: "A"}}));
if (u.origin !== location.origin || u.searchParams.get("pagina") !== "<script>&") throw Error("bad link");
for (const path of ["https://evil.example/", "//evil.example/", "javascript:alert(1)"]) {{
  let rejected = false;
  try {{ m.enllacSaltacontes(path); }} catch {{ rejected = true; }}
  if (!rejected) throw Error("external link accepted");
}}
'''
    subprocess.run(["node", "--input-type=module", "-e", script], check=True, capture_output=True)
