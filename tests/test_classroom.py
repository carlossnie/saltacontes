"""Classroom link (#181) on the mock provider: sign-in, link a class, publish a tale, send the teacher-only report."""
from fastapi.testclient import TestClient

from app.domain.progres import PROGRES
from app.main import app


def connectat(classe="CR1"):
    c = TestClient(app)
    r = c.get(f"/api/classroom/connecta?classe={classe}", follow_redirects=False)
    assert r.status_code == 303 and "/api/classroom/callback" in r.headers["location"]
    r = c.get(r.headers["location"], follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith(f"/static/mestre/index.html?classe={classe}")
    return c


def test_sign_in_link_publish_and_report():
    c = connectat("CR1")
    e = c.get("/api/classroom/estat?classe=CR1").json()
    assert e["connectat"] and e["proveidor"] == "mock" and e["vincle"] is None
    cursos = c.get("/api/classroom/cursos").json()["cursos"]
    assert c.post("/api/classroom/tasca", json={"classe": "CR1", "conte": "drac-petit"}).status_code == 409
    v = c.post("/api/classroom/vincula", json={"classe": "cr1", "curs_id": cursos[0]["id"]}).json()["vincle"]
    assert v["curs_id"] == cursos[0]["id"]
    t = c.post("/api/classroom/tasca", json={"classe": "CR1", "conte": "drac-petit", "titol": "Setmana 1"}).json()["tasca"]
    assert t["estat"] == "PUBLISHED" and "El drac petit" in t["titol"]
    PROGRES.alumne("CR1", "Nur").registra_resposta("literal", True)
    i = c.post("/api/classroom/informe", json={"classe": "CR1"}).json()["informe"]
    assert i["estat"] == "DRAFT"  # only teachers see drafts in Classroom
    hist = c.get("/api/classroom/estat?classe=CR1").json()["historial"]
    assert [h["tipus"] for h in hist] == ["informe", "tasca"]


def test_needs_sign_in_and_a_valid_state():
    c = TestClient(app)
    assert c.get("/api/classroom/cursos").status_code == 401
    assert c.get("/api/classroom/callback?state=nope&code=mock-code", follow_redirects=False).status_code == 400


def test_unknown_course_is_refused():
    c = connectat("CR2")
    assert c.post("/api/classroom/vincula", json={"classe": "CR2", "curs_id": "not-mine"}).status_code == 404


def test_report_text_has_nicknames_and_numbers_only():
    from app.domain.informe import text_informe
    PROGRES.posa_curs("CR3", "3r")
    a = PROGRES.alumne("CR3", "Aya")
    a.registra_escrit("p1", {"paraules": 12, "frases": 2, "diferents": 10, "connectors": 1, "frases_animades": 2,
                             "no_enteses": 0, "t": 0})
    t = text_informe("CR3")
    assert "Aya" in t and "100 paraules correctes/minut" in t and "Escriptura: 12 paraules en 2 frases" in t


def test_homework_goes_to_classroom_with_its_group_and_due_date():
    c = connectat("CR4")
    cursos = c.get("/api/classroom/cursos").json()["cursos"]
    c.post("/api/classroom/vincula", json={"classe": "CR4", "curs_id": cursos[0]["id"]})
    c.post("/api/mestre/grups", json={"classe": "CR4", "grups": ["Verd"], "alumnes": {}})
    d = c.post("/api/mestre/tasques", json={"classe": "CR4", "conte": "drac-petit", "grup": "Verd",
                                           "data": "2030-01-15", "nota": "Fixa't en el final."}).json()["tasca"]
    t = c.post("/api/classroom/tasca", json={"classe": "CR4", "tasca": d["id"]}).json()["tasca"]
    assert t["titol"].startswith("Grup Verd · Llegim:")
    assert c.post("/api/classroom/tasca", json={"classe": "CR4", "tasca": "nope"}).status_code == 404
    deure = c.get("/api/mestre/tasques", params={"classe": "CR4"}).json()["tasques"][0]
    assert deure["classroom"]["estat"] == "PUBLISHED"


def test_google_body_carries_the_due_date():
    from app.core.classroom import GoogleClassroom, Sessio
    g = GoogleClassroom("id", "secret")
    enviat = {}
    g._crida = lambda s, metode, path, json=None, **kw: enviat.update(json) or {"id": "1", "state": "PUBLISHED"}
    g.crea_tasca(Sessio(), "c1", titol="T", descripcio="D", enllac="http://x", data="2030-01-15")
    assert enviat["dueDate"] == {"year": 2030, "month": 1, "day": 15} and enviat["dueTime"] == {"hours": 21, "minutes": 59}
