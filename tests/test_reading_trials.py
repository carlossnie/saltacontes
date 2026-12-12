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
    library = {t["id"]: t for t in contes.llista_tots()}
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
    library = contes.llista_tots()
    markdown = mod.render_worksheet()
    sections = _parse_tale_sections(markdown)

    total_trial_rows = 0
    for tale_id, lines in sections.items():
        table_lines = [ln for ln in lines if ln.startswith("|")]
        assert len(table_lines) == 5, f"{tale_id}: expected header + separator + 3 blank rows"

        header = table_lines[0]
        assert "Pages covered" in header
        assert "Recognised" in header
        assert "Assisted advances" in header
        assert "Missed" in header
        assert "Capture fail" in header
        assert "ASR fail" in header
        assert "First green (ms)" in header
        assert "Advance gaps (ms)" in header

        data_rows = table_lines[2:]
        assert len(data_rows) == 3
        for idx, row in enumerate(data_rows, start=1):
            cells = [c.strip() for c in row.strip("|").split("|")]
            assert len(cells) == 11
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
    assert "provisional blue" in lower
    assert "confirmed advance" in lower
    assert "confirmed cursor" in lower
    assert "first confirmed green" in lower
    assert "leave" in lower and "blank" in lower
    # Guided reading setup, tap-toggle mic, active retry target, and outcome distinctions (#501).
    assert "open guided reading" in lower
    assert "al meu aire" in lower
    assert "pràctica de pronunciació" in lower
    assert "tap-toggle" in lower
    assert "space" in lower
    assert "while holding the mic" not in lower
    assert "hold-to-read" not in lower
    assert "one active retry target" in lower
    assert "solid red outline" in lower
    assert "aria-current" in lower
    assert "do not complete a sentence" in lower
    assert "recognised word" in lower
    assert "missed word" in lower
    assert "assisted advance" in lower
    assert "4 stalled" in lower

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
    assert len(sections) == len(contes.llista_tots())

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


def test_batches_are_disjoint_deterministic_and_cover_inventory_once():
    mod = _load_module()
    inventory = mod.load_library_summary()
    ids = [t["id"] for t in inventory]
    assert ids == [t["id"] for t in mod.load_library_summary()]
    assert set(ids) == {t["id"] for t in contes.llista_tots()}

    for n in (1, 2, 3, 4, 7):
        parts = [[t["id"] for t in mod.select_batch(inventory, b, n)] for b in range(1, n + 1)]
        flat = [i for part in parts for i in part]
        assert sorted(flat) == sorted(ids)
        assert len(flat) == len(set(flat))
        assert max(map(len, parts)) - min(map(len, parts)) <= 1
        sections = [_parse_tale_sections(mod.render_worksheet(batch=b, batches=n)) for b in range(1, n + 1)]
        assert sorted(i for s in sections for i in s) == sorted(ids)


def test_invalid_batch_numbers_are_rejected():
    mod = _load_module()
    for batch, batches in ((0, 3), (4, 3), (-1, 3), (1, 0)):
        with pytest.raises(ValueError):
            mod.render_worksheet(batch=batch, batches=batches)
    with pytest.raises(ValueError):
        mod.render_worksheet(batches=3)
    env = {**os.environ, "DOTENV": "0"}
    proc = subprocess.run([sys.executable, str(SCRIPT), "--batches", "3", "--batch", "4"], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 2


def test_batch_has_three_blank_rows_with_separate_assisted_column():
    mod = _load_module()
    md = mod.render_worksheet(batch=2, batches=5)
    assert "**Batch 2 of 5**" in md
    for lines in _parse_tale_sections(md).values():
        table = [ln for ln in lines if ln.startswith("|")]
        header = [c.strip() for c in table[0].strip("|").split("|")]
        assert header.index("Assisted advances (`avancos_assistits`)") != header.index("Recognised (`encerts`)")
        rows = table[2:]
        assert len(rows) == 3
        for row in rows:
            cells = [c.strip() for c in row.strip("|").split("|")]
            assert len(cells) == len(header) and all(c == "" for c in cells[1:])
