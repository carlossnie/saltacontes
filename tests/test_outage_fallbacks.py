"""Gateway outage drill: ModelError, ModelBusy (429/503), timeouts and garbage replies from every model piece must
end in a rule/glossary/silent fallback, never an unhandled 500 (product rule 2)."""
import json

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core import api
from app.core.context import Context
from app.core.llm import ask, ask_json
from app.core.models import ModelBusy, ModelError
from app.core.models.base import ASR, LLM, MT, TTS
from app.core.models.http_models import GatewayASR, GatewayTTS, OpenAICompatLLM, SalamandraTA
from app.domain.progres import PROGRES
from app.features import escriure, jocs, llegir, parlar
from app.main import ctx

STORY = "El drac vola per sobre del castell. La nena riu."
TALE = "drac-petit"
READING = {"conte": TALE, "frase": "0", "classe": "OUT324"}
ANSWER = {"conte": TALE, "pregunta": "0"}
AUDIO = {"audio": ("veu.wav", b"RIFF0000WAVE", "audio/wav")}
HINT = {"conte": TALE, "frase": 0, "text": "drac", "llengua": "es", "lliure": True}
INTERNAL = "private gateway detail"

FAILURES = {
    "error": lambda: ModelError(INTERNAL),
    "busy429": lambda: ModelBusy(INTERNAL, 429, 2.0),
    "busy503": lambda: ModelBusy(INTERNAL, 503, None),
    "timeout": lambda: ModelError("Temps d'espera esgotat"),
}


class Broken(LLM, MT, TTS, ASR):
    """One model piece that always fails (`exc`) or answers `reply`."""

    name = "broken"

    def __init__(self, exc=None, reply=None):
        self.exc, self.reply = exc, reply
        self.calls = 0

    def _go(self):
        self.calls += 1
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
def outage_app(monkeypatch, mock_models):
    monkeypatch.setenv("LLEGIR_PREVIEWS_PER_MIN", "0")
    monkeypatch.setattr(jocs, "TRADUIDES", {})
    monkeypatch.setattr(escriure, "DIBUIXOS", {})
    app = FastAPI()
    context = Context(ctx.settings, mock_models)
    for feature in (api, llegir, escriure, parlar, jocs):
        app.include_router(feature.router(context))
    return TestClient(app, raise_server_exceptions=False), mock_models


@pytest.fixture
def client(outage_app):
    return outage_app[0]


@pytest.fixture
def broken(monkeypatch, outage_app):
    def apply(exc=None, reply=None, pieces=("asr", "llm", "mt", "tts")):
        result = Broken(exc, reply)
        for p in pieces:
            monkeypatch.setattr(outage_app[1], p, result)
        return result
    return apply


GARBAGE = ["", "   ", "no json at all", "{", '{"escenes": "nope"}', '{"escenes": [null, 3, "x", {"text": 1}]}',
           '{"escenes": [{"personatges": [{"id": 5}], "accions": [{"qui": {}, "fa": []}]}]}',
           '[1,2]', '}{', None, 42,
           '{"escenes": [{"personatges": 12}]}', '{"escenes": [{"accions": true}]}',
           '{"escenes": ' + '[' * 1200 + '0' + ']' * 1200 + '}']


@pytest.mark.parametrize("kind", FAILURES)
def test_llm_helpers_return_none(kind):
    llm = Broken(FAILURES[kind])
    assert ask(llm, "escriure_escenes", "x") is None
    assert ask_json(llm, "escriure_escenes", "x", required=("escenes",)) is None


@pytest.mark.parametrize("reply", GARBAGE)
def test_ask_json_garbage(reply):
    out = ask_json(Broken(reply=reply), "escriure_escenes", "x", required=("escenes",))  # must not raise
    assert out is None or set(out) == {"escenes"}


@pytest.mark.parametrize("kind", FAILURES)
def test_escriure_scenes_and_drawing_survive(client, broken, kind):
    broken(FAILURES[kind])
    r = client.post("/api/escriure/escenes", json={"text": STORY})
    assert r.status_code == 200 and r.json()["via"] == "regles" and r.json()["escenes"]
    r = client.post("/api/escriure/dibuix", json={"paraula": f"gargot{kind}"})
    assert r.status_code == 200 and r.json()["svg"] is None


@pytest.mark.parametrize("reply", GARBAGE)
def test_escriure_garbage_llm(client, broken, reply):
    broken(reply=reply, pieces=("llm",))
    r = client.post("/api/escriure/escenes", json={"text": STORY})
    assert r.status_code == 200 and r.json()["via"] == "regles"
    assert [s["text"] for s in r.json()["escenes"]] == ["El drac vola per sobre del castell.", "La nena riu."]
    r = client.post("/api/escriure/dibuix", json={"paraula": "gargot"})
    assert r.status_code == 200 and r.json() == {"paraula": "gargot", "svg": None}


