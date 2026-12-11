# State: what works today

_Update it whenever a flow starts or stops working; the master and the people preparing the demo read it._

## Works
- Skeleton on `mock` (no network): `python scripts/serve.py` → http://127.0.0.1:8000/ — the `exemple` page answers
  typed or spoken questions by rules, and speaks with the mock voice (silence).
- With the AINA gateway (`.env`, `docs/aina-models.md`): the same page answers with ALIA, transcribes with Whisper and
  speaks with Matxa. Clients and request shapes are tested with mocked HTTP; check them live with
  `python scripts/aina_check.py --live`.
- Multi-agent queue on GitHub Issues (`docs/agents.md`).

## How to demo it
_Fill in: the exact clicks and sentences of the demo, in order, and the plan B for each step._

## Known limits
- The event TTS (`matxa-tts-ca`) speaks only the central accent; other accents need a local Matxa server
  (`TTS_PROVIDER=local`).
- The event Whisper returns text only (no timestamps) and takes at most ~10 min per file.
- The event gateway serves CatDecide only through `/chat/completions` (no `/systemone`, no `decided`): the client
  switches by itself after the first 404.
