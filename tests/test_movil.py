"""The phone app (movil/) is served on its own and never loads the web's code."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

MOVIL = Path(__file__).resolve().parents[1] / "movil"
client = TestClient(app)


def test_served_at_movil():
    r = client.get("/movil/")
    assert r.status_code == 200
    assert 'id="app"' in r.text
    assert client.get("/movil", follow_redirects=False).status_code == 308
    assert client.get("/movil/app.js").status_code == 200
    assert client.get("/movil/sw.js").status_code == 200
    assert client.get("/movil/manifest.webmanifest").status_code == 200


def test_independent_from_web_code():
    """Only the cover images returned by the API may come from /static; every script, style and font is its own."""
    for f in MOVIL.rglob("*"):
        if f.suffix not in {".js", ".css", ".html", ".json", ".webmanifest"}:
            continue
        for ref in re.findall(r"/static/[^\s\"'`)]*", f.read_text(encoding="utf-8")):
            assert ref.startswith("/static/comu/portades/"), f"{f.relative_to(MOVIL)} loads web code: {ref}"
        assert "../frontend" not in f.read_text(encoding="utf-8")


def test_no_inline_scripts_and_no_secrets():
    html = (MOVIL / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "inline scripts break the CSP"
    for f in MOVIL.rglob("*.js"):
        assert "HELMCODE_API_KEY" not in f.read_text(encoding="utf-8")


def test_service_worker_precaches_real_files_and_never_mixes_versions():
    sw = (MOVIL / "sw.js").read_text(encoding="utf-8")
    for ruta in re.findall(r'"(/movil/[^"]+)"', sw.split("];")[0]):
        assert ruta == "/movil/" or (MOVIL / ruta.removeprefix("/movil/")).is_file(), f"sw.js precaches a missing file: {ruta}"
    # the app's code comes from the network first: a cached old api.js under a new screen breaks its imports
    assert 'e.respondWith(fresc(e.request))' in sw


def test_failures_are_shown_not_only_spoken():
    """A refused microphone or a missing model shows a notice on screen: with the voice down, speech is silence."""
    pant = MOVIL / "pantalles"
    for nom in ("llegir.js", "escriure.js", "parlar.js"):
        js = (pant / nom).read_text(encoding="utf-8")
        assert "avisaMicro(e)" in js, f"{nom}: a refused microphone must be shown"
    api = (MOVIL / "nucli" / "api.js").read_text(encoding="utf-8")
    assert "avisa(" in api and "/api/estat" in api
    assert ".avis-adult" in (MOVIL / "app.css").read_text(encoding="utf-8")


def test_vector_world_is_the_default_style():
    assert 'estil: "vectorial"' in (MOVIL / "nucli" / "ajustos.js").read_text(encoding="utf-8")
    escena = (MOVIL / "motor" / "escena.js").read_text(encoding="utf-8")
    assert "vectorial }" in escena and ': "vectorial";' in escena
