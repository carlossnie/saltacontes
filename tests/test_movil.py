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
    app_js = (MOVIL / "app.js").read_text(encoding="utf-8")
    # one cache per version, named by the hash in its own URL, and the worker takes the list of files from the server
    assert "searchParams.get(\"v\")" in sw and "/api/movil/versio" in sw
    assert "/movil/sw.js?v=${versio}" in app_js and 'updateViaCache: "none"' in app_js
    # a new version reloads the page onto it; /api is never cached (nothing the child says or writes is kept)
    assert "location.reload()" in app_js
    assert 'u.pathname.startsWith("/api/")) return' in sw


def test_version_endpoint_lists_the_app_and_changes_with_it():
    r = client.get("/api/movil/versio")
    assert r.status_code == 200
    d = r.json()
    assert re.fullmatch(r"[0-9a-f]{12}", d["versio"])
    assert "/movil/" in d["fitxers"] and "/movil/app.js" in d["fitxers"] and "/movil/sw.js" not in d["fitxers"]
    for f in d["fitxers"]:
        assert f == "/movil/" or (MOVIL / f.removeprefix("/movil/")).is_file(), f
        assert ".." not in f and not f.endswith(".md")
        assert client.get(f).status_code == 200, f
    nou = MOVIL / "zz-test-versio.txt"
    try:
        nou.write_text("x")
        assert client.get("/api/movil/versio").json()["versio"] != d["versio"]
    finally:
        nou.unlink(missing_ok=True)
    assert client.get("/api/movil/versio").json()["versio"] == d["versio"]


def test_version_is_shown_in_settings():
    assert "Versió de l'app" in (MOVIL / "pantalles" / "ajustos.js").read_text(encoding="utf-8")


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


def test_phone_payloads_are_accepted_as_sent():
    """The exact bodies the phone app sends (escriure.js, llegir.js, jocs.js): none may come back «Entrada no vàlida»."""
    esc = (MOVIL / "pantalles" / "escriure.js").read_text(encoding="utf-8")
    assert "pagina: pag + 1" not in esc  # the id is a string, like the web's
    cos = {"text": "El drac vola sobre el castell.", "alumne": "Aya", "classe": "DEMO", "pagina": "k3j9x0a1b2",
           "context": "Hi havia una vegada una nena."}
    r = client.post("/api/escriure/escenes", json=cos)
    assert r.status_code == 200, r.text
    assert r.json()["escenes"]
    # an older phone (cached code) sent the page as a number: still a page
    assert client.post("/api/escriure/escenes", json={**cos, "pagina": 2}).status_code == 200
    assert client.post("/api/escriure/revisa", json={"text": cos["text"]}).status_code == 200
    assert client.post("/api/llegir/pista", json={"conte": "drac-petit", "frase": 0, "text": "drac", "llengua": None,
                                                 "alumne": "Aya", "classe": "DEMO", "lliure": False}).status_code == 200
    assert client.post("/api/jocs/partida", json={"joc": "memory", "encerts": 3, "intents": 4, "paraules": ["drac"],
                                                 "alumne": "anonim", "classe": "DEMO"}).status_code == 200
