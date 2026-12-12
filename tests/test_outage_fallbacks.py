"""Gateway outage drill: ModelError, ModelBusy (429/503), timeouts and garbage replies from every model piece must
end in a rule/glossary/silent fallback, never an unhandled 500 (product rule 2)."""
import pytest
from fastapi.testclient import TestClient

from app.core.llm import ask, ask_json
from app.core.models import ModelBusy, ModelError
from app.core.models.base import ASR, LLM, MT, TTS
from app.main import app, ctx
from app.features import jocs

client = TestClient(app, raise_server_exceptions=False)
STORY = "El drac vola per sobre del castell. La nena riu."

FAILURES = {
    "error": lambda: ModelError("gateway down"),
    "busy429": lambda: ModelBusy("429", 429, 2.0),
    "busy503": lambda: ModelBusy("503", 503, None),
    "timeout": lambda: ModelError("Temps d'espera esgotat"),
}


class Broken(LLM, MT, TTS, ASR):
    """One model piece that always fails (`exc`) or answers `reply`."""

    name = "broken"

    def __init__(self, exc=None, reply=None):
        self.exc, self.reply = exc, reply

    def _go(self):
        if self.exc:
            raise self.exc()
        return self.reply

    def chat(self, messages, **kw):
        return self._go()

    def translate(self, text, src, tgt):
        return self._go()

    def synthesize(self, text, accent="central", voice=None):
        return self._go()

    def transcribe(self, data, mime="audio/wav"):
        return self._go()


@pytest.fixture
def broken(monkeypatch):
    def apply(exc=None, reply=None, pieces=("asr", "llm", "mt", "tts")):
        for p in pieces:
            monkeypatch.setattr(ctx.models, p, Broken(exc, reply))
    jocs.TRADUIDES.clear()
    return apply


GARBAGE = ["", "   ", "no json at all", "{", '{"escenes": "nope"}', '{"escenes": [null, 3, "x", {"text": 1}]}',
           '{"escenes": [{"personatges": [{"id": 5}], "accions": [{"qui": {}, "fa": []}]}]}', "[1,2]", "}{", None]


@pytest.mark.parametrize("kind", FAILURES)
def test_llm_helpers_return_none(kind):
    llm = Broken(FAILURES[kind])
    assert ask(llm, "escriure_escenes", "x") is None
    assert ask_json(llm, "escriure_escenes", "x", required=("escenes",)) is None


@pytest.mark.parametrize("reply", GARBAGE)
def test_ask_json_garbage(reply):
    out = ask_json(Broken(reply=reply), "escriure_escenes", "x", required=("escenes",))  # must not raise
    assert out is None or "escenes" in out


@pytest.mark.parametrize("kind", FAILURES)
def test_escriure_scenes_and_drawing_survive(broken, kind):
    broken(FAILURES[kind])
    r = client.post("/api/escriure/escenes", json={"text": STORY})
    assert r.status_code == 200 and r.json()["via"] == "regles" and r.json()["escenes"]
    r = client.post("/api/escriure/dibuix", json={"paraula": f"gargot{kind}"})
    assert r.status_code == 200 and r.json()["svg"] is None


@pytest.mark.parametrize("reply", GARBAGE)
def test_escriure_garbage_llm(broken, reply):
    broken(reply=reply)
    r = client.post("/api/escriure/escenes", json={"text": STORY})
    assert r.status_code == 200 and r.json()["escenes"]
    r = client.post("/api/escriure/dibuix", json={"paraula": f"mutant{abs(hash(str(reply)))}"})
    assert r.status_code == 200 and r.json()["svg"] is None


@pytest.mark.parametrize("kind", FAILURES)
def test_jocs_translation_survives(broken, kind):
    broken(FAILURES[kind])
    r = client.get("/api/jocs/vocabulari", params={"llengua": "ur"})
    assert r.status_code == 200 and r.json()["paraules"]
    assert client.get("/api/jocs/vocabulari", params={"llengua": "es"}).status_code == 200
    assert client.get("/api/jocs/repas").status_code == 200


@pytest.mark.parametrize("reply", GARBAGE)
def test_jocs_translation_garbage(broken, reply):
    broken(reply=reply)
    r = client.get("/api/jocs/vocabulari", params={"llengua": "ur"})
    assert r.status_code == 200 and r.json()["paraules"]


@pytest.mark.parametrize("kind", FAILURES)
def test_shared_audio_endpoints(broken, kind):
    broken(FAILURES[kind])
    r = client.post("/api/transcriu", files={"audio": ("v.wav", b"RIFF0000WAVE", "audio/wav")})
    assert r.status_code == 503 and r.json()["error"]
    r = client.post("/api/tts", json={"text": "Hola"})
    assert r.status_code == 503


@pytest.mark.parametrize("kind", FAILURES)
def test_hint_and_parlar_survive(broken, kind):
    broken(FAILURES[kind])
    pista = client.post("/api/llegir/pista", json={"conte": "drac-petit", "frase": 0, "text": "drac",
                                                    "alumne": f"o{kind}", "classe": "OUT1"})
    assert pista.status_code == 200
    r = client.post("/api/parlar/explica", data={"conte": "drac-petit", "text": "El drac vivia al bosc."})
    assert r.status_code == 200 and r.json()["via"] == "regles"
    r = client.post("/api/parlar/respon", data={"conte": "drac-petit", "pregunta": "0", "text": "al bosc"})
    assert r.status_code == 200
    for path, data in (("explica", {"conte": "drac-petit"}),
                       ("respon", {"conte": "drac-petit", "pregunta": "0"})):
        r = client.post(f"/api/parlar/{path}", data=data,
                        files={"audio": ("v.webm", b"\x1aE\xdf\xa3", "audio/webm")})
        reply = r.json()
        assert r.status_code == 200 and reply["repeteix"] is True
        assert reply["sentit"] == "" and reply["via"] == "regles"
        assert "escriu" in reply["resposta"].lower()
        assert reply["emocio"] == "sorpres" and reply["escena"]
        assert "preguntes" not in reply and "encert" not in reply
