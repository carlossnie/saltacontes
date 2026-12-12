"""Unit tests for scripts/check_reader_timing.py (no Playwright required)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "check_reader_timing.py"

spec = importlib.util.spec_from_file_location("check_reader_timing", SCRIPT_PATH)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def _snap(t: float, ok: list[int], actual: int, *, aprox: list[int] | None = None, amber: list[int] | None = None) -> dict:
    return {"t": t, "ok": list(ok), "aprox": list(aprox or []), "amber": list(amber or []), "actual": actual}


def _baseline() -> tuple[dict, list[dict], list[dict], float]:
    t0 = 1000.0
    ready = {"ok": [], "aprox": [], "amber": [], "actual": 0}
    previews = [
        {"n": 0, "sentit": mod.TRANSCRIPTS[0], "t": 1800.0},
        {"n": 1, "sentit": mod.TRANSCRIPTS[1], "t": 3300.0},
        {"n": 2, "sentit": mod.TRANSCRIPTS[2], "t": 4800.0},
        {"n": 3, "sentit": mod.TRANSCRIPTS[3], "t": 6300.0},
    ]
    log = [
        _snap(900.0, [], 0),
        _snap(1810.0, [0], 1),
        _snap(3315.0, [0, 1, 2, 3], 4),
        # preview 2 ("Una vegada") changes nothing in the DOM
        _snap(6320.0, list(range(10)), 10),
    ]
    return ready, previews, log, t0


def _collect(ready: dict, previews: list[dict], log: list[dict], t0: float | None) -> tuple[list[tuple[bool, str]], dict]:
    results: list[tuple[bool, str]] = []

    def check(ok: bool, what: str) -> None:
        results.append((ok, what))

    summary = mod.evaluate_run("0 ms delay", ready, previews, log, t0, check)
    return results, summary


def test_clean_sequence_passes_and_reports_confirmed_advances():
    ready, previews, log, t0 = _baseline()
    results, summary = _collect(ready, previews, log, t0)

    assert all(ok for ok, _ in results), [msg for ok, msg in results if not ok]
    assert summary["first_ms"] == 810
    assert summary["advances_ms"] == [810, 2315, 5320]
    assert summary["gaps_ms"] == [1505, 3005]
    assert summary["unchanged"] == [3]
    assert summary["confirmed_steps"] == [[0], [0, 1, 2, 3], list(range(10))]


def test_rejects_equal_count_swap_after_shorter_preview():
    ready, previews, log, t0 = _baseline()
    # Same confirmed total (4 -> 4) and same cursor (4 -> 4), but word 3 was lost and word 17 appeared
    log.insert(3, _snap(4810.0, [0, 1, 2, 17], 4))
    results, _ = _collect(ready, previews, log, t0)

    failed = [msg for ok, msg in results if not ok]
    assert any("preserves confirmed word identities" in msg and "lost=[3]" in msg and "added=[17]" in msg for msg in failed), failed
    assert any("confirmed words never lost" in msg for msg in failed), failed


def test_rejects_missing_and_nonzero_ready_target():
    for bad_actual in (-1, 1, 5):
        ready, previews, log, t0 = _baseline()
        ready["actual"] = bad_actual
        results, _ = _collect(ready, previews, log, t0)
        failed = [msg for ok, msg in results if not ok]
        assert any("ready target is word 0" in msg for msg in failed), (bad_actual, failed)


def test_aprox_is_not_counted_as_confirmed_green():
    ready, previews, log, t0 = _baseline()
    # Replace all .ok with .aprox only
    log = [
        _snap(900.0, [], 0),
        _snap(1810.0, [], 1, aprox=[0]),
        _snap(3315.0, [], 4, aprox=[0, 1, 2, 3]),
        _snap(6320.0, [], 10, aprox=list(range(10))),
    ]
    results, summary = _collect(ready, previews, log, t0)

    failed = [msg for ok, msg in results if not ok]
    assert any("«Una i»" in msg for msg in failed), failed
    assert any("confirmed green appeared" in msg for msg in failed), failed
    assert summary["first_ms"] is None
    assert summary["advances_ms"] == []


def test_rejects_una_i_skipped_cue_or_distant_jump():
    # Skipped-word cue (amber) on "Una i"
    ready, previews, log, t0 = _baseline()
    log[1] = _snap(1810.0, [0], 1, amber=[1])
    results, _ = _collect(ready, previews, log, t0)
    failed = [msg for ok, msg in results if not ok]
    assert any("«Una i»" in msg for msg in failed), failed
    assert any("no amber" in msg for msg in failed), failed

    # Distant jump to word 17 ("i") on "Una i"
    ready, previews, log, t0 = _baseline()
    log[1] = _snap(1810.0, [0, 17], 18)
    results, _ = _collect(ready, previews, log, t0)
    failed = [msg for ok, msg in results if not ok]
    assert any("«Una i»" in msg for msg in failed), failed
