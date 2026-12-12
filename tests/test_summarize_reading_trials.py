"""Tests for the offline M1 reading-trials summariser (#127)."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # dataclasses need the module registered
    spec.loader.exec_module(mod)
    return mod


SUM = _load("summarize_reading_trials")
GEN = _load("reading_trials")

INVENTORY = [
    {"id": f"conte-{i}", "titol": f"Conte {i}", "nivell": 1 + i // 2, "nivell_etiqueta": "Inici",
     "pagines": 3, "frases": 6, "paraules": 40, "page_map": "P1 (S1-S2), P2 (S3-S4), P3 (S5-S6)"}
    for i in range(4)
]


def _blank_batches(batches: int = 2) -> list[str]:
    return [GEN.render_worksheet(INVENTORY, batch=b, batches=batches) for b in range(1, batches + 1)]


def _fill(markdown: str, tale_id: str, trial: int, cells: str) -> str:
    """Replace the blank row ``trial`` of ``tale_id`` with ``| trial | cells |``."""
    head, rest = markdown.split(f"(`{tale_id}`)", 1)
    blank = f"| {trial} | | | | | | | | | | |"
    assert blank in rest
    return head + f"(`{tale_id}`)" + rest.replace(blank, f"| {trial} | {cells} |", 1)


GOOD = "accented-L2 | 3 | 30 | 1 | 5 | no | no | | | private note Aya"


def _complete_sheets() -> list[tuple[str, str]]:
    sheets = _blank_batches()
    for idx, sheet in enumerate(sheets):
        for tale in GEN.select_batch(INVENTORY, idx + 1, 2):
            for trial in (1, 2, 3):
                sheet = _fill(sheet, tale["id"], trial, GOOD)
        sheets[idx] = sheet
    return [(f"lot{i + 1}.md", s) for i, s in enumerate(sheets)]


def test_complete_synthetic_fixture_reports_full_coverage_and_separate_totals():
    summary = SUM.summarise(_complete_sheets(), INVENTORY)
    assert summary.complete
    assert len(summary.valid) == 12
    assert summary.totals() == {"pages": 36, "recognised": 360, "assisted": 12, "missed": 60}
    assert not summary.rejected and summary.blank_rows == 0
    report = SUM.render_report(summary, ["lot1.md", "lot2.md"])
    assert "**4/4 tales complete**" in report
    assert "Recognised (`encerts`): **360**" in report
    assert "Assisted advances (`avancos_assistits`): **12**" in report
    assert "Missed (`falta`): **60**" in report
    # Personal notes and reading-style cells never reach the report.
    assert "Aya" not in report and "private note" not in report and "accented-L2" not in report


def test_blank_worksheets_cover_nothing_and_flag_every_missing_trial():
    summary = SUM.summarise([(f"lot{i}.md", s) for i, s in enumerate(_blank_batches())], INVENTORY)
    assert not summary.valid and not summary.complete
    assert summary.blank_rows == 12
    assert all(c["missing"] == [1, 2, 3] for c in summary.coverage())
    report = SUM.render_report(summary, ["a", "b"])
    assert "**0/4 tales complete**" in report and "SHORT (0/3)" in report


def test_partial_tale_is_flagged_short_with_missing_trial_numbers():
    sheets = _complete_sheets()
    name, text = sheets[0]
    sheets[0] = (name, text.replace(f"| 2 | {GOOD} |", "| 2 | | | | | | | | | | |", 1))
    summary = SUM.summarise(sheets, INVENTORY)
    short = [c for c in summary.coverage() if c["missing"]]
    assert short == [{"id": "conte-0", "nivell": 1, "valid": 2, "missing": [2]}]
    assert summary.blank_rows == 1


def test_duplicate_keys_across_and_within_worksheets_cannot_inflate_coverage():
    sheet = _fill(_blank_batches(1)[0], "conte-0", 1, GOOD)
    # Same worksheet passed twice, plus a second row reusing trial 1 inside one sheet.
    doubled = sheet.replace(f"| 1 | {GOOD} |", f"| 1 | {GOOD} |\n| 1 | {GOOD} |", 1)
    summary = SUM.summarise([("a.md", doubled), ("b.md", sheet)], INVENTORY)
    assert list(summary.valid) == [("conte-0", 1)]
    assert summary.totals()["recognised"] == 30
    assert sum("duplicate" in r[3] for r in summary.rejected) == 2
    assert summary.coverage()[0]["missing"] == [2, 3]


def test_inconsistent_counts_are_rejected():
    bad = {
        1: "s | 4 | 10 | 0 | 0 | no | no | | | ",      # more pages than the tale has
        2: "s | 3 | 35 | 0 | 10 | no | no | | | ",     # recognised + missed > expected words
        3: "s | 3 | -1 | 0 | 2 | no | no | | | ",      # negative
    }
    sheet = _blank_batches(1)[0]
    for trial, cells in bad.items():
        sheet = _fill(sheet, "conte-0", trial, cells)
    sheet = _fill(sheet, "conte-1", 1, "s | 3 | 20 | | 2 | no | no | | | ")   # missing assisted
    sheet = _fill(sheet, "conte-1", 2, "s | 2 | 20 | 50 | 2 | no | no | | | ")  # assisted > words
    sheet = _fill(sheet, "conte-1", 3, "s | three | 20 | 0 | 2 | no | no | | | ")  # non-integer
    summary = SUM.summarise([("x.md", sheet)], INVENTORY)
    assert not summary.valid
    assert len(summary.rejected) == 6
    reasons = " ".join(r[3] for r in summary.rejected)
    assert "pages covered 4 > 3" in reasons and "recognised + missed" in reasons
    assert "assisted advances >" in reasons and "non-integer" in reasons


def test_capture_and_asr_failures_do_not_count():
    sheet = _blank_batches(1)[0]
    sheet = _fill(sheet, "conte-2", 1, "s | 3 | 30 | 0 | 2 | yes | no | 1500 | 1400 | mic denied")
    sheet = _fill(sheet, "conte-2", 2, "s | 3 | 30 | 0 | 2 | no | 503 | 1600 | 1500 | ")
    sheet = _fill(sheet, "conte-2", 3, "s | | | | | x | x | | | ")
    summary = SUM.summarise([("x.md", sheet)], INVENTORY)
    assert not summary.valid
    assert summary.capture_fails == 2 and summary.asr_fails == 2
    assert summary.coverage()[2]["missing"] == [1, 2, 3]
    assert summary.totals()["recognised"] == 0
    assert summary.timing_summary()["measured_trials"] == 0
    assert "mic denied" not in SUM.render_report(summary, ["x.md"])


def test_unknown_tale_and_trial_number_out_of_range_are_rejected():
    sheet = _blank_batches(1)[0]
    sheet = sheet.replace("(`conte-3`)", "(`conte-retirat`)")
    sheet = _fill(sheet, "conte-retirat", 1, GOOD)
    sheet = sheet.replace("| 2 | | | | | | | | | | |", f"| 4 | {GOOD} |", 1)
    summary = SUM.summarise([("x.md", sheet)], INVENTORY)
    assert not summary.valid
    reasons = [r[3] for r in summary.rejected]
    assert "tale not in the active inventory" in reasons
    assert any("trial number '4'" in r for r in reasons)


def test_cli_reads_multiple_worksheets_offline(tmp_path: Path):
    blank = GEN.render_worksheet()  # real active inventory, all blank
    lot1, lot2 = tmp_path / "lot1.md", tmp_path / "lot2.md"
    lot1.write_text(blank, encoding="utf-8")
    lot2.write_text(blank, encoding="utf-8")
    out = tmp_path / "resum.md"
    env = {**os.environ, "DOTENV": "0", "LLM_PROVIDER": "mock", "ASR_PROVIDER": "mock"}
    cmd = [sys.executable, str(ROOT / "scripts" / "summarize_reading_trials.py"), str(lot1), str(lot2), "-o", str(out)]
    res = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    report = out.read_text(encoding="utf-8")
    n = len(GEN.load_library_summary())
    assert f"**0/{n} tales complete**" in report and "Worksheets: 2" in report
    strict = subprocess.run(cmd + ["--strict"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert strict.returncode == 1


LONG_INVENTORY = [
    {"id": f"llarg-{i}", "titol": f"Llarg {i}", "nivell": 3, "nivell_etiqueta": "Mitjà",
     "pagines": 5, "frases": 10, "paraules": 80, "page_map": "P1 (S1-S2), P2 (S3-S4), P3 (S5-S6), P4 (S7-S8), P5 (S9-S10)"}
    for i in range(4)
]


def test_page_coverage_separates_partial_takes_from_full_readings():
    sheet = GEN.render_worksheet(LONG_INVENTORY, batch=1, batches=1)
    one_page = "accented-L2 | 1 | 8 | 0 | 2 | no | no | | | private note Aya"
    full = "s | 5 | 60 | 2 | 10 | no | no | | | "
    for trial in (1, 2, 3):
        sheet = _fill(sheet, "llarg-0", trial, one_page)   # three one-page takes
        sheet = _fill(sheet, "llarg-1", trial, full)       # three full readings
    sheet = _fill(sheet, "llarg-2", 1, full)               # trials 2 and 3 missing
    sheet = _fill(sheet, "llarg-3", 1, "s | 5 | 60 | 0 | 2 | yes | no | | | mic denied")  # capture fail
    sheet = _fill(sheet, "llarg-3", 2, "s | 2 | 20 | 0 | 2 | no | no | | | ")
    # Duplicate of llarg-3 trial 2 (a full reading) must not count.
    sheet = sheet.replace("| 2 | s | 2 | 20 | 0 | 2 | no | no | | |  |",
                          "| 2 | s | 2 | 20 | 0 | 2 | no | no | | |  |\n| 2 | " + full + " |", 1)
    summary = SUM.summarise([("x.md", sheet)], LONG_INVENTORY)
    assert sum("duplicate" in r[3] for r in summary.rejected) == 1
    assert summary.capture_fails == 1
    cov = {c["id"]: c for c in summary.page_coverage()}
    assert cov["llarg-0"] == {"id": "llarg-0", "pagines": 5, "takes": [(1, 1), (2, 1), (3, 1)],
                              "full": 0, "partial": 3, "read": 3, "possible": 15}
    assert (cov["llarg-1"]["full"], cov["llarg-1"]["partial"], cov["llarg-1"]["read"]) == (3, 0, 15)
    assert (cov["llarg-2"]["full"], cov["llarg-2"]["partial"], cov["llarg-2"]["read"]) == (1, 0, 5)
    assert cov["llarg-3"]["takes"] == [(2, 2)]
    assert (cov["llarg-3"]["full"], cov["llarg-3"]["partial"], cov["llarg-3"]["read"]) == (0, 1, 2)
    # Eligibility is unchanged: partial takes still count as valid trials.
    assert next(c for c in summary.coverage() if c["id"] == "llarg-0")["missing"] == []
    report = SUM.render_report(summary, ["x.md"])
    assert "## Page coverage by tale" in report
    assert "| `llarg-0` | 5 | 0 | 3 | T1: 1/5, T2: 1/5, T3: 1/5 | 3/15 |" in report
    assert "| `llarg-1` | 5 | 3 | 0 | T1: 5/5, T2: 5/5, T3: 5/5 | 15/15 |" in report
    assert "| `llarg-2` | 5 | 1 | 0 | T1: 5/5 | 5/15 |" in report
    assert "4 full-tale takes · 4 partial takes · page-readings 25/60 possible" in report
    assert "not unique pages" in report and "unique pages:" not in report.lower()
    for private in ("Aya", "private note", "accented-L2", "mic denied"):
        assert private not in report


def _legacy_worksheet(tales: list[dict]) -> str:
    """Build an old 9-column worksheet (before timing columns were added)."""
    lines = ["# Team Reading Trials Worksheet (M1 / #16)", "", "## Per-Tale Trials", ""]
    for t in tales:
        lines += [
            f"### {t['titol']} (`{t['id']}`) — Level {t['nivell']} ({t['nivell_etiqueta']})",
            "",
            f"| Trial | Reading style / accent (no names) | Pages covered (of {t['pagines']}) | "
            "Recognised (`encerts`) | Assisted advances (`avancos_assistits`) | Missed (`falta`) | "
            "Capture fail | ASR fail | Notes |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            "| 1 | accented-L2 | 3 | 30 | 1 | 5 | no | no | 1800 |",
            "| 2 | child-like | 2 | 25 | 0 | 4 | no | no | private note Aya |",
            "| 3 | clear | 3 | 32 | 2 | 3 | no | no | |",
            "",
        ]
    lines += ["## Negative Controls", ""]
    return "\n".join(lines)


def test_legacy_nine_column_worksheets_keep_same_totals_and_ignore_notes_as_timing():
    old_sheet = _legacy_worksheet(INVENTORY)
    summary = SUM.summarise([("old.md", old_sheet)], INVENTORY)
    assert summary.complete
    assert len(summary.valid) == 12
    assert not summary.rejected
    assert summary.totals() == {"pages": 32, "recognised": 348, "assisted": 12, "missed": 48}
    timing = summary.timing_summary()
    assert timing["measured_trials"] == 0
    assert timing["first_green"] == {"trials": 0, "min": None, "median": None, "mean": None, "max": None}
    assert timing["advance_gaps"] == {"trials": 0, "intervals": 0, "min": None, "median": None, "mean": None, "max": None}
    assert timing["invalid_cells"] == 0
    report = SUM.render_report(summary, ["old.md"])
    assert "**4/4 tales complete**" in report
    assert "**0/12 measured valid trials**" in report
    assert "Aya" not in report and "private note" not in report


def test_valid_timing_aggregates_across_multiple_batches():
    batch1, batch2 = _blank_batches(2)
    batch1 = _fill(batch1, "conte-0", 1, "s | 3 | 30 | 1 | 5 | no | no | 1500 | 1400, 1600 | note A")
    batch1 = _fill(batch1, "conte-0", 2, "s | 3 | 30 | 0 | 4 | no | no | 1800 ms | 1700; 1900 | note B")
    batch1 = _fill(batch1, "conte-1", 1, "s | 2 | 20 | 0 | 2 | no | no | 2100 | - | single advance")
    batch2 = _fill(batch2, "conte-2", 1, "s | 3 | 28 | 1 | 3 | no | no | 1600 | 1500 1800 | note C")
    batch2 = _fill(batch2, "conte-3", 1, "s | 3 | 29 | 0 | 2 | no | no | n/a | 1300 | missed onset")

    summary = SUM.summarise([("lot1.md", batch1), ("lot2.md", batch2)], INVENTORY)
    assert len(summary.valid) == 5
    assert not summary.rejected
    timing = summary.timing_summary()
    assert timing["measured_trials"] == 5
    assert timing["invalid_cells"] == 0
    # First green: [1500, 1800, 2100, 1600] -> min 1500, median 1700, mean 1750, max 2100
    assert timing["first_green"] == {"trials": 4, "min": 1500, "median": 1700.0, "mean": 1750.0, "max": 2100}
    # Advance gaps: [1400, 1600, 1700, 1900, 1500, 1800, 1300] -> 7 intervals across 4 trials
    assert timing["advance_gaps"] == {"trials": 4, "intervals": 7, "min": 1300, "median": 1600, "mean": 1600.0, "max": 1900}

    report = SUM.render_report(summary, ["lot1.md", "lot2.md"])
    assert "**5/5 measured valid trials**" in report
    assert "| Speech onset -> first confirmed green | 4 trials | 1500 | 1700 | 1750 | 2100 |" in report
    assert "| Subsequent confirmed advance intervals | 7 intervals (4 trials) | 1300 | 1600 | 1600 | 1900 |" in report
    for private in ("note A", "note B", "note C", "single advance", "missed onset"):
        assert private not in report


def test_blank_and_invalid_timing_do_not_reject_valid_trials_or_leak_text():
    sheet = _blank_batches(1)[0]
    sheet = _fill(sheet, "conte-0", 1, "s | 3 | 30 | 0 | 2 | no | no | | | ")
    sheet = _fill(sheet, "conte-0", 2, "s | 3 | 30 | 0 | 2 | no | no | - | n/a | ")
    sheet = _fill(sheet, "conte-0", 3, "s | 3 | 30 | 0 | 2 | no | no | fast Aya | 1600, bad | ")
    sheet = _fill(sheet, "conte-1", 1, "s | 3 | 30 | 0 | 2 | no | no | -50 | 1.5s | ")
    sheet = _fill(sheet, "conte-1", 2, "s | 3 | 30 | 0 | 2 | no | no | 1750 | 1500, nope | ")

    summary = SUM.summarise([("x.md", sheet)], INVENTORY)
    assert len(summary.valid) == 5
    assert not summary.rejected
    # conte-0 is complete (3/3) even with blank and invalid timing cells.
    assert next(c for c in summary.coverage() if c["id"] == "conte-0")["missing"] == []
    timing = summary.timing_summary()
    assert timing["measured_trials"] == 1
    assert timing["first_green"] == {"trials": 1, "min": 1750, "median": 1750, "mean": 1750, "max": 1750}
    assert timing["advance_gaps"] == {"trials": 0, "intervals": 0, "min": None, "median": None, "mean": None, "max": None}
    assert timing["invalid_cells"] == 5  # fast Aya, "1600, bad", -50, 1.5s, "1500, nope"

    report = SUM.render_report(summary, ["x.md"])
    assert "**1/5 measured valid trials** · invalid timing values ignored: 5" in report
    assert "Aya" not in report and "fast" not in report and "nope" not in report


def test_timing_only_entry_is_rejected_and_cannot_count_toward_three_readings():
    sheet = _blank_batches(1)[0]
    sheet = _fill(sheet, "conte-0", 1, "s | 3 | 30 | 0 | 2 | no | no | 1600 | 1500 | ")
    sheet = _fill(sheet, "conte-0", 2, "s | 3 | 30 | 0 | 2 | no | no | 1800 | 1700 | ")
    sheet = _fill(sheet, "conte-0", 3, "s | | | | | | | 1400 | 1300, 1200 | timing only")

    summary = SUM.summarise([("x.md", sheet)], INVENTORY)
    assert len(summary.valid) == 2
    assert len(summary.rejected) == 1
    assert "timing-only" in summary.rejected[0][3]
    cov0 = next(c for c in summary.coverage() if c["id"] == "conte-0")
    assert cov0["valid"] == 2 and cov0["missing"] == [3]
    # Timing from the rejected timing-only row (1400, 1300, 1200) must not enter aggregates.
    timing = summary.timing_summary()
    assert timing["measured_trials"] == 2
    assert timing["first_green"] == {"trials": 2, "min": 1600, "median": 1700.0, "mean": 1700.0, "max": 1800}
    assert timing["advance_gaps"] == {"trials": 2, "intervals": 2, "min": 1500, "median": 1600.0, "mean": 1600.0, "max": 1700}
    report = SUM.render_report(summary, ["x.md"])
    assert "SHORT (2/3)" in report
    assert "timing only" not in report


def test_valid_repeat_in_second_worksheet_counts_after_capture_and_asr_failures():
    lot1 = _blank_batches(1)[0]
    lot1 = _fill(lot1, "conte-0", 1, "accented-L2 | 1 | 5 | 0 | 2 | yes | no | 900 | 800 | mic denied Aya")
    lot1 = _fill(lot1, "conte-0", 2, "child-like | 2 | 10 | 1 | 4 | no | 503 | 950 | 850 | gateway timeout")

    lot2 = _blank_batches(1)[0]
    lot2 = _fill(lot2, "conte-0", 1, "accented-L2 | 3 | 30 | 1 | 5 | no | no | 1500 | 1400, 1600 | clean repeat 1")
    lot2 = _fill(lot2, "conte-0", 2, "child-like | 2 | 24 | 0 | 3 | no | no | 1800 | 1700 | clean repeat 2")

    for order in ([("lot1.md", lot1), ("lot2.md", lot2)], [("lot2.md", lot2), ("lot1.md", lot1)]):
        summary = SUM.summarise(order, INVENTORY)
        assert sorted(summary.valid) == [("conte-0", 1), ("conte-0", 2)]
        assert summary.totals() == {"pages": 5, "recognised": 54, "assisted": 1, "missed": 8}
        cov0 = next(c for c in summary.coverage() if c["id"] == "conte-0")
        assert cov0["valid"] == 2 and cov0["missing"] == [3]
        assert summary.capture_fails == 1 and summary.asr_fails == 1
        assert len(summary.rejected) == 2
        reasons = {r[3] for r in summary.rejected}
        assert reasons == {"capture failure (trial 1)", "ASR failure (trial 2)"}
        timing = summary.timing_summary()
        assert timing["measured_trials"] == 2
        assert timing["first_green"] == {"trials": 2, "min": 1500, "median": 1650.0, "mean": 1650.0, "max": 1800}
        assert timing["advance_gaps"] == {"trials": 2, "intervals": 3, "min": 1400, "median": 1600, "mean": 1566.6666666666667, "max": 1700}

        report = SUM.render_report(summary, [name for name, _ in order])
        assert "Rejected rows: 2 (capture fails: 1, ASR fails: 1)" in report
        assert "| `conte-0` | 1 | 2/3 | 3 | SHORT (2/3) |" in report
        for private in ("Aya", "mic denied", "gateway timeout", "clean repeat", "accented-L2", "child-like"):
            assert private not in report


def test_valid_repeat_counts_after_malformed_first_attempt_and_preserves_legacy_format():
    bad_sheet = _blank_batches(1)[0]
    bad_sheet = _fill(bad_sheet, "conte-0", 1, "s | three | 20 | 0 | 2 | no | no | 900 | 800 | bad count Aya")
    bad_sheet = _fill(bad_sheet, "conte-0", 2, "s | 5 | 20 | 0 | 2 | no | no | 910 | 810 | too many pages")
    bad_sheet = _fill(bad_sheet, "conte-0", 3, "s | | | | | | | 920 | 820 | timing only")
    bad_sheet = _fill(bad_sheet, "conte-1", 1, "s | 3 | 20 | 0 | 2 | no | no | | | extra | col")

    repeat_sheet = _blank_batches(1)[0]
    repeat_sheet = _fill(repeat_sheet, "conte-0", 1, "s | 3 | 30 | 1 | 4 | no | no | 1600 | 1500 | ok 1")
    repeat_sheet = _fill(repeat_sheet, "conte-0", 2, "s | 3 | 28 | 0 | 3 | no | no | | | optional blank timing")
    repeat_sheet = _fill(repeat_sheet, "conte-0", 3, "s | 2 | 22 | 2 | 1 | no | no | bad-val | - | invalid timing ok")

    # Legacy 9-column worksheet repeats conte-1 trial 1.
    legacy_repeat = _legacy_worksheet([INVENTORY[1]])

    summary = SUM.summarise(
        [("bad.md", bad_sheet), ("repeat.md", repeat_sheet), ("legacy.md", legacy_repeat)],
        INVENTORY,
    )
    assert sorted(summary.valid) == [
        ("conte-0", 1), ("conte-0", 2), ("conte-0", 3),
        ("conte-1", 1), ("conte-1", 2), ("conte-1", 3),
    ]
    cov = {c["id"]: c for c in summary.coverage()}
    assert cov["conte-0"]["missing"] == [] and cov["conte-1"]["missing"] == []
    assert len(summary.rejected) == 4
    reasons = " | ".join(r[3] for r in summary.rejected)
    assert "non-integer pages" in reasons
    assert "pages covered 5 > 3" in reasons
    assert "timing-only" in reasons
    assert "expected 11 columns" in reasons
    # Totals = conte-0 (8, 80, 3, 8) + legacy conte-1 (8, 87, 3, 12)
    assert summary.totals() == {"pages": 16, "recognised": 167, "assisted": 6, "missed": 20}
    timing = summary.timing_summary()
    assert timing["measured_trials"] == 1
    assert timing["first_green"] == {"trials": 1, "min": 1600, "median": 1600, "mean": 1600, "max": 1600}
    assert timing["advance_gaps"] == {"trials": 1, "intervals": 1, "min": 1500, "median": 1500, "mean": 1500, "max": 1500}
    assert timing["invalid_cells"] == 1
    report = SUM.render_report(summary, ["bad.md", "repeat.md", "legacy.md"])
    for private in ("Aya", "bad count", "too many pages", "timing only", "optional blank timing", "bad-val"):
        assert private not in report


def test_two_valid_rows_same_key_keep_only_first_valid_even_after_rejected_attempt():
    failed = _fill(_blank_batches(1)[0], "conte-0", 1, "s | 1 | 10 | 0 | 5 | yes | no | 999 | 999 | failed first")
    first_valid = _fill(_blank_batches(1)[0], "conte-0", 1, "s | 2 | 25 | 1 | 3 | no | no | 1500 | 1400 | first valid")
    second_valid = _fill(_blank_batches(1)[0], "conte-0", 1, "s | 3 | 35 | 0 | 1 | no | no | bad-ms | nope | second valid")

    summary = SUM.summarise(
        [("fail.md", failed), ("ok1.md", first_valid), ("ok2.md", second_valid)],
        INVENTORY,
    )
    assert list(summary.valid) == [("conte-0", 1)]
    assert summary.totals() == {"pages": 2, "recognised": 25, "assisted": 1, "missed": 3}
    assert summary.capture_fails == 1 and summary.asr_fails == 0
    assert len(summary.rejected) == 2
    assert summary.rejected[0][0] == "fail.md" and "capture failure (trial 1)" in summary.rejected[0][3]
    assert summary.rejected[1][0] == "ok2.md" and "duplicate tale/trial key (trial 1)" in summary.rejected[1][3]
    timing = summary.timing_summary()
    assert timing["measured_trials"] == 1
    assert timing["first_green"] == {"trials": 1, "min": 1500, "median": 1500, "mean": 1500, "max": 1500}
    assert timing["advance_gaps"] == {"trials": 1, "intervals": 1, "min": 1400, "median": 1400, "mean": 1400, "max": 1400}
    assert timing["invalid_cells"] == 0
    cov0 = next(c for c in summary.coverage() if c["id"] == "conte-0")
    assert cov0["valid"] == 1 and cov0["missing"] == [2, 3]
    report = SUM.render_report(summary, ["fail.md", "ok1.md", "ok2.md"])
    for private in ("failed first", "first valid", "second valid", "bad-ms", "nope"):
        assert private not in report
