"""Classic literacy metrics (#181)."""
from fastapi.testclient import TestClient

from app.domain.metriques import banda, mesures_escrit, nivell_precisio, pendent_setmanal, resum_escriptura
from app.main import app


def test_accuracy_levels():
    assert nivell_precisio(0.98)["id"] == "autonom"
    assert nivell_precisio(0.92)["id"] == "amb_suport"
    assert nivell_precisio(0.7)["id"] == "massa_dificil"
    assert nivell_precisio(None) is None


def test_benchmark_bands():
    assert banda(105, "3r")["id"] == "en_linia"
    assert banda(85, "3r")["id"] == "a_prop"
    assert banda(40, "3r")["id"] == "per_sota"
    assert banda(40, None) is None


def test_weekly_growth():
    d = 24 * 3600
    assert pendent_setmanal([(0, 40), (7 * d, 45), (14 * d, 50), (21 * d, 55)]) == 5.0
    assert pendent_setmanal([(0, 40), (60, 50), (120, 60), (180, 70)]) is None  # within one day: no trend yet


def test_writing_counts_never_keep_the_text():
    m = mesures_escrit("El gat salta. Després el gat dorm.", frases_animades=2, paraules_no_enteses=0)
    assert (m["paraules"], m["frases"], m["connectors"]) == (7, 2, 1)
    assert not any(isinstance(v, str) for v in m.values())
    r = resum_escriptura([m])
    assert r["longitud_frase"] == 3.5 and r["frases_animades"] == 1.0


def test_escriure_records_counts_for_the_teacher():
    c = TestClient(app)
    c.post("/api/escriure/escenes", json={"text": "El gat salta. El drac vola.", "alumne": "Lia", "classe": "MET1", "pagina": "a"})
    c.post("/api/escriure/escenes", json={"text": "El gat salta. El drac vola. I llavors dorm.", "alumne": "Lia", "classe": "MET1", "pagina": "a"})
    c.post("/api/mestre/curs", json={"classe": "MET1", "curs": "2n"})
    inf = c.get("/api/mestre/informe?classe=MET1").json()
    assert inf["barem"]["ppm"] == 70
    e = next(x for x in inf["alumnes"] if x["alumne"] == "Lia")["escriptura"]
    assert e["pagines"] == 1 and e["frases"] == 3  # the page counts once, in its latest version
    assert c.post("/api/mestre/curs", json={"classe": "MET1", "curs": "7è"}).status_code == 422
