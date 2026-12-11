# Goal

_The master keeps this file up to date (`/goal …` on the 📊 Estado issue changes it). Criteria must be checkable._

**Goal:** _pending — write `docs/idea.md`, then post `/goal <one sentence>` on the 📊 Estado issue (or edit this line
by hand on `dev`)._ A working demo for AINA Hack 2026 (Sat 12 Dec), running on the AINA models.

## Criteria
- [ ] `python -m pytest -q tests` green on `dev`.
- [ ] `python scripts/aina_check.py --live` passes against the event gateway.
- [ ] _Main demo flow, end to end on the AINA models: (fill in from `docs/idea.md`)._
- [ ] _Second flow or the "wow" moment of the demo: (fill in)._
- [ ] Every LLM step has a rule-based fallback that answers on `mock` (tests prove it).
- [ ] Plan-B demo video rendered (`video/`), in case the venue network fails.
- [ ] `docs/entrega/` filled in (closing sheet, AI-use list, slides) before Sat 12:00.

## Notes
- Until the goal line above is filled in, the master creates no product tasks: only set-up and the criteria that
  already hold for any idea (tests, `aina_check`, delivery templates).
