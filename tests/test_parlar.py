"""Parlar: retell a tale to its character, answer its questions; ALIA's reply when valid, rules otherwise."""
import json

import pytest
from fastapi.testclient import TestClient

from app.core.models import Models, ModelBusy, ModelError
from app.core.models.mock import MockASR, MockLLM, MockMT, MockTTS
from app.domain import contes
from app.features.parlar import explica, respon
from app.main import app, ctx
from conftest import ScriptedLLM

client = TestClient(app)
C = "drac-petit"


def test_character_greets_with_the_tale():
    j = client.get(f"/api/parlar/{C}").json()
    assert j["personatge"] == {"id": "drac", "nom": "el drac"}
    assert "El drac petit" in j["salutacio"]
    assert j["escena"]["personatges"][0]["id"] == "drac"
    assert client.get("/api/parlar/no-existeix").status_code == 404


def test_flow_on_mock_rules():
    r = client.post("/api/parlar/explica", data={"conte": C, "text": "El drac vivia al bosc i estava trist."})
    j = r.json()
    assert r.status_code == 200 and j["via"] == "regles" and j["sentit"].startswith("El drac")
    assert "drac" in j["recordats"] and "bosc" in j["recordats"]
    ns = [q["n"] for q in j["preguntes"]]
    assert 2 <= len(ns) <= 3 and 3 in ns  # the castle was not told: asked first
    q = contes.conte(C)["preguntes"]
    ok = client.post("/api/parlar/respon", data={"conte": C, "pregunta": "3", "text": "del castell"}).json()
    assert ok["encert"] and ok["resposta"].startswith("Molt bé") and ok["escena"]["personatges"][0]["emocio"] == "content"
    ko = client.post("/api/parlar/respon", data={"conte": C, "pregunta": "1", "text": "estava content"}).json()
    assert not ko["encert"] and q[1]["opcions"][1] in ko["resposta"] and "malament" not in ko["resposta"]


def test_voice_goes_through_asr_and_errors():
    r = client.post("/api/parlar/explica", data={"conte": C}, files={"audio": ("v.webm", b"\x1aE\xdf\xa3", "audio/webm")})
    assert r.status_code == 200 and r.json()["sentit"]  # mock Whisper hears the tale's first sentence
    assert client.post("/api/parlar/explica", data={"conte": C}).status_code == 400
    assert client.post("/api/parlar/respon", data={"conte": C, "pregunta": "9", "text": "x"}).status_code == 404


def test_model_reply_used_when_valid():
    c = contes.conte(C)
    llm = ScriptedLLM({"parlar_explica": json.dumps({"resposta": "Quina història tan bonica!", "preguntes": [2, 0]}),
                       "parlar_respon": '{"encert": true, "resposta": "Sí! Vivia al bosc."}'})
    e = explica(llm, c, "un drac")
    assert e["via"] == "model" and e["resposta"] == "Quina història tan bonica!" and [q["n"] for q in e["preguntes"]] == [2, 0]
    r = respon(llm, c, 0, "a la selva")
    assert r == {**r, "via": "model", "encert": True, "resposta": "Sí! Vivia al bosc."}


def test_invalid_model_reply_falls_back_to_rules():
    c = contes.conte(C)
    llm = ScriptedLLM({"parlar_explica": json.dumps({"resposta": "x" * 500, "preguntes": [99, "a", True]}),
                       "parlar_respon": '{"encert": "potser", "resposta": "Hmm"}'})
    e = explica(llm, c, "El drac vivia al bosc.")
    assert e["via"] == "regles" and 2 <= len(e["preguntes"]) <= 3
    assert respon(llm, c, 0, "al bosc")["via"] == "regles"
    # Model picks bad questions but a fine reply: keep the reply, rules pick the questions.
    llm.answers["parlar_explica"] = '{"resposta": "Molt bé!", "preguntes": [7]}'
    e = explica(llm, c, "")
    assert e["resposta"] == "Molt bé!" and 2 <= len(e["preguntes"]) <= 3


def test_every_tale_has_a_character_and_questions():
    for t in contes.llista():
        j = client.get(f"/api/parlar/{t['id']}").json()
        assert j["personatge"]["id"] and j["salutacio"]


def _models(monkeypatch, **fallen):
    """Swap the app's models for mocks, some failing with the given exception."""
    m = Models(asr=MockASR(), llm=MockLLM(), mt=MockMT(), tts=MockTTS())
    for field in ("asr", "llm"):
        monkeypatch.setattr(ctx.models, field, getattr(m, field))
    for meth, exc in fallen.items():
        obj, name = {"transcribe": (m.asr, "transcribe"), "chat": (m.llm, "chat")}[meth]

        def boom(*a, _exc=exc, **k):
            raise _exc
        monkeypatch.setattr(obj, name, boom)
    return m


AUDIO = {"audio": ("v.webm", b"\x1aE\xdf\xa3", "audio/webm")}


@pytest.mark.parametrize("exc", [ModelError("down"), ModelBusy("busy", 429, 3), RuntimeError("bug")],
                         ids=["outage", "busy", "unexpected"])
def test_llm_outage_or_busy_falls_back_to_kind_rules(monkeypatch, exc):
    _models(monkeypatch, chat=exc)
    e = client.post("/api/parlar/explica", data={"conte": C, "text": "El drac vivia al bosc."})
    assert e.status_code == 200 and e.json()["via"] == "regles" and not e.json()["repeteix"]
    assert 2 <= len(e.json()["preguntes"]) <= 3 and e.json()["resposta"]
    r = client.post("/api/parlar/respon", data={"conte": C, "pregunta": "0", "text": "al bosc"})
    assert r.status_code == 200 and r.json()["via"] == "regles" and r.json()["resposta"].startswith("Molt bé")


@pytest.mark.parametrize("exc,paraula", [(ModelError("down"), "sentir"), (ModelBusy("busy", 503), "molts"),
                                         (ValueError("bad audio"), "sentir")], ids=["outage", "busy", "undecodable"])
def test_asr_failure_asks_again_kindly_on_the_same_step(monkeypatch, exc, paraula):
    _models(monkeypatch, transcribe=exc)
    for path, data in (("explica", {"conte": C}), ("respon", {"conte": C, "pregunta": "0"})):
        r = client.post(f"/api/parlar/{path}", data=data, files=AUDIO)
        j = r.json()
        assert r.status_code == 200 and j["repeteix"] and j["via"] == "regles" and j["sentit"] == ""
        assert paraula in j["resposta"] and "escriu" in j["resposta"].lower()
        assert j["escena"]["personatges"][0]["emocio"] == "sorpres"


def test_silent_answer_is_not_a_miss(monkeypatch):
    m = _models(monkeypatch)
    monkeypatch.setattr(m.asr, "transcribe", lambda *a, **k: "  ")
    j = client.post("/api/parlar/respon", data={"conte": C, "pregunta": "0"}, files=AUDIO).json()
    assert j["repeteix"] and "encert" not in j
    # A silent retelling still moves on: the character helps with questions.
    e = client.post("/api/parlar/explica", data={"conte": C}, files=AUDIO).json()
    assert not e["repeteix"] and e["preguntes"]
