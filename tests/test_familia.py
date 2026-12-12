"""Família: read-only report of one child, keyed by nickname + class code."""
from fastapi.testclient import TestClient

from app.domain.alineacio import alinea
from app.domain.contes import conte
from app.domain.progres import PROGRES
from app.main import app

client = TestClient(app)
C = "drac-petit"


def test_family_sees_only_their_child_and_writes_nothing():
    t = conte(C)
    for i in t["pagines"][0]["frases"]:
        txt = t["frases"][i]["text"]
        PROGRES.registra_lectura("fam1", "Mia", C, i, alinea(txt, txt), 5.0)
    PROGRES.registra_lectura("fam1", "Pau", C, 0, alinea("a b", "a"), 5.0)
    PROGRES.alumne("fam1", "Pau").consulta("secret")
    PROGRES.registra_lectura("fam2", "Mia", C, 0, alinea("x y", "x"), 5.0)
    abans = {k: len(v.lectures) for k, v in PROGRES.classe("fam1").items()}

    r = client.get("/api/familia/informe", params={"alumne": " Mia ", "classe": "fam1"})
    assert r.status_code == 200
    j = r.json()
    assert j["alumne"] == "Mia" and j["classe"] == "FAM1" and j["pagines_llegides"] == 1
    assert j["contes"] == [{"id": C, "titol": t["titol"], "pagines_llegides": 1, "pagines": len(t["pagines"])}]
    assert "secret" not in str(j) and "Pau" not in str(j) and "alumnes" not in j and j["precisio"] == 1.0

    # unknown child or wrong class: 404 and no pupil is created
    for params in ({"alumne": "Zzz", "classe": "fam1"}, {"alumne": "Mia", "classe": "fam3"}, {"alumne": "", "classe": "fam1"}):
        assert client.get("/api/familia/informe", params=params).status_code == 404
    assert PROGRES.busca("fam1", "Zzz") is None and PROGRES.classe("fam3") == {}
    assert {k: len(v.lectures) for k, v in PROGRES.classe("fam1").items()} == abans

    # read-only: no write method on the route
    assert client.post("/api/familia/informe", json={"alumne": "Mia", "classe": "fam1"}).status_code == 405


def test_family_page_is_served():
    r = client.get("/static/familia/index.html")
    assert r.status_code == 200 and "familia.js" in r.text
    assert 'class="salta" href="#contingut"' in r.text
    assert '<main id="contingut">' in r.text
    assert 'label for="alumne"' in r.text and 'label for="classe"' in r.text
    assert 'role="status" aria-live="polite"' in r.text

    css = client.get("/static/familia/familia.css")
    assert css.status_code == 200
    assert '[data-tema="fosc"]' in css.text
    assert '[data-contrast="alt"]' in css.text
    assert '@media (forced-colors: active)' in css.text
    assert '@media print' in css.text
