"""Data integrity regression tests across all 226 active tales (curated + corpus, #414).

Enforces:
- Unique IDs and exact active library coverage (9 curated + 217 active corpus = 226 tales).
- Non-empty titles, authors (no scraped body fragments), sentences, and pages.
- No leftover HTML tags, unescaped HTML entities, mojibake, replacement chars, or control chars.
- Valid, non-empty cover image files in ``frontend/comu/portades/``.
- Curated tales have >= 3 valid comprehension questions and complete multilingual glossaries
  across supported home languages with expected Unicode scripts.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from app.core.config import DATA_DIR, FRONTEND_DIR
from app.domain import contes

CURATED_DIR = DATA_DIR / "contes"
CORPUS_PATH = DATA_DIR / "corpus_contes.json"
PORTADES_DIR = FRONTEND_DIR / "comu" / "portades"
PORTADA_PREFIX = "/static/comu/portades/"

SUPPORTED_HOME_LANGS = ("es", "ar", "uk", "ur", "zh", "ro", "en", "fr", "am")

EXPECTED_SCRIPTS: dict[str, set[str]] = {
    "es": {"LATIN"},
    "en": {"LATIN"},
    "fr": {"LATIN"},
    "ro": {"LATIN"},
    "pt": {"LATIN"},
    "ar": {"ARABIC"},
    "ur": {"ARABIC"},
    "uk": {"CYRILLIC"},
    "ru": {"CYRILLIC"},
    "zh": {"CJK"},
    "am": {"ETHIOPIC"},
}

HTML_TAG_RE = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(?:\s[^<>]*)?/?>")
HTML_ENTITY_RE = re.compile(r"&(?:#[0-9]+|#x[0-9a-fA-F]+|[a-zA-Z][a-zA-Z0-9]{1,15});")
MOJIBAKE_RE = re.compile(r"(?:Ã[\x80-\xbf]|Â[\x80-\xbf]|â€[™œ\x9d\x93\x94¦˜¢]|â[\x80-\xbf]{2}|\ufffd|ï»¿)")


def _assert_clean_text(text: str, *, where: str, allow_newline: bool = False) -> None:
    assert isinstance(text, str) and text.strip(), f"{where}: empty text"
    assert text == text.strip(), f"{where}: leading/trailing whitespace in {text!r}"
    assert not HTML_TAG_RE.search(text), f"{where}: leftover HTML tag in {text!r}"
    assert not HTML_ENTITY_RE.search(text), f"{where}: unescaped HTML entity in {text!r}"
    assert not MOJIBAKE_RE.search(text), f"{where}: mojibake/broken UTF-8 in {text!r}"
    for ch in text:
        if allow_newline and ch == "\n":
            continue
        cat = unicodedata.category(ch)
        assert not cat.startswith("C"), f"{where}: control/format char U+{ord(ch):04X} in {text!r}"
        assert not (cat == "Zs" and ch != " "), f"{where}: unusual space char U+{ord(ch):04X} in {text!r}"


def _is_valid_image_file(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    head = path.read_bytes()[:12]
    is_webp = head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    is_png = head[:8] == b"\x89PNG\r\n\x1a\n"
    is_jpg = head[:3] == b"\xff\xd8\xff"
    return is_webp or is_png or is_jpg


def _alpha_scripts(value: str) -> set[str]:
    scripts: set[str] = set()
    for ch in value:
        if ch.isalpha():
            name = unicodedata.name(ch, "UNKNOWN")
            scripts.add(name.split()[0])
    return scripts


@pytest.fixture(scope="module")
def raw_data() -> dict[str, Any]:
    curated_paths = sorted(CURATED_DIR.glob("*.json"))
    curated = [json.loads(p.read_text(encoding="utf-8")) for p in curated_paths]
    corpus_doc = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    corpus_tales = corpus_doc.get("contes", [])
    curated_ids = {c["id"] for c in curated}
    active_corpus = [c for c in corpus_tales if c["id"] not in curated_ids]
    return {
        "curated": curated,
        "corpus_all": corpus_tales,
        "active_corpus": active_corpus,
        "active_all": curated + active_corpus,
    }


def test_active_tales_count_and_unique_ids(raw_data: dict[str, Any]) -> None:
    curated = raw_data["curated"]
    corpus_all = raw_data["corpus_all"]
    active_all = raw_data["active_all"]

    curated_ids = [c["id"] for c in curated]
    corpus_ids = [c["id"] for c in corpus_all]
    assert len(curated_ids) == len(set(curated_ids)) == 9
    assert len(corpus_ids) == len(set(corpus_ids))

    active_ids = [c["id"] for c in active_all]
    assert len(active_ids) == len(set(active_ids)) == 226
    assert all(isinstance(cid, str) and cid.strip() for cid in active_ids)

    library = contes.llista_tots()
    library_ids = [c["id"] for c in library]
    assert len(library_ids) == len(set(library_ids)) == 226
    assert set(library_ids) == set(active_ids)


def test_all_active_tales_text_metadata_and_covers(raw_data: dict[str, Any]) -> None:
    for tale in raw_data["active_all"]:
        cid = tale["id"]
        _assert_clean_text(tale["titol"], where=f"{cid}:titol")

        if "autor" in tale:
            autor = tale["autor"]
            _assert_clean_text(autor, where=f"{cid}:autor")
            assert len(autor) <= 60, f"{cid}: suspiciously long autor (scraped body?): {autor!r}"
            assert not autor[0].islower(), f"{cid}: autor starts lowercase (scraped fragment?): {autor!r}"
            assert not autor.endswith("…"), f"{cid}: truncated autor: {autor!r}"

        if "resum" in tale:
            _assert_clean_text(tale["resum"], where=f"{cid}:resum")

        frases = tale.get("frases") or []
        assert frases, f"{cid}: no sentences"
        for i, f in enumerate(frases):
            _assert_clean_text(f["text"], where=f"{cid}:frases[{i}]")
            assert any(ch.isalpha() for ch in f["text"]), f"{cid}:frases[{i}] has no letters: {f['text']!r}"

        for i, pg in enumerate(tale.get("paragrafs") or []):
            _assert_clean_text(pg, where=f"{cid}:paragrafs[{i}]", allow_newline=True)

        pagines = tale.get("pagines") or []
        if pagines:
            ordre = [idx for p in pagines for idx in p["frases"]]
            assert ordre == list(range(len(frases))), f"{cid}: pages do not cover sentences in order"
            for i, p in enumerate(pagines):
                assert 1 <= len(p["frases"]) <= contes.MAX_FRASES_PAGINA, f"{cid}:pagines[{i}] bad size"

        portada = tale.get("portada") or f"{PORTADA_PREFIX}{cid}.webp"
        assert portada.startswith(PORTADA_PREFIX), f"{cid}: unexpected portada path {portada!r}"
        cover_path = PORTADES_DIR / portada.removeprefix(PORTADA_PREFIX)
        assert _is_valid_image_file(cover_path), f"{cid}: missing or invalid cover {cover_path}"


def test_all_active_tales_hydrate_cleanly(raw_data: dict[str, Any]) -> None:
    for tale in raw_data["active_all"]:
        cid = tale["id"]
        hydrated = contes.conte(cid)
        assert hydrated is not None, f"{cid}: failed to hydrate"
        assert hydrated["frases"], f"{cid}: hydrated frases empty"
        assert hydrated["pagines"], f"{cid}: hydrated pagines empty"
        for i, page in enumerate(hydrated["pagines"]):
            _assert_clean_text(page["text"], where=f"{cid}:hydrated.pagines[{i}]")

        preguntes = hydrated.get("preguntes") or []
        assert len(preguntes) >= 3, f"{cid}: expected >= 3 questions, got {len(preguntes)}"
        for i, q in enumerate(preguntes):
            _assert_clean_text(q["pregunta"], where=f"{cid}:preguntes[{i}].pregunta")
            opts = q.get("opcions") or []
            assert len(opts) >= 2 and len(set(opts)) == len(opts), f"{cid}:preguntes[{i}] invalid/duplicate options"
            for j, opt in enumerate(opts):
                _assert_clean_text(opt, where=f"{cid}:preguntes[{i}].opcions[{j}]")
            assert type(q["correcta"]) is int and 0 <= q["correcta"] < len(opts)

        assert hydrated.get("glossari"), f"{cid}: hydrated glossary empty"


def test_curated_tales_questions_and_glossaries(raw_data: dict[str, Any]) -> None:
    for tale in raw_data["curated"]:
        cid = tale["id"]
        preguntes = tale.get("preguntes") or []
        assert len(preguntes) >= 3, f"{cid}: expected >= 3 curated questions"
        for i, q in enumerate(preguntes):
            assert q.get("tipus") in {"literal", "inferencia"}, f"{cid}:q[{i}] bad tipus"
            _assert_clean_text(q["pregunta"], where=f"{cid}:q[{i}].pregunta")
            opts = q.get("opcions") or []
            assert len(opts) >= 2 and len(set(opts)) == len(opts), f"{cid}:q[{i}] invalid/duplicate options"
            for j, opt in enumerate(opts):
                _assert_clean_text(opt, where=f"{cid}:q[{i}].opcions[{j}]")
            assert type(q["correcta"]) is int and 0 <= q["correcta"] < len(opts)

        glossari = tale.get("glossari") or {}
        assert glossari, f"{cid}: empty curated glossary"
        for word, translations in glossari.items():
            _assert_clean_text(word, where=f"{cid}:glossari.key[{word!r}]")
            assert isinstance(translations, dict) and translations
            for lang in SUPPORTED_HOME_LANGS:
                assert lang in translations, f"{cid}:glossari[{word!r}] missing required lang {lang!r}"
            for lang, value in translations.items():
                assert lang in contes.LLENGUES, f"{cid}:glossari[{word!r}] unknown lang {lang!r}"
                _assert_clean_text(value, where=f"{cid}:glossari[{word!r}][{lang}]")
                scripts = _alpha_scripts(value)
                assert scripts, f"{cid}:glossari[{word!r}][{lang}] has no letters: {value!r}"
                expected = EXPECTED_SCRIPTS[lang]
                assert scripts <= expected, (
                    f"{cid}:glossari[{word!r}][{lang}]={value!r} has unexpected scripts {scripts} (expected {expected})"
                )
