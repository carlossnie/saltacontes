"""Coherent scenes (`domain.rica.coherent`): a scene never contradicts itself or its sentence. A fish swims in the
water the sentence names, never walks down a street; a target the scene does not hold, or the actor itself, is no
target. Code only: nothing the sentence does not say is added."""
from app.domain import contes
from app.domain.escena import escena_de
from app.domain.rica import NEDADORS, enriqueix

MAR = {"text": "El peix neda.", "lloc": "mar", "personatges": [{"id": "peix", "emocio": None}], "accions": []}
CASA = {**MAR, "lloc": "casa"}


def escena(text, anterior=None):
    """The scene a tale page gets: rules, then the full enrichment (as `domain.contes` does)."""
    return enriqueix(escena_de(text, anterior)[0], text, anterior, conte=True)


def test_a_fish_goes_to_the_water_the_sentence_names():
    assert escena("En una caseta vora el mar vivia un peix.")["lloc"] == "mar"  # rules took the first place: casa
    assert escena("El peix neda al llac.", CASA)["lloc"] == "riu"  # a lake beyond the catalogue, drawn as the river


def test_no_water_is_invented():
    assert escena("El peix porta un llaç.", CASA)["lloc"] == "casa"  # «llaç» is a ribbon, not «llac»
    assert escena("El gat va al llac.", CASA)["lloc"] == "casa"  # only a swimmer is moved to the water


def test_a_fish_swims_instead_of_walking():
    e = escena("El peix va arribar al riu.", MAR)
    assert [a["fa"] for a in e["accions"]] == ["nedar"]
    e = escena("El peix corre cap a la nena.", CASA)
    assert e["accions"][0] == {"qui": "peix", "fa": "nedar", "relacio": "cap_a", "desti": "nena"}
    assert escena("El peix no camina.", MAR)["accions"][0]["fa"] == "caminar"  # a negated walk stays as written


def test_an_unnamed_fish_is_not_the_subject_on_dry_land():
    """«Torna a casa.» after the fish spoke: the fish is not who goes home."""
    e = escena("Torna a casa.", MAR)
    assert e["lloc"] == "casa" and e["personatges"] == [] and e["accions"] == []
    assert [p["id"] for p in escena("El peixet era a casa.", MAR)["personatges"]] == ["peix"]  # named: it stays


def test_a_target_in_another_place_is_dropped():
    e = escena("El conill estava espantat i va córrer cap al riu. El conill es va amagar dins una cova.")
    assert e["lloc"] == "riu"
    amaga = next(a for a in e["accions"] if a["fa"] == "amagar")
    assert amaga["desti"] is None and amaga["relacio"] is None


def test_an_object_misread_as_a_subject_does_not_act_on_itself():
    e = escena("Aleshores una nena arriba a la platja amb una galleda i mira el gat amb simpatia. La nena parla amb el gat.")
    assert all(a["qui"] != a["desti"] for a in e["accions"])
    assert not any(a["qui"] == "gat" and a["fa"] == "parlar" for a in e["accions"])  # the cat does not talk
    assert {"qui": "nena", "fa": "parlar", "relacio": "al_costat", "desti": "gat"} in e["accions"]


def test_every_tale_page_is_coherent():
    for c in contes.llista_tots():
        for n, p in enumerate(contes.conte(c["id"])["pagines"]):
            e = p["escena"]
            if not e:
                continue
            hi_son = {x["id"] for x in e["personatges"]} | {"extra:" + x["paraula"].lower() for x in e.get("extres") or []}
            for a in e["accions"]:
                on = (c["id"], n, a)
                assert a["desti"] in hi_son | {None, e["lloc"]} and a["desti"] != a["qui"], on
                assert not (a["qui"] in NEDADORS and a["fa"] in {"caminar", "correr", "arribar"} and not a.get("no")), on
