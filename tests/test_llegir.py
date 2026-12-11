"""Llegir: reading a tale aloud, scenes as reward, limited hints after an attempt."""
from fastapi.testclient import TestClient

from app.features.llegir import pista
from app.domain import contes
from app.main import app

client = TestClient(app)
C = "drac-petit"


def _intent(frase, alumne, **kw):
    data = {"conte": C, "frase": str(frase), "alumne": alumne, **{k: str(v) for k, v in kw.items()}}
    return client.post("/api/llegir/intent", data=data)


def test_tale_list_and_tale():
    j = client.get("/api/llegir/contes").json()
    assert any(c["id"] == C for c in j["contes"]) and "ar" in j["llengues"]
    t = client.get(f"/api/llegir/contes/{C}").json()
    assert t["frases"][0]["escena"] and "preguntes" not in t
    assert client.get("/api/llegir/contes/no-existeix").status_code == 404


def test_reading_with_mock_asr_plays_the_scene():
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0", "alumne": "t-veu", "durada_ms": "6000"},
                    files={"audio": ("a.wav", b"RIFF....", "audio/wav")})
    j = r.json()
    assert r.status_code == 200 and j["llegida"] and j["escena"]["lloc"] == "bosc" and j["ppm"] == 110.0


def test_misread_sentence_gives_no_scene():
    j = _intent(5, "t-mal", text="el gat").json()
    assert not j["llegida"] and j["escena"] is None
    assert _intent(0, "t-mal").status_code == 400


def test_hint_only_after_an_attempt_and_limited():
    body = {"conte": C, "frase": 1, "text": "trist", "llengua": "es", "alumne": "t-pista"}
    assert client.post("/api/llegir/pista", json=body).status_code == 409
    _intent(1, "t-pista", text="el drac")
    j = client.post("/api/llegir/pista", json=body).json()
    assert j["traduccio"] and j["pistes_restants"] == 4
    assert client.post("/api/llegir/pista", json={**body, "text": "castell"}).status_code == 400  # not in sentence
    for _ in range(4):
        client.post("/api/llegir/pista", json=body)
    assert client.post("/api/llegir/pista", json=body).status_code == 409


def test_hint_falls_back_to_the_glossary():
    from app.core.models import ModelError

    class Down:
        def translate(self, *a):
            raise ModelError("down")

    c = contes.conte(C)
    assert pista(Down(), c, "Drac", "uk") == {"traduccio": "дракон", "via": "glossari"}
    assert pista(Down(), c, "petit", "uk") == {"traduccio": None, "via": "cap"}


def test_every_page_has_a_scene_for_the_page_view():
    t = client.get(f"/api/llegir/contes/{C}").json()
    assert t["pagines"] and all(p["escena"] and p["frases"] for p in t["pagines"])
    assert sorted(i for p in t["pagines"] for i in p["frases"]) == list(range(len(t["frases"])))


def test_library_shows_level_progress_and_assigned_first():
    from app.domain.progres import PROGRES
    q = {"alumne": "t-biblio", "classe": "BIB"}
    cs = client.get("/api/llegir/biblioteca", params=q).json()["contes"]
    d = next(c for c in cs if c["id"] == C)
    assert d["pagines_llegides"] == 0 and not d["assignat"] and d["nivell_etiqueta"] == "1r-2n"
    assert "t-biblio" not in PROGRES.classe("BIB")  # browsing the library adds no pupil to the teacher's report
    t = client.get(f"/api/llegir/contes/{C}").json()
    for i in t["pagines"][0]["frases"]:
        assert client.post("/api/llegir/intent", data={"conte": C, "frase": str(i), "text": t["frases"][i]["text"],
                                                       **q}).json()["llegida"]
    r = client.post("/api/mestre/assignats", json={"classe": "bib", "contes": ["el-peix-al-mar", "no-existeix", C]})
    assert r.json()["contes"] == ["el-peix-al-mar", C]
    cs = client.get("/api/llegir/biblioteca", params=q).json()["contes"]
    assert [c["id"] for c in cs[:2]] == ["el-peix-al-mar", C] and all(c["assignat"] for c in cs[:2])
    assert next(c for c in cs if c["id"] == C)["pagines_llegides"] == 1
    assert client.get("/api/mestre/assignats", params={"classe": "BIB"}).json()["contes"] == ["el-peix-al-mar", C]
    PROGRES.assigna("BIB", [])
