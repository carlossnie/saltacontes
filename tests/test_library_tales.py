"""Audit the pinned library before and after the tale loader applies defaults."""

import json
from urllib.parse import urlsplit

import pytest

from app.core.config import DATA_DIR
from app.domain import contes
from app.domain.cataleg import ids
from app.domain.text import frases

TALE_FILES = sorted((DATA_DIR / "contes").glob("*.json"))
LEVELS = {0, 1, 3, 4}
TEAM_AUTHOR = "Equip MondongoTV (Saltacontes)"


def assert_scene_catalogue_ids(scene):
    assert scene.get("lloc") is None or scene["lloc"] in ids("llocs")
    characters = {character["id"] for character in scene.get("personatges", [])}
    assert characters <= ids("personatges")
    for character in scene.get("personatges", []):
        emotion = character.get("emocio")
        assert emotion is None or emotion in ids("emocions")
    # stickers (#153): things beyond the catalogue may act or be targets, as `extra:<word>` of the scene's own extres
    stickers = {"extra:" + extra["paraula"].lower() for extra in scene.get("extres", [])}
    for extra in scene.get("extres", []):
        assert extra["emoji"]  # tales show only things with a picture, never word signs
    for action in scene.get("accions", []):
        assert action["qui"] in characters | stickers
        assert action["fa"] in ids("accions")
        relation, target = action.get("relacio"), action.get("desti")
        assert relation is None or relation in ids("relacions")
        assert target is None or target in ids("personatges") | ids("llocs") | stickers


def test_library_covers_all_reading_levels():
    library = contes.llista()
    assert len(library) == len(TALE_FILES) >= 9
    assert {tale["nivell"] for tale in library} == LEVELS


@pytest.mark.parametrize("path", TALE_FILES, ids=[path.stem for path in TALE_FILES])
def test_pinned_tale(path):
    tale = json.loads(path.read_text(encoding="utf-8"))
    assert tale["id"] == path.stem
    assert tale["titol"].strip()
    assert type(tale["nivell"]) is int and tale["nivell"] in LEVELS

    if "font" in tale or "llicencia" in tale:
        source = urlsplit(tale["font"])
        assert source.scheme in {"http", "https"} and source.hostname
        licence = tale["llicencia"].strip()
        assert licence.startswith(("CC ", "Domini públic"))
    else:
        assert tale["autor"] == TEAM_AUTHOR

    assert len(tale["preguntes"]) >= 3
    for question in tale["preguntes"]:
        assert question["tipus"] in {"literal", "inferencia"}
        assert question["pregunta"].strip()
        options = question["opcions"]
        assert isinstance(options, list) and len(options) >= 2
        assert all(option.strip() for option in options)
        assert type(question["correcta"]) is int and 0 <= question["correcta"] < len(options)

    assert tale["glossari"]
    for word, translations in tale["glossari"].items():
        assert word.strip() and translations
        assert translations.keys() <= contes.LLENGUES.keys()
        assert all(translation.strip() for translation in translations.values())

    for group in (*tale["frases"], *tale.get("pagines", [])):
        if "escena" in group:
            assert_scene_catalogue_ids(group["escena"])

    loaded = contes.conte(path.stem)
    assert loaded["pagines"]
    for page in loaded["pagines"]:
        assert 1 <= len(frases(page["text"])) <= 3, page["text"]
    for group in (*loaded["frases"], *loaded["pagines"]):
        assert_scene_catalogue_ids(group["escena"])
