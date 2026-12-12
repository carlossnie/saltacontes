"""Domain shared by the features: catalogue, rule parser, validation, alignment, tales."""
import json
import re
from pathlib import Path

from app.domain import contes
from app.domain.alineacio import alinea, ppm
from app.domain.cataleg import cataleg
from app.domain.escena import regles, valida

SPRITES = Path(__file__).resolve().parents[1] / "frontend" / "comu" / "sprites.json"


def test_every_drawable_id_has_a_sprite():
    sprites = json.loads(SPRITES.read_text(encoding="utf-8"))
    for tipus in ("personatges", "llocs", "emocions"):
        assert set(cataleg()[tipus]) <= set(sprites[tipus]), tipus


def test_default_style_draws_the_whole_catalogue():
    """«Món vectorial» (default), «Drac pintat» and «Conte dibuixat» draw every character and place natively: no emoji."""
    for nom in ("vectorial.js", "drac_pintat.js", "dibuixat.js"):
        js = (SPRITES.parent / "motor" / "estils" / nom).read_text(encoding="utf-8")
        personatges = re.search(r"personatges: \{([^}]*)\}", js).group(1)
        objectes = re.search(r"const OBJECTES = \{(.*?)\n\};", js, re.S).group(1)
        assert set(cataleg()["personatges"]) <= set(re.findall(r"\w+", personatges)), nom
        assert set(cataleg()["llocs"]) <= set(re.findall(r"\b(\w+)(?=\s*[,:])", objectes)), nom
    escena_js = (SPRITES.parent / "escena.js").read_text(encoding="utf-8")
    assert ': "vectorial";' in escena_js


def test_rules_draw_exactly_what_the_text_says():
    (e,), no = regles("El drac vola per sobre del castell.")
    assert e["lloc"] == "castell"
    assert e["accions"] == [{"qui": "drac", "fa": "volar", "relacio": "sobre", "desti": "castell"}]
    (e,), _ = regles("El drac vola.")
    assert e["accions"][0]["relacio"] is None and e["lloc"] is None


def test_rules_never_invent_a_subject_and_report_unknown_words():
    escenes, no = regles("El drac vola. Un unicorn menja pastanaga. Després va dormir.")
    assert escenes[1] is None  # the unicorn eats: nobody we can draw does, and no place was named
    assert escenes[2]["accions"][0]["qui"] == "drac"  # implicit subject: the protagonist
    assert no == ["unicorn", "pastanaga"]


def test_rules_tell_place_from_verb():
    (e,), _ = regles("La nena riu al riu.")
    assert e["lloc"] == "riu" and e["accions"][0]["fa"] == "riure"


def test_valida_drops_unknown_ids():
    e = valida({"lloc": "lluna", "personatges": [{"id": "drac", "emocio": "feliç"}, {"id": "unicorn"}],
                "accions": [{"qui": "drac", "fa": "volar", "desti": "castell"}, {"qui": "unicorn", "fa": "volar"}]},
               "x")
    assert e == {"text": "x", "lloc": None, "personatges": [{"id": "drac", "emocio": None}],
                 "accions": [{"qui": "drac", "fa": "volar", "relacio": None, "desti": "castell"}]}
    assert valida({"personatges": [{"id": "unicorn"}]}) is None
    assert valida("no") is None


def test_alignment_is_tolerant():
    r = alinea("Hi havia una vegada un drac petit.", "hi havia una vegada un drag petit")
    assert r["llegida"] and [p["estat"] for p in r["paraules"]][5] == "aprox"
    r = alinea("El drac va volar per sobre del castell.", "el gat")
    assert not r["llegida"] and r["paraules"][1]["estat"] == "falta"
    assert ppm(30, 30) == 60.0 and ppm(3, None) is None


def test_every_tale_sentence_has_a_scene_and_questions_are_valid():
    assert contes.llista()
    for t in contes.llista():
        c = contes.conte(t["id"])
        assert all(f["escena"] for f in c["frases"]), t["id"]
        for q in c["preguntes"]:
            assert q["tipus"] in ("literal", "inferencia") and 0 <= q["correcta"] < len(q["opcions"])


def test_tale_pages():
    for t in contes.llista():
        c = contes.conte(t["id"])
        assert [i for p in c["pagines"] for i in p["frases"]] == list(range(len(c["frases"])))
        assert all(1 <= len(p["frases"]) <= 3 and p["escena"] and p["text"] for p in c["pagines"]), t["id"]
