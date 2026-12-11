# Goal

_The master keeps this file up to date (`/goal …` on the 📊 Estado issue changes it). Criteria must be checkable._

**Goal:** Saltacontes demo for AINA Hack 2026 (Sat 12 Dec): a child reads a Catalan tale aloud and the scene moves,
writes a story and sees it animated exactly as written, with limited hints and a teacher report, on the AINA models.
Product context: `docs/idea.md`.

## Criteria
- [x] `python -m pytest -q tests` green on `dev`.
- [ ] `python scripts/aina_check.py --live` passes against the event gateway.
- [ ] **Llegir** end to end on the AINA models: Whisper recognises a real reading of every sentence of «El drac petit»
      (tune `domain/alineacio.py` tolerance with recordings of the team), the scene plays, Matxa reads on «Escolta».
- [ ] **Escriure** with ALIA: 10 test stories (pinned in `tests/`) give scenes that only contain what the text says;
      the rule fallback gives a scene for each.
- [ ] **The 2D engine looks like a picture book**: `frontend/comu/escena.js` + drawn assets replace the emoji
      placeholders (same `pinta(el, escena)` contract, `contracts/escena.md`), with every action in the catalogue.
- [ ] At least 3 pinned tales (levels 1–2) with questions and glossary; a hint in Arabic/Ukrainian comes from SalamandraTA.
- [ ] **Parlar** (stretch): retell the tale to a character who asks questions (Whisper + ALIA, rule fallback).
- [ ] Plan-B demo video rendered (`video/`, skill `demo-video`), in case the venue network fails.
- [ ] `docs/entrega/` filled in (closing sheet, AI-use list, slides) before Sat 12:00.

## Notes
- Agents work feature by feature (`backend/app/features/<name>/` + `frontend/<name>/`): parallel tasks must not edit
  the same feature, `domain/` module or contract at once (chain them with `--depende`).
- Shared pieces (`backend/app/domain/`, `backend/app/data/`, `frontend/comu/`, `contracts/escena.md`) change in their own
  small task.
