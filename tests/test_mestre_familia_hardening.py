"""Hardening of Mestres, Famílies and domain.progres (#405): CSV formula injection, malformed or oversized inputs,
memory bounds and minors' privacy (no Escriure text, no audio, no data across class codes)."""
import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.domain import progres as progres_mod
from app.domain.alineacio import alinea
from app.domain.progres import PROGRES, Progres
from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]
C = "drac-petit"


def _classe() -> str:
    return "H" + uuid.uuid4().hex[:8].upper()


def _llegeix(classe: str, nom: str, text: str = "el drac estava") -> None:
    PROGRES.registra_lectura(classe, nom, C, 0, alinea(text, text), 3.0)


# ---------- CSV export (frontend/mestre/mestre.js builds it in the browser) ----------

def _cela_js() -> str:
    src = (ROOT / "frontend/mestre/mestre.js").read_text(encoding="utf-8")
    m = re.search(r"const celaCsv = \(v\) => \{.*?\n\};", src, re.S)
    assert m, "celaCsv must stay a standalone helper in mestre.js"
    return m.group(0)


def test_csv_export_uses_the_safe_cell_helper():
    src = (ROOT / "frontend/mestre/mestre.js").read_text(encoding="utf-8")
    _cela_js()
    assert "f.map(celaCsv)" in src


@pytest.mark.skipif(not shutil.which("node"), reason="Node is optional")
def test_csv_cells_neutralise_formulas_and_keep_catalan():
    casos = ["=HYPERLINK(\"http://x\")", "+1+1", "-2+3", "@SUM(A1)", "\t=1", "\r=1", "Núria", "Pol·la", "Ça va",
             "a=b", "dit \"hola\"", 42, 0, -3, ""]
    script = _cela_js() + f"\nconsole.log(JSON.stringify({json.dumps(casos)}.map(celaCsv)));"
    out = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True, encoding="utf-8").stdout
    cel = json.loads(out)
    for v in cel[:6]:
        assert v.startswith("\"'"), v  # quoted, then the neutralising apostrophe
    assert cel[6:12] == ['"Núria"', '"Pol·la"', '"Ça va"', '"a=b"', '"dit ""hola"""', '"42"']
    assert cel[12:] == ['"0"', '"-3"', '""']  # numbers are numbers, never prefixed


# ---------- malformed / empty / oversized inputs: never a 500 ----------

RAROS = ["", " ", "x" * 128, "Ñ'«»·", "=1+1", "../../etc", "DEMO;DROP", "🐉", "a b c"]


@pytest.mark.parametrize("raro", RAROS)
def test_get_endpoints_never_crash(raro):
    for url, params in [("/api/mestre/informe", {"classe": raro}), ("/api/mestre/llista", {"classe": raro}),
                        ("/api/mestre/assignats", {"classe": raro}), ("/api/mestre/grups", {"classe": raro}),
                        ("/api/mestre/tasques", {"classe": raro}), ("/api/mestre/curs", {"classe": raro}),
                        ("/api/mestre/alumne", {"alumne": raro, "classe": raro}),
                        ("/api/familia/informe", {"alumne": raro, "classe": raro})]:
        r = client.get(url, params=params)
        assert r.status_code < 500, (url, raro, r.status_code)


@pytest.mark.parametrize("raro", RAROS)
def test_post_endpoints_never_crash(raro):
    cos = [("/api/mestre/llista", {"classe": raro, "alumnes": [raro, raro, ""]}),
           ("/api/mestre/assignats", {"classe": raro, "contes": [raro, {"id": raro, "mode": raro}]}),
           ("/api/mestre/grups", {"classe": raro, "grups": [raro], "alumnes": {raro: raro}}),
           ("/api/mestre/curs", {"classe": raro, "curs": raro}),
           ("/api/mestre/tasques", {"classe": raro, "conte": raro, "grup": raro, "data": raro, "nota": raro}),
           ("/api/mestre/valoracio", {"classe": raro, "alumne": raro, "criteris": {raro: raro}, "nota": raro})]
    for url, body in cos:
        r = client.post(url, json=body)
        assert r.status_code < 500, (url, raro, r.status_code)
    assert client.delete(f"/api/mestre/tasques/{raro or 'x'}", params={"classe": raro}).status_code < 500


@pytest.mark.parametrize("body", [None, [], "text", {"classe": 5}, {"alumnes": "Aya"}, {"alumnes": [1, None]},
                                  {"contes": {"a": 1}}, {"grups": "x"}, {"alumnes": {"Aya": 3}}, {"criteris": []}])
def test_wrong_json_shapes_are_422_not_500(body):
    for url in ["/api/mestre/llista", "/api/mestre/assignats", "/api/mestre/grups", "/api/mestre/tasques",
                "/api/mestre/valoracio", "/api/mestre/curs"]:
        r = client.post(url, json=body)
        assert r.status_code in (400, 404, 422) or r.status_code < 300, (url, body, r.status_code)
        assert r.status_code < 500


def test_broken_json_body_is_rejected():
    r = client.post("/api/mestre/llista", content=b"{not json", headers={"content-type": "application/json"})
    assert 400 <= r.status_code < 500


