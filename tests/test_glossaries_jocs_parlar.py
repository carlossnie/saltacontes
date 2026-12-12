"""Regression audit of curated tale glossaries, Jocs vocabulary, and Parlar pinned questions (#437)."""

from __future__ import annotations

import json
import pathlib
import re

import pytest

from app.core.config import DATA_DIR
from app.domain import cataleg, contes, dibuixos, vocabulari
from app.domain.text import normalitza, tokens
from app.features.parlar import _encert_regles

TALE_FILES = sorted((DATA_DIR / "contes").glob("*.json"))
REQUIRED_NINE_LANGS = ("es", "ar", "uk", "ur", "zh", "ro", "en", "fr", "am")
ALL_SUPPORTED_LANGS = tuple(sorted(contes.LLENGUES.keys()))

MOJIBAKE_RE = re.compile(r"[\uFFFD\x00-\x1f\x7f]|Ã[©¨¡­³º±§]|â€")
PLACEHOLDER_RE = re.compile(r"(^\s*$|^\[.*\]$|\b(?:TODO|TBD|FIXME|PLACEHOLDER)\b|\?\?\?)", re.I)
CATALAN_WORD_RE = re.compile(r"^[a-zàèéíïòóúüç·'-]+$", re.I)
LATIN_LETTER_RE = re.compile(r"[A-Za-z]")

RU_ONLY_RE = re.compile(r"[ыэёъЫЭЁЪ]")
UK_ONLY_RE = re.compile(r"[іїєґІЇЄҐ]")
UR_ONLY_RE = re.compile(r"[پچژگٹڈڑںےھہ]")

SCRIPT_RANGES: dict[str, tuple[tuple[int, int], ...]] = {
    "ar": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)),
    "ur": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)),
    "uk": ((0x0400, 0x04FF), (0x0500, 0x052F)),
    "ru": ((0x0400, 0x04FF), (0x0500, 0x052F)),
    "zh": ((0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0xF900, 0xFAFF)),
    "am": ((0x1200, 0x137F), (0x1380, 0x139F), (0x2D80, 0x2DDF)),
    "es": ((0x0041, 0x007A), (0x00C0, 0x024F)),
    "en": ((0x0041, 0x007A),),
    "fr": ((0x0041, 0x007A), (0x00C0, 0x024F)),
    "ro": ((0x0041, 0x007A), (0x00C0, 0x024F)),
    "pt": ((0x0041, 0x007A), (0x00C0, 0x024F)),
}

NON_LATIN_LANGS = {"ar", "ur", "uk", "ru", "zh", "am"}
LATIN_LANGS = {"es", "en", "fr", "ro", "pt"}


def _has_script(text: str, lang: str) -> bool:
    ranges = SCRIPT_RANGES[lang]
    return any(lo <= ord(ch) <= hi for ch in text for lo, hi in ranges)


def _assert_valid_translation(value: object, lang: str, label: str) -> None:
    assert isinstance(value, str) and value.strip(), f"{label}[{lang}]: empty or non-string"
    assert value == value.strip(), f"{label}[{lang}]: unexpected leading/trailing whitespace {value!r}"
    assert not MOJIBAKE_RE.search(value), f"{label}[{lang}]: mojibake or control char in {value!r}"
    assert not PLACEHOLDER_RE.search(value), f"{label}[{lang}]: placeholder value {value!r}"
    assert _has_script(value, lang), f"{label}[{lang}]: missing expected Unicode script in {value!r}"

    if lang in NON_LATIN_LANGS:
        assert not LATIN_LETTER_RE.search(value), f"{label}[{lang}]: unexpected Latin letters in {value!r}"
    if lang in LATIN_LANGS:
        for ch in value:
            assert ord(ch) <= 0x024F or ch in "’‘–—·«»…", (
                f"{label}[{lang}]: unexpected non-Latin char U+{ord(ch):04X} in {value!r}"
            )
    if lang == "uk":
        assert not RU_ONLY_RE.search(value), f"{label}[uk]: Russian-only character in {value!r}"
    if lang == "ru":
        assert not UK_ONLY_RE.search(value), f"{label}[ru]: Ukrainian-only character in {value!r}"
    if lang == "ar":
        assert not UR_ONLY_RE.search(value), f"{label}[ar]: Urdu-only character in {value!r}"


def _assert_valid_catalan_text(text: object, label: str) -> None:
    assert isinstance(text, str) and text.strip(), f"{label}: empty or non-string Catalan text"
    assert text == text.strip(), f"{label}: leading/trailing whitespace in {text!r}"
    assert not MOJIBAKE_RE.search(text), f"{label}: mojibake or control char in {text!r}"
    assert not PLACEHOLDER_RE.search(text), f"{label}: placeholder value {text!r}"
    assert LATIN_LETTER_RE.search(text), f"{label}: no Catalan/Latin letters in {text!r}"


def test_required_nine_home_languages_are_supported():
    assert set(REQUIRED_NINE_LANGS) <= set(ALL_SUPPORTED_LANGS)


