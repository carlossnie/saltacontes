"""Static checks for the redesigned entry flow: benvinguda, entrar, and inici.

Covers CSP (no inline scripts), early theme script loading (dark/contrast/spaced-font),
RTL logo/stage guards, and RTL translation direction in entrar.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_entry_pages_load_tema_and_respect_csp():
    for path in ("/static/benvinguda/index.html", "/static/entrar/index.html", "/"):
        resp = client.get(path)
        assert resp.status_code == 200, path
        html = resp.text
        assert "<script>" not in html, f"inline script in {path}"
        assert "/static/comu/tema.js" in html, f"missing tema.js in {path}"


def test_entry_css_supports_dark_contrast_rtl_and_touch_targets():
    for path in (
        "/static/benvinguda/benvinguda.css",
        "/static/entrar/entrar.css",
        "/static/inici/inici.css",
    ):
        css = client.get(path).text
        assert '[data-tema="fosc"]' in css, path
        assert '[data-contrast="alt"]' in css, path
        assert "direction: ltr" in css, path
        assert "min-height: 44px" in css, path


def test_entrar_sets_rtl_direction_for_arabic_and_urdu_sticker():
    js = client.get("/static/entrar/entrar.js").text
    assert '"ar"' in js and '"ur"' in js and '.dir =' in js
