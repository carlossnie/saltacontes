# State: what works today

_Update it whenever a flow starts or stops working; the master and the people preparing the demo read it._

## Works (on `mock`, no network: `python scripts/serve.py` → http://127.0.0.1:8000/)
- Home: nickname, class code and home language (stored in the browser only), menu of the four pages.
- **Llegir** «El drac petit»: hold to read (mock ASR always "hears" sentence 1) or type what was read ("Sense
  micròfon"); words marked ok/aprox/falta; a read sentence plays its scene; «Escolta» calls Matxa; tapping a word
  after an attempt gives a hint (mock MT answers `[es] word`; glossary on MT outage), 5 per tale.
- **Escriure**: story → scenes by rules (ALIA when configured, validated against the catalogue), unknown words listed,
  rude words refused.
- **Jocs**: pinned multiple-choice questions; review list of looked-up and missed words with «Escolta».
- **Mestres**: per class code, per child: sentences read, words/minute, comprehension, looked up, stuck at.
- The 2D engine is a **placeholder** (emoji + CSS keyframes in `frontend/comu/escena.js`).
- With the AINA gateway (`.env`, `docs/aina-models.md`): Whisper, ALIA, SalamandraTA and Matxa clients are tested with
  mocked HTTP; check them live with `python scripts/aina_check.py --live`.

## How to demo it
_Fill in: the exact clicks and sentences of the demo, in order, and the plan B for each step (`docs/idea.md` → Flow)._

## Known limits
- Alignment compares ASR text with the expected sentence (the event Whisper returns no timestamps): no per-word
  timing; words/minute uses the recording length sent by the page.
- Progress lives in memory: a server restart empties the teacher report.
- The rule parser knows only the catalogue's word forms (present/imperfect 3rd person, infinitives); ALIA covers
  synonyms.
- The event TTS (`matxa-tts-ca`) speaks only the central accent; other accents need a local Matxa
  (`TTS_PROVIDER=local`).
- The event gateway serves CatDecide only through `/chat/completions`: the client switches by itself after a 404.