@pytest.mark.parametrize("path", TALE_FILES, ids=[p.stem for p in TALE_FILES])
def test_curated_tale_glossaries_scripts_and_presence(path: pathlib.Path):
    tale = json.loads(path.read_text(encoding="utf-8"))
    glossari = tale.get("glossari", {})
    assert glossari, f"{path.stem}: empty glossary"
    tale_tokens = {t for f in tale["frases"] for t in tokens(f["text"])}

    for key, translations in glossari.items():
        assert key == " ".join(tokens(key)), f"{path.stem}: glossary key {key!r} is not normalized"
        assert set(tokens(key)) <= tale_tokens, f"{path.stem}: glossary key {key!r} absent from tale text"
        for lang in ALL_SUPPORTED_LANGS:
            assert lang in translations, f"{path.stem}.glossari[{key}]: missing language {lang}"
            _assert_valid_translation(translations[lang], lang, f"{path.stem}.glossari[{key}]")


def test_jocs_40_words_catalan_translations_and_drawable_targets():
    words = vocabulari.paraules()
    assert len(words) == 40, f"expected 40 Jocs words, got {len(words)}"

    cat_personatges = cataleg.ids("personatges")
    cat_llocs = cataleg.ids("llocs")
    cat_emocions = cataleg.ids("emocions")
    cat_formes = cataleg.formes()
    emoji_ca = json.loads((DATA_DIR / "emoji_ca.json").read_text(encoding="utf-8"))

    seen_words: set[str] = set()
    seen_emojis: set[str] = set()
    valid_tipus = {"personatge", "lloc", "emocio", "cosa"}

    for item in words:
        paraula = item.get("paraula", "")
        tipus = item.get("tipus", "")
        emoji = item.get("emoji", "")
        traduccions = item.get("traduccions", {})

        _assert_valid_catalan_text(paraula, f"vocabulari[{paraula}]")
        assert CATALAN_WORD_RE.match(paraula), f"vocabulari[{paraula}]: invalid Catalan word"
        assert paraula not in seen_words, f"vocabulari: duplicate word {paraula!r}"
        seen_words.add(paraula)

        assert tipus in valid_tipus, f"vocabulari[{paraula}]: unexpected tipus {tipus!r}"
        assert isinstance(emoji, str) and emoji.strip(), f"vocabulari[{paraula}]: missing emoji"
        assert emoji not in seen_emojis, f"vocabulari[{paraula}]: duplicate emoji {emoji!r}"
        seen_emojis.add(emoji)

        # Translations across all supported languages (including the 9 target home languages)
        for lang in ALL_SUPPORTED_LANGS:
            assert lang in traduccions, f"vocabulari[{paraula}]: missing translation for {lang}"
            _assert_valid_translation(traduccions[lang], lang, f"vocabulari[{paraula}]")

        # Drawable target check: catalogue ID for personatge/lloc/emocio, sticker/emoji for cosa
        norm = normalitza(paraula)
        if tipus == "personatge":
            assert norm in cat_personatges, f"vocabulari[{paraula}]: not in cataleg personatges"
        elif tipus == "lloc":
            assert norm in cat_llocs, f"vocabulari[{paraula}]: not in cataleg llocs"
        elif tipus == "emocio":
            assert norm in cat_emocions, f"vocabulari[{paraula}]: not in cataleg emocions"
        elif tipus == "cosa":
            in_emoji = paraula in emoji_ca or norm in emoji_ca
            ext = dibuixos.extres(paraula, [], {}, cat_formes)
            assert in_emoji or ext, f"vocabulari[{paraula}]: cosa has no drawable sticker/emoji_ca target"


@pytest.mark.parametrize("path", TALE_FILES, ids=[p.stem for p in TALE_FILES])
def test_parlar_pinned_questions_catalan_quality_and_structure(path: pathlib.Path):
    tale = json.loads(path.read_text(encoding="utf-8"))
    preguntes = tale.get("preguntes", [])
    assert len(preguntes) >= 2, f"{path.stem}: Parlar needs at least 2 pinned questions"

    for i, q in enumerate(preguntes):
        label = f"{path.stem}.preguntes[{i}]"
        pregunta = q.get("pregunta")
        _assert_valid_catalan_text(pregunta, f"{label}.pregunta")
        assert pregunta.endswith("?"), f"{label}.pregunta: expected question mark in {pregunta!r}"

        tipus = q.get("tipus")
        assert tipus in {"literal", "inferencia"}, f"{label}: unexpected tipus {tipus!r}"

        opcions = q.get("opcions")
        assert isinstance(opcions, list) and len(opcions) >= 2, f"{label}: need at least 2 options"
        for j, opcio in enumerate(opcions):
            _assert_valid_catalan_text(opcio, f"{label}.opcions[{j}]")
        assert len(set(opcions)) == len(opcions), f"{label}: duplicate options"

        correcta = q.get("correcta")
        assert isinstance(correcta, int) and not isinstance(correcta, bool), f"{label}: non-int correcta"
        assert 0 <= correcta < len(opcions), f"{label}: correcta {correcta} out of range"

        # Offline Parlar rule matcher must recognize the pinned correct answer
        assert _encert_regles(q, opcions[correcta]), (
            f"{label}: Parlar rule matcher failed on pinned correct option {opcions[correcta]!r}"
        )