def test_oversized_lists_are_capped():
    c = _classe()
    noms = [f"Nen{i}" for i in range(400)]
    assert len(client.post("/api/mestre/llista", json={"classe": c, "alumnes": noms}).json()["alumnes"]) == 60
    g = client.post("/api/mestre/grups", json={"classe": c, "grups": [f"G{i}" for i in range(50)],
                                                "alumnes": {n: "G0" for n in noms}}).json()
    assert len(g["grups"]) == 8 and len(g["alumnes"]) <= 80
    a = client.post("/api/mestre/assignats", json={"classe": c, "contes": [C] * 300}).json()
    assert a["contes"] == [C]
    v = client.post("/api/mestre/valoracio", json={"classe": c, "alumne": "N" * 120, "nota": "n" * 5000,
                                                    "criteris": {f"k{i}": "AE" for i in range(200)}}).json()
    assert v["criteris"] == {} and len(v["nota"]) == 1000


def test_long_nickname_and_class_are_truncated_consistently():
    c = _classe() + "X" * 30
    nom = "Aya" + "a" * 60
    _llegeix(c, nom)
    inf = client.get("/api/mestre/informe", params={"classe": c}).json()
    assert inf["classe"] == c.upper()[:20]
    assert [a["alumne"] for a in inf["alumnes"]] == [nom[:40]]
    assert client.get("/api/mestre/alumne", params={"alumne": nom, "classe": c}).status_code == 200
    f = client.get("/api/familia/informe", params={"alumne": nom, "classe": c})
    assert f.status_code == 200 and f.json()["alumne"] == nom[:40] and f.json()["classe"] == c.upper()[:20]


@pytest.mark.parametrize("data", ["20261218", "2026-W51-1", "2026-12-18T10:00", "2026-13-01", "2026-02-30",
                                  "18/12/2026", "demà", "2026-1-5"])
def test_due_date_must_be_strict_iso_day(data):
    r = client.post("/api/mestre/tasques", json={"classe": _classe(), "conte": C, "data": data})
    assert r.status_code == 422, data


def test_valid_due_date_is_kept_and_blank_means_none():
    c = _classe()
    t = client.post("/api/mestre/tasques", json={"classe": c, "conte": C, "data": "2000-01-01"}).json()["tasca"]
    assert t["data"] == "2000-01-01" and t["vencuda"] is True
    t = client.post("/api/mestre/tasques", json={"classe": c, "conte": C, "data": "  "}).json()["tasca"]
    assert t["data"] is None and t["vencuda"] is False


def test_unknown_tale_and_group_are_rejected():
    c = _classe()
    assert client.post("/api/mestre/tasques", json={"classe": c, "conte": "no-existeix"}).status_code == 404
    assert client.post("/api/mestre/tasques", json={"classe": c, "conte": C, "grup": "Fantasma"}).status_code == 422
    assert PROGRES.tasques(c) == []


def test_curs_rejects_anything_but_1r_to_6e():
    c = _classe()
    for curs in ["7è", "1R", " 1r", "x" * 100]:
        assert client.post("/api/mestre/curs", json={"classe": c, "curs": curs}).status_code == 422
    assert client.post("/api/mestre/curs", json={"classe": c, "curs": "3r"}).json() == {"curs": "3r"}


# ---------- memory bounds ----------

def test_teacher_settings_per_class_are_bounded(monkeypatch):
    monkeypatch.setattr(progres_mod, "MAX_CLASSES", 5)
    monkeypatch.setattr(progres_mod, "MAX_VALORACIONS", 7)
    p = Progres()
    for i in range(30):
        c = f"C{i}"
        p.posa_llista(c, ["Aya"])
        p.assigna(c, [C])
        p.posa_curs(c, "2n")
        p.posa_grups(c, ["G"], {"Aya": "G"})
        p.afegeix_tasca(c, {"conte": C, "grup": None, "data": None, "nota": ""})
        p.valora(c, "Aya", {"criteris": {}, "nota": ""})
    for d in (p._llistes, p._assignats, p._modes, p._cursos, p._grups, p._tasques):
        assert len(d) == 5
    assert len(p._valoracions) == 7
    assert p.llista("C29") == ["Aya"] and p.llista("C0") == []  # the newest stay, the oldest go
    p.posa_llista("C27", ["Leo"])  # updating an existing class evicts nobody
    assert len(p._llistes) == 5 and p.llista("C25") == ["Aya"]


def test_deleting_a_task_in_an_unknown_class_leaves_no_entry():
    p = Progres()
    assert p.esborra_tasca("CAP", "x") is False
    assert p._tasques == {}


def test_read_only_views_never_create_pupils():
    c = _classe()
    client.get("/api/familia/informe", params={"alumne": "Fantasma", "classe": c})
    client.get("/api/mestre/alumne", params={"alumne": "Fantasma", "classe": c})
    client.get("/api/mestre/informe", params={"classe": c})
    client.get("/api/mestre/tasques", params={"classe": c})
    assert PROGRES.classe(c) == {}


