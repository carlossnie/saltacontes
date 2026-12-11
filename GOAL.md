# Goal

_The master keeps the checkboxes up to date. The goal text and the milestones come from the team (Ilyas, 11 Dec): do
not rewrite them on a `/goal` that only says "see GOAL.md"; turn the open criteria into tasks, milestone by milestone._

**Goal:** Saltacontes, a Catalan web app (desktop and mobile browser) that helps children from 3 to 12 (P3 to 6è)
learn to read and enjoy it — including children with reading difficulties and children with another home language.
The child has a **library** of short tales; while reading aloud, the text **follows them word by word**, the page's
**scene animates** when the page is read, any word can be **understood in their home language**, a tale can be
**listened to** instead, and the child can **write** and see it animated. Teachers (and speech therapists) get a
**reading report**. Everything smart runs on the AINA models. Product context and rules: `docs/idea.md`.

Demo: Sat 12 Dec, AINA Hack 2026. Milestones are in priority order: finish M1 before starting M2, M2 before M3.

## M1 — The demo works end to end (by Fri night)
- [x] `python -m pytest -q tests` green on `dev`.
- [x] `python scripts/aina_check.py --live` passes against the event gateway.
- [ ] **Reader follows the child word by word**: in `llegir`, while the child reads a page aloud, the current word
      is highlighted and moves on when it is recognised (Whisper on short chunks of ~1–2 s, or after each sentence if
      chunks prove too slow: measure and write the latency in `docs/estat.md`). Misread words get the amber underline
      and «Escolta» after scoring. For #126, show the first target when ready and measure time to first highlight
      and subsequent updates. In «La princesa i el pèsol», preview «Una i» must not jump to «veritable» or mark
      skipped words amber. Shorter or late previews must preserve confirmed greens and cursor position until
      the final result. Tolerance checked with at least 3 team recordings per tale (child-like or accented reading).
- [x] **Page = short unit of text (1–3 sentences)**; when a page is read, its scene animates beside the text (left
      on desktop, above on mobile). Tales in `data/contes/` support pages without breaking `contracts/escena.md`.
- [x] **Tap a word → home language**: the child's profile stores the home language (at least es, ar, uk, ur, zh, ro,
      en, fr, am); the translation comes from SalamandraTA with the tale glossary as fallback. **No limit and no
      attempt needed** (team decision 11 Dec): remove `PISTES_PER_CONTE` and the try-first check in `llegir`.
- [x] **Listen mode («Escolta el conte»)**: Matxa reads the page aloud and highlights each word as it is read
      (timing estimated from the audio length if the gateway gives no timestamps).
- [x] **Works on a phone**: the home, library and reader pages are usable at 375 px wide (checked with a Playwright
      screenshot in the task's PR) and with touch (hold-to-read button, tap a word).
- [x] **Escriure** with ALIA: 10 test stories (pinned in `tests/`) give scenes that only contain what the text says;
      the rule fallback gives a scene for each.

## M2 — A product, not a single tale (Sat morning)
- [x] **Library**: at least 8 tales across 4 levels (P3–P5 picture-and-word; 1r–2n short sentences; 3r–4t short
      paragraphs; 5è–6è longer pages), each with pages, glossary and 3 questions. Text comes from **public-domain or CC-licensed Catalan
      sources** found on the web (source URL and licence stored in each tale's JSON) or written by the team; a script
      in `scripts/` fetches and converts a source so it can be repeated. Pinned in the repo (no live scraping in the demo).
- [x] **Library page**: the child sees their tales (assigned by the teacher + free choice), with level and progress.
- [x] **Free mode («Lectura lliure»)**: read without the word-by-word check (no amber marks, no metrics).
- [x] **The 2D engine looks like a picture book**: drawn assets replace the emoji placeholders (same
      `pinta(el, escena)` contract), with every action in the catalogue; the catalogue covers the library's tales.
- [x] **Reading report**: per child, words correct per minute, accuracy, words looked up, words missed, pages
      read, time; teacher view per class code; **export as PDF or printable page** to send to a teacher or a speech
      therapist (logopeda). No personal data beyond nickname + class code.
- [x] Plan-B demo video rendered (`video/`, skill `demo-video`), in case the venue network fails.
- [ ] `docs/entrega/` filled in (closing sheet, AI-use list, slides) before Sat 12:00.

## M3 — Stretch (only if M1 and M2 are done)
- [x] Family view: a parent enters with the child's code and sees the same report (read-only).
- [x] **Parlar**: retell the tale to a character who asks questions (Whisper + ALIA, rule fallback).
- [x] Reading in the child's accent: `TTS_PROVIDER=local` with the multi-accent Matxa (central, balear,
      nord-occidental, valencià) chosen in the profile; the event gateway stays central-only.

## Later (do not create tasks; pitch only)
Accounts and persistence, Google Classroom and other connectors, assignments and evaluation flows, scraping at
scale, generated tales, levels that withdraw help, whiteboard mode.

## Notes
- Agents work feature by feature (`backend/app/features/<name>/` + `frontend/<name>/`): parallel tasks must not edit
  the same feature, `domain/` module or contract at once (chain them with `--depende`).
- Shared pieces (`backend/app/domain/`, `backend/app/data/`, `frontend/comu/`, `contracts/escena.md`) change in their
  own small task. Children's privacy rules in `docs/idea.md` bind every task.
