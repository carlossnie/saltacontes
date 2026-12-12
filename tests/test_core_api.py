"""Shared endpoints and the LLM helper, end to end on mock models."""
from fastapi.testclient import TestClient

from app.core.llm import ask_json
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)


def test_estat_lists_models_and_features():
    j = client.get("/api/estat").json()
    assert j["models"]["llm"] == "mock"
    assert {"llegir", "escriure", "jocs", "mestre"} <= set(j["features"])
    # the phone app tells the adult what the laptop is missing (ffmpeg for phone audio, Tesseract for the photo)
    assert set(j["eines"]) == {"ffmpeg", "ocr"} and all(isinstance(v, bool) for v in j["eines"].values())


def test_asr_and_tts_on_mock():
    r = client.post("/api/transcriu", files={"audio": ("a.wav", b"RIFF....", "audio/wav")})
    assert r.status_code == 200 and r.json()["text"]
    r = client.post("/api/tts", json={"text": "Bon dia"})
    assert r.status_code == 200 and r.content.startswith(b"RIFF")


def test_ask_json_extracts_and_validates():
    task = "escriure_escenes"
    llm = ScriptedLLM({})
    assert ask_json(llm, task, "x") is None  # no scripted answer: mock fails -> None
    llm.answers[task] = 'Aquí tens:\n```json\n{"a": 1}\n```'
    assert ask_json(llm, task, "x", required=("a",)) == {"a": 1}
    assert ask_json(llm, task, "x", required=("b",)) is None
    llm.answers[task] = "no json here"
    assert ask_json(llm, task, "x") is None


def test_ask_json_closes_brackets_the_model_left_open():
    llm = ScriptedLLM({"escriure_escenes": '{"escenes": [{"lloc": "bosc", "t": "a}[\\"b"}]'})
    assert ask_json(llm, "escriure_escenes", "x", required=("escenes",)) == {"escenes": [{"lloc": "bosc", "t": 'a}[\"b'}]}
    llm.answers["escriure_escenes"] = '{"escenes": [{"lloc": "bo'  # cut inside a string: give up
    assert ask_json(llm, "escriure_escenes", "x") is None


def test_home_page_is_served():
    r = client.get("/")
    assert r.status_code == 200 and "<html" in r.text.lower()
