"""One-click teacher sign-in, server-side classes, Classroom import, demo seed and persistence (all on mock)."""
import json
import logging
from datetime import date

from fastapi.testclient import TestClient

from app.core import persist
from app.domain import demo
from app.domain.progres import PROGRES, Progres
from app.features import classroom as cr
from app.main import app


def entra():
    c = TestClient(app)
    r = c.get("/api/docent/google", follow_redirects=False)
    assert r.status_code == 303 and "/api/classroom/callback" in r.headers["location"]
    r = c.get(r.headers["location"], follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/static/mestre/index.html?classroom=1"
    return c


def test_google_sign_in_connects_classroom_and_names_the_teacher():
    c = entra()
    jo = c.get("/api/docent/jo").json()
    assert jo == {"connectat": True, "nom": "Mestra de prova", "correu": "mestra@prova.cat", "proveidor": "mock",
                  "configurat": True}
    assert c.get("/api/classroom/estat").json()["connectat"]  # Classroom is connected by the same click
    assert len(c.get("/api/classroom/cursos").json()["cursos"]) == 2
    c.post("/api/docent/surt")
    assert c.get("/api/docent/jo").json()["connectat"] is False


def test_denied_google_goes_back_to_the_login_page():
    c = TestClient(app)
    loc = c.get("/api/docent/google", follow_redirects=False).headers["location"]
    state = loc.split("state=")[1]
    r = c.get(f"/api/classroom/callback?state={state}&error=access_denied", follow_redirects=False)
    assert r.headers["location"] == "/static/entrar/index.html?google_error=1#docent"
    assert c.get("/api/docent/jo").json()["connectat"] is False


def test_redirect_uri_comes_from_public_base_url(monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://saltacontes.example.org/")
    # the feature reads ctx.settings once at mount time: check the same rule on a fresh router
    from app.core.context import Context
    ctx = Context(settings=get_settings(), models=None)
    capturat = {}
    from app.core import classroom as core
    orig = core.MockClassroom.url_autoritzacio
    monkeypatch.setattr(core.MockClassroom, "url_autoritzacio",
                        lambda self, state, uri: capturat.setdefault("uri", uri) and orig(self, state, uri))
    from fastapi import FastAPI
    a = FastAPI()
    a.include_router(cr.router(ctx))
    TestClient(a).get("/api/docent/google", follow_redirects=False)
    assert capturat["uri"] == "https://saltacontes.example.org/api/classroom/callback"


def test_classes_need_sign_in_and_keep_valid_codes_only():
    anon = TestClient(app)
    assert anon.get("/api/docent/classes").status_code == 401
    assert anon.post("/api/docent/classes", json={"classes": []}).status_code == 401
    assert anon.post("/api/classroom/importa").status_code == 401
    c = entra()
    cr.DOCENTS.pop("mestra@prova.cat", None)
    assert c.get("/api/docent/classes").json() == {"classes": []}
    r = c.post("/api/docent/classes", json={"classes": [
        {"codi": "drac12", "nom": "Primer"}, {"codi": "DRAC12", "nom": "Repetida"}, {"codi": "tot massa llarg!!", "nom": "x"},
        {"codi": "A-1", "nom": ""}, {"nom": "sense codi"}]}).json()["classes"]
    assert r == [{"codi": "DRAC12", "nom": "Primer"}, {"codi": "A-1", "nom": "Classe A-1"}]
    assert c.get("/api/docent/classes").json()["classes"] == r
    many = [{"codi": f"C{i}", "nom": f"n{i}"} for i in range(80)]
    assert len(c.post("/api/docent/classes", json={"classes": many}).json()["classes"]) == 50


def test_import_courses_makes_unique_codes_and_is_idempotent():
    for k in list(cr.VINCLES):
        if cr.VINCLES[k]["curs_id"].startswith("mock-"):
            del cr.VINCLES[k]
    cr.DOCENTS.pop("mestra@prova.cat", None)
    c = entra()
    PROGRES.posa_llista("5EALLENGUAPR", ["Nur"])  # a code already in use by someone else must not be reused
    a = c.post("/api/classroom/importa").json()["classes"]
    assert len(a) == 2 and all(x["nova"] for x in a)
    codis = [x["codi"] for x in a]
    assert len(set(codis)) == 2 and "5EALLENGUAPR" not in codis
    assert all(cr.CODI.match(x) for x in codis)
    for x in a:
        assert cr.VINCLES[x["codi"]]["curs_id"] == x["curs_id"]
    assert [x["codi"] for x in c.get("/api/docent/classes").json()["classes"]] == codis
    b = c.post("/api/classroom/importa").json()["classes"]
    assert [x["codi"] for x in b] == codis and not any(x["nova"] for x in b)
    assert len(c.get("/api/docent/classes").json()["classes"]) == 2
    assert c.get(f"/api/classroom/estat?classe={codis[0]}").json()["vincle"]["curs_id"] == a[0]["curs_id"]


def test_demo_seed_fills_an_empty_class_once_and_never_over_data(monkeypatch):
    nou = Progres()
    monkeypatch.setattr(demo, "PROGRES", nou)
    assert demo.sembra() is True
    assert len(nou.llista("DEMO")) == 8 and len(nou.grups("DEMO")["grups"]) == 2 and nou.curs("DEMO")
    ts = nou.tasques("DEMO")
    assert len(ts) == 3 and any(t["data"] < date.today().isoformat() for t in ts)
    assert len(nou.classe("DEMO")) == 7 and nou.alumne("DEMO", "Aya").resum()["intents"] > 0
    assert demo.sembra() is False
    altre = Progres()
    monkeypatch.setattr(demo, "PROGRES", altre)
    altre.posa_llista("DEMO", ["Solet"])
    assert demo.sembra() is False and altre.llista("DEMO") == ["Solet"]


def test_demo_class_report_has_numbers_and_alerts(monkeypatch):
    nou = Progres()
    monkeypatch.setattr(demo, "PROGRES", nou)
    demo.sembra()
    from app.features.mestre import alertes
    tots = {n: alertes(a.resum()) for n, a in nou.classe("DEMO").items()}
    assert any(tots.values()) and tots["Aya"] == []


def test_persist_round_trip_teacher_data_without_tokens(tmp_path):
    fitxer = tmp_path / "estat.json"
    p = persist.Persistencia(fitxer)
    pr = Progres()
    pr.posa_llista("PX1", ["Aya"])
    pr.posa_grups("PX1", ["Verd"], {"Aya": "Verd"})
    pr.afegeix_tasca("PX1", {"conte": "drac-petit", "grup": None, "data": "2030-01-01", "nota": ""})
    pr.alumne("PX1", "Aya").registra_resposta("literal", True)
    p.registra("progres", lambda: pr.instantania(False), pr.restaura)
    p.registra("classroom", cr.instantania, cr.restaura)
    c = entra()  # leaves a token in SESSIONS
    cr.VINCLES["PX1"] = {"curs_id": "mock-5a", "nom": "5è"}
    cr.DOCENTS["mestra@prova.cat"] = [{"codi": "PX1", "nom": "Prova"}]
    assert p.desa() is True and p.desa() is False  # nothing changed the second time
    text = fitxer.read_text()
    assert "mock-token" not in text and "access_token" not in text and "sc_classroom" not in text
    assert "alumnes" not in json.loads(text)["progres"]  # children's records: only with PERSIST_PROGRES
    assert not list(tmp_path.glob("*.tmp"))
    del c
    nou = Progres()
    cr.VINCLES.pop("PX1"), cr.DOCENTS.pop("mestra@prova.cat")
    q = persist.Persistencia(fitxer)
    q.registra("progres", lambda: nou.instantania(False), nou.restaura)
    q.registra("classroom", cr.instantania, cr.restaura)
    q.carrega()
    assert nou.llista("PX1") == ["Aya"] and nou.grups("PX1")["alumnes"] == {"Aya": "Verd"}
    assert nou.tasques("PX1")[0]["conte"] == "drac-petit" and nou.busca("PX1", "Aya") is None
    assert cr.VINCLES["PX1"]["curs_id"] == "mock-5a" and cr.DOCENTS["mestra@prova.cat"][0]["codi"] == "PX1"
    cr.VINCLES.pop("PX1"), cr.DOCENTS.pop("mestra@prova.cat")


def test_persist_children_progress_round_trip(tmp_path):
    pr = Progres()
    a = pr.alumne("PX2", "Biel")
    a.registra_resposta("inferencia", False)
    a.registra_joc("troba", 3, 4, ["gat"])
    a.intents.add(("drac-petit", 1))
    a.pistes["drac-petit"] += 2
    a.encallades.update(["drac"])
    d = json.loads(json.dumps(pr.instantania(True)))
    nou = Progres()
    nou.restaura(d)
    b = nou.busca("PX2", "Biel")
    assert b.respostes_tipus == [("inferencia", False)] and ("drac-petit", 1) in b.intents
    assert b.pistes["drac-petit"] == 2 and b.practicades["gat"] == 1 and b.resum() == a.resum()


def test_corrupt_or_missing_file_starts_empty(tmp_path, caplog):
    p = persist.Persistencia(tmp_path / "falta.json")
    pr = Progres()
    p.registra("progres", pr.instantania, pr.restaura)
    p.carrega()
    dolent = tmp_path / "dolent.json"
    dolent.write_text("{no és json", encoding="utf-8")
    q = persist.Persistencia(dolent)
    q.registra("progres", pr.instantania, pr.restaura)
    with caplog.at_level(logging.WARNING):
        q.carrega()
    assert "starting empty" in caplog.text and pr.llista("DEMO") == []
    dolent.write_text(json.dumps({"progres": {"llistes": "no"}, "classroom": 5}), encoding="utf-8")
    q.carrega()  # wrong shapes are skipped too
    q.desa()
    assert json.loads(dolent.read_text())["progres"]["llistes"] == {}
