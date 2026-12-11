"""Escriure: a story becomes scenes, by the model when it answers, by rules otherwise."""
import json

from fastapi.testclient import TestClient

from app.features.escriure import escenes
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)
STORY = "El drac vola per sobre del castell. La nena riu."


def test_rules_on_mock():
    j = client.post("/api/escriure/escenes", json={"text": STORY}).json()
    assert j["via"] == "regles" and len(j["escenes"]) == 2
    assert j["escenes"][0]["accions"][0]["desti"] == "castell"


def test_model_path_is_validated_and_gaps_use_rules():
    reply = {"escenes": [{"lloc": "castell", "personatges": [{"id": "drac", "emocio": "content"}, {"id": "unicorn"}],
                          "accions": [{"qui": "drac", "fa": "volar", "relacio": "sobre", "desti": "castell"}]}]}
    llm = ScriptedLLM({"escriure_escenes": json.dumps(reply)})
    j = escenes(llm, STORY)
    assert j["via"] == "model" and llm.calls == ["escriure_escenes"]
    assert j["escenes"][0]["personatges"] == [{"id": "drac", "emocio": "content"}]
    assert j["escenes"][1]["accions"][0]["fa"] == "riure"  # sentence 2 missing in the reply: rules


def test_empty_and_inappropriate_stories_are_refused():
    assert client.post("/api/escriure/escenes", json={"text": " "}).status_code == 400
    assert client.post("/api/escriure/escenes", json={"text": "El drac és un imbècil."}).status_code == 422
