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


def test_hint_any_time_no_limit_and_profile_language():
    body = {"conte": C, "frase": 1, "text": "trist", "llengua": "es", "alumne": "t-pista"}
    for _ in range(8):  # no attempt needed, no limit
        j = client.post("/api/llegir/pista", json=body)
        assert j.status_code == 200 and j.json()["traduccio"]
    assert client.post("/api/llegir/pista", json={**body, "text": "castell"}).status_code == 400  # not in sentence
    for l in ("es", "ar", "uk", "ur", "zh", "ro", "en", "fr", "am"):
        assert client.post("/api/llegir/perfil", json={"llengua": l, "alumne": "t-perfil"}).status_code == 200
    assert client.post("/api/llegir/perfil", json={"llengua": "xx"}).status_code == 400
    body2 = {"conte": C, "frase": 1, "text": "trist", "alumne": "t-perfil"}  # no llengua: uses the profile
    assert client.post("/api/llegir/pista", json=body2).json()["traduccio"]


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
