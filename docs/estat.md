# State: what works today

_Update it whenever a flow starts or stops working; the master and the people preparing the demo read it._

## Works (on `mock`, no network: `python scripts/serve.py` → http://127.0.0.1:8000/)
- **Entry flow, Home & Settings (`benvinguda` → `entrar` → `/` → `configuracio`):**
  - Without a browser session (`localStorage.sessio`), `/` (`frontend/inici/index.html`, gated by `comu/porta.js`)
    redirects to **Benvinguda** (`/static/benvinguda/index.html`, with book covers drifting slowly in rows of
    alternating direction — static under reduced motion — and the sun/moon theme toggle), where the child picks
    `La meva llengua` and enters `Codi de la classe` + **«Comença»** (or clicks **«Entra»**) to open **Entrar**
    (`/static/entrar/index.html`).
  - On **Entrar**, the child enters `El teu nom o sobrenom` + `Codi de la classe` and clicks **«Entra»** (browser-only
    session, no email or password); teachers and families have **«Crea una classe»** and footer links (`Biblioteca`,
    `Mestres`, `Famílies`, `Privadesa`).
  - Logged in, **Inici** (`/`) shows two animated doors — **«Llegir»** (`/static/llegir/biblioteca.html`) and
    **«Escriure»** (`/static/escriure/index.html`) — navigable by click/tap or `←`/`→` + `Enter`.
  - Shared Paper header (`frontend/comu/capcalera.js`) on every Paper page: optional back arrow, `Saltacontes` logo
    (to `/`), optional centre slot (library reading-mode toggle), sun/moon light/dark toggle (`comu/boto-tema.js`),
    quick home-language globe selector (`La meva llengua de casa`, 11 endonyms with RTL support), and the avatar
    profile menu (`El meu perfil`, `Configuració`, `Mode fosc`, `Ajuda`, `Canvia d'usuari`, `Surt`).
  - **Configuració** (`/static/configuracio/index.html`): searchable settings in 10 sections (`Perfil`, `Armari`,
    `Lectura`, `Veu i so`, `Idioma`, `Aparença`, `Accessibilitat`, `Privacitat`, `Ajuda`, `Sobre Saltacontes`) with a
    window-fitted, independently scrollable section index that follows the active section, stored in the browser only.
    Nickname/avatar live in `Perfil`; the wardrobe showroom in `Armari` (5-step turntable with arrows + drag, head zoom
    for head pieces, dome-shaped hat clips so hair stays on the head, pieces grouped into `Les teves` / `A la botiga` /
    `Per descobrir llegint` with a worn badge); reading defaults in `Lectura`; Catalan accent and volumes in
    `Veu i so`; home language and text direction in `Idioma`; dark mode and drawing style (`Com es dibuixen els contes`:
    «Conte dibuixat», «Paper retallat», «Ombres xineses»; «Plastilina» only in `/static/galeria/`, team decision 11 Dec)
    with a live dragon preview in `Aparença` (`?estil=` on a page still overrides it, #81); text size, spacing,
    `Lletra espaiada`, `Contrast alt`, `Regle de lectura`, `Fletxa del ratolí grossa`, `Textura del paper`, `Animacions`
    and `Mode senzill` in `Accessibilitat`.
  - Other flows remain live at `/static/jocs/index.html`, `/static/parlar/index.html`, `/static/mestre/index.html` and
    `/static/familia/index.html` (Catalan UI copy, internal links and HTML accessibility attributes audited in
    `tests/test_frontend_links_a11y.py`; `Parlar`, `Jocs` and shared `comu/` URL/session helpers hardened in
    `tests/test_parlar_jocs_hardening.py`).
- **Llegir** (library `/static/llegir/biblioteca.html` with 226 active tales — audited in `tests/test_corpus_integrity.py`
  — featuring a top carousel with shelf chips including **«De la mestra»** where the boy jumps up and pushes the cover
  via `salts.js` `empenyQuadre`, header mode toggle **«🎤 En veu alta»** / **«📖 Al meu aire»**, and the down arrow /
  **«📚 Mira tots els contes»** scrolling to the in-page **«Tots els contes»** section below where search by
  title/author and **«Filtres»** by `Edat` / `De què va?` / `Quant dura?` / `Ja l'has llegit?` live, with no tale
  counter; two-page book reader `/static/llegir/index.html`, e.g. «El drac petit»): tap the cover to open, then toggle
  recording with the round mic button **«Llegeix en veu alta»** (`Toca o prem Espai` / `Toca i llegeix` on touch to
  start, `T'escolto. Toca per acabar` to stop; mock ASR always "hears" sentence 1; no typed answer since #274, guided
  attempts are voice only); words marked ok/aprox/falta (gentle amber, never red ✗). When a sentence has missed words
  (#427, #458, #479), `decideixRepas`/`decideixFinal` always preserve confirmed words (including when **≥ 50 %** of
  the sentence is missed or when the backend's tolerant `llegida`/`assistida` pass still has omissions) and keep **one
  active missed-word target** in reading order (`actual` + `aria-current="step"`), sending confirmed `fetes` to
  `/api/llegir/intent` and `/api/llegir/segueix`. The text itself cues the retry (no written retry instructions or word
  lists below the text): pending words use accessible red with a thick underline, only the active target has a solid
  outline and mic cue (breathing disabled under reduced motion), and screen readers announce only the active word.
  Saying a pending word clears it immediately and resets the stall budget (allowing gradual corrections beyond 4 turns);
  after 4 stalled attempts with no newly confirmed word, or 2 failed ASR requests in a row, the emergency exit lets the
  child go on without giving unheard words reading credit. A forward corner tap on an unread page explains why gently
  (respecting reduced motion). A read sentence plays its scene on the left page (the
  whole 2:1 stage fits inside a 3:2 box via `meet` so feet and low props are never cropped); on long pages (e.g. mobile
  or large font), only the text pane auto-scrolls smoothly to keep the current word (confirmed reading or narration,
  never the provisional guide) in view while respecting manual scrolling (`python scripts/check_reader_layout.py`); the
  speaker button **«Escolta el conte»** has Matxa read the whole page and highlights each word (timing shared out of the
  audio length by letters, no timestamps; with no voice or the mock's silence the same highlight runs silently at ~0.5 s
  per word); tapping **any word at any time** (no attempt needed first) gives a home-language hint (mock MT answers
  `[<lang>] word`; pinned glossary on MT outage), with unlimited hints. The **«Opcions de lectura»** popover (a small button in the book's top
  outer corner, #458) holds **«Al meu aire, sense micròfon»** (free reading without
  checks or metrics) and the optional **«Pràctica de pronunciació»** mode (off by default: 5 visual states on the
  transcription + per-word practice box with **«Escolta la paraula»** and **«Mantén i repeteix»**; conservative Catalan
  rules on transcription, never acoustic phoneme scoring or clinical diagnosis; see `docs/pronunciacio.md`).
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
- **Escriure** (a two-page book the child writes, `/static/escriure/index.html`, #85, #424): the animated stage sits on
  the left page and a ruled notebook sheet sits on the right with the round **«Fes-ho moure»** button (`Ctrl`/`Cmd+Enter`).
  Each sentence is animated as soon as it is finished (. ! ? followed by a space, a pause of 0.8 s, Enter, or clicking
  **«Fes-ho moure»**); later sentences add to the same scene; editing an earlier one rebuilds the page's scene. The two
  lower page corners (`Pàgina anterior` / `Pàgina següent`, or `Pàgina nova` on the last page; no bar under the book,
  #458) replay earlier pages and add new ones; **«He acabat»** sits in the book's top outer corner.
  `/api/escriure/escenes` also accepts `context` (earlier pages), passing the story so far and current place/characters
  to ALIA (and seeding the rule path with `estat_de(context)`) so places, characters and pronouns persist across pages.
  The page sends the page's finished sentences (ALIA when configured, else rules, validated against the catalogue) and
  plays only the new ones, matched by `escena.text`. Unknown words listed, rude words refused. A kind step-by-step
  writing assistant (`POST /api/escriure/revisa`, rules in `domain/ortografia.py` for accents, Spanish words, chat
  spellings, capitals, repeated words and final stop + ALIA notes validated against the text with rule fallback) lets
  the boy show one note at a time (before/after in context, why, **«Canvia-ho»** / **«Deixa-ho així»** /
  **«Canvia-les totes»**) while lighting the word on the sheet in gentle amber/green (never red, no scroll). The story
  lives in the page's memory only.
- **Escriure draws anything (#90):** a noun the catalogue lacks becomes a sticker: its emoji from Unicode CLDR's Catalan
  names (~5,000 words, pinned), worn on the head/body or held when the sentence says so («La nena que portava
  barret» → 👒 on her head; «Portava una corona.» → on the previous scene's character), else on the ground with a hop
  («Hi havia un unicorn» → 🦄). No emoji: a small sign with the word, swapped for an SVG sticker drawn by the LLM
  (`/api/escriure/dibuix`, shapes only, cached); on mock the sign stays. Not checked yet: the real ALIA drawing quality.
- **Escriure animates most sentences (#116):** 45 actions with ~2,800 verb forms (`scripts/verbs_ca.py`); stickers act
  and are targets («El gat va pujar a l'avió. L'avió vola.»: the cat climbs on and flies with it), riding («La nena
  puja al drac i el drac vola»), giving and taking things, eating them. A verb outside the table still shows
  «Encara no sé animar: …» if ALIA does not map it.
- **Escriure tells the tale (#132):** the Matxa voice reads each sentence as it plays, with synthesised sounds
  (WebAudio: whoosh, boing, munch…; **«He acabat»** → **«Veu i sons»** turns both off, kept in the browser). Size,
  colour, «tres gats», «no vola», night, dusk, rain, snow and wind are drawn (`domain/atributs.py`). ALIA can map a verb
  the catalogue lacks («galopava» → run) and make stickers act. **«He acabat»** → **«Fes-ne un vídeo»** replays every
  page and records it in the browser (canvas + MediaRecorder, narration and sounds, the sentence as a subtitle; then
  shows **«Baixa el vídeo»**): `.mp4` in Chrome/Edge, `.webm` elsewhere; nothing is uploaded. Not checked yet: the real
  Matxa voice timing with long sentences.
- **Voice level and sounds in every book (#283):** `/api/tts` levels every Matxa WAV to one speech level
  (`core/audio_conv.normalitza_veu`: active-speech RMS ≈ -17 dBFS, gain bounded -12…+18 dB, soft knee under -1 dBFS,
  silence and non-16-bit audio untouched). Every voice in Llegir/Escriure («Escolta el conte», word samples, hints,
  scenes) goes through `comu/so.js`: voice slider, mute, a -1 dBFS limiter (also feeds the video export), effects at
  0.7× and ducked under the voice, no effects while the mic records. Every catalogue action has a fitting sound
  (`comu/so_accions.js`); a page that would play nothing gets a soft page cue (`pagina`), also pages with no scene.
  Before: 2,782 of 4,107 reader pages and 15 whole books silent; now 0 (`python scripts/so_cobertura.py [--abans]`).
  Browser check `python scripts/check_so_browser.py` measures the real output (quiet sample -25.6 → -17.0 dBFS RMS,
  loud -8.2 → -16.7, peaks ≤ -8 dBFS) on synthetic speech; **not yet heard with the real Matxa voice**.
- **Llegir animates like Escriure (#153):** all 226 active tales get stickers, sticker actions,
  size/colour/number, negation, night and weather on their pages (`domain/rica.py`, shared with Escriure). Literary
  sentences still give some odd stickers (a 💔 for «desolat» was fixed by hand); «El drac petit» now shows a small dragon,
  as its text says.
- **Parlar** (`/static/parlar/index.html`): pick or search a tale and retell it aloud to its protagonist
  («🎙 Parla · Espai o un toc», or «Sense micròfon»); 2–3 pinned questions per tale; ALIA reacts in character
  (validated) with rule-based fallback, and Matxa speaks the character's replies («🔊 Escolta»).
  Mobile smoke (#470): `python scripts/mobil.py` opens *El drac petit*, waits for its first question and checks the
  answer and displayed reply. Repeated taps respect the shared 400 ms touch guard.
- **Jocs (#203)**: four general vocabulary games on 40 everyday words: «Troba-la a l'escena» (Matxa says a word, the child taps it in an animated scene), «Pont de llengües» (Catalan ↔ home language), «Memory parlant» (picture ↔ word, every card speaks), «Completa la frase» (the missing word is parsed and animated like Escriure). Words to review come first; results reach the teacher (`jocs`, `paraules_practicades`). The per-tale comprehension questions are off the page (API kept), so the report's comprehension stays empty unless another screen uses them.
  Browser check (#220): `python scripts/check_jocs.py` plays all four rounds on desktop and at 375 px with touch and Ukrainian home-language settings, using mock models. `python scripts/mobil.py` also checks the menu and Memory at 375 px. These are automated Chromium checks, not trials with children or real AINA voices.
- **Mestres** (`/static/mestre/index.html`): one screen, no tabs. Top bar: class selector (multi-class, «+ Nova classe»),
  copyable class code and ⚙. Main area: «N de M han llegit · coincidència mitjana X %», the student table (search, group
  filter and «+ Nou grup…», sort by match / words per minute / last reading / name, group per row, **«CSV»**,
  **«Imprimeix»**) and a right column «Tasques» (reading tasks with due dates tracked per child, «+ Nova tasca», Classroom
  button per task). Clicking a child opens a side panel: next step, evolution, stuck words, tales read, NA/AS/AN/AE
  assessment, **«Imprimeix la fitxa»**. ⚙ opens a small dialog: class name/course/entry link, live data (every 20 s) and
  Google Classroom.
- **Teacher report on classic metrics (#181):** words correct per minute with its weekly growth and the XTEC
  orientative benchmark of the class's course, accuracy levels (≥97/90-96/<90 %), literal vs inferential comprehension,
  and writing counts from Escriure (words, sentences, words per sentence, variety, connectors, animated sentences; no
  text kept). Spelling scores and correct word sequences are not tracked in the teacher report (inline writing notes
  stay in Escriure only). **Classroom (#181):** teacher signs in with Google,
  links a course, publishes tales as assignments and sends the report as a teacher-only draft; `mock` by default, real
  Google needs the school's OAuth client (`docs/classroom.md`), not set up yet. The login page's «Continua amb Google»
  signs the teacher in and connects Classroom in one click (`/api/docent/google`); the teacher's classes are kept on the
  server per e-mail and «Importa les classes de Classroom» turns the courses into classes (no roster is read).
- **Google Classroom** (`frontend/comu/classroom.js`): plain «Share to Classroom» links, no OAuth, no Google script.
  Teacher (Mestres, Classroom in ⚙ and per task): share the class library (material), announce the class code (login link), publish a class-level summary
  (totals + most-stuck words, no child named), and a reading plan: assigned tales grouped by level, one a week, one
  assignment each, plus a per-level library link (`biblioteca.html?nivell=`). Pupil: «Lliura a Classroom» at the end
  of a tale (Llegir), of all questions (Jocs), of the talk (Parlar) and in Escriure, where the story travels in the
  link (`escriure/index.html?pagina=…`, one per page, replayed on open; never stored on the server). Shared links carry
  `?classe=` (stored by `comu/api.js`); a child arriving without a nickname is asked for one. Limits: links use the
  page's origin (must be reachable by pupils), due dates and groups are picked in Classroom's dialog, no grade or
  roster sync (needs OAuth + the Classroom API).
- **Famílies**: read-only report of one child (nickname + class code), same numbers plus tales read.
- The 2D engine (`frontend/comu/escena.js` + `comu/motor/`): springs and rigs, all 17 actions and 7 relations, the
  stage kept between sentences, four styles (`?estil=dibuixat|paper|plastilina|ombres`). All four styles
  (`dibuixat`, `paper`, `ombres`, and `plastilina`) draw every catalogue character and place natively (checked by
  `scripts/check_estils_cataleg.py`). Review: `/static/galeria/` (motion), `galeria/cataleg.html` (stills).
  Default style: «Món vectorial» (Carlos, 2026-12-12; skill `estil-kurzgesagt`); before it «Drac pintat» (Carlos, skills `estil-drac-pintat` + `animacio-principis-disney`): white page, one
  watercolour splash, dip-pen line, dust puffs, sighs, drifting leaves in the forest; mood tint kept light (`llum`).
  Camera with parallax sky (clouds drift at half the pan), framing per beat and landing shake; mood light, grey
  cloud, drizzle or birds from the sentence's strongest emotion (#79). The filtered background is cached as a bitmap (camera moves do not re-run it); the boil filters of actors/fx use one
  noise octave (cheaper repaints). In #416, `paper`, `ombres`, and `plastilina` moved actor filters to per-`.actor`
  bounds (1 drop shadow per puppet in `paper` instead of 6–7 per-part filters; tight puppet blur/shadow in `ombres` and
  `plastilina`), replaced `plastilina`'s per-lump `feGaussianBlur` highlights with a radial gradient, removed full-stage
  `mix-blend-mode: multiply` overlays in favour of alpha-blended grain/weave, reused rod `<line>` nodes in `ombres`,
  and cached layer lookups / unchanged transforms in `motor.js`. `scripts/check_motor_perf.py` (headless Chromium
  software rendering, 6-scene camera benchmark; compare runs, not absolutes; still not measured on a real phone) improved
  1280 px desktop p50/p95 from `133.4/366.6 → 33.3/83.4 ms` (`paper`), `149.9/316.7 → 33.4/83.3 ms` (`ombres`), and
  `66.7/133.4 → 33.3/66.6 ms` (`plastilina`), and 375 px mobile from `33.3/66.7 → 16.7/16.7 ms` (`paper`, drops
  `434 → 11`), `16.7/33.4 → 16.7/16.8 ms` (`ombres`, drops `137 → 7`), and `16.7/16.7 → 16.7/16.8 ms` (`plastilina`,
  drops `7 → 3`).
- **Live on the AINA gateway (checked 11 Dec, `.env` in the main checkout):** `aina_check.py --live` all OK (each call
  0.5–1 s). Matxa reads «El drac petit» and Whisper recognises it 11/11 and 9/9 words (~0.9 s); SalamandraTA hints
  in uk/ar/es (~0.4 s); ALIA story → scenes in 3–5 s (`via: model`).

## Plan-B demo video
Composition `Demo` (≈ 106 s, captions in Catalan, no audio): the real app on mock models, recorded with Playwright and
framed in Remotion (#199). Steps: profile, library, read aloud (amber missed word), scene, tap a word, listen, next page,
write and see it move (including `unicorn` sticker), teacher report. Invented child "Nur"; no keys, no real data.
An alternate Matxa-voiced backup capture (`PlaB`, `npm run render:pla-b` → `video/out/pla-b.mp4`, see `video/pla-b.md`)
is also pinned in `video/`.
```bash
python scripts/serve.py                                   # backend, note its port
cd video && npm ci && pip install playwright && python -m playwright install ffmpeg
python scripts/capture_app.py http://127.0.0.1:<port>     # records public/demo/app.mp4 + src/demo/marks.json (needs Edge, or Chrome with `BROWSER_CHANNEL=chrome`; restart the backend first for clean report data)
npm run render:demo                                       # → video/out/demo.mp4
npm run stills:demo                                       # review stills + sheet in out/stills/Demo/
```
On Node 19/20 set `NODE_OPTIONS=--dns-result-order=ipv4first` if Remotion fails with `ECONNREFUSED ::1:3000`.

## How to demo it

Saturday live walkthrough (aligned with `docs/entrega/diapositives.md` slide 7, `2:30–4:40`, ~2 min live; skip or shorten
steps 5–6 if time is tight).

### Before going on stage
1. Confirm `.env` has `HELMCODE_API_KEY` and `*_PROVIDER=aina`, then run `python scripts/aina_check.py --live`.
2. Start a fresh backend (`python scripts/serve.py`, clean in-memory report) and open `http://127.0.0.1:8000/`.
3. Grant browser microphone permission once and keep `video/out/demo.mp4` (and/or `video/out/pla-b.mp4`) open in a local
   video player ready to switch immediately if venue Wi-Fi or the AINA gateway fails.

### Step-by-step walkthrough

1. **Welcome, Sign-in & Home (`/static/benvinguda/index.html` → `/static/entrar/index.html` → `/`)**
   - Open `http://127.0.0.1:8000/` on a fresh browser (redirects to **Benvinguda** with drifting book covers when no
     session is stored; use `/?sessio=0` or avatar menu → **«Surt»** to reset).
   - On **Benvinguda**: pick `La meva llengua` = `ucraïnès` (or switch it any time from the header globe selector,
     next to the sun/moon light/dark toggle), enter `Codi de la classe` = `3A`, and click **«Comença»** (or click
     **«Entra»**).
   - On **Entrar** (`/static/entrar/index.html`): fill `El teu nom o sobrenom` = `Nur`, confirm `Codi de la classe` =
     `3A`, and click **«Entra»**.
   - *Expected:* profile is saved locally in the browser (no account/email) and opens **Inici** (`/`) with the two
     animated doors (**«Llegir»** and **«Escriure»**), the sun/moon theme toggle, the header globe selector (`UK`), and
     the avatar menu.
   - *(Optional / if asked)* Open the avatar menu → **«Configuració»** (`/static/configuracio/index.html`) to show
     `Armari` (wardrobe turntable showroom with arrows/drag and head zoom), `Aparença` → `Com es dibuixen els contes`
     (live dragon preview), `Veu i so` (`Accent de la veu`), or `Accessibilitat` (`Lletra espaiada`, `Contrast alt`,
     `Regle de lectura`, `Mode senzill`).
   - Click the **«Llegir»** door (or press `Enter`).
   - *Plan B:* if Benvinguda/Entrar or Inici glitches, navigate directly to `/static/llegir/biblioteca.html`; if the
     local server fails, switch to `video/out/demo.mp4`.

2. **Library (`/static/llegir/biblioteca.html`)**
   - Briefly show the top carousel (with shelf chips, **«De la mestra»** if a task is assigned, and the boy jumping to
     push the cover) and the header mode toggle (**«🎤 En veu alta»** / **«📖 Al meu aire»** — keep
     **«🎤 En veu alta»** active). Click the down arrow or **«📚 Mira tots els contes»** to scroll to the in-page
     **«Tots els contes»** section (226 active tales) with search (`Cerca un conte`) and **«Filtres»**
     (`Quins contes vols veure?`).
   - Click **«El drac petit»** (search `drac petit` in **«Tots els contes»** if it is not visible in the carousel).
   - *Expected:* opens `/static/llegir/index.html?conte=drac-petit` showing the closed book cover; tap the cover to open
     page 1 with the empty forest stage on the left page and the text on the right page.
   - *Plan B:* open `/static/llegir/index.html?conte=drac-petit` directly.

3. **Llegir — live follow, targeted retry, tap-to-translate, and Escolta (`/static/llegir/index.html`)**
   - Tap the cover to open page 1 (if closed).
   - Click the round mic button **«Llegeix en veu alta»** (`Toca o prem Espai`, or press `Space`) and read page 1 aloud:
     *«Hi havia una vegada un drac petit que vivia al bosc. El drac estava trist perquè no tenia amics.»*
     (Optionally skip or misread *trist*: it turns red «say me» with an underline — never a ✗ — for a targeted retry:
     missing < 50 % of the sentence lets the child repeat only the missed word to finish the sentence and unlock the
     page, whereas missing ≥ 50 % asks to repeat the full sentence.)
     Click the mic button again (`T'escolto. Toca per acabar`, or press `Space`) to finish.
   - *Expected:* immediate sky-blue VAD halo on the active word while speaking, provisional blue progress bar filling
     under the word at the reader's pace (never turns words green on its own), words turning green as Whisper confirms
     them, and once read the small dragon animates in the forest matching the text (on long/mobile pages, the text pane
     auto-scrolls to follow the current confirmed or narrated word while keeping the full scene fitted on the page).
   - Tap **«trist»** in the text.
   - *Expected:* Ukrainian hint appears (`trist → сумний` via SalamandraTA; unlimited, no attempt required first;
     language switchable any time from the header globe selector).
   - Click the speaker button **«Escolta el conte»** beside the text.
   - *Expected:* Matxa reads the page aloud while highlighting each word in sync. Optionally tap the lower-right page corner
     (**«Pàgina següent»**) to show page 2 (*«Un dia, una nena va arribar al bosc.»*).
   - *(Optional / if asked)* Open **«Opcions de lectura»** (sliders icon in the book's top corner) to show
     **«Al meu aire, sense micròfon»**, or check
     **«Pràctica de pronunciació»** (off by default: 5-state transcription feedback and per-word practice box with
     **«Escolta la paraula»** + **«Mantén i repeteix»**, noting it uses Catalan transcription rules rather than acoustic
     phoneme scoring).
   - *Plan B:* if the microphone or Whisper lags/fails, use **«Escolta el conte»** or **«Al meu aire»** (#274: the
     reader has no typed answer; guided attempts are voice only, the HTTP `text` field stays for tests). If Matxa TTS
     fails, **«Escolta el conte»** still
     highlights each word silently (~0.5 s/word). If SalamandraTA fails, the pinned glossary still returns `сумний` for
     `trist`. If venue Wi-Fi/gateway drops completely, switch to `video/out/demo.mp4` (or `video/out/pla-b.mp4`).

4. **Escriure — animated story (`/static/escriure/index.html`)**
   - Click `Saltacontes` in the header (returns to `/`) → open the **«Escriure»** door.
   - Type `El drac vola per sobre del castell.` in the right-page notebook and pause ~0.8 s (or click
     **«Fes-ho moure»** / press `Ctrl+Enter`).
   - *Expected:* the dragon flies over the castle on the left-page stage, narrated by Matxa with WebAudio sound effects.
   - Add a second sentence: `Hi havia un unicorn.` (or `La nena portava un barret.`).
   - *Expected:* the `🦄` sticker hops onto the scene (or `👒` appears on the girl's head), showing that nouns outside the
     drawn catalogue still animate as stickers; only an unmapped verb shows «Encara no sé animar: …». *(Optional)* Write
     a typo or Spanish word (e.g. `hi havia un drac y un gat`) to show the boy's step-by-step writing assistant
     (`POST /api/escriure/revisa`, amber/green highlight, **«Canvia-ho»** / **«Deixa-ho així»**), or turn to a new page
     to show that scene context carries over. Optionally open **«He acabat»** in the book's top corner to show
     **«Fes-ne un vídeo»** and **«Veu i sons»**.
   - *Plan B:* if ALIA is slow or unreachable, the rule-based parser + CLDR emoji stickers animate both sentences locally
     with no wait; if Matxa audio stalls, open **«He acabat»** and toggle **«Veu i sons»** off (`Veu i sons: no`) and
     continue. If the browser/app fails, jump to the Escriure segment in `video/out/demo.mp4` (~66 s).

5. **Jocs (`/static/jocs/index.html`)** *(brief stop; shorten if < 45 s left)*
   - Open `/static/jocs/index.html` directly (keep a tab ready, as `/` shows only the two child doors). Point out
     **«Paraules per repassar»** at the bottom (carrying looked-up/missed words from Llegir).
   - Click **«🔎 Troba-la a l'escena»** (Matxa says a word; tap it in the animated scene) or **«🌉 Pont de llengües»**
     (match Catalan ↔ Ukrainian) and complete one quick round.
   - *Expected:* immediate positive feedback and the practiced word is sent to the teacher report.
   - *Plan B:* if Matxa TTS is silent, switch to **«🌉 Pont de llengües»** (pinned translations work without SalamandraTA)
     or **«🃏 Memory parlant»**. If short on time, mention the 4 vocabulary games and move to Mestres.

6. **Parlar (`/static/parlar/index.html`)** *(brief stop; shorten if < 30 s left)*
   - Open `/static/parlar/index.html` directly and select **«El drac petit»**.
   - Click **«🎙 Parla · Espai o un toc»**, answer the dragon's question briefly (e.g.
     *«El drac vivia al bosc i estava trist fins que va arribar una nena.»*), and click again to stop.
   - *Expected:* Whisper transcribes the answer, ALIA replies in character (validated), and Matxa speaks the response
     (replayable via «🔊 Escolta»).
   - *Plan B:* if the mic or Whisper fails, open **«Sense micròfon»**, type the answer and click **«Envia»**. If ALIA is
     unavailable, rule-based character replies keep the dialogue moving.

7. **Mestres & Famílies (`/static/mestre/index.html` and `/static/familia/index.html`)**
   - Open `/static/mestre/index.html` directly (or via **«Crea una classe»** / footer **«Mestres»** on
     `/static/entrar/index.html`) and open class `3A`.
   - *Expected:* **Resum** updates live with `Nur` — words correct per minute, text accuracy, looked-up words (`trist`),
     stuck words and Escriure counts. Briefly point out **Tasques** (due-date reading tasks), **Alumnes** (level groups
     and child sheet), **Classroom** (share links / reading plan), **«Exporta CSV»** and **«Imprimeix»** (print/PDF).
   - Open `/static/familia/index.html` (or footer **«Famílies»** on `/static/entrar/index.html`), enter `Nur` + `3A` and
     click **«Mira l'informe»**.
   - *Expected:* read-only family summary (tales read + words) with the in-memory privacy notice.
   - *Plan B:* Mestres and Famílies use **no AI** (in-memory server state only), so they keep working even during a
     gateway outage. If the server restarted and `3A` is empty, either read one sentence aloud in Llegir
     to populate `Nur`, or play the teacher-report segment of `video/out/demo.mp4` (~86 s).

### Global Plan B (venue Wi-Fi / AINA gateway outage)
- **First choice:** switch to the pre-rendered **`video/out/demo.mp4`** (≈ 106 s, silent with Catalan captions so the
  presenter narrates live) or **`video/out/pla-b.mp4`** (Matxa-voiced backup capture).
- **Second choice (live interactive without internet):** restart with mock providers (`*_PROVIDER=mock`,
  `python scripts/serve.py`) and state transparently to the jury that it is running on local mock models.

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
  - *Synthetic browser timing (`dev` revision `730f681`, `python scripts/check_reader_timing.py`, 375×812 touch phone,
    fake mic, mock providers, real `segueix` alignment on scripted transcripts for «La princesa i el pèsol», measured
    from capture start `aria-pressed="true"` on `#llegeix`):* ready target is **word 0** in both runs; all assertions
    pass. With `0 ms` simulated request delay, the first confirmed green (`.ok`) appears at **1258 ms** and confirmed
    advances occur at **[1258, 2756, 5759] ms** (`words=[[0], [0..3], [0..9]]`, subsequent gaps **[1498, 3003] ms**,
    preview 3 unchanged). With `400 ms` simulated delay, the first confirmed green appears at **1708 ms** and confirmed
    advances occur at **[1708, 3231, 6212] ms** (`words=[[0], [0..3], [0..9]]`, subsequent gaps **[1523, 2980] ms**,
    preview 3 unchanged). In both runs, «Una i» confirms only word 0 (`ok=[0]`, `aprox=[]`, `amber=[]`, cursor at word
    1) with no amber cue at any point, and the shorter «Una vegada» preview preserves every confirmed word identity and
    the cursor (`ok [0, 1, 2, 3] → [0, 1, 2, 3]`, `actual 4 → 4`, `dropped=[]`).
  - *Synthetic delayed-preview check (`dev` revision `730f681`, `python scripts/check_reader_slow_preview.py`, 375×812
    touch phone, fake mic, mock providers, deterministic replies on «El drac petit», measured from capture start on
    `#llegeix`):* first preview sent at **1195 ms** and held **4200 ms** (2.8 capture intervals) while capture keeps
    running with **1** request in flight and nothing confirmed or pending (`actual=0`); its late provisional `aprox`
    reply keeps `ok=0`; preview 2 follows **28 ms** after release with more audio (**4041 → 21485 bytes**) and confirms
    words `[0, 1]` (`actual=2`); stopping while preview 3 is parked delivers final scoring in **137 ms** (`9/11`
    confirmed `okIdx=[0..8]`, `actual=9`, `falta=2`/`pendent=2` at `[9, 10]`, `pressed="false"`), and the subsequent
    late full-sentence answer to abandoned preview 3 changes nothing (`before == after`; 3 preview requests, 1 final
    request, 0 page errors, 0 off-localhost requests). The script exited 1 only on its stale `#missatge` assertion
    expecting `"Digues només …"` (removed in `#479` so the highlighted text itself cues retries; tracked in `#505`).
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
- Progress lives in memory: a server restart empties the teacher report. Demo servers can opt in: `PERSIST=1` keeps the
  teacher's data (rosters, groups, homework, Classroom links, class lists with the teacher's e-mail) in
  `estat-demo.json` (git-ignored, saved every ~15 s and on exit), `PERSIST_PROGRES=1` also the children's numbers per
  nickname (never audio or text), `DEMO_SEED=1` fills an empty class `DEMO` with a sample class. Google sign-ins and
  tokens are never saved: after a restart the teacher signs in again.
- The rule parser knows only the catalogue's word forms (present/imperfect 3rd person, infinitives); ALIA covers
  synonyms.
- The event TTS (`matxa-tts-ca`) speaks only the central accent; other accents need a local Matxa
  (`TTS_PROVIDER=local`).
- The event gateway serves CatDecide only through `/chat/completions`: the client switches by itself after a 404.
