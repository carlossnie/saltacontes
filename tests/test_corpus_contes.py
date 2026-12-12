"""Tests for the unified Catalan children's tale library (curated + corpus), covers, filters and app flows."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from fastapi.testclient import TestClient

from app.core.config import DATA_DIR, FRONTEND_DIR
from app.domain import contes, corpus
from app.domain.text import frases as domain_frases, tokens as domain_tokens
from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]


def _load_scraper():
    spec = importlib.util.spec_from_file_location("scrape_corpus_contes", ROOT / "scripts" / "scrape_corpus_contes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pinned_corpus_schema_covers_and_app_structure():
    path = DATA_DIR / "corpus_contes.json"
    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))

    contes_list = data["contes"]
    assert len(contes_list) >= 100
    assert data["edats"] == [3, 4, 5, 6, 7, 8]

    tipus_valid = set(data["catalegs"]["tipus"])
    generes_valid = set(data["catalegs"]["generes"])
    epoques_valid = set(data["catalegs"]["epoques"])
    fonts_valid = {f["id"] for f in data["fonts"]}
    portades_dir = FRONTEND_DIR / "comu" / "portades"

    seen_ids = set()
    covered_ages = set()
    covered_levels = set()
    seen_tipus = set()
    seen_generes = set()
    seen_epoques = set()
    seen_fonts = set()
    web_covers = 0
    total_scenes = 0

    for c in contes_list:
        assert c["id"] and c["id"] not in seen_ids
        seen_ids.add(c["id"])
        assert c["titol"].strip()
        assert c["autor"].strip()
        assert type(c["edat_min"]) is int and type(c["edat_max"]) is int
        assert 3 <= c["edat_min"] <= c["edat_max"] <= 8
        assert type(c["nivell"]) is int and c["nivell"] in {0, 1, 3}
        covered_ages.update(range(c["edat_min"], c["edat_max"] + 1))
        covered_levels.add(c["nivell"])

        assert c["tipus"] in tipus_valid
        assert c["genere"] in generes_valid
        assert c["generes"] and set(c["generes"]) <= generes_valid and c["genere"] == c["generes"][0]
        assert c["epoca"] in epoques_valid
        assert c["font_id"] in fonts_valid

        parsed = urlsplit(c["font_url"])
        assert parsed.scheme in {"http", "https"} and parsed.hostname
        assert c["paraules"] > 0 and c["temps_lectura_min"] >= 1

        # Uniform pinned WebP cover exists in shared frontend/comu/portades/.
        assert c["portada"] == f"/static/comu/portades/{c['id']}.webp"
        assert c["portada_origen"] in {"web", "generada"}
        if c["portada_origen"] == "web":
            web_covers += 1
        cover_file = portades_dir / f"{c['id']}.webp"
        assert cover_file.is_file(), cover_file
        header = cover_file.read_bytes()[:12]
        assert header[:4] == b"RIFF" and header[8:12] == b"WEBP", cover_file

        # Saltacontes-ready sentence and 1-3 sentence page structure (`contracts/escena.md`).
        frases_list = c["frases"]
        pagines_list = c["pagines"]
        assert frases_list and pagines_list
        assert c["n_frases"] == len(frases_list)
        assert c["n_pagines"] == len(pagines_list)
        for f in frases_list:
            text = f["text"]
            assert domain_tokens(text), (c["id"], text)
            assert len(domain_frases(text)) == 1, (c["id"], text)
            assert not re.search(r"<[a-zA-Z][^>]*>", text), (c["id"], text)

        ordre = [idx for g in pagines_list for idx in g["frases"]]
        assert ordre == list(range(len(frases_list))), c["id"]
        for g in pagines_list:
            assert 1 <= len(g["frases"]) <= 3, c["id"]
            page_text = " ".join(frases_list[i]["text"] for i in g["frases"])
            assert 1 <= len(domain_frases(page_text)) <= 3, (c["id"], page_text)

        total_scenes += c["escenes_detectades"]
        seen_tipus.add(c["tipus"])
        seen_generes.update(c["generes"])
        seen_epoques.add(c["epoca"])
        seen_fonts.add(c["font_id"])

    # Every curated tale in backend/app/data/contes/ also has a matching uniform cover.
    for cur in contes.llista():
        cf = portades_dir / f"{cur['id']}.webp"
        assert cf.is_file(), cf

    assert covered_ages == {3, 4, 5, 6, 7, 8}
    assert covered_levels == {0, 1, 3}
    assert web_covers >= 100
    assert total_scenes >= 1000
    assert len(seen_tipus) >= 6
    assert len(seen_generes) >= 6
    assert len(seen_epoques) >= 5
    assert len(seen_fonts) >= 4


def test_unified_app_flows_work_on_scraped_corpus_books():
    """Verify a scraped corpus book works end-to-end across Llegir, Jocs, Parlar, Mestre and Família."""
    bib = client.get("/api/llegir/biblioteca", params={"alumne": "Nora", "classe": "CORPUS1"}).json()
    assert len(bib["contes"]) >= 200
    assert bib["catalegs"]["tipus"] and bib["edats"] == [3, 4, 5, 6, 7, 8]
    # Pick a non-curated corpus book with scenes.
    corpus_book = next(c for c in bib["contes"] if not c["destacat"] and c["escenes_detectades"] >= 1)
    cid = corpus_book["id"]
    assert corpus_book["portada"] == f"/static/comu/portades/{cid}.webp"
    assert client.get(corpus_book["portada"]).status_code == 200

    # 1. Llegir: load tale, read first page, ask word hint
    tale = client.get(f"/api/llegir/contes/{cid}").json()
    assert tale["id"] == cid and tale["portada"] == corpus_book["portada"]
    p0 = tale["pagines"][0]
    who = {"alumne": "Nora", "classe": "CORPUS1"}
    for idx in p0["frases"]:
        r_read = client.post("/api/llegir/intent", data={"conte": cid, "frase": str(idx), "text": tale["frases"][idx]["text"], **who})
        assert r_read.status_code == 200 and r_read.json()["llegida"]
    first_word = domain_tokens(tale["frases"][0]["text"])[0]
    r_hint = client.post("/api/llegir/pista", json={"conte": cid, "frase": 0, "text": first_word, "llengua": "es", **who})
    assert r_hint.status_code == 200 and r_hint.json()["traduccio"]

    # 2. Jocs: 3 valid comprehension questions + answering records progress
    qs = client.get(f"/api/jocs/preguntes/{cid}").json()["preguntes"]
    assert len(qs) == 3
    r_ans = client.post("/api/jocs/resposta", json={"conte": cid, "pregunta": 0, "opcio": 0, **who})
    assert r_ans.status_code == 200 and "correcta" in r_ans.json()

    # 3. Parlar: character/storyteller greeting, retelling and answering a question
    r_par = client.get(f"/api/parlar/{cid}")
    assert r_par.status_code == 200 and r_par.json()["portada"] == corpus_book["portada"]
    r_exp = client.post("/api/parlar/explica", data={"conte": cid, "text": tale["frases"][0]["text"]})
    assert r_exp.status_code == 200 and len(r_exp.json()["preguntes"]) >= 2

    # 4. Mestre & Família: teacher can assign corpus book and see reading progress
    r_ass = client.post("/api/mestre/assignats", json={"classe": "CORPUS1", "contes": [{"id": cid, "mode": "lliure"}]})
    assert r_ass.status_code == 200 and r_ass.json()["contes"] == [cid] and r_ass.json()["modes"] == {cid: "lliure"}
    fam = client.get("/api/familia/informe", params=who).json()
    assert any(c["id"] == cid and c["pagines_llegides"] >= 1 for c in fam["contes"])


def test_corpus_api_filters_and_sorting():
    r = client.get("/api/corpus/contes")
    assert r.status_code == 200
    full = r.json()
    assert full["total"] == full["filtrats"] >= 100
    first = full["contes"][0]
    assert "paragrafs" not in first and "frases" not in first and "pagines" not in first
    assert first["portada"].startswith("/static/comu/portades/")
    assert first["n_pagines"] >= 1 and first["n_frases"] >= 1

    r_age = client.get("/api/corpus/contes", params={"edat": 3})
    assert r_age.status_code == 200 and r_age.json()["filtrats"] > 0
    assert all(c["edat_min"] <= 3 <= c["edat_max"] for c in r_age.json()["contes"])

    r_lvl = client.get("/api/corpus/contes", params={"nivell": 0})
    assert r_lvl.status_code == 200 and r_lvl.json()["filtrats"] > 0
    assert all(c["nivell"] == 0 for c in r_lvl.json()["contes"])

    assert client.get("/api/corpus/contes", params={"edat": 2}).status_code == 422
    assert client.get("/api/corpus/contes", params={"edat": 9}).status_code == 422

    r_fab = client.get("/api/corpus/contes", params={"tipus": "faula", "genere": "animals", "epoca": "antiguitat"})
    assert r_fab.status_code == 200 and r_fab.json()["filtrats"] >= 5

    r_q = client.get("/api/corpus/contes", params={"q": "pesol"})
    assert r_q.status_code == 200
    assert any("pèsol" in c["titol"].lower() or "pèsols" in c["titol"].lower() for c in r_q.json()["contes"])

    curts = client.get("/api/corpus/contes", params={"ordena": "curts"}).json()["contes"]
    llargs = client.get("/api/corpus/contes", params={"ordena": "llargs"}).json()["contes"]
    assert curts[0]["paraules"] <= curts[-1]["paraules"]
    assert llargs[0]["paraules"] >= llargs[-1]["paraules"]

    epoques = client.get("/api/corpus/contes", params={"ordena": "epoca"}).json()["contes"]
    orders = [corpus.ERA_ORDER[c["epoca"]] for c in epoques]
    assert orders == sorted(orders)


def test_home_menu_and_library_assets_clean():
    home_html = client.get("/").text
    # Developer playground must not clutter the normal Saltacontes home menu.
    assert "/static/playground/index.html" not in home_html
    assert "/static/llegir/biblioteca.html" in home_html

    bib_html = client.get("/static/llegir/biblioteca.html").text
    assert 'id="nivells-botons"' in bib_html and 'id="generes-botons"' in bib_html and 'id="filtres"' in bib_html


def test_scraper_helpers_offline():
    sc = _load_scraper()

    paras = sc.clean_html_paragraphs("<p>Hi havia una vegada un drac petit.</p><p>Publicitat</p><p>Vivia al bosc amb els seus amics.</p>")
    assert paras == ["Hi havia una vegada un drac petit.", "Vivia al bosc amb els seus amics."]

    assert sc.is_catalan("El drac petit", ["Hi havia una vegada un drac petit que vivia al bosc amb els seus amics i també volava molt alt."])
    assert not sc.is_catalan("The Little Dragon", ["Once upon a time there was a little dragon living in the woods with all his friends."])

    era, author = sc.infer_classic_era_and_author("La princesa i el pèsol", "contemporani", "Anònim")
    assert era == "segle_xix" and "Andersen" in author

    structured = sc.estructura_per_app(
        [
            "El drac petit vivia al bosc. Un dia va arribar una nena.",
            "—Hola, drac! —va dir la nena. El drac va somriure content.",
        ],
        nivell=1,
    )
    assert structured["n_frases"] == 5
    assert structured["n_pagines"] == 2
    assert structured["lloc_principal"] == "bosc"
    assert "drac" in structured["personatges_detectats"]
    assert structured["escenes_detectades"] == 2

    deduped = sc.deduplicate_tales([
        {"id": "el-drac", "titol": "El drac"},
        {"id": "el-drac", "titol": "El Drac!"},
        {"id": "la-lluna", "titol": "La lluna"},
    ])
    assert [t["id"] for t in deduped] == ["el-drac", "la-lluna"]
