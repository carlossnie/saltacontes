"""M1 reading accuracy: live previews (`segueix`) never reach the teacher report; only the final `intent` does."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
C = "drac-petit"
FRASE = 0
TEXT = "Hi havia una vegada un drac petit que vivia al bosc."
PARCIALS = ["hi havia", "hi havia una", "hi havia una vegada un", "hi havia una vegada un", "hi havia hi havia una"]
DURADA_MS = 6000


def _classe():
    return "T" + uuid.uuid4().hex[:8].upper()


def _segueix(text, frase=FRASE, alumne="Aya", classe=None):
    data = {"conte": C, "frase": str(frase), "text": text}
    if alumne:
        data["alumne"] = alumne
    if classe:
        data["classe"] = classe
    r = client.post("/api/llegir/segueix", data=data)
    assert r.status_code == 200
    return r.json()


def _intent(text, alumne, classe, frase=FRASE, durada=DURADA_MS):
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": str(frase), "text": text, "alumne": alumne,
                                                "classe": classe, "durada_ms": str(durada)})
    assert r.status_code == 200
    return r.json()


def _alumne(alumne, classe):
    r = client.get("/api/mestre/alumne", params={"alumne": alumne, "classe": classe})
    return r


def _informe(classe):
    return client.get("/api/mestre/informe", params={"classe": classe}).json()


def test_previews_alone_create_no_pupil_and_no_report():
    classe = _classe()
    for t in PARCIALS + [TEXT]:
        j = _segueix(t, alumne="Aya", classe=classe)
        assert "ppm" not in j
    assert _alumne("Aya", classe).status_code == 404
    assert _informe(classe)["alumnes"] == []


def test_previews_then_final_equal_final_only_control():
    classe = _classe()
    for t in PARCIALS + [TEXT, "hi havia una vegada"]:
        _segueix(t, alumne="Aya", classe=classe)
    fin = _intent(TEXT, "Aya", classe)
    _intent(TEXT, "Control", classe)
    a, c = _alumne("Aya", classe).json(), _alumne("Control", classe).json()
    assert fin["llegida"] and fin["encerts"] == fin["total"]
    assert a["intents"] == c["intents"] == 1
    assert a["frases_llegides"] == c["frases_llegides"] == 1
    assert a["encallades"] == c["encallades"] == []
    for k in ("ppm", "ppm_global", "precisio", "paraules_encertades", "temps_s", "pagines_llegides"):
        assert a[k] == c[k], k
    assert a["precisio"] == 1.0 and a["temps_s"] == DURADA_MS / 1000
    assert a["paraules_encertades"] == fin["total"]
    assert a["ppm"] == fin["ppm"] == a["ppm_global"]


def test_abandoned_preview_leaves_no_trace():
    classe = _classe()
    _segueix("hi havia una", alumne="Nou", classe=classe)
    _segueix("hi havia una vegada", alumne="Nou", classe=classe)  # child lets go, never sends the final reading
    assert _alumne("Nou", classe).status_code == 404
    _intent(TEXT, "Control", classe)
    informe = _informe(classe)
    assert [x["alumne"] for x in informe["alumnes"]] == ["Control"]
    assert informe["classe_resum"]["alumnes"] == 1


def test_abandoned_preview_on_existing_pupil_changes_nothing():
    classe = _classe()
    _intent(TEXT, "Aya", classe)
    abans = _alumne("Aya", classe).json()
    for t in PARCIALS:
        _segueix(t, alumne="Aya", classe=classe)
    assert _alumne("Aya", classe).json() == abans


@pytest.mark.parametrize("previsualitzacions", [["hi havia una vegada un drac petit que vivia al bosc"],
                                                ["hi havia", "hi havia una vegada un drac"]])
def test_wrong_final_reading_decides_accuracy_not_the_complete_preview(previsualitzacions):
    classe = _classe()
    for t in previsualitzacions:
        _segueix(t, alumne="Aya", classe=classe)
    fin = _intent("el gat", "Aya", classe)
    _intent("el gat", "Control", classe)
    a, c = _alumne("Aya", classe).json(), _alumne("Control", classe).json()
    assert not fin["llegida"] and fin["escena"] is None
    assert a["frases_llegides"] == 0 and a["pagines_llegides"] == 0
    assert a["intents"] == 1
    assert a["precisio"] < 0.5
    assert a["paraules_encertades"] == fin["encerts"]
    assert a["encallades"], "missed words come from the final reading only"
    for k in ("ppm", "ppm_global", "precisio", "paraules_encertades", "temps_s", "encallades", "frases_llegides"):
        assert a[k] == c[k], k


def test_partial_final_counts_only_its_own_missed_words():
    classe = _classe()
    for t in PARCIALS + [TEXT]:  # a perfect preview must not hide the final's misses
        _segueix(t, alumne="Aya", classe=classe)
    parcial = "hi havia una vegada un drac"
    fin = _intent(parcial, "Aya", classe)
    _intent(parcial, "Control", classe)
    a, c = _alumne("Aya", classe).json(), _alumne("Control", classe).json()
    assert a["precisio"] == c["precisio"] == round(fin["encerts"] / fin["total"], 2) < 1.0
    assert a["encallades"] == c["encallades"] and "bosc" in a["encallades"]
    assert a["ppm"] == c["ppm"] and a["paraules_encertades"] == fin["encerts"]


def test_previews_interleaved_with_finals_do_not_add_attempts():
    classe = _classe()
    for frase in (0, 1):
        for t in PARCIALS:
            _segueix(t, frase=frase, alumne="Aya", classe=classe)
    _intent(TEXT, "Aya", classe)
    for t in PARCIALS:
        _segueix(t, alumne="Aya", classe=classe)
    a = _alumne("Aya", classe).json()
    assert a["intents"] == 1 and a["frases_llegides"] == 1
    assert _informe(classe)["classe_resum"]["alumnes"] == 1