@pytest.fixture
def missing_urdu(monkeypatch):
    """Simulate a glossary gap even when all supported languages ship offline."""
    lookup = jocs.vocabulari.traduccio
    monkeypatch.setattr(jocs.vocabulari, "traduccio",
                        lambda word, lang: None if lang == "ur" else lookup(word, lang))


@pytest.mark.parametrize("kind", FAILURES)
def test_jocs_pinned_urdu_needs_no_model_during_outage(client, broken, kind):
    mt = broken(FAILURES[kind], pieces=("mt",))
    r = client.get("/api/jocs/vocabulari", params={"llengua": "ur"})
    assert r.status_code == 200
    words = {w["paraula"]: w["traduccio"] for w in r.json()["paraules"]}
    assert words["drac"] == "\u0688\u0631\u06cc\u06af\u0646"
    assert words["gat"] == "\u0628\u0644\u06cc"
    assert all(words.values()) and mt.calls == 0


@pytest.mark.parametrize("kind", FAILURES)
@pytest.mark.usefixtures("missing_urdu")
def test_jocs_translation_survives(client, broken, kind):
    mt = broken(FAILURES[kind], pieces=("mt",))
    jocs.TRADUIDES[("drac", "ur")] = "اژدہا"
    r = client.get("/api/jocs/vocabulari", params={"llengua": "ur"})
    assert r.status_code == 200
    words = {w["paraula"]: w["traduccio"] for w in r.json()["paraules"]}
    assert words["drac"] == "اژدہا" and words["gat"] is None
    assert mt.calls == 1
    pinned = client.get("/api/jocs/vocabulari", params={"llengua": "es"}).json()["paraules"]
    assert next(w for w in pinned if w["paraula"] == "drac")["traduccio"] == "dragón"
    questions = client.get(f"/api/jocs/preguntes/{TALE}")
    assert questions.status_code == 200 and questions.json()["preguntes"][0]["opcions"]
    answer = client.post("/api/jocs/resposta", json={**ANSWER, "opcio": 0, "classe": "OUT324J"})
    assert answer.status_code == 200 and answer.json() == {"correcta": True, "solucio": 0}
    game = client.post("/api/jocs/partida", json={"joc": "pont", "classe": "OUT324J"})
    assert game.status_code == 200 and game.json() == {"ok": True}
    review = client.get("/api/jocs/repas", params={"classe": "OUT324J"})
    assert review.status_code == 200 and review.json() == {"consultades": [], "encallades": []}
    assert mt.calls == 1
    broken(reply="بلی", pieces=("mt",))
    recovered = client.get("/api/jocs/vocabulari", params={"llengua": "ur"}).json()["paraules"]
    assert next(w for w in recovered if w["paraula"] == "gat")["traduccio"] == "بلی"


@pytest.mark.parametrize("reply", [None, "", "  "])
@pytest.mark.usefixtures("missing_urdu")
def test_blank_translation_uses_glossary_or_null(client, broken, reply):
    broken(reply=reply, pieces=("mt",))
    r = client.post("/api/llegir/pista", json=HINT)
    assert r.status_code == 200 and r.json() == {"via": "glossari", "traduccio": "dragón"}
    r = client.get("/api/jocs/vocabulari", params={"llengua": "ur"})
    assert r.status_code == 200 and len(r.json()["paraules"]) >= 30
    assert all(w["traduccio"] is None for w in r.json()["paraules"])


@pytest.mark.parametrize("kind", FAILURES)
def test_shared_audio_endpoints(client, broken, kind):
    broken(FAILURES[kind])
    r = client.post("/api/transcriu", files={"audio": ("v.wav", b"RIFF0000WAVE", "audio/wav")})
    assert r.status_code == 503 and "escriure" in r.json()["error"] and INTERNAL not in r.text
    r = client.post("/api/tts", json={"text": "Hola"})
    assert r.status_code == 503 and set(r.json()) == {"detail"} and INTERNAL not in r.text


@pytest.mark.parametrize("kind", FAILURES)
def test_hint_and_parlar_survive(client, broken, kind):
    broken(FAILURES[kind])
    pista = client.post("/api/llegir/pista", json=HINT)
    assert pista.status_code == 200 and pista.json() == {"via": "glossari", "traduccio": "dragón"}
    r = client.post("/api/parlar/explica", data={"conte": "drac-petit", "text": "El drac vivia al bosc."})
    assert r.status_code == 200 and r.json()["via"] == "regles"
    r = client.post("/api/parlar/respon", data={**ANSWER, "text": "al bosc"})
    assert r.status_code == 200 and r.json()["via"] == "regles" and r.json()["encert"] is True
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


