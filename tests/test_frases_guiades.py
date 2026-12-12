"""Guided sentences on pages with 2+ sentences: the web reader and the phone app wire the guide (logic: frases.test.mjs)."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parent.parent


def test_web_reader_loads_the_guide():
    c = TestClient(app)
    assert c.get("/static/llegir/frases.js").status_code == 200
    js = c.get("/static/llegir/llegir.js").text
    assert 'from "/static/llegir/frases.js"' in js and "pintaGuiaFrases" in js
    assert 'id="guia-frases"' in (ROOT / "frontend/llegir/index.html").read_text()
    css = (ROOT / "frontend/llegir/llegir.css").read_text()
    assert ".lectura.varies" in css and "white-space: pre-line" in css


def test_phone_reader_guides_each_sentence():
    js = (ROOT / "movil/pantalles/llegir.js").read_text()
    assert "guia-frases" in js and 'classList.toggle("varies"' in js and "Frase ${actual + 1} de" in js
    css = (ROOT / "movil/app.css").read_text()
    assert ".lectura.varies .frase.activa" in css and ".lectura.varies .frase.ve" in css


def test_catalogue_has_pages_with_several_sentences():
    """The guide only shows on such pages: keep at least one tale that has them (drac-petit has two)."""
    import json
    d = json.loads((ROOT / "backend/app/data/contes/drac-petit.json").read_text())
    assert any(len(p.get("frases", [])) > 1 for p in d["pagines"])
