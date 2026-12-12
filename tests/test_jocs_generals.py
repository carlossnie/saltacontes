"""General vocabulary games (#203): vocabulary with translations, game results reach the teacher."""
from fastapi.testclient import TestClient

from app.domain import vocabulari
from app.main import app


def test_vocabulary_has_emoji_and_pinned_translations():
    ws = vocabulari.paraules()
    assert len(ws) >= 30 and all(w["emoji"] for w in ws)
    assert len({w["emoji"] for w in ws}) == len(ws)  # memory pairs need distinct pictures
    assert all(set(w["traduccions"]) >= {"es", "en", "ar", "uk", "ro"} for w in ws)


def test_vocabulary_endpoint_marks_words_to_review():
    c = TestClient(app)
    c.post("/api/llegir/pista", json={"conte": "drac-petit", "frase": 0, "text": "drac", "llengua": "uk",
                                      "alumne": "Ola", "classe": "JG1"})
    d = c.get("/api/jocs/vocabulari?llengua=uk&alumne=Ola&classe=JG1").json()
    drac = next(w for w in d["paraules"] if w["paraula"] == "drac")
    assert drac["traduccio"] == "дракон" and d["nom_llengua"] == "ucraïnès"
    assert drac["repassar"]


def test_language_without_pinned_words_on_mock_has_no_fake_translation(monkeypatch):
    monkeypatch.setattr(vocabulari, "traduccio", lambda _p, _l: None)
    d = TestClient(app).get("/api/jocs/vocabulari?llengua=am").json()
    assert all(w["traduccio"] is None for w in d["paraules"])


def test_game_result_reaches_the_teacher():
    c = TestClient(app)
    assert c.post("/api/jocs/partida", json={"joc": "nope"}).status_code == 422
    c.post("/api/jocs/partida", json={"joc": "memory", "encerts": 6, "intents": 9, "paraules": ["gat", "poma", "inventada"],
                                      "alumne": "Ola", "classe": "JG2"})
    a = c.get("/api/mestre/alumne?alumne=Ola&classe=JG2").json()
    assert a["jocs"]["memory"] == {"partides": 1, "encerts": 6, "intents": 9}
    assert set(a["paraules_practicades"]) == {"gat", "poma"}
