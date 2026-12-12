"""Generate an offline Markdown worksheet for M1 team reading trials (#16).

Reads the same library the reader exposes (``contes.llista_tots()``: curated tales
plus the pinned corpus) without network or model calls and prints a blank per-tale
checklist (3 trial rows per tale) for collecting accented/child-like reading
evidence, optional live highlight timing (ms), and negative controls. Assisted
advances (``avancos_assistits``, #102) have their own column and are never added
to recognised words.

The inventory can be split into disjoint, deterministic batches so several people
share the work: batch N of M is a contiguous slice of the (level, id)-sorted
inventory; all M batches together cover every eligible tale exactly once.

Usage:
    python scripts/reading_trials.py
    python scripts/reading_trials.py --output trials.md
    # Offline CLI example: person 2 of a team of 4 prints their own batch.
    python scripts/reading_trials.py --batches 4 --batch 2 --output lot2.md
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
    """Return reader-accessible tales sorted by (level, id) with page/word metadata.

    Eligible = listed by ``contes.llista_tots()``, loadable and with at least one page.
    """
    rows: list[dict] = []
    for item in contes.llista_tots():
        tale = contes.conte(item["id"])
        if tale is None or not tale.get("pagines") or not tale.get("frases"):
            continue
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


def split_batches(tales: list[dict], batches: int) -> list[list[dict]]:
    """Split tales into ``batches`` disjoint contiguous slices (sizes differ by at most 1)."""
    if batches < 1:
        raise ValueError("batches must be >= 1")
    size, extra = divmod(len(tales), batches)
    out: list[list[dict]] = []
    start = 0
    for i in range(batches):
        end = start + size + (1 if i < extra else 0)
        out.append(tales[start:end])
        start = end
    return out


def select_batch(tales: list[dict], batch: int, batches: int) -> list[dict]:
    """Return batch ``batch`` (1-based) of ``batches``; reject invalid numbers."""
    if batches < 1:
        raise ValueError("batches must be >= 1")
    if not 1 <= batch <= batches:
        raise ValueError(f"batch must be between 1 and {batches}")
    return split_batches(tales, batches)[batch - 1]


def render_worksheet(
    tales: list[dict] | None = None,
    *,
    trials_per_tale: int = DEFAULT_TRIALS,
    batch: int | None = None,
    batches: int = 1,
) -> str:
    """Render the blank Markdown worksheet (all tales, or batch ``batch`` of ``batches``)."""
    if trials_per_tale < 1:
        raise ValueError("trials_per_tale must be >= 1")
    items = load_library_summary() if tales is None else tales
    if batch is not None:
        items = select_batch(items, batch, batches)
    elif batches != 1:
        raise ValueError("batches > 1 requires a batch number")

    total_pages = sum(t["pagines"] for t in items)
    total_sentences = sum(t["frases"] for t in items)
    total_words = sum(t["paraules"] for t in items)
    levels = sorted({t["nivell"] for t in items})
    total_trials = len(items) * trials_per_tale

    lines: list[str] = [
        "# Team Reading Trials Worksheet (M1 / #16)",
        "",
    ]
    if batch is not None:
        lines.extend([f"**Batch {batch} of {batches}** — {len(items)} tales.", ""])
    lines += [
        (
            f"Library: **{len(items)} tales** · **{len(levels)} levels** · "
            f"**{total_pages} pages** · **{total_sentences} sentences** · "
            f"**{total_words} words** · **{trials_per_tale} blank trials/tale** "
            f"({total_trials} trial rows)."
        ),
        "",
        "## Protocol & Rules",
        "",
        "- **Live check:** Verify `GET /api/estat` reports real ASR (`whisper-large-v3-ca`, not `mock`) before logging trials in `/llegir/`.",
        "- **Open guided reading:** Open `/llegir/?conte=<id>` (or pick the tale from `/llegir/biblioteca.html`) and wait for the book to open. In **Opcions de lectura** (top outer corner), ensure both **Al meu aire, sense micròfon** (`?lliure=1`) and **Pràctica de pronunciació** (`?pronunciacio=1`) are **off** so guided aloud reading is active.",
        "- **Mic control (tap-toggle):** Tap the round mic button (`#llegeix`: «Toca i llegeix» / «Toca o prem Espai») or press `Space` to start recording; tap again or press `Space` to stop and submit (a deliberate hold still finishes on release, `Esc` cancels without submitting, and a fully read sentence can auto-stop after a short silence grace).",
        "- **Accented & child-like readings (3 trials/tale):** Vary voice style across trials — e.g. (1) clear or dialectal Catalan (`central`, `valencià`, `balear`, `nord-occidental`), (2) L2/accented Catalan, and (3) child-like pacing (slower speed, hesitations, self-corrections). Log style tags only (e.g. `accented-L2`, `child-like-slow`).",
        "- **Guided completion, active retry word & recording attempts:** In guided reading, a sentence completes only when every word is confirmed (`ok`/`aprox`) — the backend `llegida` (`>= 70%`) and `assistida` flags do not complete a sentence that still has missed words. Confirmed words stay **green** across attempts; unconfirmed words stay **red with a thick underline**, and **one active retry target** at a time (the first remaining pending word in reading order) is highlighted with a **solid red outline and mic badge** (`aria-current=\"step\"`, with no written retry list). Tap the mic (or press `Space`) again and say the active target word (and any remaining red words); each newly confirmed word turns green, advances the active target, and resets the 4-stall emergency-exit counter. Turn pages with the lower outer page corner once all sentences on the page are complete, and log the tale's totals in the trial row.",
        "- **Distinguishing word outcomes:**",
        "  - **Recognised word (`encerts`):** confirmed `ok` or `aprox` from `POST /api/llegir/segueix` / `POST /api/llegir/intent` (shown **green** with a checkmark).",
        "  - **Missed word (`falta`):** unconfirmed word left pending in **red** on retry (`falta` in `POST /api/llegir/intent` or `escolta` in `POST /api/llegir/segueix`).",
        "  - **Assisted advance (`avancos_assistits`, #102):** when the reader advances without all words independently confirmed — either backend `assistida: true` or the UI emergency exit after 4 stalled retry attempts (no newly confirmed word) or 2 consecutive ASR failures. Log assisted advances in their own column; **never** add them to `encerts` or to `Pages covered`.",
        "- **Separate failure flags:**",
        "  - **Capture fail:** mic permission denied, tap-toggle or browser/touch recording drop, empty/silent audio (`400`), or local `audio/webm` / `audio/ogg` recording glitch before the gateway.",
        "  - **ASR fail:** gateway/Whisper error (`503`, timeout, remux failure) or garbled/empty transcript despite clean local mic capture (note: `429` preview back-off on `/api/llegir/segueix` is not a reading mistake).",
        "- **Live highlight timing (optional, real mic, in ms):**",
        "  - **Provisional blue guide vs confirmed cursor movement:** Ignore the **provisional blue guide** (local voice-activity underline filling inside the current target word and faint dotted next-word hint); it never confirms recognition or moves the confirmed cursor. Only time a **confirmed advance**, when ASR (`/api/llegir/segueix`) turns word(s) **green** (`ok`/`aprox`) and moves the **confirmed cursor** forward.",
        "  - **Procedure:** Tap the mic (or press `Space`) to start, then start a lap timer (or timestamped screen clock, without saving audio/video) at **speech onset** (first spoken word). Record a lap when the **first confirmed green** and confirmed cursor movement appear (`First green (ms)`), then a lap on each subsequent confirmed advance in the same take and enter the gaps between consecutive laps (`Advance gaps (ms)`, comma-separated ms, e.g. `1650, 1800, 1550`). Tap the mic (or press `Space`) to stop if auto-stop does not end the take.",
        "  - **Leave blank when unmeasurable:** Leave either or both timing cells blank (or `-`) if you cannot measure reliably (e.g. solo reader without a timer, single-advance sentence with no subsequent gap, or unclear onset). Missing or unparseable timing never disqualifies a valid recognition trial, and timing alone never counts as one of the three readings per tale.",
        "- **Negative controls:** Run the negative-control checks below (silence, wrong sentence, >30% skipped) to confirm the reader does **not** falsely set `llegida: true`, complete the sentence, or animate the scene.",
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
                    "Recognised (`encerts`) | Assisted advances (`avancos_assistits`) | Missed (`falta`) | "
                    "Capture fail | ASR fail | First green (ms) | Advance gaps (ms) | Notes |"
                ),
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for trial_num in range(1, trials_per_tale + 1):
            lines.append(f"| {trial_num} | | | | | | | | | | |")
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
    ap.add_argument("--batches", type=int, default=1, help="Split the inventory into this many disjoint batches.")
    ap.add_argument("--batch", type=int, default=None, help="Which batch to print (1-based); needs --batches.")
    args = ap.parse_args(argv)
    if args.trials < 1:
        ap.error("--trials must be >= 1")
    if args.batches < 1:
        ap.error("--batches must be >= 1")
    if args.batch is None and args.batches != 1:
        ap.error("--batches > 1 requires --batch")
    if args.batch is not None and not 1 <= args.batch <= args.batches:
        ap.error(f"--batch must be between 1 and {args.batches}")

    markdown = render_worksheet(trials_per_tale=args.trials, batch=args.batch, batches=args.batches)
    if args.output is not None:
        args.output.write_text(markdown, encoding="utf-8")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
