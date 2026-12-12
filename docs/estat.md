# State: what works today

_Update it whenever a flow starts or stops working; the master and the people preparing the demo read it._

## Works (on `mock`, no network: `python scripts/serve.py` → http://127.0.0.1:8000/)
- Home: nickname, class code, home language, Catalan accent and drawing style (stored in the browser only), menu of the four pages.
  The style («Conte dibuixat», «Paper retallat», «Ombres xineses»; «Plastilina» only in the gallery, team decision 11 Dec)
  is previewed on the home page and used by every stage; `?estil=` on a page still overrides it (#81).
- **Llegir** «El drac petit»: hold to read (mock ASR always "hears" sentence 1) or type what was read ("Sense
  micròfon"); words marked ok/aprox/falta; a read sentence plays its scene; «Escolta el conte» has Matxa read the whole page
  and highlights each word (timing shared out of the audio length by letters, no timestamps; with no voice or the
  mock's silence the same highlight runs silently at ~0.5 s per word); tapping a word
  after an attempt gives a hint (mock MT answers `[es] word`; glossary on MT outage), with unlimited hints.
- **Llegir, live follow:** while recording is active, a 40 ms adaptive Web Audio VAD shows a provisional sky-blue halo
  (≤ 40 ms local feedback, never turns words green), `MediaRecorder` collects 250 ms mono Opus slices (750 ms fallback
  when VAD is unavailable), and `/api/llegir/segueix` previews stay strictly ≥ 1500 ms apart with one request in flight.
  The first preview waits for 750 ms of actual speech after detected onset (avoiding empty requests and short-clip
  Whisper hallucinations), silent pauses are skipped, resumed speech waits 450 ms before flushing fresh audio via
  `requestData()`, and releasing runs the authoritative `intent` (skipping redundant `OfflineAudioContext` decoding when
  live VAD already confirmed signal). No chunk is stored. Between ASR answers a **provisional guide** (#202,
  `frontend/llegir/guia.js`) fills a blue bar under the current target word only while the VAD hears speech, at the
  reader's measured pace (EMA of speech time per confirmed word weight, clamped), never past 90 % of the word; once the
  pace is known, the last answer advanced and a full estimated word of speech has passed, a faint dotted blue hint may
  mark the next word (one word ahead at most, dropped in silence and after an answer with no advance). The guide never
  changes colours, the cursor, credit, scene unlocks or teacher reports; it resets with the recording.
- **Escriure** (a book the child writes, #85): the writing area sits where Llegir shows the text, the stage beside it.
  Each sentence is animated as soon as it is finished (. ! ? followed by a space, a pause of 0.8 s, or Enter, which
  adds a missing full stop); later sentences add to the same scene; editing an earlier one rebuilds the page's scene.
  «Pàgina nova» starts a new page and scene, «Enrere»/«Següent» replay earlier pages. The page sends the page's
  finished sentences (ALIA when configured, else rules, validated against the catalogue) and plays only the new ones,
  matched by `escena.text`. Unknown words listed, rude words refused. The story lives in the page's memory only.
- **Escriure draws anything (#90):** a noun the catalogue lacks becomes a sticker: its emoji from Unicode CLDR's Catalan
  names (~5,000 words, pinned), worn on the head/body or held when the sentence says so («La nena que portava
  barret» → 👒 on her head; «Portava una corona.» → on the previous scene's character), else on the ground with a hop
  («Hi havia un unicorn» → 🦄). No emoji: a small sign with the word, swapped for an SVG sticker drawn by the LLM
  (`/api/escriure/dibuix`, shapes only, cached); on mock the sign stays. Not checked yet: the real ALIA drawing quality.
- **Escriure animates most sentences (#116):** 45 actions with ~2,800 verb forms (`scripts/verbs_ca.py`); stickers act
  and are targets («El gat va pujar a l'avió. L'avió vola.»: the cat climbs on and flies with it), riding («La nena
  puja al drac i el drac vola»), giving and taking things, eating them. Not yet: adjectives (colour, size), numbers
  («tres gats»), negation («no vola»); a verb outside the table still shows «Encara no sé animar: …».
- **Escriure tells the tale (#132):** the Matxa voice reads each sentence as it plays, with synthesised sounds
  (WebAudio: whoosh, boing, munch…; «🔊 Veu i sons» turns both off, kept in the browser). Size, colour, «tres gats»,
  «no vola», night, dusk, rain, snow and wind are drawn (`domain/atributs.py`). ALIA can map a verb the catalogue lacks
  («galopava» → run) and make stickers act. «🎬 He acabat: fes-ne un vídeo» replays every page and records it in the
  browser (canvas + MediaRecorder, narration and sounds, the sentence as a subtitle): `.mp4` in Chrome/Edge, `.webm`
  elsewhere; nothing is uploaded. Not checked yet: the real Matxa voice timing with long sentences.
- **Llegir animates like Escriure (#153):** all 227 tales (9 curated + 218 corpus) get stickers, sticker actions,
  size/colour/number, negation, night and weather on their pages (`domain/rica.py`, shared with Escriure). Literary
  sentences still give some odd stickers (a 💔 for «desolat» was fixed by hand); «El drac petit» now shows a small dragon,
  as its text says.
- **Jocs (#203)**: four general vocabulary games on 40 everyday words: «Troba-la a l'escena» (Matxa says a word, the child taps it in an animated scene), «Pont de llengües» (Catalan ↔ home language), «Memory parlant» (picture ↔ word, every card speaks), «Completa la frase» (the missing word is parsed and animated like Escriure). Words to review come first; results reach the teacher (`jocs`, `paraules_practicades`). The per-tale comprehension questions are off the page (API kept), so the report's comprehension stays empty unless another screen uses them.
  Browser check (#220): `python scripts/check_jocs.py` plays all four rounds on desktop and at 375 px with touch and Ukrainian home-language settings, using mock models. `python scripts/mobil.py` also checks the menu and Memory at 375 px. These are automated Chromium checks, not trials with children or real AINA voices.
- **Mestres**: per class code, per child: sentences read, words/minute, comprehension, looked up, stuck at.
- **Teacher report on classic metrics (#181):** words correct per minute with its weekly growth and the XTEC
  orientative benchmark of the class's course, accuracy levels (≥97/90-96/<90 %), literal vs inferential comprehension,
  and writing counts from Escriure (words, sentences, words per sentence, variety, connectors, animated sentences; no
  text kept). Spelling and correct word sequences are not measured. **Classroom (#181):** teacher signs in with Google,
  links a course, publishes tales as assignments and sends the report as a teacher-only draft; `mock` by default, real
  Google needs the school's OAuth client (`docs/classroom.md`), not set up yet.
- **Google Classroom** (`frontend/comu/classroom.js`): plain «Share to Classroom» links, no OAuth, no Google script.
  Teacher (Mestres, «Classroom» tab): share the class library (material), announce the class code (login link), publish a class-level summary
  (totals + most-stuck words, no child named), and a reading plan: assigned tales grouped by level, one a week, one
  assignment each, plus a per-level library link (`biblioteca.html?nivell=`). Pupil: «Lliura a Classroom» at the end
  of a tale (Llegir), of all questions (Jocs), of the talk (Parlar) and in Escriure, where the story travels in the
  link (`escriure/index.html?pagina=…`, one per page, replayed on open; never stored on the server). Shared links carry
  `?classe=` (stored by `comu/api.js`); a child arriving without a nickname is asked for one. Limits: links use the
  page's origin (must be reachable by pupils), due dates and groups are picked in Classroom's dialog, no grade or
  roster sync (needs OAuth + the Classroom API).
- **Famílies**: read-only report of one child (nickname + class code), same numbers plus tales read.
- The 2D engine (`frontend/comu/escena.js` + `comu/motor/`): springs and rigs, all 17 actions and 7 relations, the
  stage kept between sentences, four styles (`?estil=dibuixat|paper|plastilina|ombres`). The default
  `dibuixat` style draws every catalogue character and place; the other styles draw `drac`, `nena`, `castell`, `bosc`,
  `muntanya` and borrow the `dibuixat` drawing for the rest. Review: `/static/galeria/` (motion), `galeria/cataleg.html` (stills).
  Default style: «Drac pintat» (Carlos, skills `estil-drac-pintat` + `animacio-principis-disney`): white page, one
  watercolour splash, dip-pen line, dust puffs, sighs, drifting leaves in the forest; mood tint kept light (`llum`).
  Camera with parallax sky (clouds drift at half the pan), framing per beat and landing shake; mood light, grey
  cloud, drizzle or birds from the sentence's strongest emotion (#79). Not measured yet on a slow device: the
  `dibuixat` background has a displacement filter, so camera moves repaint it while they last.
- **Live on the AINA gateway (checked 11 Dec, `.env` in the main checkout):** `aina_check.py --live` all OK (each call
  0.5–1 s). Matxa reads «El drac petit» and Whisper recognises it 11/11 and 9/9 words (~0.9 s); SalamandraTA hints
  in uk/ar/es (~0.4 s); ALIA story → scenes in 3–5 s (`via: model`).

## Plan-B demo video
Composition `Demo` (≈ 77 s, captions in Catalan, no audio): the real app on mock models, recorded with Playwright and
framed in Remotion. Steps: profile, library, read aloud (amber missed word), scene, tap a word, listen, next page,
write and see it move, teacher report. Invented child "Nur"; no keys, no real data.
```bash
python scripts/serve.py                                   # backend, note its port
cd video && npm ci && pip install playwright && python -m playwright install ffmpeg
python scripts/capture_app.py http://127.0.0.1:<port>     # records public/demo/app.mp4 + src/demo/marks.json (needs Edge, or Chrome with `BROWSER_CHANNEL=chrome`; restart the backend first for clean report data)
npm run render:demo                                       # → video/out/demo.mp4
npm run stills:demo                                       # review stills + sheet in out/stills/Demo/
```
On Node 19/20 set `NODE_OPTIONS=--dns-result-order=ipv4first` if Remotion fails with `ECONNREFUSED ::1:3000`.

## How to demo it
_Fill in: the exact clicks and sentences of the demo, in order, and the plan B for each step (`docs/idea.md` → Flow)._

## Known limits
- Live-follow latency: distinguish four layers—**provisional feedback** (≤ 40 ms adaptive Web Audio VAD sky-blue halo on
  the current target word; never turns words green), **capture cadence** (250 ms `MediaRecorder` timeslice with
  `requestData()` flush when VAD is active; 750 ms fallback without VAD), **request spacing** (1500 ms minimum floor
  between `/api/llegir/segueix` request starts, one request in flight, speech-aware 750 ms initial window after onset,
  450 ms resumed-speech window after pauses), and **actual recognition** (confirmed greens and cursor advances only after
  `/api/llegir/segueix` returns ASR + alignment).
  - *Synthetic offline scheduling benchmark (`node scripts/bench_live_reading.mjs`, real `micro.js` + `seguiment.js` +
    `alineacio.py`, 400 ms simulated gateway, 15 scenarios):* delayed start (800 ms) onset → first green dropped from
    **1850 ms → 1150 ms (-37.8%)** with empty requests **1 → 0**; delayed start (3000 ms) dropped **1940 ms → 1150 ms
    (-40.7%)** with empty requests **2 → 0**; slow reading dropped **2250 ms → 1150 ms (-48.9%)**; silence-and-resume
    recovery dropped **1920 ms → 870 ms (-54.7%)**; steady background noise (0.015 RMS) onset → first green dropped
    **1450 ms → 1150 ms (-20.7%)**; quiet voice (0.008 RMS) gained 20 ms local feedback; stop → final submission dropped
    **45 ms → 0 ms**; zero false positives, cursor jumps or lost greens.
  - *Synthetic page timing (`dev` revision `bd7fe49`, `python scripts/check_reader_timing.py`, 375 px touch, fake mic,
    mock providers, real `segueix` alignment on scripted transcripts):* ready target is word 0 in both runs; with `0 ms`
    simulated delay the first confirmed green appears at **1282 ms** after capture start and subsequent visible advances
    occur at **[1282, 2782, 5810] ms** (intervals **1500 ms** and **3028 ms**); with `400 ms` simulated delay the first
    confirmed green appears at **1686 ms** and visible advances occur at **[1686, 3185, 6204] ms** (intervals
    **1500 ms** and **3018 ms**).
  - *Controlled live AINA gateway probe (12 Dec, 1 Matxa TTS utterance of «La princesa i el pèsol», 7.48 s, `whisper-large-v3-ca`):*
    gateway accepts `audio/webm` directly (**605 ms**, 30.4 KB), comparable to `audio/ogg` (**638 ms**, 28.4 KB), while
    16 kHz mono WAV is **1503 ms** (233.7 KB, 2.3× slower — rejected). Cumulative OGG/Opus scales sub-linearly
    (`0.75 s`: 374 ms, `2.0 s`: 473 ms, `4.0 s`: 582 ms, `7.48 s`: 638 ms — rolling windows rejected). Short prefixes
    under 750 ms (`450 / 550 / 650 ms`) hallucinated Catalan filler on `whisper-large-v3-ca`, whereas `750 ms` returned
    clean `«Una vegada.»` — confirming the 750 ms post-onset initial window.
  - *Visual synchronization (#202, synthetic, `node scripts/bench_live_reading.mjs`, scripted word timing as ground
    truth, 400 ms gateway, 1500 ms spacing):* **actual** recognition latency is unchanged (same onset → first green and
    request counts as above). **Perceived** sync: mean distance between the reader and the display drops
    2.68 → 1.92 words (normal princess), 2.00 → 1.29 (El gat al bosc), 0.96 → 0.45 (slow), 1.25 → 0.63 (syllable by
    syllable), 4.42 → 3.65 (fast); mean time from the reader starting a word to the display reaching it drops
    962 → 696 ms (-28 %), 825 → 556 ms (-33 %), 395 → 215 ms (-46 %), 514 → 279 ms (-46 %), 1017 → 853 ms (-16 %).
    Across 0–3000 ms delays the display is ahead of the reader at most 0.68 word (slow reader, 0 ms delay; ≤ 0.43 at
    ≥ 200 ms); zero false greens, cursor jumps or lost greens; 1–7 hints per sentence are withdrawn without
    confirmation. Without VAD the guide is off (no change). The within-word fill gives the distance gain, the next-word
    hint gives the time-to-reach gain (ablation `BENCH_NO_HINT=1`). Browser: `python scripts/check_reader_guia.py`.
  - *Rejected in #202:* a staggered reveal of words confirmed together (40–80 ms per word, ≤ 200 ms;
    `BENCH_STAGGER=1`) made the display reach each word ~70–80 ms later and 0.2 words further behind, with no
    measurable continuity gain over the guide and the existing CSS colour fades, so batches still render at once.
    Shorter request spacing (offline sweep 1500/1250/1100/1000/900/750 ms) helps less than the guide (immediate
    reading: 2.13 → 1.72 words at 1000 ms) and costs 37.5 → 60 req/min for **one** continuous reader, i.e. the whole
    team budget (60 req/min, 20 concurrent, shared with `intent`, TTS, MT and every agent). Even at 1500 ms three
    continuous readers would ask ~113 req/min, so production stays at 1500 ms; `mantenPerGravar(..., {cadenciaMs})`
    (clamped ≥ 750 ms) exists for offline benchmarks and controlled trials only and no page passes it.
  - *Load handling (#218):* gateway 429/5xx surface from `/api/llegir/segueix` as `429`/`503` + `Retry-After`
    (`ModelBusy` in `core/models`); `comu/micro.js` backs off previews (Retry-After, else 3 s → 20 s doubling, reset on
    success; never below 1500 ms; one in flight; the final `intent` is never delayed or throttled) and a refused
    preview changes no word state. An optional in-process token bucket (`features/llegir/limiter.py`, 90/min, burst 8)
    drops previews first; it only knows its own process, so it is **not** a team-wide guarantee. Bench
    (`node scripts/bench_live_reading.mjs`, 429 burst 2–12 s, Retry-After 4 s): slow reader 8 → 4 requests, normal
    reader 3 → 2, zero lost greens / false positives / cursor jumps in both. Production spacing stays 1500 ms.
  - *Pending team trials (#16):* end-to-end live-follow latency with real microphones and children's or accented voices
    has not been measured yet.
  The audio sent grows with the sentence (sentences are short), as webm/ogg chunks are not decodable alone. On ASR
  failure the page silently keeps the per-sentence reading.
- ALIA adds things the text does not say (seen live: a place nobody named, an action from no sentence).
  `domain.escena.ancora` drops them and falls back to the rules' scene, so ALIA only improves who-does-what; words
  outside the catalogue forms are never drawn, even when ALIA understands them (add forms to `data/cataleg.json`).
- Reading was checked live only with Matxa's voice, not with children or accented readers.
- Alignment compares ASR text with the expected sentence (the event Whisper returns no timestamps): no per-word
  timing; words/minute uses the recording length sent by the page.
- Progress lives in memory: a server restart empties the teacher report.
- The rule parser knows only the catalogue's word forms (present/imperfect 3rd person, infinitives); ALIA covers
  synonyms.
- The event TTS (`matxa-tts-ca`) speaks only the central accent; other accents need a local Matxa
  (`TTS_PROVIDER=local`).
- The event gateway serves CatDecide only through `/chat/completions`: the client switches by itself after a 404.
