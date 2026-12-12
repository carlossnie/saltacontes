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


def test_report_metrics_pages_and_class_view():
    from app.domain.alineacio import alinea
    from app.domain.contes import conte
    from app.domain.progres import PROGRES
    t = conte(C)
    pg = t["pagines"][0]
    for i in pg["frases"]:
        txt = t["frases"][i]["text"]
        PROGRES.registra_lectura("t9", "Noa", C, i, alinea(txt, txt), 6.0)
    PROGRES.registra_lectura("t9", "Noa", C, len(t["frases"]) - 1, alinea("a b c d", "a b"), 6.0)  # half right
    PROGRES.registra_lectura("t9", "Leo", C, 0, alinea("a b", "a b"), None)
    inf = client.get("/api/mestre/informe", params={"classe": "t9"}).json()
    noa = next(a for a in inf["alumnes"] if a["alumne"] == "Noa")
    n = len(pg["frases"])
    assert noa["pagines_llegides"] == 1 and noa["temps_s"] == 6.0 * (n + 1)
    assert noa["paraules_encertades"] > 0 and 0 < noa["precisio"] < 1
    leo = next(a for a in inf["alumnes"] if a["alumne"] == "Leo")
    assert leo["ppm_global"] is None and leo["pagines_llegides"] == 0
    assert inf["classe_resum"]["alumnes"] == 2 and inf["classe_resum"]["pagines_llegides"] == 1
    one = client.get("/api/mestre/alumne", params={"alumne": "Noa", "classe": "t9"}).json()
    assert one["alumne"] == "Noa" and one["pagines_llegides"] == 1
    assert client.get("/api/mestre/alumne", params={"alumne": "Zzz", "classe": "t9"}).status_code == 404


def test_ppm_global_maths():
    from app.domain.progres import Alumne
    a = Alumne()
    a.registra_lectura("x", 0, {"encerts": 3, "total": 4, "llegida": True, "paraules": []}, 6.0)
    a.registra_lectura("x", 1, {"encerts": 3, "total": 4, "llegida": True, "paraules": []}, 6.0)
    r = a.resum()
    assert r["ppm_global"] == 30.0 and r["precisio"] == 0.75 and r["temps_s"] == 12.0


def test_classroom_share_links_are_served_and_keyless():
    """Google Classroom: plain «Share to Classroom» links (no OAuth, no script from Google, no child data)."""
    js = client.get("/static/comu/classroom.js")
    assert js.status_code == 200 and "https://classroom.google.com/share" in js.text
    assert 'id="p-classroom"' in client.get("/static/mestre/index.html").text
    assert 'id="classroom"' in client.get("/static/llegir/index.html").text
    assert "classroom.js" in client.get("/static/mestre/mestre.js").text
    assert "classroom.js" in client.get("/static/llegir/llegir.js").text
    assert "classe" in client.get("/static/comu/api.js").text
    assert "classroom.google.com" not in client.get("/").headers.get("content-security-policy", "")


def test_every_pupil_page_can_hand_in_to_classroom():
    for page in ("llegir", "escriure", "jocs", "parlar"):
        assert 'id="classroom"' in client.get(f"/static/{page}/index.html").text, page
        assert "botoLliura" in client.get(f"/static/{page}/{page}.js").text, page
    assert "pla-inici" in client.get("/static/mestre/index.html").text
    assert "getAll(\"pagina\")" in client.get("/static/escriure/escriure.js").text
    assert "nivellURL" in client.get("/static/llegir/biblioteca.js").text