@pytest.mark.parametrize("kind", FAILURES)
def test_reading_failures_keep_the_child_on_the_same_sentence(client, broken, kind):
    broken(FAILURES[kind], pieces=("asr",))
    reading = {**READING, "alumne": f"fallada-{kind}"}
    final = client.post("/api/llegir/intent", files=AUDIO, data=reading)
    assert final.status_code == 503 and "escriure" in final.json()["error"]
    assert "Retry-After" not in final.headers and INTERNAL not in final.text
    preview = client.post("/api/llegir/segueix", files=AUDIO, data=reading)
    if kind in ("busy429", "busy503"):
        code, delay = (429, 2) if kind == "busy429" else (503, 3)
        assert preview.status_code == code and preview.headers["Retry-After"] == str(delay)
        assert preview.json()["ocupat"] and preview.json()["retry_after"] == delay
    else:
        assert preview.status_code == 503 and set(preview.json()) == {"error"}
        assert "Retry-After" not in preview.headers
    assert INTERNAL not in preview.text and PROGRES.busca(reading["classe"], reading["alumne"]) is None
    sentence = client.get(f"/api/llegir/contes/{TALE}").json()["frases"][0]["text"]
    typed = client.post("/api/llegir/intent", data={**reading, "text": sentence})
    assert typed.status_code == 200 and typed.json()["llegida"] and typed.json()["escena"]


@pytest.mark.parametrize("reply", ["not JSON", '{"encert": "true", "resposta": "Contingut del model"}',
                                   '{"encert": true, "resposta": "  "}',
                                   r'{"encert": true, "resposta": "\ud800"}'])
def test_spoken_answer_uses_the_pinned_solution_on_malformed_feedback(client, broken, reply):
    broken(reply=reply, pieces=("llm",))
    r = client.post("/api/parlar/respon", data={**ANSWER, "text": "a la lluna"})
    assert r.status_code == 200
    answer = r.json()
    assert answer["via"] == "regles" and not answer["encert"] and not answer["repeteix"]
    assert answer["solucio"] == "Al bosc" and answer["solucio"] in answer["resposta"]


def test_hallucinated_scene_matches_the_rule_scene(client, broken):
    expected = client.post("/api/escriure/escenes", json={"text": STORY}).json()
    broken(reply=json.dumps({"escenes": [
        {"lloc": "bosc", "personatges": [{"id": "drac", "emocio": "trist"}, {"id": "unicorn"}],
         "accions": [{"qui": "drac", "fa": "volar", "desti": "lluna"}, {"qui": "drac", "fa": "saltar"}]},
        {"lloc": "planeta", "personatges": [{"id": "gegant"}]},
    ]}), pieces=("llm",))
    r = client.post("/api/escriure/escenes", json={"text": STORY})
    assert r.status_code == 200 and r.json() == expected


@pytest.mark.parametrize("path,form", [
    ("/api/transcriu", None), ("/api/llegir/intent", READING), ("/api/llegir/segueix", READING),
    ("/api/llegir/practica", {**READING, "paraula_idx": "0"}),
    ("/api/parlar/explica", {"conte": TALE}), ("/api/parlar/respon", ANSWER),
])
def test_empty_and_oversized_audio_is_rejected_before_asr(client, broken, path, form):
    asr = broken(FAILURES["error"], pieces=("asr",))
    for data, code in ((b"", 400), (b"a" * (api.MAX_AUDIO + 1), 413)):
        r = client.post(path, data=form, files={"audio": ("veu.wav", data, "audio/wav")})
        assert r.status_code == code and set(r.json()) == {"detail"}
    assert asr.calls == 0


@pytest.mark.parametrize("path,form", [
    ("/api/llegir/intent", READING), ("/api/llegir/segueix", READING), ("/api/parlar/respon", ANSWER),
])
def test_blank_typed_answer_is_rejected(client, broken, path, form):
    model = broken(FAILURES["error"])
    r = client.post(path, data={**form, "text": "  "})
    assert r.status_code == 400 and set(r.json()) == {"detail"} and model.calls == 0


def test_oversized_reading_duration_is_rejected_before_asr(client, broken):
    asr = broken(FAILURES["error"], pieces=("asr",))
    r = client.post("/api/llegir/intent", data={**READING, "durada_ms": "9" * 400}, files=AUDIO)
    assert r.status_code == 400 and set(r.json()) == {"detail"} and asr.calls == 0


