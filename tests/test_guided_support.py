from fastapi.testclient import TestClient

from app.domain.alineacio import alinea, segueix
from app.domain.progres import PROGRES
from app.main import app


def test_order_repetition_and_no_double_credit():
    assert alinea("casa casa", "cosa")["encerts"] == 1
    assert alinea("gat gos", "gos gat")["encerts"] == 1
    assert segueix("la nena la mira", "la")["actual"] == 1
    assert segueix("la nena juga", "la la ne nena")["actual"] == 2
    assert segueix("la nena juga", "")["actual"] == 0


def test_split_join_and_spelling_are_approximate_in_both_paths():
    # "l escola" (Whisper dropping the apostrophe) is an exact reading since #386: see test_alineacio_catala.py
    for expected, heard in [("cotxe", "coche"), ("viu", "biu"),
                            ("el gat", "elgat"), ("papallona", "papa llona")]:
        final = alinea(expected, heard)
        live = segueix(expected, heard)
        assert live["acabada"] and live["paraules"] == final["paraules"]
        assert all(w["estat"] == "aprox" for w in final["paraules"])


def test_support_keeps_word_evidence():
    assert not alinea("El gat salta", "El gat")["assistida"]
    assert alinea("El gat salta", "El gat", suport="flexible")["assistida"]
    for txt in ["", "el", "el al", "hola bon dia"]:
        r = alinea("el gat al bosc", txt, suport="acompanyat")
        assert not r["llegida"] and not r["assistida"]


def test_assisted_scene_is_not_recorded_as_independent_reading():
    client = TestClient(app)
    data = dict(conte="el-gat-al-bosc", frase=0, classe="suport102", alumne="Prova",
                text="el gat camina", suport="acompanyat")
    r = client.post("/api/llegir/intent", data=data).json()
    assert r["assistida"] and not r["llegida"] and r["escena"]
    a = PROGRES.alumne("suport102", "Prova").resum()
    assert a["avancos_assistits"] == 1 and a["frases_llegides"] == a["pagines_llegides"] == 0
    assert a["precisio"] == 0.6 and a["paraules_encertades"] == 3
    client.post("/api/llegir/intent", data={**data, "text": "El gat kamina al bosc"})
    assert PROGRES.alumne("suport102", "Prova").resum()["paraules_aproximades"] == 1