def test_per_child_lists_stay_bounded():
    c, nom = _classe(), "Escriptor"
    a = PROGRES.alumne(c, nom)
    for i in range(300):
        a.registra_escrit(f"p{i}", {"paraules": 1, "frases": 1, "diferents": 1, "connectors": 0,
                                    "frases_animades": 1, "no_enteses": 0, "t": float(i)})
    assert len(a.escrits) == 200
    det = client.get("/api/mestre/alumne", params={"alumne": nom, "classe": c}).json()
    assert len(det["escrits"]) == 20


# ---------- privacy ----------

SECRET = "Lacabraverdamenjavapomesalcampdelavia"


def test_escriure_text_never_reaches_any_report():
    c, nom = _classe(), "Nora"
    text = f"El drac vola. {SECRET} menja."
    r = client.post("/api/escriure/escenes", json={"text": text, "alumne": nom, "classe": c, "pagina": "p1"})
    assert r.status_code == 200
    assert PROGRES.busca(c, nom).escrits  # counts were recorded …
    llocs = [client.get("/api/mestre/informe", params={"classe": c}),
             client.get("/api/mestre/alumne", params={"alumne": nom, "classe": c}),
             client.get("/api/familia/informe", params={"alumne": nom, "classe": c})]
    for resp in llocs:
        assert resp.status_code == 200
        cos = resp.text.lower()
        assert SECRET.lower() not in cos and "drac vola" not in cos  # … never the text
    assert SECRET not in repr(PROGRES.busca(c, nom))


def test_escrit_counts_are_numbers_only():
    c, nom = _classe(), "Comptes"
    client.post("/api/escriure/escenes", json={"text": "El gat salta.", "alumne": nom, "classe": c, "pagina": "p"})
    (m,) = PROGRES.busca(c, nom).escrits.values()
    assert all(isinstance(v, (int, float)) for v in m.values())


def test_reading_record_keeps_no_audio_or_transcript():
    c, nom = _classe(), "Veu"
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0", "text": "frase dita en veu alta zzqx",
                                                 "alumne": nom, "classe": c, "durada_ms": "2000"})
    assert r.status_code == 200
    a = PROGRES.busca(c, nom)
    assert a is not None
    for x in a.lectures:
        assert set(x) <= {"conte", "frase", "encerts", "total", "llegida", "assistida", "aprox", "ppm", "durada", "t"}
        assert not any(isinstance(v, (bytes, bytearray)) for v in x.values())
    assert "zzqx" not in repr(a) and "zzqx" not in client.get("/api/mestre/alumne",
                                                              params={"alumne": nom, "classe": c}).text


def test_no_data_leaks_between_class_codes():
    a, b = _classe(), _classe()
    _llegeix(a, "Aya")
    _llegeix(b, "Biel")
    client.post("/api/mestre/llista", json={"classe": a, "alumnes": ["Aya", "Carla"]})
    client.post("/api/mestre/valoracio", json={"classe": a, "alumne": "Aya", "criteris": {"fluidesa": "AE"},
                                               "nota": "nota privada A"})
    client.post("/api/mestre/tasques", json={"classe": a, "conte": C})
    inf_b = client.get("/api/mestre/informe", params={"classe": b})
    assert [x["alumne"] for x in inf_b.json()["alumnes"]] == ["Biel"]
    assert "Aya" not in inf_b.text and "Carla" not in inf_b.text and "nota privada" not in inf_b.text
    assert client.get("/api/mestre/tasques", params={"classe": b}).json()["tasques"] == []
    assert client.get("/api/mestre/alumne", params={"alumne": "Aya", "classe": b}).status_code == 404
    assert client.get("/api/familia/informe", params={"alumne": "Aya", "classe": b}).status_code == 404
    assert client.get("/api/familia/informe", params={"alumne": "Biel", "classe": a}).status_code == 404
    # class codes match in any case and with spaces, but only that class
    assert client.get("/api/familia/informe", params={"alumne": "Aya", "classe": f" {a.lower()} "}).status_code == 200


def test_family_report_shows_one_child_and_no_teacher_data():
    c = _classe()
    _llegeix(c, "Aya")
    _llegeix(c, "Germà")
    client.post("/api/mestre/valoracio", json={"classe": c, "alumne": "Aya", "criteris": {"fluidesa": "NA"},
                                               "nota": "només per a la mestra"})
    j = client.get("/api/familia/informe", params={"alumne": "Aya", "classe": c})
    assert j.status_code == 200
    assert "Germà" not in j.text and "només per a la mestra" not in j.text and "valoracio" not in j.json()
    assert "alertes" not in j.json() and "classe_resum" not in j.json()


def test_family_needs_both_nickname_and_class():
    c = _classe()
    _llegeix(c, "Aya")
    assert client.get("/api/familia/informe", params={"alumne": "Aya", "classe": " "}).status_code == 404
    assert client.get("/api/familia/informe", params={"alumne": " ", "classe": c}).status_code == 404
    assert client.get("/api/familia/informe", params={"alumne": "Aya"}).status_code == 422
