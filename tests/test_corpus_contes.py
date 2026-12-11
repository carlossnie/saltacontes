"""Tests for the scraped Catalan children's tale corpus, API endpoints, playground and scraper helpers."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from fastapi.testclient import TestClient

from app.core.config import DATA_DIR
from app.domain import corpus
from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]


def _load_scraper():
    spec = importlib.util.spec_from_file_location("scrape_corpus_contes", ROOT / "scripts" / "scrape_corpus_contes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pinned_corpus_schema_and_diversity():
    path = DATA_DIR / "corpus_contes.json"
    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))

    contes = data["contes"]
    assert len(contes) >= 100
    assert data["edats"] == [3, 4, 5, 6, 7, 8]

    tipus_valid = set(data["catalegs"]["tipus"])
    generes_valid = set(data["catalegs"]["generes"])
    epoques_valid = set(data["catalegs"]["epoques"])
    fonts_valid = {f["id"] for f in data["fonts"]}

    seen_ids = set()
    covered_ages = set()
    seen_tipus = set()
    seen_generes = set()
    seen_epoques = set()
    seen_fonts = set()

    for c in contes:
        assert c["id"] and c["id"] not in seen_ids
        seen_ids.add(c["id"])
        assert c["titol"].strip()
        assert c["autor"].strip()
        assert type(c["edat_min"]) is int and type(c["edat_max"]) is int
        assert 3 <= c["edat_min"] <= c["edat_max"] <= 8
        covered_ages.update(range(c["edat_min"], c["edat_max"] + 1))

        assert c["tipus"] in tipus_valid
        assert c["genere"] in generes_valid
        assert c["generes"] and set(c["generes"]) <= generes_valid and c["genere"] == c["generes"][0]
        assert c["epoca"] in epoques_valid
        assert c["font_id"] in fonts_valid

        parsed = urlsplit(c["font_url"])
        assert parsed.scheme in {"http", "https"} and parsed.hostname
        assert c["paraules"] > 0 and c["temps_lectura_min"] >= 1
        assert c["paragrafs"] and all(p.strip() for p in c["paragrafs"])
        assert not any(re.search(r"<[a-zA-Z][^>]*>", p) for p in c["paragrafs"]), c["id"]

        seen_tipus.add(c["tipus"])
        seen_generes.update(c["generes"])
        seen_epoques.add(c["epoca"])
        seen_fonts.add(c["font_id"])

    assert covered_ages == {3, 4, 5, 6, 7, 8}
    assert len(seen_tipus) >= 6
    assert len(seen_generes) >= 6
    assert len(seen_epoques) >= 5
    assert len(seen_fonts) >= 4


def test_corpus_api_filters_and_sorting():
    r = client.get("/api/corpus/contes")
    assert r.status_code == 200
    full = r.json()
    assert full["total"] == full["filtrats"] >= 100
    assert "paragrafs" not in full["contes"][0]

    # Exact age filter
    r_age = client.get("/api/corpus/contes", params={"edat": 3})
    assert r_age.status_code == 200
    age_data = r_age.json()
    assert age_data["filtrats"] > 0
    assert all(c["edat_min"] <= 3 <= c["edat_max"] for c in age_data["contes"])

    # Invalid age bounds rejected
    assert client.get("/api/corpus/contes", params={"edat": 2}).status_code == 422
    assert client.get("/api/corpus/contes", params={"edat": 9}).status_code == 422

    # Combined type + genre + era + search filter
    r_fab = client.get("/api/corpus/contes", params={"tipus": "faula", "genere": "animals", "epoca": "antiguitat"})
    assert r_fab.status_code == 200
    fab_data = r_fab.json()
    assert fab_data["filtrats"] >= 5
    assert all(
        c["tipus"] == "faula" and "animals" in c["generes"] and c["epoca"] == "antiguitat"
        for c in fab_data["contes"]
    )

    # Accent-insensitive query search
    r_q = client.get("/api/corpus/contes", params={"q": "pesol"})
    assert r_q.status_code == 200
    assert any("pèsol" in c["titol"].lower() or "pèsols" in c["titol"].lower() for c in r_q.json()["contes"])

    # Sorting: shortest first vs longest first
    curts = client.get("/api/corpus/contes", params={"ordena": "curts"}).json()["contes"]
    llargs = client.get("/api/corpus/contes", params={"ordena": "llargs"}).json()["contes"]
    assert curts[0]["paraules"] <= curts[-1]["paraules"]
    assert llargs[0]["paraules"] >= llargs[-1]["paraules"]

    # Chronological era sorting
    epoques = client.get("/api/corpus/contes", params={"ordena": "epoca"}).json()["contes"]
    orders = [corpus.ERA_ORDER[c["epoca"]] for c in epoques]
    assert orders == sorted(orders)


def test_corpus_detail_and_not_found():
    first_id = client.get("/api/corpus/contes").json()["contes"][0]["id"]
    r = client.get(f"/api/corpus/contes/{first_id}")
    assert r.status_code == 200
    detail = r.json()
    assert detail["id"] == first_id
    assert isinstance(detail["paragrafs"], list) and len(detail["paragrafs"]) >= 1

    r_missing = client.get("/api/corpus/contes/aquest-conte-no-existeix")
    assert r_missing.status_code == 404


def test_playground_static_assets_and_csp():
    for path in ("/static/playground/index.html", "/static/playground/playground.js", "/static/playground/playground.css"):
        r = client.get(path)
        assert r.status_code == 200, path

    html_text = client.get("/static/playground/index.html").text
    # No inline <script> blocks (blocked by CSP).
    inline_scripts = [
        m.group(0)
        for m in re.finditer(r"<script\b[^>]*>(.*?)</script>", html_text, flags=re.S | re.I)
        if m.group(1).strip()
    ]
    assert not inline_scripts
    assert "<dialog" in html_text and 'closedby="any"' in html_text

    home_html = client.get("/").text
    assert "/static/playground/index.html" in home_html


def test_scraper_helpers_offline():
    sc = _load_scraper()

    paras = sc.clean_html_paragraphs("<p>Hi havia una vegada un drac petit.</p><p>Publicitat</p><p>Vivia al bosc amb els seus amics.</p>")
    assert paras == ["Hi havia una vegada un drac petit.", "Vivia al bosc amb els seus amics."]

    assert sc.is_catalan("El drac petit", ["Hi havia una vegada un drac petit que vivia al bosc amb els seus amics i també volava molt alt."])
    assert not sc.is_catalan("The Little Dragon", ["Once upon a time there was a little dragon living in the woods with all his friends."])

    era, author = sc.infer_classic_era_and_author("La princesa i el pèsol", "contemporani", "Anònim")
    assert era == "segle_xix" and "Andersen" in author

    lo, hi = sc.infer_age_range(90, ["El gat salta. El gos riu."])
    assert 3 <= lo <= hi <= 8

    deduped = sc.deduplicate_tales([
        {"id": "el-drac", "titol": "El drac"},
        {"id": "el-drac", "titol": "El Drac!"},
        {"id": "la-lluna", "titol": "La lluna"},
    ])
    assert [t["id"] for t in deduped] == ["el-drac", "la-lluna"]
