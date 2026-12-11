"""Jocs (questions, review) and Mestre (class report) over the in-memory progress."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
C = "drac-petit"


def test_questions_hide_the_answer_and_answers_count():
    qs = client.get(f"/api/jocs/preguntes/{C}").json()["preguntes"]
    assert qs and "correcta" not in qs[0]
    j = client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 0, "opcio": 0, "alumne": "Aya", "classe": "t1"}).json()
    assert j == {"correcta": True, "solucio": 0}
    client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 1, "opcio": 0, "alumne": "Aya", "classe": "t1"})


def test_review_and_report_follow_the_child():
    client.post("/api/llegir/intent", data={"conte": C, "frase": "1", "text": "el drac estava", "alumne": "Ivan",
                                             "classe": "t2", "durada_ms": "3000"})
    client.post("/api/llegir/pista", json={"conte": C, "frase": 1, "text": "amics", "llengua": "uk",
                                           "alumne": "Ivan", "classe": "t2"})
    rep = client.get("/api/jocs/repas", params={"alumne": "Ivan", "classe": "t2"}).json()
    assert rep["consultades"] == ["amics"] and "trist" in rep["encallades"]
    inf = client.get("/api/mestre/informe", params={"classe": "t2"}).json()
    (a,) = inf["alumnes"]
    assert a["alumne"] == "Ivan" and a["intents"] == 1 and a["frases_llegides"] == 0 and a["ppm"] == 60.0
