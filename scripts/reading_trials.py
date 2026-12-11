"""Generate an offline Markdown worksheet for M1 team reading trials (#16).

Reads the pinned tale library in ``backend/app/data/contes/`` without network or
model calls and prints a blank per-tale checklist (3 trial rows per tale) for
collecting accented/child-like reading evidence and negative controls.

Usage:
    python scripts/reading_trials.py
    python scripts/reading_trials.py --output trials.md
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Keep the script strictly offline and independent of any local .env file.
os.environ.setdefault("DOTENV", "0")

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.domain import contes  # noqa: E402
from app.domain.text import tokens  # noqa: E402

DEFAULT_TRIALS = 3
NEGATIVE_CONTROL_CASES = (
    "Silence / ambient noise",
    "Off-script / wrong sentence",
    "Partial reading (>30% words skipped)",
)


def load_library_summary() -> list[dict]:
    """Return pinned library tales sorted by (level, id) with page/word metadata."""
    rows: list[dict] = []
    for item in contes.llista():
        tale = contes.conte(item["id"])
        assert tale is not None
        page_spans: list[str] = []
        for idx, page in enumerate(tale["pagines"], start=1):
            sent_nums = [s + 1 for s in page["frases"]]
            span = f"S{sent_nums[0]}" if len(sent_nums) == 1 else f"S{sent_nums[0]}-S{sent_nums[-1]}"
            page_spans.append(f"P{idx} ({span})")
        word_count = sum(len(tokens(f["text"])) for f in tale["frases"])
        rows.append(
            {
                "id": item["id"],
                "titol": item["titol"],
                "nivell": item["nivell"],
                "nivell_etiqueta": item["nivell_etiqueta"],
                "pagines": item["pagines"],
                "frases": item["frases"],
                "paraules": word_count,
                "page_map": ", ".join(page_spans),
            }
        )
    rows.sort(key=lambda r: (r["nivell"], r["id"]))
    return rows


def render_worksheet(tales: list[dict] | None = None, *, trials_per_tale: int = DEFAULT_TRIALS) -> str:
    """Render the blank Markdown worksheet for all pinned tales."""
    if trials_per_tale < 1:
        raise ValueError("trials_per_tale must be >= 1")
    items = load_library_summary() if tales is None else tales

    total_pages = sum(t["pagines"] for t in items)
    total_sentences = sum(t["frases"] for t in items)
    total_words = sum(t["paraules"] for t in items)
    levels = sorted({t["nivell"] for t in items})
    total_trials = len(items) * trials_per_tale

    lines: list[str] = [
        "# Team Reading Trials Worksheet (M1 / #16)",
        "",
        (
            f"Pinned library: **{len(items)} tales** · **{len(levels)} levels** · "
            f"**{total_pages} pages** · **{total_sentences} sentences** · "
            f"**{total_words} words** · **{trials_per_tale} blank trials/tale** "
            f"({total_trials} trial rows)."
        ),
        "",
        "## Protocol & Rules",
        "",
        "- **Live check:** Verify `GET /api/estat` reports real ASR (`whisper-large-v3-ca`, not `mock`) before logging trials in `/llegir/`.",
        "- **Accented & child-like readings (3 trials/tale):** Vary voice style across trials — e.g. (1) clear or dialectal Catalan (`central`, `valencià`, `balear`, `nord-occidental`), (2) L2/accented Catalan, and (3) child-like pacing (slower speed, hesitations, self-corrections). Log style tags only (e.g. `accented-L2`, `child-like-slow`).",
        "- **Counts & coverage:** Record pages completed (`Pages covered`), words recognised (`encerts`: `ok` + `aprox`), and words missed (`falta` / amber `escolta` from `POST /api/llegir/segueix` and `POST /api/llegir/intent`, where `llegida` triggers at `>= 70%`).",
        "- **Separate failure flags:**",
        "  - **Capture fail:** mic permission, browser/touch hold-to-read drop, empty audio (`400`), or local `audio/webm` recording glitch before the gateway.",
        "  - **ASR fail:** gateway/Whisper error (`503`, timeout, remux failure) or garbled/empty transcript despite clean local mic capture.",
        "- **Negative controls:** Run the negative-control checks below (silence, wrong sentence, >30% skipped) to confirm the reader does **not** falsely set `llegida: true`.",
        "- **Privacy & integrity:** **No real names** (use anonymous labels only), **no stored or committed audio**, and **no invented results**. Leave rows blank until run live, then summarise real results in `docs/estat.md` (keep `#16` open until real trials are recorded).",
        "",
        "## Per-Tale Trials",
        "",
    ]

    for tale in items:
        lines.extend(
            [
                f"### {tale['titol']} (`{tale['id']}`) — Level {tale['nivell']} ({tale['nivell_etiqueta']})",
                "",
                (
                    f"Pages: **{tale['pagines']}** | Sentences: **{tale['frases']}** | "
                    f"Expected words: **{tale['paraules']}** | Page map: {tale['page_map']}"
                ),
                "",
                (
                    f"| Trial | Reading style / accent (no names) | Pages covered (of {tale['pagines']}) | "
                    "Recognised (`encerts`) | Missed (`falta`) | Capture fail | ASR fail | Notes |"
                ),
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for trial_num in range(1, trials_per_tale + 1):
            lines.append(f"| {trial_num} | | | | | | | |")
        lines.append("")

    lines.extend(
        [
            "## Negative Controls",
            "",
            "Confirm that non-readings and incomplete readings stay below the `llegida` (`>= 70%`) threshold and do not animate the scene.",
            "",
            "| Control | Tale ID | Expected | Observed (`llegida`) | Recognised / Missed | Capture fail | ASR fail | Notes |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for case in NEGATIVE_CONTROL_CASES:
        lines.append(f"| {case} | | `llegida: false` | | | | | |")
    lines.append("")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Print a blank Markdown reading-trials worksheet for the pinned tale library (offline)."
    )
    ap.add_argument(
        "--trials",
        type=int,
        default=DEFAULT_TRIALS,
        help=f"Blank trial rows per tale (default: {DEFAULT_TRIALS}).",
    )
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Optional file path to write the Markdown worksheet (UTF-8) instead of stdout.",
    )
    args = ap.parse_args(argv)
    if args.trials < 1:
        ap.error("--trials must be >= 1")

    markdown = render_worksheet(trials_per_tale=args.trials)
    if args.output is not None:
        args.output.write_text(markdown, encoding="utf-8")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
