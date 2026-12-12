"""Escriure: the kind spelling and grammar review (rules on mock, model corrections checked before they are shown) and
the story context that keeps the scenes' cast and place across pages."""

import json

from fastapi.testclient import TestClient

from app.domain.ortografia import revisa_regles, valida_model
from app.features.escriure import revisa
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)


def test_rules_find_capitals_accents_spanish_words_repeats_and_the_full_stop():
    text = "hi havia un drac y un gos gos. El gat estava content despres"
    c = revisa_regles(text)
    parells = [(x["original"], x["correcte"], x["tipus"]) for x in c]
    assert ("hi", "Hi", "majuscula") in parells
    assert ("y", "i", "paraula") in parells
    assert ("gos gos", "gos", "gramatica") in parells
    assert ("despres", "després.", "accent") in parells  # the missing full stop joins the same fix
    for x in c:  # every rule correction says exactly where it is
        assert text[x["inici"]:x["inici"] + len(x["original"])] == x["original"]
        assert x["per_que"]


def test_a_well_written_story_has_nothing_to_fix():
    assert revisa_regles("Hi havia una vegada un drac. El drac vola per sobre del castell!") == []


def test_endpoint_works_on_mock_with_rules_and_says_it_kindly(mock_models):
    j = client.post("/api/escriure/revisa", json={"text": "el drac vola"}).json()
    assert j["via"] == "regles"
    assert {c["correcte"] for c in j["correccions"]} >= {"El", "vola."}
    assert j["missatge"].startswith("Molt bé")
    ok = client.post("/api/escriure/revisa", json={"text": "El drac vola."}).json()
    assert ok["correccions"] == [] and "molt bé" in ok["missatge"].lower()


def test_empty_and_inappropriate_texts_are_refused():
    assert client.post("/api/escriure/revisa", json={"text": "  "}).status_code == 400
    assert client.post("/api/escriure/revisa", json={"text": "El drac imbecil."}).status_code == 422


def test_model_corrections_are_checked_and_joined_with_the_rules():
    reply = {"correccions": [
        {"original": "va anar al bosc", "correcte": "va anar al bosc", "per_que": "igual", "tipus": "gramatica"},  # no change
        {"original": "inventat", "correcte": "x", "per_que": "no hi és", "tipus": "ortografia"},  # not in the text
        {"original": "els gat", "correcte": "els gats", "per_que": "Si n'hi ha molts, gats acaba amb s.", "tipus": "gramatica"},
    ]}
    j = revisa(ScriptedLLM({"escriure_revisa": json.dumps(reply)}), "Els gat va anar al bosc.")
    assert j["via"] == "model"
    assert [(c["original"], c["correcte"]) for c in j["correccions"]] == [("els gat", "els gats")]


def test_model_output_validation_rejects_junk():
    assert valida_model("El drac.", "no és una llista") == []
    assert valida_model("El drac.", [{"original": "drac", "correcte": ""}]) == []
    got = valida_model("El drac.", [{"original": "drac", "correcte": "Drac", "tipus": "res"}])
    assert got[0]["tipus"] == "ortografia" and got[0]["per_que"]


# ── #animation context: the story so far keeps the cast and the place across pages ──

def test_earlier_pages_keep_place_and_protagonist_on_mock(mock_models):
    from app.features.escriure import escenes
    sense = escenes(ScriptedLLM({}), "Salta molt alt.")
    amb = escenes(ScriptedLLM({}), "Salta molt alt.", context="El drac és al castell. El drac està content.")
    assert not sense["escenes"] or not any(p["id"] == "drac" for p in sense["escenes"][0]["personatges"])
    e = amb["escenes"][0]
    assert any(p["id"] == "drac" for p in e["personatges"])
    assert e["lloc"] == "castell"


def test_the_model_reads_the_story_so_far():
    from app.features.escriure import escenes

    class Espia(ScriptedLLM):
        def chat(self, messages, **kw):
            self.peticio = messages[-1]["content"]
            return super().chat(messages, **kw)

    llm = Espia({})
    escenes(llm, "Llavors vola.", context="Hi havia una vegada un drac al castell.")
    assert "Història fins ara" in llm.peticio and "drac al castell" in llm.peticio
    assert "On som ara: lloc: castell" in llm.peticio


def test_context_travels_through_the_endpoint(mock_models):
    j = client.post("/api/escriure/escenes", json={"text": "Salta.", "context": "La nena és al bosc."}).json()
    assert j["escenes"] and j["escenes"][0]["lloc"] == "bosc"