@pytest.mark.parametrize("path,body", [
    ("/api/llegir/pista", HINT), ("/api/escriure/escenes", {"text": STORY}),
    ("/api/escriure/dibuix", {"paraula": "gargot"}), ("/api/tts", {"text": "Hola"}),
])
def test_blank_json_text_is_rejected_before_model_call(client, broken, path, body):
    model = broken(FAILURES["error"])
    field = "paraula" if "paraula" in body else "text"
    r = client.post(path, json={**body, field: "  "})
    assert r.status_code == 400 and set(r.json()) == {"detail"} and model.calls == 0


def test_oversized_text_is_bounded_or_rejected(client, monkeypatch, outage_app):
    spoken = []
    tts = outage_app[1].tts
    synthesize = tts.synthesize

    def record(text, **kwargs):
        spoken.append(text)
        return synthesize(text, **kwargs)

    monkeypatch.setattr(tts, "synthesize", record)
    assert client.post("/api/tts", json={"text": "a" * 2200}).status_code == 200
    assert spoken == ["a" * 2000]
    for path in ("intent", "segueix"):
        r = client.post(f"/api/llegir/{path}", data={**READING, "text": "a" * 550})
        assert r.status_code == 200 and r.json()["sentit"] == "a" * 500
    r = client.post("/api/parlar/respon", data={**ANSWER, "text": "a" * 1200})
    assert r.status_code == 200 and r.json()["sentit"] == "a" * 1000 and r.json()["via"] == "regles"
    r = client.post("/api/escriure/dibuix", json={"paraula": "a" * 80})
    assert r.status_code == 200 and r.json() == {"paraula": "a" * 40, "svg": None}
    r = client.post("/api/escriure/escenes", json={"text": "El drac vola." + " " * 2000 + "La nena riu."})
    assert r.status_code == 200 and [s["text"] for s in r.json()["escenes"]] == ["El drac vola."]
    assert client.post("/api/llegir/pista", json={**HINT, "text": "a" * 550}).status_code == 400
    assert client.get("/api/jocs/vocabulari", params={"llengua": "a" * 250}).json()["llengua"] == "es"


@pytest.mark.parametrize("fault", ["rate-limit", "invalid-retry-after", "timeout", "wrong-content-type", "invalid-text"])
@pytest.mark.usefixtures("missing_urdu")
def test_real_model_adapters_fall_back_on_gateway_faults(outage_app, monkeypatch, caplog, fault):
    client, models = outage_app
    url = "https://gateway.test/v1"
    models.asr = GatewayASR(url, "whisper")
    models.llm = OpenAICompatLLM(url, "alia")
    models.mt = SalamandraTA(url, "salamandra")
    models.tts = GatewayTTS(url, "matxa")

    def post(url, **kwargs):
        if fault == "timeout":
            raise httpx.ReadTimeout(INTERNAL)
        if fault == "wrong-content-type":
            return httpx.Response(200, json={"choices": [{"message": {"content": ["unexpected"]}}]})
        if fault == "invalid-text":
            return httpx.Response(200, content=br'{"text":"\ud800","choices":[{"message":{"content":"\ud800"}}]}')
        retry = "7" if fault == "rate-limit" else "NaN"
        return httpx.Response(429, text=INTERNAL, headers={"Retry-After": retry})

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr("app.core.models.http_models.time.sleep", lambda _: None)
    with caplog.at_level("INFO"):
        preview = client.post("/api/llegir/segueix", data=READING, files=AUDIO)
        scenes = client.post("/api/escriure/escenes", json={"text": STORY})
        hint = client.post("/api/llegir/pista", json=HINT)
        voice = client.post("/api/tts", json={"text": "Hola", "veu": "²"})
        games = client.get("/api/jocs/vocabulari", params={"llengua": "ur"})
    if fault in ("rate-limit", "invalid-retry-after"):
        assert preview.status_code == 429 and preview.headers["Retry-After"] == ("7" if fault == "rate-limit" else "3")
    else:
        assert preview.status_code == 503 and "Retry-After" not in preview.headers
    assert scenes.status_code == 200 and scenes.json()["via"] == "regles"
    assert hint.status_code == 200 and hint.json() == {"via": "glossari", "traduccio": "dragón"}
    assert voice.status_code == 503 and set(voice.json()) == {"detail"}
    assert games.status_code == 200 and all(w["traduccio"] is None for w in games.json()["paraules"])
    assert all(INTERNAL not in r.text for r in (preview, scenes, hint, voice, games))
    assert INTERNAL not in caplog.text
