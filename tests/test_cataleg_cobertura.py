"""Catalogue integrity and Catalan word-form coverage tests (#334)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.domain.cataleg import TIPUS, cataleg
from app.domain.escena import MAX_FORMA, regles
from app.domain.text import tokens

SPRITES = Path(__file__).resolve().parents[1] / "frontend" / "comu" / "sprites.json"


def test_catalogue_ids_match_sprites_and_have_no_duplicates():
    cat = cataleg()
    sprites = json.loads(SPRITES.read_text(encoding="utf-8"))

    for tipus in ("personatges", "llocs", "emocions"):
        assert set(cat[tipus]) == set(sprites[tipus]), f"ID mismatch with sprites.json in {tipus}"

    for tipus in TIPUS:
        seen_in_cat: dict[tuple[str, ...], str] = {}
        for id_, forms in cat[tipus].items():
            seen_in_list: set[tuple[str, ...]] = set()
            for form in forms:
                norm = tuple(tokens(form))
                assert norm, f"Empty normalised form for {tipus}.{id_}: {form!r}"
                if tipus != "relacions":
                    assert len(norm) <= MAX_FORMA, f"Too many tokens for {tipus}.{id_}: {form!r}"
                assert norm not in seen_in_list, f"Duplicate form inside {tipus}.{id_}: {form!r}"
                seen_in_list.add(norm)
            for form in {id_.replace("_", " "), *forms}:
                norm = tuple(tokens(form))
                assert norm, f"Empty normalised form for {tipus}.{id_}: {form!r}"
                if norm in seen_in_cat and seen_in_cat[norm] != id_:
                    pytest.fail(
                        f"Duplicate form {form!r} ({norm}) in {tipus}: "
                        f"conflicts between {seen_in_cat[norm]!r} and {id_!r}"
                    )
                seen_in_cat[norm] = id_


@pytest.mark.parametrize(
    ("frase", "esperat"),
    [
        ("El draguet vola pel cel.", "drac"),
        ("Una dragueta dorm tranquil·la.", "drac"),
        ("La princeseta canta una cançó.", "princesa"),
        ("La cavalleressa camina valenta.", "cavaller"),
        ("El bruixot mira les estrelles.", "bruixa"),
        ("Una fetillera balla contenta.", "bruixa"),
        ("La xiqueta juga contenta.", "nena"),
        ("Una noieta dibuixa un sol.", "nena"),
        ("L'al·lota riu molt.", "nena"),
        ("El xiquet corre ràpid.", "nen"),
        ("Els infants juguen junts.", "nen"),
        ("L'al·lot salta alt.", "nen"),
        ("Els gatets dormen junts.", "gat"),
        ("El moix salta al sofà.", "gat"),
        ("La gosseta corre feliç.", "gos"),
        ("Un cadellet salta content.", "gos"),
        ("Els ocellets canten al matí.", "ocell"),
        ("Les aus volen alt.", "ocell"),
        ("Els peixets neden junts.", "peix"),
        ("La lloba corre ràpid.", "llop"),
        ("En Llobet camina sol.", "llop"),
        ("La conilleta salta contenta.", "conill"),
        ("Una conilla busca menjar.", "conill"),
    ],
)
def test_character_variants_resolve_to_drawn_personatges(frase: str, esperat: str):
    (escena,), _ = regles(frase)
    assert escena is not None
    assert [p["id"] for p in escena["personatges"]] == [esperat]


@pytest.mark.parametrize(
    ("frase", "esperat"),
    [
        ("La princesa arriba al palau.", "castell"),
        ("El cavaller vigila la fortalesa.", "castell"),
        ("El conill corre pel bosquet.", "bosc"),
        ("Un gos recorre la selva.", "bosc"),
        ("El peix neda per l'oceà.", "mar"),
        ("El gat passeja per la platgeta.", "platja"),
        ("El drac vola sobre la muntanyeta.", "muntanya"),
        ("L'ocell creua la vall.", "muntanya"),
        ("La nena entra a la cabana.", "casa"),
        ("Un ratolí vivia dins una masia.", "casa"),
        ("El nen dorm a la barraca.", "casa"),
        ("La xiqueta estudia a l'aula.", "escola"),
        ("Els infants pinten a la classe.", "escola"),
        ("La nena arriba al col·legi.", "escola"),
        ("El cavaller camina per la vila.", "ciutat"),
        ("Un gat passeja pel poblet.", "ciutat"),
        ("L'ocell canta vora el rierol.", "riu"),
        ("La nena mira l'estany.", "riu"),
        ("El llop s'amaga dins la gruta.", "cova"),
        ("El drac dorm a la caverna.", "cova"),
        ("Les aus volen pel firmament.", "cel"),
    ],
)
def test_place_variants_resolve_to_drawn_llocs(frase: str, esperat: str):
    (escena,), _ = regles(frase)
    assert escena is not None
    assert escena["lloc"] == esperat


def test_representative_child_and_tale_sentences():
    (e1,), _ = regles("Un draguet emocionat vola cap al palau.")
    assert e1 is not None
    assert e1["lloc"] == "castell"
    assert e1["personatges"] == [{"id": "drac", "emocio": "content"}]
    assert e1["accions"][0]["fa"] == "volar"
    assert e1["accions"][0]["desti"] == "castell"

    (e2,), _ = regles("La xiqueta i el xiquet llegeixen a l'aula.")
    assert e2 is not None
    assert e2["lloc"] == "escola"
    assert [p["id"] for p in e2["personatges"]] == ["nena", "nen"]
    assert all(a["fa"] == "llegir" for a in e2["accions"])

    (e3,), _ = regles("La lloba i la conilleta corren pel rierol.")
    assert e3 is not None
    assert e3["lloc"] == "riu"
    assert [p["id"] for p in e3["personatges"]] == ["llop", "conill"]
    assert all(a["fa"] == "correr" for a in e3["accions"])

    (e4,), _ = regles("El bruixot va exclamar i va llençar una poma des de la gruta.")
    assert e4 is not None
    assert e4["lloc"] == "cova"
    assert [p["id"] for p in e4["personatges"]] == ["bruixa"]
    assert [a["fa"] for a in e4["accions"]] == ["parlar", "donar"]

    (e5,), _ = regles("La princeseta tocava la flauta a la cabana.")
    assert e5 is not None
    assert e5["lloc"] == "casa"
    assert [p["id"] for p in e5["personatges"]] == ["princesa"]
    assert [a["fa"] for a in e5["accions"]] == ["musica"]


def test_ambiguous_homographs_do_not_trigger_false_positives():
    # "llaç" (ribbon) normalises to "llac" — must not trigger "riu"
    (e1,), _ = regles("La nena va comprar un llaç rosa.")
    assert e1 is not None and e1["lloc"] is None

    # "costa" (verb costar) — must not trigger "platja"
    (e2,), _ = regles("A la nena li costa entendre el conte.")
    assert e2 is not None and e2["lloc"] is None

    # "príncep" and "cavall" are distinct entities, not "princesa" or "cavaller"
    (e3,), _ = regles("Un príncep muntava un cavall.")
    assert e3 is None
