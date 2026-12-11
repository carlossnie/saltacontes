"""The example feature and the shared endpoints, end to end on mock models."""
from fastapi.testclient import TestClient

from app.core.llm import ask_json
from app.features.exemple import respon
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)


def test_estat_lists_models_and_features():
    j = client.get("/api/estat").json()
    assert j["models"]["llm"] == "mock"
    assert "exemple" in j["features"]


def test_question_falls_back_to_rules_on_mock():
    j = client.post("/api/exemple/pregunta", json={"text": "Hola"}).json()
    assert j["via"] == "regles" and "Hola" in j["resposta"]


def test_model_path_with_scripted_llm():
    llm = ScriptedLLM({"exemple_resposta": "Bon dia!"})
    assert respon(llm, "Hola") == {"resposta": "Bon dia!", "via": "model"}
    assert llm.calls == ["exemple_resposta"]


def test_empty_question_is_refused():
    assert client.post("/api/exemple/pregunta", json={"text": "  "}).status_code == 400


def test_asr_and_tts_on_mock():
    r = client.post("/api/transcriu", files={"audio": ("a.wav", b"RIFF....", "audio/wav")})
    assert r.status_code == 200 and r.json()["text"]
    r = client.post("/api/tts", json={"text": "Bon dia"})
    assert r.status_code == 200 and r.content.startswith(b"RIFF")


def test_ask_json_extracts_and_validates():
    llm = ScriptedLLM({"t": 'Aquí tens:\n```json\n{"a": 1, "b": 2}\n```'})
    assert ask_json(llm, "exemple_resposta", "x") is None  # task without a scripted answer: mock fails -> None
    llm.answers["exemple_resposta"] = '{"a": 1}'
    assert ask_json(llm, "exemple_resposta", "x", required=("a",)) == {"a": 1}
    assert ask_json(llm, "exemple_resposta", "x", required=("b",)) is None
    llm.answers["exemple_resposta"] = "no json here"
    assert ask_json(llm, "exemple_resposta", "x") is None


def test_home_page_is_served():
    r = client.get("/")
    assert r.status_code == 200 and "<html" in r.text.lower()
