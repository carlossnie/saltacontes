"""Escriure reads how things look and when (#132): size, colour, how many, negation, time and weather; and ALIA may
map a verb the catalogue lacks, only when it names that word of the sentence."""
import json

from app.domain.atributs import atributs, entesos
from app.domain.escena import escena_de
from app.features.escriure import escenes

from conftest import ScriptedLLM


def escena(text, reply=None):
    llm = ScriptedLLM({"escriure_escenes": json.dumps(reply)} if reply else {})
    return escenes(llm, text)


def test_how_many_and_colour():
    e = escena("Hi havia tres gats negres.")["escenes"][0]
    assert e["personatges"][0] == {"id": "gat", "emocio": None, "quants": 3, "color": "#33302C"}


def test_size_after_a_copula_and_before_the_noun():
    assert escena("El drac era molt gran.")["escenes"][0]["personatges"][0]["mida"] == "gran"
    assert escena("Hi havia un petit gat.")["escenes"][0]["personatges"][0]["mida"] == "petit"


def test_a_worn_thing_takes_its_colour():
    r = escena("La nena porta un barret vermell.")
    assert r["escenes"][0]["extres"][0]["color"] == "#D94436"
    assert "vermell" not in r["no_entes"]


def test_negation_marks_the_action():
    acc = escena("El drac no vola.")["escenes"][0]["accions"]
    assert acc == [{"qui": "drac", "fa": "volar", "relacio": None, "desti": None, "no": True}]
    assert "no" not in escena("El drac vola.")["escenes"][0]["accions"][0]


def test_time_and_weather_make_a_scene_on_their_own():
    r = escena("Era de nit i plovia.")
    assert r["escenes"][0]["ambient"] == {"hora": "nit", "temps": "pluja"}
    assert r["no_entes"] == []


def test_the_moon_sets_the_sky_and_is_not_a_sticker():
    e = escena("El coet va a la lluna.")["escenes"][0]
    assert e["ambient"]["hora"] == "nit"
    assert all(x["paraula"] != "lluna" for x in e.get("extres", []))


def test_sol_alone_is_not_weather():
    e, _ = escena_de("El gat està sol.")
    assert "ambient" not in (atributs("El gat està sol.", e) or {})
    assert atributs("Feia sol.", {"text": "", "lloc": None, "personatges": [], "accions": []})["ambient"]["temps"] == "sol"


def test_understood_words():
    assert entesos(["vermelles", "tres", "plovia", "unicorn"]) == {"vermelles", "tres", "plovia"}


def test_alia_maps_an_unknown_verb_it_names():
    reply = {"escenes": [{"lloc": "bosc", "personatges": [{"id": "llop", "emocio": None}],
                          "accions": [{"qui": "llop", "fa": "correr", "paraula": "galopava", "relacio": None, "desti": None}]}]}
    r = escena("El llop galopava pel bosc.", reply)
    assert r["via"] == "model"
    assert r["escenes"][0]["accions"] == [{"qui": "llop", "fa": "correr", "relacio": None, "desti": None}]
    assert "galopava" not in r["no_entes"]


def test_alia_cannot_invent_a_verb_the_sentence_does_not_have():
    reply = {"escenes": [{"lloc": "bosc", "personatges": [{"id": "llop", "emocio": None}],
                          "accions": [{"qui": "llop", "fa": "volar", "paraula": "vola", "relacio": None, "desti": None}]}]}
    r = escena("El llop galopava pel bosc.", reply)
    assert all(a["fa"] != "volar" for a in r["escenes"][0]["accions"])


def test_alia_may_make_a_sticker_act():
    reply = {"escenes": [{"lloc": None, "personatges": [],
                          "accions": [{"qui": "extra:coet", "fa": "volar", "paraula": "enlaira", "relacio": None, "desti": None}]}]}
    e = escena("El coet s'enlaira.", reply)["escenes"][0]
    assert {"qui": "extra:coet", "fa": "volar", "relacio": None, "desti": None} in e["accions"]
    assert e["extres"][0]["paraula"] == "coet"