def test_roster_alerts_and_individual_assessment():
    from app.domain.alineacio import alinea
    from app.domain.progres import PROGRES
    l = client.post("/api/mestre/llista", json={"classe": "t10", "alumnes": ["Aya", " Biel ", "aya2", "Biel", ""]}).json()
    assert l["alumnes"] == ["Aya", "Biel", "aya2"]
    for i in range(4):
        PROGRES.registra_lectura("t10", "aya", C, i, alinea("el drac vola alt", "el gat"), 4.0)  # any case
    inf = client.get("/api/mestre/informe", params={"classe": "t10"}).json()
    noms = [a["alumne"] for a in inf["alumnes"]]
    assert noms == ["aya", "aya2", "Biel"]
    aya = inf["alumnes"][0]
    assert aya["a_la_llista"] and "Coincidència baixa" in aya["alertes"]
    assert inf["alumnes"][2]["alertes"] == ["Sense lectures"]
    res = inf["classe_resum"]
    assert res["actius"] == 1 and res["amb_alertes"] == 1 and res["paraules_dificils"][0]["n"] == 4
    one = client.get("/api/mestre/alumne", params={"alumne": "aya", "classe": "t10"}).json()
    assert one["contes"][0]["id"] == C and one["contes"][0]["intents"] == 4 and len(one["evolucio"]) == 4
    assert one["tendencia"]["canvi"] == 0 and one["recomanacio"] and one["valoracio"] == {"criteris": {}, "nota": ""}
    assert client.get("/api/mestre/alumne", params={"alumne": "Biel", "classe": "t10"}).json()["intents"] == 0
    v = client.post("/api/mestre/valoracio", json={"classe": "t10", "alumne": "aya", "nota": " Molt atenta ",
                                                   "criteris": {"fluidesa": "AS", "comprensio": "XX", "altre": "AE"}}).json()
    assert v == {"criteris": {"fluidesa": "AS"}, "nota": "Molt atenta"}
    one = client.get("/api/mestre/alumne", params={"alumne": "aya", "classe": "t10"}).json()
    assert one["valoracio"]["criteris"] == {"fluidesa": "AS"}


def test_groups_and_homework_follow_each_child():
    from datetime import date, timedelta
    from app.domain.alineacio import alinea
    from app.domain.contes import conte
    from app.domain.progres import PROGRES
    k = "t11"
    client.post("/api/mestre/llista", json={"classe": k, "alumnes": ["Aya", "Biel", "Lin"]})
    g = client.post("/api/mestre/grups", json={"classe": k, "grups": ["Verd", "Groc", "Verd", ""],
                                               "alumnes": {"Aya": "Verd", "Biel": "Groc", "Lin": "Blau"}}).json()
    assert g == {"grups": ["Verd", "Groc"], "alumnes": {"Aya": "Verd", "Biel": "Groc"}}
    ahir = (date.today() - timedelta(days=1)).isoformat()
    assert client.post("/api/mestre/tasques", json={"classe": k, "conte": C, "grup": "Lila"}).status_code == 422
    assert client.post("/api/mestre/tasques", json={"classe": k, "conte": C, "data": "demà"}).status_code == 422
    t = client.post("/api/mestre/tasques", json={"classe": k, "conte": C, "grup": "Verd", "data": ahir}).json()["tasca"]
    assert [x["alumne"] for x in t["alumnes"]] == ["Aya"] and t["vencuda"] and t["alumnes"][0]["endarrerida"]
    tot = client.post("/api/mestre/tasques", json={"classe": k, "conte": C}).json()["tasca"]
    assert tot["total"] == 3 and C in client.get("/api/mestre/assignats", params={"classe": k}).json()["contes"]
    tl = conte(C)
    for p in tl["pagines"]:
        for i in p["frases"]:
            PROGRES.registra_lectura(k, "aya", C, i, alinea(tl["frases"][i]["text"], tl["frases"][i]["text"]), 3.0)
    ts = client.get("/api/mestre/tasques", params={"classe": k}).json()["tasques"]
    assert ts[0]["id"] == tot["id"] and ts[0]["fets"] == 1 and ts[1]["alumnes"][0]["estat"] == "fet"
    inf = client.get("/api/mestre/informe", params={"classe": k}).json()
    biel = next(a for a in inf["alumnes"] if a["alumne"] == "Biel")
    assert inf["grups"] == ["Verd", "Groc"] and biel["grup"] == "Groc" and biel["tasques_pendents"] == 1
    one = client.get("/api/mestre/alumne", params={"alumne": "Aya", "classe": k}).json()
    assert {x["estat"] for x in one["tasques"]} == {"fet"} and one["grup"] == "Verd"
    lib = client.get("/api/llegir/biblioteca", params={"alumne": "Aya", "classe": k}).json()["contes"]
    assert lib[0]["id"] == C and lib[0]["data_lliurament"] == ahir
    assert client.delete(f"/api/mestre/tasques/{tot['id']}", params={"classe": k}).json() == {"esborrada": tot["id"]}
    assert client.delete(f"/api/mestre/tasques/{tot['id']}", params={"classe": k}).status_code == 404
