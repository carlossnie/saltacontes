"""Escriure: a story becomes scenes, by the model when it answers, by rules otherwise."""
import json

from fastapi.testclient import TestClient

from app.domain.escena import regles
from app.features.escriure import escenes
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)
STORY = "El drac vola per sobre del castell. La nena riu."


def test_rules_on_mock():
    j = client.post("/api/escriure/escenes", json={"text": STORY}).json()
    assert j["via"] == "regles" and len(j["escenes"]) == 2
    assert j["escenes"][0]["accions"][0]["desti"] == "castell"


def test_model_path_drops_what_the_sentence_does_not_say_and_gaps_use_rules():
    reply = {"escenes": [{"lloc": "castell", "personatges": [{"id": "drac", "emocio": "content"}, {"id": "unicorn"}],
                          "accions": [{"qui": "drac", "fa": "volar", "relacio": "sobre", "desti": "castell"}]}]}
    llm = ScriptedLLM({"escriure_escenes": json.dumps(reply)})
    j = escenes(llm, STORY)
    assert j["via"] == "model" and llm.calls == ["escriure_escenes"]
    assert j["escenes"][0]["personatges"] == [{"id": "drac", "emocio": None}]  # "content" is not in the sentence
    assert j["escenes"][1]["accions"][0]["fa"] == "riure"  # sentence 2 missing in the reply: rules


def test_live_alia_inventions_fall_back_to_rules():
    # ALIA's real reply on 11 Dec: a forest nobody named, the dog in sentence 1, a cat sleeping in no sentence.
    story = "El gat s'enfila a l'arbre i després salta dins la casa. El gos el mira espantat."
    reply = '{"escenes": [{"lloc": "bosc", "personatges": [{"id": "gat", "emocio": null}, {"id": "gos", "emocio": "espantat"}], "accions": [{"qui": "gat", "fa": "saltar", "relacio": null, "desti": null}, {"qui": "gos", "fa": "mirar", "relacio": null, "desti": null}]}, {"lloc": "casa", "personatges": [{"id": "gat", "emocio": null}], "accions": [{"qui": "gat", "fa": "dormir", "relacio": null, "desti": null}]}]'
    j = escenes(ScriptedLLM({"escriure_escenes": reply}), story)
    e1, e2 = j["escenes"]
    assert j["via"] == "regles"
    assert e1["lloc"] == "casa" and [p["id"] for p in e1["personatges"]] == ["gat"]
    assert e1["accions"] == [{"qui": "gat", "fa": "saltar", "relacio": "dins", "desti": "casa"}]
    assert e2["personatges"] == [{"id": "gos", "emocio": "espantat"}] and e2["accions"][0]["fa"] == "mirar"
    assert "dormir" not in json.dumps(j)


def test_model_wins_when_it_covers_the_rules_with_better_structure():
    story = "Al castell, el drac mira la princesa i plora."  # rules make the princess cry; the dragon does
    reply = {"escenes": [{"lloc": "castell", "personatges": [{"id": "drac", "emocio": None}, {"id": "princesa", "emocio": None}],
                          "accions": [{"qui": "drac", "fa": "mirar", "relacio": None, "desti": "princesa"},
                                      {"qui": "drac", "fa": "plorar", "relacio": None, "desti": None}]}]}
    j = escenes(ScriptedLLM({"escriure_escenes": json.dumps(reply)}), story)
    assert j["via"] == "model" and j["escenes"][0]["accions"][1]["qui"] == "drac"


def test_model_that_drops_an_action_loses_to_rules():
    # Seen live: "they both run" came back as only the girl running.
    reply = {"escenes": [{"lloc": "riu", "personatges": [{"id": "nena", "emocio": None}, {"id": "gos", "emocio": None}],
                          "accions": [{"qui": "nena", "fa": "correr", "relacio": "cap_a", "desti": "riu"}]}]}
    j = escenes(ScriptedLLM({"escriure_escenes": json.dumps(reply)}), "La nena i el gos corren cap al riu.")
    assert j["via"] == "regles"
    assert j["escenes"][0]["accions"] == [{"qui": q, "fa": "correr", "relacio": "cap_a", "desti": "riu"} for q in ("nena", "gos")]


def test_model_that_drops_a_target_loses_to_rules():
    # Seen live: "per sobre del castell" came back with no target (the castle was still the place).
    reply = {"escenes": [{"lloc": "castell", "personatges": [{"id": "drac", "emocio": None}],
                          "accions": [{"qui": "drac", "fa": "volar", "relacio": "sobre", "desti": None}]}]}
    j = escenes(ScriptedLLM({"escriure_escenes": json.dumps(reply)}), "El drac vola per sobre del castell.")
    assert j["via"] == "regles" and j["escenes"][0]["accions"][0]["desti"] == "castell"


def test_cap_al_is_a_relation():
    (e,), _ = regles("El gat corre cap al castell.")
    assert e["accions"] == [{"qui": "gat", "fa": "correr", "relacio": "cap_a", "desti": "castell"}]


def test_empty_and_inappropriate_stories_are_refused():
    assert client.post("/api/escriure/escenes", json={"text": " "}).status_code == 400
    assert client.post("/api/escriure/escenes", json={"text": "El drac és un imbècil."}).status_code == 422
