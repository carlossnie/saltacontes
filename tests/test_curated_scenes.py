"""Regression tests for scene enrichment across all 9 curated tales (#238)."""

import pytest

from app.domain import contes
from app.domain.cataleg import ids
from app.domain.dibuixos import NO_DIBUIX, NO_EXTRA, extres
from app.domain.escena import MAX_ACCIONS, MAX_PERSONATGES, escena_de
from app.domain.rica import MAX_EXTRES_CONTE, enriqueix
from app.domain.text import normalitza

# Audited concrete stickers allowed on each curated tale (sentences and pages).
EXPECTED_STICKERS: dict[str, set[tuple[str, str]]] = {
    "bruixa-de-la-muntanya": {("arbres", "🌳")},
    "cova-del-riu": {("arbres", "🌳"), ("niu", "🪹")},
    "drac-petit": set(),
    "el-conill-i-el-llop": set(),
    "el-gat-al-bosc": set(),
    "el-peix-al-mar": set(),
    "gat-de-la-platja": {("galleda", "🪣"), ("sol", "☀"), ("poma", "🍎")},
    "la-princesa-i-el-pesol": {
        ("príncep", "🤴"),
        ("rei", "👑"),
        ("vestits", "👗"),
        ("sabates", "👞"),
        ("reina", "👑"),
        ("llit", "🛏"),
        ("pèsol", "🫛"),
    },
    "viatge-del-cel": {("refugi", "🛖"), ("sol", "☀")},
}

FORBIDDEN_EMOJIS = {"🪼", "🫀", "🪷", "✈", "👥", "🐕", "🚰", "⌛", "💞", "🦚", "🐾", "🦳", "👁", "👃", "💇\u200d♂", "💕", "👄", "🧚", "🛼", "🛐", "💔"}
VALID_ON = {"cap", "cos", "ma", "terra"}


def _assert_valid_contract_scene(scene: dict) -> None:
    assert scene is not None
    assert scene.get("lloc") is None or scene["lloc"] in ids("llocs")

    pers = scene.get("personatges", [])
    assert len(pers) <= MAX_PERSONATGES
    char_ids = [p["id"] for p in pers]
    assert len(char_ids) == len(set(char_ids))
    assert set(char_ids) <= ids("personatges")
    for p in pers:
        assert p.get("emocio") is None or p["emocio"] in ids("emocions")

    stickers = scene.get("extres", [])
    assert len(stickers) <= MAX_EXTRES_CONTE
    sticker_ids = set()
    for x in stickers:
        assert x["paraula"].strip()
        assert x["emoji"], f"Tale sticker without emoji: {x}"
        assert x["on"] in VALID_ON
        assert x["qui"] is None or x["qui"] in char_ids
        assert normalitza(x["paraula"]) not in NO_EXTRA | NO_DIBUIX
        assert x["emoji"] not in FORBIDDEN_EMOJIS, f"Odd/off-tone emoji in tale: {x}"
        sticker_ids.add("extra:" + x["paraula"].lower())

    accions = scene.get("accions", [])
    assert len(accions) <= MAX_ACCIONS
    for a in accions:
        assert a["qui"] in set(char_ids) | sticker_ids
        assert a["fa"] in ids("accions")
        assert a.get("relacio") is None or a["relacio"] in ids("relacions")
        assert a.get("desti") is None or a["desti"] in ids("personatges") | ids("llocs") | sticker_ids


@pytest.mark.parametrize("tale_id", sorted(EXPECTED_STICKERS))
def test_curated_tale_scenes_are_valid_and_faithful(tale_id):
    tale = contes.conte(tale_id)
    assert tale is not None
    seen: set[tuple[str, str]] = set()
    for group in (*tale["frases"], *tale["pagines"]):
        scene = group["escena"]
        _assert_valid_contract_scene(scene)
        for x in scene.get("extres", []):
            seen.add((x["paraula"].lower(), x["emoji"]))
    assert seen == EXPECTED_STICKERS[tale_id]


def test_all_curated_tales_are_covered():
    curated_ids = {t["id"] for t in contes.llista()}
    assert curated_ids == set(EXPECTED_STICKERS)


def test_negated_possession_never_draws_a_sticker():
    for text in (
        "El drac estava trist perquè no tenia amics.",
        "La nena no portava barret.",
        "El nen caminava sense barret.",
        "La bruixa no tenia una corona.",
    ):
        e, _ = escena_de(text)
        rich = enriqueix(e, text, None, conte=False)
        assert not (rich or {}).get("extres"), f"Unexpected sticker for negated possession: {text} -> {rich}"


def test_desolat_maps_to_trist_emotion_and_pobles_to_ciutat():
    tale = contes.conte("la-princesa-i-el-pesol")
    f2 = tale["frases"][2]
    assert "desolat" in f2["text"].lower()
    assert f2["escena"]["personatges"][0]["emocio"] == "trist"
    assert not f2["escena"].get("extres")

    e, _ = escena_de("Els pobles estan lluny.")
    assert e is not None and e["lloc"] == "ciutat"


def test_princess_page_6_keeps_reina_llit_and_pesol():
    tale = contes.conte("la-princesa-i-el-pesol")
    page6 = tale["pagines"][6]
    stickers = [(x["paraula"].lower(), x["emoji"]) for x in page6["escena"].get("extres", [])]
    assert stickers == [("reina", "👑"), ("llit", "🛏"), ("pèsol", "🫛")]


def test_no_extra_words_are_not_treated_as_adjectives():
    # «cor» is in NO_EXTRA (not NO_DIBUIX), so «generós» after «un cor» must not become a noun sticker.
    ex = extres("La bruixa té un cor generós.", ["cor", "generós"], ["bruixa"], {"bruixa": "bruixa"})
    assert ex == []


def test_off_topic_words_are_filtered_and_corrected_stickers(monkeypatch):
    """#373: «el món» draws no map; rei/reina wear a crown, not a prince/princess face; concrete nouns still work."""
    e = enriqueix(None, "Va fer un gran viatge pel món.", None, conte=True)
    assert not e or all(x["paraula"] != "món" for x in e.get("extres", []))
    e = enriqueix(None, "El rei i la reina portaven sabates.", None, conte=True)
    got = {x["paraula"]: x["emoji"] for x in e["extres"]}
    assert got.get("rei") == "👑" and got.get("reina") == "👑"


def test_escriure_concrete_nouns_still_become_stickers():
    for frase, emoji in [("Hi havia un unicorn.", "🦄"), ("La nena portava un barret.", "👒")]:
        e = enriqueix(escena_de(frase, None)[0], frase, None)
        assert emoji in {x.get("emoji") for x in e["extres"]}, frase
    e = enriqueix(None, "La bruixa portava una corona.", None)
    assert e and any(x["paraula"] == "corona" for x in e["extres"])
