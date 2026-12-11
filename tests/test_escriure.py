"""Escriure: a story becomes scenes, by the model when it answers, by rules otherwise."""
import json

import pytest
from fastapi.testclient import TestClient

from app.domain.escena import regles
from app.features.escriure import escenes
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)
STORY = "El drac vola per sobre del castell. La nena riu."


def action(actor, verb, relation=None, target=None):
    return {"qui": actor, "fa": verb, "relacio": relation, "desti": target}


def scene(sentence, place, characters, *actions):
    return {"text": sentence, "lloc": place,
            "personatges": [{"id": actor, "emocio": emotion} for actor, emotion in characters],
            "accions": list(actions)}


# The expected scenes are pinned alongside the sentences, independently of the parser and catalogue.
PINNED_STORIES = [
    pytest.param([
        scene("El drac vola per sobre del castell.", "castell", [("drac", None)],
              action("drac", "volar", "sobre", "castell")),
        scene("La princesa riu.", "castell", [("princesa", None)], action("princesa", "riure")),
    ], id="dragon-over-castle"),
    pytest.param([
        scene("La nena i el gos corren cap al riu.", "riu", [("nena", None), ("gos", None)],
              action("nena", "correr", "cap_a", "riu"), action("gos", "correr", "cap_a", "riu")),
        scene("El gos neda.", "riu", [("gos", None)], action("gos", "nedar")),
    ], id="shared-action"),
    pytest.param([
        scene("El gat mira el gos.", None, [("gat", None), ("gos", None)], action("gat", "mirar", target="gos")),
        scene("El gos salta dins la casa.", "casa", [("gos", None)], action("gos", "saltar", "dins", "casa")),
    ], id="character-target"),
    pytest.param([
        scene("La nena està trista a l'escola.", "escola", [("nena", "trist")]),
        scene("La nena abraça el gos.", "escola", [("nena", None), ("gos", None)],
              action("nena", "abracar", target="gos")),
    ], id="emotion-and-accent"),
    pytest.param([
        scene("Al bosc, el conillet passeja.", "bosc", [("conill", None)], action("conill", "caminar")),
        scene("Després va saltar.", "bosc", [("conill", None)], action("conill", "saltar")),
    ], id="implicit-subject"),
    pytest.param([
        scene("El peix neda al mar.", "mar", [("peix", None)], action("peix", "nedar")),
        scene("A la platja, el nen canta.", "platja", [("nen", None)], action("nen", "cantar")),
    ], id="place-change"),
    pytest.param([
        scene("L'ocellet canta i vola.", None, [("ocell", None)],
              action("ocell", "cantar"), action("ocell", "volar")),
        scene("Els ocells arriben al bosc.", "bosc", [("ocell", None)], action("ocell", "arribar")),
    ], id="two-actions-and-word-forms"),
    pytest.param([
        scene("El llop espantat s'amaga dins la cova.", "cova", [("llop", "espantat")],
              action("llop", "amagar", "dins", "cova")),
        scene("El llop dorm.", "cova", [("llop", None)], action("llop", "dormir")),
    ], id="reflexive-verb"),
    pytest.param([
        scene("El cavaller camina davant del castell.", "castell", [("cavaller", None)],
              action("cavaller", "caminar", "davant", "castell")),
        scene("La princesa balla contenta!", "castell", [("princesa", "content")], action("princesa", "ballar")),
    ], id="relation-and-punctuation"),
    pytest.param([
        scene("Al castell, el drac canta.", "castell", [("drac", None)], action("drac", "cantar")),
        # beyond the catalogue: the unicorn is drawn as a sticker (team decision 11 Dec, #90), with no actions
        # the sticker acts too (#116): the unicorn sleeps and jumps; nobody else does it for him
        {**scene("Un unicorn dorm trist i salta.", "castell", [],
                 action("extra:unicorn", "dormir"), action("extra:unicorn", "saltar")),
         "extres": [{"paraula": "unicorn", "emoji": "🦄", "qui": None, "on": "terra"}]},
    ], id="unknown-subject"),
]


@pytest.mark.parametrize("expected", PINNED_STORIES)
def test_pinned_stories_use_rules_when_the_model_does_not_answer(mock_models, expected):
    result = escenes(mock_models.llm, " ".join(e["text"] for e in expected))
    assert result["via"] == "regles"
    assert result["escenes"] == expected


@pytest.mark.parametrize("expected", PINNED_STORIES)
def test_pinned_stories_ground_scripted_model_scenes(expected):
    reply = []
    for e in expected:
        characters = [{**p, "emocio": p["emocio"] or "enfadat"} for p in e["personatges"]]
        actions = [{**a, "relacio": a["relacio"] or "darrere", "desti": a["desti"] or "ciutat"}
                   for a in e["accions"]]
        if characters:
            actions.append(action(characters[0]["id"], "caure"))
        else:
            # The model assigns the unknown subject's action to the previous protagonist.
            characters.append({"id": "drac", "emocio": "trist"})
            actions.extend([action("drac", "dormir"), action("drac", "saltar")])
        reply.append({"lloc": "ciutat", "personatges": [*characters, {"id": "bruixa"}], "accions": actions})

    llm = ScriptedLLM({"escriure_escenes": json.dumps({"escenes": reply})})
    result = escenes(llm, " ".join(e["text"] for e in expected))
    assert llm.calls == ["escriure_escenes"]
    assert result["via"] == "model"
    assert result["escenes"] == expected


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
    # «s'enfila a l'arbre» climbs the tree sticker (#116), then the jump into the house
    assert e1["accions"] == [{"qui": "gat", "fa": "pujar", "relacio": None, "desti": "extra:arbre"},
                             {"qui": "gat", "fa": "saltar", "relacio": "dins", "desti": "casa"}]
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
