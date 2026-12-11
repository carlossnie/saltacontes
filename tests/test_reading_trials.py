"""Tests for the offline M1 reading-trials worksheet generator."""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.domain import contes
from app.domain.text import tokens

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "reading_trials.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("reading_trials", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parse_tale_sections(markdown: str) -> dict[str, list[str]]:
    """Split the Per-Tale Trials section into {tale_id: section_lines}."""
    assert "## Per-Tale Trials" in markdown
    assert "## Negative Controls" in markdown
    body = markdown.split("## Per-Tale Trials", 1)[1].split("## Negative Controls", 1)[0]

    sections: dict[str, list[str]] = {}
    current_id: str | None = None
    heading_re = re.compile(r"^### .+ \(`([^`]+)`\) — Level \d+ \(.+\)$")
    for line in body.splitlines():
        m = heading_re.match(line)
        if m:
            tale_id = m.group(1)
            assert tale_id not in sections, f"Tale {tale_id} appeared more than once"
            current_id = tale_id
            sections[current_id] = [line]
        elif current_id is not None:
            sections[current_id].append(line)
    return sections


def test_worksheet_covers_every_library_tale_once_with_accurate_counts():
    mod = _load_module()
    library = {t["id"]: t for t in contes.llista()}
    markdown = mod.render_worksheet()
    sections = _parse_tale_sections(markdown)

    assert set(sections.keys()) == set(library.keys())
    assert len(sections) == len(library)

    for tale_id, info in library.items():
        tale = contes.conte(tale_id)
        assert tale is not None
        expected_words = sum(len(tokens(f["text"])) for f in tale["frases"])
        section_text = "\n".join(sections[tale_id])

        assert info["titol"] in section_text
        assert f"Pages: **{info['pagines']}**" in section_text
        assert f"Sentences: **{info['frases']}**" in section_text
        assert f"Expected words: **{expected_words}**" in section_text
        assert f"Pages covered (of {info['pagines']})" in section_text


def test_worksheet_has_three_blank_trial_rows_and_required_columns_per_tale():
    mod = _load_module()
    library = contes.llista()
    markdown = mod.render_worksheet()
    sections = _parse_tale_sections(markdown)

    total_trial_rows = 0
    for tale_id, lines in sections.items():
        table_lines = [ln for ln in lines if ln.startswith("|")]
        assert len(table_lines) == 5, f"{tale_id}: expected header + separator + 3 blank rows"

        header = table_lines[0]
        assert "Pages covered" in header
        assert "Recognised" in header
        assert "Missed" in header
        assert "Capture fail" in header
        assert "ASR fail" in header

        data_rows = table_lines[2:]
        assert len(data_rows) == 3
        for idx, row in enumerate(data_rows, start=1):
            cells = [c.strip() for c in row.strip("|").split("|")]
            assert len(cells) == 8
            assert cells[0] == str(idx)
            # Every result cell must be blank (no invented results or names).
            assert all(cell == "" for cell in cells[1:]), f"{tale_id} row {idx} is not blank: {cells}"
            total_trial_rows += 1

    assert total_trial_rows == 3 * len(library)


def test_worksheet_includes_instructions_and_negative_controls():
    mod = _load_module()
    markdown = mod.render_worksheet()
    lower = markdown.lower()

    assert "accented" in lower
    assert "child-like" in lower
    assert "negative controls" in lower
    assert "capture fail" in lower
    assert "asr fail" in lower
    assert "no real names" in lower
    assert "no stored or committed audio" in lower
    assert "no invented results" in lower

    neg_section = markdown.split("## Negative Controls", 1)[1]
    neg_rows = [ln for ln in neg_section.splitlines() if ln.startswith("|")][2:]
    assert len(neg_rows) == len(mod.NEGATIVE_CONTROL_CASES)
    for row in neg_rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert len(cells) == 8
        assert cells[2] == "`llegida: false`"
        # Tale ID, observed outcome, counts, failure flags, and notes must be blank.
        assert cells[1] == ""
        assert all(cell == "" for cell in cells[3:])


def test_cli_runs_offline_and_supports_output_file(tmp_path: Path):
    env = {**os.environ, "DOTENV": "0", "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    sections = _parse_tale_sections(proc.stdout)
    assert len(sections) == len(contes.llista())

    out_file = tmp_path / "worksheet.md"
    proc_file = subprocess.run(
        [sys.executable, str(SCRIPT), "--trials", "4", "--output", str(out_file)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc_file.returncode == 0, proc_file.stderr
    written = out_file.read_text(encoding="utf-8")
    written_sections = _parse_tale_sections(written)
    for lines in written_sections.values():
        data_rows = [ln for ln in lines if ln.startswith("|")][2:]
        assert len(data_rows) == 4


def test_cli_rejects_invalid_trial_count():
    mod = _load_module()
    with pytest.raises(ValueError):
        mod.render_worksheet(trials_per_tale=0)
