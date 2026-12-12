"""Metadata, licence, and attribution integrity tests across all active tales (#326)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from app.core.config import DATA_DIR, FRONTEND_DIR
from app.domain import contes

ROOT = Path(__file__).resolve().parents[1]
CURATED_DIR = DATA_DIR / "contes"
CORPUS_PATH = DATA_DIR / "corpus_contes.json"
PORTADES_DIR = FRONTEND_DIR / "comu" / "portades"
ATRIBUCIONS_DOC = ROOT / "docs" / "entrega" / "atribucions.md"

VALID_LEVELS = {0, 1, 3, 4}
VALID_QUESTION_TYPES = {"literal", "inferencia"}


def _parse_atribucions_rows(markdown: str) -> dict[str, list[str]]:
    """Return {tale_id: cells} for every row in the detailed per-source inventory."""
    marker = "## Inventari detallat per font"
    assert marker in markdown, f"Missing section {marker!r} in {ATRIBUCIONS_DOC}"
    body = markdown.split(marker, 1)[1]
    rows: dict[str, list[str]] = {}
    id_re = re.compile(r"^`([^`]+)`$")
    for line in body.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert len(cells) == 7, f"Expected 7 columns in atribucions.md row: {cells}"
        match = id_re.match(cells[0])
        assert match, f"Malformed tale ID cell: {cells[0]}"
        tale_id = match.group(1)
        assert tale_id not in rows, f"Duplicate tale ID in atribucions.md: {tale_id}"
        rows[tale_id] = cells
    return rows


def _assert_http_url(url: str, label: str) -> None:
    parsed = urlsplit(url)
    assert parsed.scheme in {"http", "https"} and parsed.hostname, f"Invalid URL for {label}: {url!r}"


@pytest.fixture(scope="module")
def library_snapshot() -> dict:
    curated_raw: dict[str, dict] = {}
    for path in sorted(CURATED_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        curated_raw[data["id"]] = data

    corpus_doc = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    corpus_by_id = {entry["id"]: entry for entry in corpus_doc.get("contes", [])}
    declared_font_ids = {font["id"] for font in corpus_doc.get("fonts", [])}
    active_summaries = contes.llista_tots()

    return {
        "curated_raw": curated_raw,
        "corpus_doc": corpus_doc,
        "corpus_by_id": corpus_by_id,
        "declared_font_ids": declared_font_ids,
        "active_summaries": active_summaries,
        "doc_text": ATRIBUCIONS_DOC.read_text(encoding="utf-8"),
    }


def test_every_active_tale_has_valid_required_fields_and_questions(library_snapshot: dict) -> None:
    active_summaries = library_snapshot["active_summaries"]
    seen_ids: set[str] = set()

    assert len(active_summaries) > 0
    for summary in active_summaries:
        tale_id = summary["id"]
        assert isinstance(tale_id, str) and tale_id.strip()
        assert tale_id not in seen_ids, f"Duplicate active tale ID: {tale_id}"
        seen_ids.add(tale_id)

        tale = contes.conte(tale_id)
        assert tale is not None, f"Active tale failed to load: {tale_id}"
        assert tale["id"] == tale_id
        assert isinstance(tale.get("titol"), str) and tale["titol"].strip(), tale_id
        assert type(tale.get("nivell")) is int and tale["nivell"] in VALID_LEVELS, tale_id

        # Sentences and 1..MAX_FRASES_PAGINA pages covering all sentences in order.
        frases = tale.get("frases")
        pagines = tale.get("pagines")
        assert isinstance(frases, list) and len(frases) >= 1, tale_id
        for idx, frase in enumerate(frases):
            assert isinstance(frase.get("text"), str) and frase["text"].strip(), (tale_id, idx)
            assert "escena" in frase and (frase["escena"] is None or isinstance(frase["escena"], dict)), (tale_id, idx)

        assert isinstance(pagines, list) and len(pagines) >= 1, tale_id
        sentence_order = [idx for page in pagines for idx in page["frases"]]
        assert sentence_order == list(range(len(frases))), tale_id
        for page_idx, page in enumerate(pagines):
            assert 1 <= len(page["frases"]) <= contes.MAX_FRASES_PAGINA, (tale_id, page_idx)
            assert isinstance(page.get("text"), str) and page["text"].strip(), (tale_id, page_idx)
            assert "escena" in page and (page["escena"] is None or isinstance(page["escena"], dict)), (tale_id, page_idx)

        # Comprehension questions required by Jocs / Parlar.
        preguntes = tale.get("preguntes")
        assert isinstance(preguntes, list) and len(preguntes) >= 3, tale_id
        for q_idx, question in enumerate(preguntes):
            assert question.get("tipus") in VALID_QUESTION_TYPES, (tale_id, q_idx)
            assert isinstance(question.get("pregunta"), str) and question["pregunta"].strip(), (tale_id, q_idx)
            opcions = question.get("opcions")
            assert isinstance(opcions, list) and len(opcions) >= 2, (tale_id, q_idx)
            assert all(isinstance(opt, str) and opt.strip() for opt in opcions), (tale_id, q_idx)
            correcta = question.get("correcta")
            assert type(correcta) is int and 0 <= correcta < len(opcions), (tale_id, q_idx)

        # Pinned WebP cover exists for every active tale.
        expected_cover_url = f"/static/comu/portades/{tale_id}.webp"
        assert summary.get("portada") == expected_cover_url, tale_id
        assert tale.get("portada") == expected_cover_url, tale_id
        assert (PORTADES_DIR / f"{tale_id}.webp").is_file(), tale_id


def test_every_active_tale_has_valid_attribution_and_licence_metadata(library_snapshot: dict) -> None:
    curated_raw = library_snapshot["curated_raw"]
    corpus_by_id = library_snapshot["corpus_by_id"]
    declared_font_ids = library_snapshot["declared_font_ids"]
    active_summaries = library_snapshot["active_summaries"]

    for summary in active_summaries:
        tale_id = summary["id"]
        if tale_id in curated_raw:
            raw = curated_raw[tale_id]
            has_font = bool((raw.get("font") or "").strip())
            has_licence = bool((raw.get("llicencia") or "").strip())
            if has_font or has_licence:
                assert has_font and has_licence, f"Curated tale {tale_id} must set both font and llicencia"
                _assert_http_url(raw["font"], f"{tale_id}.font")
                licence = raw["llicencia"].strip()
                assert licence.startswith(("CC ", "Domini públic")), (tale_id, licence)
            else:
                assert isinstance(raw.get("autor"), str) and raw["autor"].strip(), tale_id
        else:
            assert tale_id in corpus_by_id, f"Active tale missing from both curated and corpus: {tale_id}"
            raw = corpus_by_id[tale_id]
            assert raw.get("font_id") in declared_font_ids, tale_id
            assert isinstance(raw.get("font_nom"), str) and raw["font_nom"].strip(), tale_id
            assert isinstance(raw.get("autor"), str) and raw["autor"].strip(), tale_id
            _assert_http_url(raw.get("font_url", ""), f"{tale_id}.font_url")
            cover_origin = raw.get("portada_origen")
            assert cover_origin in {"web", "generada"}, (tale_id, cover_origin)
            if cover_origin == "web":
                _assert_http_url(raw.get("portada_font_url", ""), f"{tale_id}.portada_font_url")
            if "llicencia" in raw and raw["llicencia"] is not None:
                assert isinstance(raw["llicencia"], str) and raw["llicencia"].strip(), tale_id


def test_atribucions_doc_matches_active_tale_count_and_rights_status(library_snapshot: dict) -> None:
    curated_raw = library_snapshot["curated_raw"]
    corpus_by_id = library_snapshot["corpus_by_id"]
    active_ids = [summary["id"] for summary in library_snapshot["active_summaries"]]
    doc_text = library_snapshot["doc_text"]

    assert ATRIBUCIONS_DOC.is_file()
    rows = _parse_atribucions_rows(doc_text)
    assert len(rows) == len(active_ids)
    assert set(rows.keys()) == set(active_ids)

    # Check the top-level reconciliation and totals lines match the active count.
    active_total = len(active_ids)
    curated_count = len(curated_raw)
    corpus_count = len(corpus_by_id)
    overlap_count = len(set(curated_raw) & set(corpus_by_id))
    assert curated_count + corpus_count - overlap_count == active_total

    assert f"**{active_total}** contes actius" in doc_text
    assert f"## Inventari detallat per font ({active_total} contes actius)" in doc_text
    assert f"| **Total biblioteca activa** | — | **{active_total}** |" in doc_text
    assert f"| **Total biblioteca activa** | **{active_total}** |" in doc_text

    # Every row's recorded licence and pending-rights flag must match the pinned JSON metadata.
    for tale_id in active_ids:
        cells = rows[tale_id]
        licence_cell = cells[4]
        evidence_cell = cells[6]
        if tale_id in curated_raw:
            raw = curated_raw[tale_id]
            recorded_licence = (raw.get("llicencia") or "").strip()
            has_source_url = bool((raw.get("font") or "").strip())
            cover_origin = "generada"
        else:
            raw = corpus_by_id[tale_id]
            recorded_licence = (raw.get("llicencia") or "").strip()
            has_source_url = bool((raw.get("font_url") or "").strip())
            cover_origin = (raw.get("portada_origen") or "generada").strip()

        if recorded_licence:
            assert recorded_licence in licence_cell, (tale_id, licence_cell)
        else:
            assert licence_cell == "Sense registrar al JSON", (tale_id, licence_cell)

        if recorded_licence and has_source_url and cover_origin == "generada":
            assert evidence_cell == "Cap (registrada)", (tale_id, evidence_cell)
        else:
            assert "TODO-humà" in evidence_cell, (tale_id, evidence_cell)
