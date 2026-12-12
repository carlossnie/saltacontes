"""Offline home-language glossary & Jocs vocabulary coverage across all supported languages (#325)."""

from __future__ import annotations

import json
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from app.core.config import DATA_DIR
from app.core.models import ModelError
from app.domain import contes, vocabulari
from app.domain.text import tokens
from app.features.llegir import pista
from app.main import app

ROOT = pathlib.Path(__file__).resolve().parents[1]
TALE_FILES = sorted((DATA_DIR / "contes").glob("*.json"))
SUPPORTED_LANGS = set(contes.LLENGUES.keys())
PLACEHOLDER_RE = re.compile(r"(^\s*$|^\[.*\]$|\b(?:TODO|TBD|FIXME|PLACEHOLDER)\b|\?\?\?)", re.I)


class _DownMT:
    name = "down"

    def translate(self, text: str, src: str, dst: str) -> str:
        raise ModelError("SalamandraTA unavailable")


def _assert_clean_translations(translations: dict[str, str], label: str) -> None:
    missing = SUPPORTED_LANGS - set(translations.keys())
    assert not missing, f"{label}: missing languages {sorted(missing)}"
    extra = set(translations.keys()) - SUPPORTED_LANGS
    assert not extra, f"{label}: unknown languages {sorted(extra)}"
    for lang, value in translations.items():
        assert isinstance(value, str) and value.strip(), f"{label}[{lang}]: empty translation"
        assert not PLACEHOLDER_RE.search(value.strip()), f"{label}[{lang}]: placeholder value {value!r}"


def test_supported_languages_match_frontend_selector():
    header_js = (ROOT / "frontend/comu/capcalera.js").read_text(encoding="utf-8")
    frontend_langs = set(re.findall(r'codi:\s*"([a-z]{2})"', header_js))
    assert frontend_langs == SUPPORTED_LANGS


def test_flagship_tales_cover_every_level_with_at_least_two_tales():
    by_level: dict[int, list[str]] = {}
    for path in TALE_FILES:
        tale = json.loads(path.read_text(encoding="utf-8"))
        by_level.setdefault(tale["nivell"], []).append(tale["id"])
    for level in (0, 1, 3, 4):
        assert len(by_level.get(level, [])) >= 2, f"level {level} has fewer than 2 curated tales"


@pytest.mark.parametrize("path", TALE_FILES, ids=[p.stem for p in TALE_FILES])
def test_curated_tale_glossary_complete_and_normalized(path: pathlib.Path):
    tale = json.loads(path.read_text(encoding="utf-8"))
    glossari = tale["glossari"]
    assert len(glossari) >= 10, f"{path.stem}: expected at least 10 glossary entries, got {len(glossari)}"

    tale_tokens = {t for f in tale["frases"] for t in tokens(f["text"])}
    for key, translations in glossari.items():
        assert key == " ".join(tokens(key)), f"{path.stem}: glossary key {key!r} is not normalized for pista()"
        assert set(tokens(key)) <= tale_tokens, f"{path.stem}: glossary key {key!r} does not appear in tale text"
        _assert_clean_translations(translations, f"{path.stem}.glossari[{key}]")


@pytest.mark.parametrize(
    ("tale_id", "word"),
    [
        ("drac-petit", "Drac"),
        ("drac-petit", "petit"),
        ("drac-petit", "amics"),
        ("la-princesa-i-el-pesol", "pèsol"),
        ("bruixa-de-la-muntanya", "abraça"),
        ("gat-de-la-platja", "sorprès"),
    ],
)
def test_pista_offline_fallback_works_in_all_supported_languages(tale_id: str, word: str):
    tale = contes.conte(tale_id)
    assert tale is not None
    down = _DownMT()
    for lang in sorted(SUPPORTED_LANGS):
        res = pista(down, tale, word, lang)
        assert res["via"] == "glossari", f"{tale_id} / {word} / {lang}: got {res}"
        assert res["traduccio"] and res["traduccio"].strip()


def test_vocabulari_covers_all_40_words_in_all_supported_languages():
    words = vocabulari.paraules()
    assert len(words) == 40
    for item in words:
        _assert_clean_translations(item["traduccions"], f"vocabulari[{item['paraula']}]")


def test_jocs_vocabulari_endpoint_offline_all_languages(mock_models):
    client = TestClient(app)
    for lang in sorted(SUPPORTED_LANGS):
        r = client.get("/api/jocs/vocabulari", params={"llengua": lang, "alumne": "glossari_cov", "classe": "COV"})
        assert r.status_code == 200
        body = r.json()
        assert body["llengua"] == lang
        assert len(body["paraules"]) == 40
        assert all(p["traduccio"] and p["traduccio"].strip() for p in body["paraules"]), f"missing translation in {lang}"
