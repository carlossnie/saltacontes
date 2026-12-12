"""Tests for the offline per-source attribution inventory generator (#118)."""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

from app.domain import contes

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "attribution_inventory.py"
DOC_PATH = ROOT / "docs" / "entrega" / "atribucions.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("attribution_inventory", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _parse_inventory_rows(markdown: str) -> dict[str, list[str]]:
    """Extract {tale_id: cells} from the detailed per-source inventory section."""
    marker = "## Inventari detallat per font"
    assert marker in markdown
    body = markdown.split(marker, 1)[1]
    rows: dict[str, list[str]] = {}
    id_re = re.compile(r"^`([^`]+)`$")
    for line in body.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        assert len(cells) == 7, f"Unexpected column count: {cells}"
        m = id_re.match(cells[0])
        assert m, f"Invalid ID cell: {cells[0]}"
        tale_id = m.group(1)
        assert tale_id not in rows, f"Duplicate tale ID in inventory: {tale_id}"
        rows[tale_id] = cells
    return rows


def test_inventory_covers_every_active_tale_once_and_reconciles_totals():
    mod = _load_module()
    inv = mod.collect_inventory()
    totals = inv["totals"]
    active_ids = [t["id"] for t in contes.llista_tots()]

    assert totals["active_total"] == len(active_ids) == 226
    assert totals["curated_files"] == 9
    assert totals["corpus_entries"] == 218
    assert totals["overlap_ids"] == ["la-princesa-i-el-pesol"]
    assert totals["curated_files"] + totals["corpus_entries"] - len(totals["overlap_ids"]) == totals["active_total"]

    # Source totals reconcile to active_total with the Viquitexts overlap counted once.
    by_source = {row["source_id"]: row for row in inv["by_source"]}
    assert sum(row["active_total"] for row in inv["by_source"]) == totals["active_total"]
    assert by_source["saltacontes"]["active_total"] == 8
    assert by_source["viquitexts"]["active_total"] == 12
    assert by_source["viquitexts"]["curated_count"] == 1
    assert by_source["viquitexts"]["corpus_active_count"] == 11
    assert by_source["viquitexts"]["overlap_count"] == 1
    assert by_source["racodecontes"]["active_total"] == 88
    assert by_source["contesencatala"]["active_total"] == 54
    assert by_source["contescat"]["active_total"] == 52
    assert by_source["culturapagesa"]["active_total"] == 12

    # Cover totals reconcile to active_total.
    assert totals["covers_generated"] == 82
    assert totals["covers_web"] == 144
    assert totals["covers_generated"] + totals["covers_web"] == totals["active_total"]
    assert sum(row["covers_generated"] for row in inv["by_source"]) == totals["covers_generated"]
    assert sum(row["covers_web"] for row in inv["by_source"]) == totals["covers_web"]

    markdown = mod.render_markdown(inv)
    parsed = _parse_inventory_rows(markdown)
    assert set(parsed.keys()) == set(active_ids)
    assert len(parsed) == totals["active_total"]


def test_inventory_marks_recorded_licences_and_missing_rights_evidence():
    mod = _load_module()
    markdown = mod.render_markdown()
    parsed = _parse_inventory_rows(markdown)

    # Curated Viquitexts overlap appears once with recorded licence and no missing rights.
    pesol = parsed["la-princesa-i-el-pesol"]
    assert "solapament corpus comptat 1 cop" in pesol[2]
    assert "ca.wikisource.org" in pesol[3]
    assert "CC BY-SA 4.0" in pesol[4]
    assert "Procedural" in pesol[5]
    assert pesol[6] == "Cap (registrada)"

    # The team-written tale records its repository and own licence.
    drac = parsed["drac-petit"]
    assert drac[3] == "<https://github.com/carlossnie/saltacontes>"
    assert drac[4] == "Pròpia de l'equip Saltacontes"
    assert drac[6] == "Cap (registrada)"

    corb = parsed["el-corb-i-la-guineu"]
    assert corb[4] == "CC BY-SA 4.0 (edició Viquitexts)"
    assert corb[6] == "Cap (registrada)"

    # External portal tale with web cover flags both text licence and web cover rights.
    poal = parsed["es-poal-florit"]
    assert "culturapagesa.cat" in poal[3]
    assert poal[4] == "pendent de verificar"
    assert "Web harmonitzada" in poal[5]
    assert "TODO-humà" in poal[6]
    assert "llicència del text" in poal[6]
    assert "portada web" in poal[6]

    # Complete rights count matches entries without TODO-humà.
    complete = [tid for tid, cells in parsed.items() if cells[6] == "Cap (registrada)"]
    missing = [tid for tid, cells in parsed.items() if "TODO-humà" in cells[6]]
    assert len(complete) == 20
    assert len(missing) == 206
    assert "| **Total biblioteca activa** | — | **226** | **9** | **217** | **20** | **206** |" in markdown
    assert len(complete) + len(missing) == 226


def test_repeat_runs_are_identical_and_committed_doc_matches(tmp_path: Path):
    env = {**os.environ, "DOTENV": "0", "PYTHONIOENCODING": "utf-8"}

    out1 = tmp_path / "run1.md"
    out2 = tmp_path / "run2.md"
    for target in (out1, out2):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--output", str(target)],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, proc.stderr

    bytes1 = out1.read_bytes()
    bytes2 = out2.read_bytes()
    assert bytes1 == bytes2
    assert DOC_PATH.read_bytes() == bytes1

    check_ok = subprocess.run(
        [sys.executable, str(SCRIPT), "--check", str(DOC_PATH)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert check_ok.returncode == 0, check_ok.stderr

    stale = tmp_path / "stale.md"
    stale.write_text("# stale\n", encoding="utf-8")
    check_fail = subprocess.run(
        [sys.executable, str(SCRIPT), "--check", str(stale)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert check_fail.returncode == 1
