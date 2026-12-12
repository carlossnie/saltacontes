"""Summarise filled M1 reading-trial worksheets (#16) offline.

Reads one or more Markdown worksheets produced by ``scripts/reading_trials.py`` (full
or batch, see #106) after the team filled them in, checks every row against the
active reader inventory (``reading_trials.load_library_summary()``) and prints a
Markdown report with:

- coverage by tale ID (valid trials out of ``--trials``, default 3) and the trial
  numbers still missing, so tales short of three trials are flagged;
- recognised (``encerts``), assisted (``avancos_assistits``) and missed (``falta``)
  totals, kept separate (assisted never adds to recognised);
- page coverage per tale: for each accepted take, whether it read the full tale
  (pages covered == tale pages) or only part of it, plus the page-readings summed
  across takes against the possible total (tale pages x ``--trials``). Counts carry
  no page identities, so this is never reported as unique pages (three one-page
  takes may all be page 1);
- every row that was rejected and why.

Only valid trials count. A row is ignored when blank, and rejected (never counted)
when it is a duplicate tale/trial key, has an unknown tale or trial number, has
missing/non-integer/negative counts, covers more pages than the tale has, reports
more recognised + missed words than the tale's expected words, or is flagged as a
capture or ASR failure. Reading-style and Notes cells are never output; no audio is
read or stored. Real results and sign-off stay in #16.

Usage (offline CLI example; each person filled their own batch):
    python scripts/summarize_reading_trials.py lot1.md lot2.md lot3.md lot4.md
    python scripts/summarize_reading_trials.py lot*.md --output resum.md --strict
``--strict`` exits with status 1 unless every inventory tale has all its trials.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRIALS = 3

HEADING_RE = re.compile(r"^###\s.*\(`([^`]+)`\)\s+—\s+Level\b")
# Values that mean "no failure" in the Capture fail / ASR fail columns.
NO_FAIL = {"", "no", "n", "0", "false", "-", "—", "cap", "none", "ok"}
COLUMNS = 9  # Trial | style | pages | recognised | assisted | missed | capture | asr | notes


def load_inventory() -> list[dict]:
    """Active reader inventory, exactly as the worksheet generator sees it."""
    spec = importlib.util.spec_from_file_location("reading_trials", ROOT / "scripts" / "reading_trials.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.load_library_summary()


@dataclass
class Row:
    source: str
    line: int
    tale_id: str
    cells: list[str]


@dataclass
class Summary:
    trials_per_tale: int
    inventory: list[dict]
    valid: dict[tuple[str, int], dict] = field(default_factory=dict)
    rejected: list[tuple[str, int, str, str]] = field(default_factory=list)  # source, line, tale, reason
    blank_rows: int = 0
    capture_fails: int = 0
    asr_fails: int = 0

    def coverage(self) -> list[dict]:
        out = []
        for tale in self.inventory:
            done = sorted(n for (tid, n) in self.valid if tid == tale["id"])
            missing = [n for n in range(1, self.trials_per_tale + 1) if n not in done]
            out.append({"id": tale["id"], "nivell": tale["nivell"], "valid": len(done), "missing": missing})
        return out

    def totals(self) -> dict[str, int]:
        keys = ("pages", "recognised", "assisted", "missed")
        return {k: sum(v[k] for v in self.valid.values()) for k in keys}

    def page_coverage(self) -> list[dict]:
        """Per tale: full vs partial accepted takes and page-readings vs possible.

        ``read`` sums page counts across accepted takes (page-readings, not unique
        pages); ``possible`` is ``pagines * trials_per_tale``.
        """
        out = []
        for tale in self.inventory:
            takes = sorted((n, v["pages"]) for (tid, n), v in self.valid.items() if tid == tale["id"])
            full = [n for n, p in takes if p == tale["pagines"]]
            partial = [n for n, p in takes if p < tale["pagines"]]
            out.append({
                "id": tale["id"], "pagines": tale["pagines"], "takes": takes,
                "full": len(full), "partial": len(partial),
                "read": sum(p for _, p in takes), "possible": tale["pagines"] * self.trials_per_tale,
            })
        return out

    @property
    def complete(self) -> bool:
        return all(not c["missing"] for c in self.coverage())


def _split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in body.split("|")]


def parse_worksheet(text: str, source: str = "<worksheet>") -> list[Row]:
    """Extract trial rows (with their tale ID) from the Per-Tale Trials section."""
    rows: list[Row] = []
    tale_id: str | None = None
    in_trials = False
    for num, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            in_trials = line.strip() == "## Per-Tale Trials"
            tale_id = None
            continue
        if not in_trials:
            continue
        m = HEADING_RE.match(line)
        if m:
            tale_id = m.group(1)
            continue
        if tale_id is None or not line.lstrip().startswith("|"):
            continue
        cells = _split_row(line)
        if not cells or cells[0].lower() == "trial" or set("".join(cells)) <= set("-: "):
            continue  # header or separator
        rows.append(Row(source, num, tale_id, cells))
    return rows


def _count(value: str) -> int | None:
    return int(value) if re.fullmatch(r"\d+", value) else None


def _failed(value: str) -> bool:
    return value.strip().strip("*`").lower() not in NO_FAIL


def summarise(
    worksheets: list[tuple[str, str]],
    inventory: list[dict],
    *,
    trials_per_tale: int = DEFAULT_TRIALS,
) -> Summary:
    """Validate rows from ``[(source, markdown), ...]`` against ``inventory``."""
    if trials_per_tale < 1:
        raise ValueError("trials_per_tale must be >= 1")
    tales = {t["id"]: t for t in inventory}
    summary = Summary(trials_per_tale, inventory)
    seen: set[tuple[str, int]] = set()

    for source, text in worksheets:
        for row in parse_worksheet(text, source):
            def reject(reason: str) -> None:
                summary.rejected.append((row.source, row.line, row.tale_id, reason))

            cells = (row.cells + [""] * COLUMNS)[:COLUMNS]
            if len(row.cells) > COLUMNS:
                reject(f"expected {COLUMNS} columns, found {len(row.cells)}")
                continue
            trial_cell, _style, pages, rec, assisted, missed, cap, asr, _notes = cells
            if not any(c for c in (pages, rec, assisted, missed, cap, asr)):
                summary.blank_rows += 1
                continue
            tale = tales.get(row.tale_id)
            if tale is None:
                reject("tale not in the active inventory")
                continue
            trial = _count(trial_cell)
            if trial is None or not 1 <= trial <= trials_per_tale:
                reject(f"trial number {trial_cell!r} not in 1..{trials_per_tale}")
                continue
            key = (row.tale_id, trial)
            if key in seen:
                reject(f"duplicate tale/trial key (trial {trial})")
                continue
            seen.add(key)
            cap_fail, asr_fail = _failed(cap), _failed(asr)
            if cap_fail or asr_fail:
                summary.capture_fails += cap_fail
                summary.asr_fails += asr_fail
                kinds = " + ".join(k for k, f in (("capture", cap_fail), ("ASR", asr_fail)) if f)
                reject(f"{kinds} failure (trial {trial})")
                continue
            values = {"pages": _count(pages), "recognised": _count(rec), "assisted": _count(assisted), "missed": _count(missed)}
            bad = [k for k, v in values.items() if v is None]
            if bad:
                reject(f"missing or non-integer {', '.join(bad)} (trial {trial})")
                continue
            if values["pages"] > tale["pagines"]:
                reject(f"pages covered {values['pages']} > {tale['pagines']} (trial {trial})")
                continue
            if values["recognised"] + values["missed"] > tale["paraules"]:
                reject(f"recognised + missed > {tale['paraules']} expected words (trial {trial})")
                continue
            if values["assisted"] > tale["paraules"]:
                reject(f"assisted advances > {tale['paraules']} expected words (trial {trial})")
                continue
            summary.valid[key] = values
    return summary


def render_report(summary: Summary, sources: list[str]) -> str:
    cov = summary.coverage()
    totals = summary.totals()
    pages = summary.page_coverage()
    complete = sum(1 for c in cov if not c["missing"])
    n = summary.trials_per_tale
    lines = [
        "# Reading Trials Summary (M1 / #16)",
        "",
        f"Worksheets: {len(sources)} · Inventory: **{len(cov)} tales** · Trials required: **{n}/tale**.",
        "",
        f"- Coverage: **{complete}/{len(cov)} tales complete** · "
        f"**{len(summary.valid)}/{len(cov) * n} valid trials** · {len(cov) - complete} tales short of {n} trials.",
        f"- Recognised (`encerts`): **{totals['recognised']}** · Assisted advances (`avancos_assistits`): "
        f"**{totals['assisted']}** · Missed (`falta`): **{totals['missed']}**.",
        f"- Page coverage: {sum(c['full'] for c in pages)} full-tale takes · "
        f"{sum(c['partial'] for c in pages)} partial takes · "
        f"page-readings {totals['pages']}/{sum(c['possible'] for c in pages)} possible "
        "(summed across takes, not unique pages).",
        f"- Rejected rows: {len(summary.rejected)} (capture fails: {summary.capture_fails}, "
        f"ASR fails: {summary.asr_fails}) · Blank rows ignored: {summary.blank_rows}.",
        "",
        "## Coverage by tale",
        "",
        "| Tale ID | Level | Valid trials | Missing trials | Status |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in cov:
        missing = ", ".join(map(str, c["missing"])) or "—"
        status = "complete" if not c["missing"] else f"SHORT ({c['valid']}/{n})"
        lines.append(f"| `{c['id']}` | {c['nivell']} | {c['valid']}/{n} | {missing} | {status} |")
    lines += [
        "",
        "## Page coverage by tale",
        "",
        "Accepted takes only. *Full* = the take covered every page of the tale; *partial* = fewer pages. "
        "*Page-readings* sum the page counts across takes against tale pages x trials; counts do not say "
        "which pages were read, so this is not a count of unique pages.",
        "",
        "| Tale ID | Pages | Full takes | Partial takes | Pages per take | Page-readings |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for c in pages:
        per_take = ", ".join(f"T{n}: {p}/{c['pagines']}" for n, p in c["takes"]) or "—"
        lines.append(f"| `{c['id']}` | {c['pagines']} | {c['full']} | {c['partial']} | {per_take} | "
                     f"{c['read']}/{c['possible']} |")
    lines += ["", "## Rejected rows", ""]
    if summary.rejected:
        lines += ["| Worksheet | Line | Tale ID | Reason |", "| --- | --- | --- | --- |"]
        for source, line, tale_id, reason in summary.rejected:
            lines.append(f"| {source} | {line} | `{tale_id}` | {reason} |")
    else:
        lines.append("None.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Summarise filled reading-trial worksheets (offline).")
    ap.add_argument("worksheets", nargs="+", type=Path, help="Filled Markdown worksheets (full or batches).")
    ap.add_argument("--trials", type=int, default=DEFAULT_TRIALS, help=f"Trials required per tale (default {DEFAULT_TRIALS}).")
    ap.add_argument("-o", "--output", type=Path, default=None, help="Write the report here (UTF-8) instead of stdout.")
    ap.add_argument("--strict", action="store_true", help="Exit 1 unless every tale has all its trials.")
    args = ap.parse_args(argv)
    if args.trials < 1:
        ap.error("--trials must be >= 1")
    for path in args.worksheets:
        if not path.is_file():
            ap.error(f"worksheet not found: {path}")

    docs = [(p.name, p.read_text(encoding="utf-8")) for p in args.worksheets]
    summary = summarise(docs, load_inventory(), trials_per_tale=args.trials)
    report = render_report(summary, [name for name, _ in docs])
    if args.output is not None:
        args.output.write_text(report, encoding="utf-8")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print(report, end="")
    return 1 if args.strict and not summary.complete else 0


if __name__ == "__main__":
    raise SystemExit(main())
