# HTTP contract (backend ↔ web)

Source: `backend/app/core/api.py` (`/api/estat`, `/api/transcriu`, `/api/tts`), `backend/app/main.py` (`/api/salut`,
`/api/movil/versio`, `/`, `/static`, `/movil`), `backend/app/core/security.py` (`/acces`, headers, caps, rate limits) and each feature's router in
`backend/app/features/<name>/__init__.py`. A feature's endpoints exist only if it is listed in `FEATURES`. If you
change a shape, update this file in the same PR ("Contract change" in the PR body).

Field names are Catalan (they are part of the code). Errors: `{"detail": "..."}` (HTTPException) or
`{"error": "..."}` with 503 when a model fails.

**Security & timing headers (every response, #298):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`,
`Referrer-Policy: no-referrer`, `Permissions-Policy: microphone=(self), camera=(), geolocation=()`,
`Cross-Origin-Opener-Policy: same-origin`, strict self-hosted `Content-Security-Policy` (`default-src 'self';
script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data: blob:;
media-src 'self' blob: data:; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'self';
form-action 'self'; frame-ancestors 'self'`), and `X-Temps-ms`. Behind HTTPS (`TRUST_PROXY=1` + `X-Forwarded-Proto:
https`), adds `Strict-Transport-Security: max-age=15552000`. Every `/api/` response adds `Cache-Control: no-store`.
When `PUBLIC=0`, responses also include `Server-Timing` and `/docs`, `/redoc`, `/openapi.json` are enabled (hidden when
`PUBLIC=1`). `GET /` serves the home page (`Cache-Control: no-cache`); `/static` serves `frontend/`.

**Public-mode errors (any `/api` call, `{"error": "..."}`):** 401 access code missing/wrong (send `X-Access-Code` or
log in via `GET`/`POST /acces`, which sets HttpOnly cookie `app_acces` and is rate-limited to 8 attempts/min), 413 body
over the cap (JSON 2 MB, audio/multipart 12 MB, endpoints marked `upload()`: `MAX_UPLOAD_MB` + 1), 429 per-IP 60 s
rate limit (`Retry-After` seconds; stricter heavy tier on `POST /api/transcriu`, `/api/tts`, `/api/llegir/*`,
`/api/escriure/*`, `/api/parlar/*`). Details: `docs/desplegament.md`.

## Core (every idea)
### `GET /api/salut` → `{ "ok": true }`
Health check; open even behind the access code.

### `GET /api/movil/versio` → `{ "versio": "<12 hex>", "fitxers": ["/movil/", "/movil/app.js", …] }`
The phone app's version: a hash of every file in `movil/` (`.md` and dotfiles left out) and the files its service
worker keeps (all but `sw.js`). The phone asks on every opening; a new hash registers `sw.js?v=<hash>`, which
downloads that list into its own cache and reloads the page. Only present when `movil/` exists.

### `GET /api/estat`
```jsonc
{ "models": { "asr": "whisper-large-v3-ca|mock", "llm": "alia-40b|mock", "mt": "salamandra-ta-7b|mock",
              "tts": "matxa-tts-ca|mock", "decisor": "catdecide-1|regles" },
  "accents": ["central", "nord-occidental", "valencia", "balear"],
  "features": ["llegir", "escriure", "jocs", "mestre", "parlar", "familia", "corpus", "classroom"],
  "eines": { "ffmpeg": true, "ocr": true } }
```
Any `"mock"` means that piece answers without a model (the page says «Models de proves»). `eines` says whether the
server has `ffmpeg` (phone audio conversion) and the OCR (Tesseract, the photo in Escriure); booleans only. The phone
app shows the adult what is missing on its home screen.

### `POST /api/transcriu` (multipart `audio`, ≤ 10 MB) → `{ "text", "temps_asr_ms" }`
Browser `audio/webm` is retried once as OGG for HTTP 400/415/422 only; any other non-native container (iPhone
`audio/mp4`, 3gp…) is decoded in memory to 16 kHz mono WAV and retried once (needs `ffmpeg`). WAV, MP3 and OGG are never converted. Speech endpoints allow 12 s for final
transcription, 4 s for a live preview and 8 s for Parlar feedback before rule fallback. ASR timeout returns 503. 400 empty audio, 413 too
long, 503 `{"error"}` when the ASR is down (the page should offer to type).

### `POST /api/tts` (JSON `{ "text", "accent?", "veu?" }`) → `audio/wav`
Text cut at 2,000 characters; emoji and other symbols are dropped before synthesis. Blank text, or text with nothing speakable (only emoji or punctuation), returns 400. `accent` only matters with a local multi-accent Matxa
(`TTS_PROVIDER=local`). The event voice is central and `veu` `"0"`–`"7"` picks its speaker. 503 `{"detail"}` when the
voice is down (show the text anyway). The WAV is levelled to one speech level (16-bit PCM; same format, rate and
length; silence untouched, #283).

## Saltacontes features
`escena` = a scene script (`contracts/escena.md`). `alumne` (nickname, default `"anonim"`) and `classe` (class code,
default `"DEMO"`) key the in-memory progress (a nickname in another case or spacing is the same child); nothing is stored. Children are never shown a score.

### Llegir (`llegir`)
#### `GET /api/llegir/contes` → `{ "contes": [{ "id", "titol", "autor", "nivell", "nivell_etiqueta", "edat_min", "edat_max", "tipus", "genere", "generes", "epoca", "font_nom", "portada", "resum", "paraules", "temps_lectura_min", "frases", "pagines", "escenes_detectades", "destacat" }], "llengues": { "es": "castellà", … }, "catalegs": { … }, "edats": [3..8] }`
Returns the full unified library (curated Saltacontes originals + all scraped corpus books), all with uniform `/static/comu/portades/<id>.webp` covers and ready for `llegir`, `jocs`, `parlar` and `mestre`. `nivell_etiqueta` = school years (`"P3-P5"`, `"1r-2n"`, `"3r-4t"`, `"5è-6è"`).
#### `GET /api/llegir/biblioteca?alumne=&classe=` → `{ "contes": [{ …as above, "pagines_llegides", "assignat", "mode_assignat", "data_lliurament" }], "catalegs": { … }, "edats": [3..8], "curs": "2n"|null, "nivell_recomanat": 1|3 }`
`curs`: the class school year the teacher set (`/api/mestre/curs`); `nivell_recomanat`: the library level it maps to
(1r-2n → 1, 3r-4t and 5è-6è → 3; no school year → 1, newcomer classes). Tales by «Equip MondongoTV» (the team's demo
tales) and 5è-6è tales (level 4) are left out unless the teacher assigned them (#289).
`mode_assignat`: the teacher's reading mode for an assigned tale, `"veu"` (aloud, word by word) or `"lliure"` (on
their own, `llegir/index.html?lliure=1`); `null` when the tale is not assigned. The library opens assigned tales in
that mode whatever the child's own toggle says.
`data_lliurament`: the earliest due date of homework for this child, or null.
The child's library: tales the teacher assigned to the class first (in the teacher's order), then the rest by distance from `nivell_recomanat` (curated originals first within a level). `pagines_llegides` = pages whose sentences were all read (in memory).
#### `GET /api/llegir/contes/{id}` → `{ "id", "titol", "autor", "nivell", "portada", "frases": [{ "text", "escena" }], "pagines": [{ "text", "frases": [index, …], "escena" }] }` (404 unknown). A page groups 1-3 consecutive sentences with one scene (`escena` may be `null` on a corpus page without catalogue words; the reader displays `portada` as fallback). `frases` stays for per-sentence reading (`intent`/`pista` still index sentences).
Questions and glossary are not sent.

#### `POST /api/llegir/intent` (multipart: `conte`, `frase` (index), `audio` **or** `text` (kept for tests/integrations; the reader only sends audio), `suport?` (ignored by the reader since #274), `fetes?` (optional comma-separated word indices already confirmed, for targeted retry of missed words: earlier attempts plus the words the live follow confirmed in this recording; only the rest is aligned, in any order, and indices covering every word mean `llegida: true`), `durada_ms?`, `alumne?`, `classe?`)
```jsonc
{ "paraules": [{ "text": "drac", "estat": "ok|aprox|falta" }],
  "classificacio": [{ "text": "drac", "categoria": "correcta|aproximada|pronunciacio_possible|incompleta|omesa|substituida|repetida|autocorregida|incerta|pendent",
                      "estat_visual": "ok|aprox|incorrecta|pendent", "incert": false, "autocorregida": false, "repetida": false }],
  "encerts": 10, "total": 11,
  "llegida": true,             // ≥ 70 % of the words read: the scene plays
  "assistida": false,           // extra advancement only, leaves llegida and word counts unchanged
  "sentit": "what Whisper heard", "ppm": 110.0,    // words correct per minute, null without durada_ms
  "escena": { … } }            // null unless llegida or assistida
```
`text` is the no-microphone mode (and tests). 400 neither audio nor text, empty audio or `durada_ms` > 600000 (a
negative or zero duration is ignored: `ppm` null). 404 unknown tale/sentence (also any id outside `[A-Za-z0-9_.-]{1,80}`),
413 audio > 10 MB, 503 `{"error"}` ASR down or the audio could not be decoded (offer the typed mode). All Llegir audio
endpoints (`intent`, `segueix`, `practica`) answer corrupt, truncated or non-16-bit audio this way, never 500.

Support defaults to estandard. Flexible (flexible, at least 2/3) and accompanied (acompanyat, at least 1/2)
allow assisted advancement with two matches including one direct match of at least three letters.
Preview and final use the same ordered alignment including sound-like spellings and split/joined tokens.
Only final requests record progress. `classificacio` provides conservative transcript-based reading observations
(not clinical pronunciation assessment or acoustic confidence); uncertain words map to `estat_visual: "pendent"`.

#### `POST /api/llegir/segueix` (multipart: `conte`, `frase`, `audio` **or** `text`, `alumne?`, `classe?`, `fetes?` (optional comma-separated confirmed word indices for targeted retry))
Live follow-along: the page sends the audio recorded **so far** every ~1.5 s while the button is held. Stores nothing
(no progress, audio dropped after transcribing).
```jsonc
{ "paraules": [{ "text": "drac", "estat": "ok|aprox|escolta|pendent" }],
  "classificacio": [{ "text": "drac", "categoria": "…", "estat_visual": "ok|aprox|incorrecta|pendent",
                      "incert": false, "autocorregida": false, "repetida": false }],
  "actual": 3,  // index of the next word
  "acabada": false, "encerts": 3, "total": 11, "llegida": false, "assistida": false, "sentit": "…" }
```
`escolta` = skipped/misread (amber underline, offer «Escolta»). Same errors as `intent`, plus **load signals (#218,
previews only)**: `429` + `Retry-After: <s>` when the gateway answered 429 or this server's own preview limiter
(token bucket, `LLEGIR_PREVIEWS_PER_MIN`, default 40 of the team's 60/min gateway quota with a real ASR and off with the mock ASR, `0` = off; shared fairly: with N readers active in the last 15 s each gets at most 1/N, keyed by `classe` + `alumne` (optional form fields; children without a nickname only meet the shared bucket); local to one process, not a team-wide guarantee) dropped
the request; `503` + `Retry-After` when the gateway answered 5xx. Both bodies are `{ "error", "ocupat": true, "retry_after": s }`;
a plain `503` without them still means «ASR down». The page backs off previews (header, else 3 s doubling to 20 s, reset
on success), keeps one preview in flight and never counts a refused preview as a mistake. The final `intent` on release
still decides `llegida` and records progress.

#### `POST /api/llegir/practica` (multipart: `conte`, `frase`, `paraula_idx`, `audio` **or** `text`, `escoltada?`, `alumne?`, `classe?`)
Voluntary single-word practice retry in Pronunciation Practice mode: evaluates one word without restarting the sentence.
Audio is dropped after transcribing; only the expected-word outcome is recorded in memory.
```jsonc
{ "paraula": "princesa", "categoria": "correcta|aproximada|pronunciacio_possible|incompleta|substituida|autocorregida|incerta",
  "estat_visual": "ok|aprox|incorrecta|pendent", "incert": false, "corregida": true,
  "sentit": "princesa", "missatge": "Molt bé, ho has aconseguit!" }
```
400 invalid `paraula_idx` or missing/empty audio/text, 404 unknown tale/sentence, 413 audio > 10 MB, 503 `{"error"}` ASR down.

#### `POST /api/llegir/pista` (JSON `{ "conte", "frase", "text", "llengua?", "alumne?", "classe?", "lliure?" }`)
`lliure: true` (free reading mode «Lectura lliure») answers the hint but records nothing (no hint count, no looked-up word). Free mode never calls `intent`/`segueix`, so no accuracy, missed-word or pace metric exists for it.
→ `{ "traduccio": "…|null", "via": "glossari|model|cap" }`: the pinned glossary (tale glossary, then the game vocabulary) first, else SalamandraTA, whose answer must be in the target language's script; Urdu and Amharic are never sent to it (it writes them in Hindi and Arabic script), so they come only from pinned translations. `text` = a word or phrase of that sentence (else 400);
`llengua` optional (default: the profile's home language), must be in `llengues` (else 400). Any word, any time, no
limit and no prior attempt needed.

#### `POST /api/llegir/perfil` (JSON `{ "llengua?", "accent?", "alumne?", "classe?" }`) → `{ "llengua", "accent" }`
Stores the child's home language (`es`, `ar`, `uk`, `ur`, `zh`, `ro`, `en`, `fr`, `am`, …) and Catalan accent
(`central`, `balear`, `nord-occidental`, `valencia`; else 400). Memory only.

### Escriure (`escriure`)
#### `POST /api/escriure/escenes` (JSON `{ "text", "alumne?", "classe?", "pagina?", "context?" }`; with `alumne` + `pagina` the teacher report counts words and sentences of that page, never keeping the text; `context` = the earlier pages, ≤ 4,000 chars, read for this request only) → `{ "escenes": [ … ], "via": "model|regles", "no_entes": ["pintava"] }`
One scene per sentence that names something drawable (≤ 12 sentences, 2,000 chars). With `context` the first sentence
continues from where the story is (rules: `domain.escena.estat_de`; the model also reads the story so far), so an
implicit subject or a pronoun keeps the same character and place across pages. Child spellings of catalogue words that
are not real words are read as the word they mean («el dra bola per sobra del castel» → drac, castell; `escena.text`
stays as written). ALIA only sees sentences it has not answered yet (≤ 4 per call, the sentences before as context) and
gets 10 s, then the rules draw. In a sentence that hurts someone («mata», «fereix»…) no weapon sticker is drawn and
those words are not in `no_entes`. Things beyond the catalogue come
as `escena.extres` (emoji sticker or a sign, worn or on their own: `contracts/escena.md`). `no_entes` = content words
the scene still does not show (mostly unknown verbs; drawn words, wearing verbs and adjectives are not listed).
400 empty, 422 inappropriate words (`{"detail"}` to show as is). Scenes may carry the #132 fields (`mida`, `color`, `quants`, `no`,
`ambient`; `contracts/escena.md`); words read as size, colour, number or weather are not in `no_entes`.
#### `POST /api/escriure/revisa` (JSON `{ "text" }`) → `{ "correccions": [{ "original", "correcte", "per_que", "tipus", "inici"? }], "missatge", "via": "model|regles" }`
Kind spelling and grammar review the boy shows after «Fes-ho moure» (≤ 6 corrections, never stored). `tipus` ∈
`ortografia accent majuscula puntuacio gramatica paraula`; `per_que` is a short reason for a child; `inici` (rule
corrections only) is the character offset of `original` in `text`. ALIA (`escriure_revisa` prompt, checked: the
original must be in the text and differ from the fix) joined with the rules (`domain/ortografia.py`: capitals, final
stop, repeated words, double spaces, missing accents on everyday words, Spanish words); rules alone on mock/outage.
400 empty, 422 inappropriate words.
#### `POST /api/escriure/dibuix` (JSON `{ "paraula" }`) → `{ "paraula", "svg": "<path …/>…" | null }`
A sticker for a word with no emoji, drawn by the LLM (`escriure_dibuix` prompt) in a 0–100 box and reduced by code to
plain shapes (`g path circle ellipse rect polygon polyline line`, no text, links, scripts or `url()`). Cached per word
for the process. `null` (mock or outage): keep the sign. 400 empty or inappropriate word.

#### `POST /api/escriure/foto` (multipart: `imatge`, JPEG/PNG/WebP ≤ 8 MB) → `{ "text", "via": "model|regles" }`
The phone app's photo button (`movil/`). The image is read in memory by Tesseract on the server (`core/ocr.py`, `cat`
data; not an AINA model, see `docs/decisiones.md`), never stored or logged. Rules tidy the raw text (noise lines,
joined lines and cut words, all-capitals → sentence case); ALIA (`escriure_foto`) then fixes only reading errors, kept
only if it stays the same text (`valida_text`). `text: ""` when no letters were found. 400 empty or not an image, 413
too big, 503 `{ "error" }` when Tesseract is not installed or fails (the app asks the child to type or dictate).

### Jocs (`jocs`)

#### `GET /api/jocs/preguntes/{conte}` → `{ "preguntes": [{ "tipus": "literal|inferencia", "pregunta", "opcions" }] }` (404 unknown tale)
#### `POST /api/jocs/resposta` (JSON `{ "conte", "pregunta", "opcio", "alumne?", "classe?" }`) → `{ "correcta", "solucio" }` (404 unknown tale/question)
#### `GET /api/jocs/vocabulari?llengua=es&alumne=anonim&classe=DEMO` → `{ "llengua", "nom_llengua", "paraules": [{ "paraula", "tipus": "personatge|lloc|emocio|cosa", "emoji", "traduccio"|null, "repassar" }] }`
Game vocabulary (#203, `data/vocabulari.json`): unknown `llengua` falls back to `"es"`; pinned translations (es, en,
fr, ar, uk, ro, ru, zh, pt, ur, am), else SalamandraTA (successful translations are cached; none on mock). If SalamandraTA
fails, the request returns pinned and cached translations and `null` for the remaining words.
`repassar` marks words the child looked up or got stuck on.
#### `POST /api/jocs/partida` (JSON `{ "joc": "troba|pont|memory|completa", "encerts?", "intents?", "paraules?", "alumne?", "classe?" }`) → `{ "ok": true }`; 422 unknown game. `encerts` capped 0–50, `intents` 0–100, `paraules` filtered to known game vocabulary (≤ 20). The teacher's child entry gets `jocs` `{joc: {partides, encerts, intents}}` and `paraules_practicades`.
The Jocs page (#203) no longer shows the per-tale questions below; their endpoints stay.
#### `GET /api/jocs/repas?alumne=anonim&classe=DEMO` → `{ "consultades": ["amics"], "encallades": ["trist"] }` (top 10 missed words)

### Parlar (`parlar`)
The child retells a tale by voice to its protagonist, who then asks 2-3 of the tale's pinned questions. `escena` = the
character alone on the tale's first place, talking, with the reply's emotion (`content|sorpres`). `via`: `model`
(ALIA's reply, validated) or `regles`. Audio is transcribed and dropped; nothing is recorded in the progress.
#### `GET /api/parlar/{conte}` → `{ "personatge": { "id": "drac"|null, "nom": "el drac" }, "titol", "portada", "salutacio", "escena": { … }|null }` (404 unknown tale or no questions)
#### `POST /api/parlar/explica` (multipart: `conte`, `audio` **or** `text`)
```jsonc
{ "sentit": "what Whisper heard", "resposta": "Que bé! …", "via": "model|regles",
  "recordats": ["bosc", "drac"],                    // tale words the child said (catalogue ids or words)
  "preguntes": [{ "n": 0, "pregunta": "On vivia el drac?" }],   // 2-3, n = index for /respon
  "emocio": "content|sorpres", "repeteix": false, "escena": { … }|null }
```
#### `POST /api/parlar/respon` (multipart: `conte`, `pregunta` (n), `audio` **or** `text`)
→ `{ "sentit", "resposta", "via", "encert": true, "solucio": "Al bosc", "emocio", "repeteix": false, "escena": { … }|null }`. `resposta` is always
kind (a miss gives the tale's answer, never "wrong"). 400 neither audio nor text (or empty audio), 404 unknown tale/question, 413 audio > 10 MB.
Both POSTs return `"repeteix": false` normally. Whisper down, busy or the audio undecodable (and, in `/respon`, an
empty transcription) → 200 `{ "sentit": "", "resposta": "Ui, ara no t'he pogut sentir bé…", "via": "regles",
"repeteix": true, "emocio": "sorpres", "escena" }`: stay on the same step and offer typed mode (no `preguntes`/`encert`).
ALIA outage, busy, timeout or any error → rules (`via: "regles"`), never a 5xx.

### Mestre (`mestre`)
Teacher-only. Alerts and the suggested next step are rule-based (no model) and never reach the child or the family.
The teacher's classes list (name + code) lives in the teacher's browser (`localStorage.mestre_classes`); the server only
keys data by class code. Everything below is in memory only, like progress.
#### `GET /api/mestre/informe?classe=DEMO`
```jsonc
{ "classe": "DEMO", "curs": "2n",                                // null if not set
  "grups": ["Dracs"],                                            // class group names
  "barem": { "curs": "2n", "ppm": 70, "font": "XTEC, orientatiu (final de curs)" },  // null without curs
  "alumnes": [{ "alumne": "Aya", "frases_llegides": 6, "intents": 9, "ppm": 42.5,   // ppm = median per attempt
    "ppm_global": 40.1,          // words correct per minute over all attempts (null without durations)
    "precisio": 0.86,            // correct words / expected words, all attempts (null if none)
    "paraules_aproximades": 4, "avancos_assistits": 1, // subset of matches, assisted advances outside completion counts
    "paraules_encertades": 38, "temps_s": 57.0, "pagines_llegides": 3,  // pages with every sentence read
    "comprensio": 0.75, "comprensio_tipus": { "literal": 0.8, "inferencia": 0.5 },
    "nivell_precisio": { "id": "autonom|amb_suport|massa_dificil", "text": "…" },    // ≥97% / 90-96% / <90%, or null
    "creixement_setmanal": 2.4,  // WCPM/week least-squares slope; null under 4 points or < 1 day
    "escriptura": { "pagines": 1, "paraules": 18, "frases": 3, "longitud_frase": 6.0, "varietat": 0.83,
                    "connectors": 2, "frases_animades": 1.0, "paraules_no_enteses": 0 }, // or null
    "fluidesa_banda": { "id": "en_linia|a_prop|per_sota", "text": "…", "referent": 70, "curs": "2n" }, // or null
    "jocs": { "troba": { "partides": 1, "encerts": 4, "intents": 5 } },
    "paraules_practicades": ["drac"],
    "paraules_consultades": ["amics"], "encallades": ["trist"],
    "pistes": 2, "respostes": 4, "darrera_activitat": 1765500000,  // hints used, quiz answers, epoch s (null if none)
    "a_la_llista": true,         // on the class roster (case-insensitive); roster pupils with no reading appear too
    "grup": "Dracs",             // child's group or null
    "tasques_pendents": 1, "tasques_endarrerides": 0,
    "alertes": ["Coincidència baixa"],   // or "Sense lectures", "Comprensió a reforçar", "Molta ajuda", "Tasca endarrerida"
    "observacions": { "coincidencies_directes": 34, "coincidencies_aproximades": 4,
                      "possibles_substitucions": 1, "possibles_omissions": 0, "paraules_incompletes": 1,
                      "autocorreccions": 2, "paraules_a_practicar": ["castell"],
                      "corregides_despres_escoltar": ["castell"], "reconeixements_incerts": 3,
                      "avancos_assistits": 1 } }],
  "classe_resum": { "alumnes": 1, "pagines_llegides": 3, "temps_s": 57.0, "paraules_consultades": 1,
    "ppm_global": 40.1, "precisio": 0.86, "comprensio": 0.75,  // rates = mean over children that have one
    "comprensio_literal": 0.8, "comprensio_inferencial": 0.5,
    "fluidesa_bandes": { "en_linia": 1 },
    "escriptura": { "escriptors": 1, "paraules": 18, "frases": 3, "longitud_frase": 6.0 }, // or null
    "actius": 1, "amb_alertes": 0,                               // children who read; readers with an alert
    "paraules_dificils": [{ "paraula": "trist", "n": 3 }],      // most missed content words (no articles)
    "mes_consultades": [{ "paraula": "amics", "n": 1 }] } }
```
Metric definitions (#181): `backend/app/domain/metriques.py`.
#### `GET /api/mestre/alumne?alumne=Aya&classe=DEMO` → one child's file; 404 if neither read nor on the roster.
```jsonc
{ /* …the child's row as above… */
  "contes": [{ "id": "drac-petit", "titol": "El drac petit", "nivell": 1, "pagines_llegides": 1, "pagines": 4,
               "intents": 5, "precisio": 0.8 }],             // most recent first
  "evolucio": [{ "precisio": 0.75, "ppm": 38.0, "t": 1765500000 }],  // last 40 attempts, oldest first
  "tendencia": { "abans": 0.7, "ara": 0.85, "canvi": 0.15 },   // first vs second half of attempts; null under 4
  "escrits": [{ "paraules": 18, "frases": 3, "diferents": 15, "connectors": 2,
                "frases_animades": 3, "no_enteses": 0, "t": 1765500000 }], // last 20 Escriure pages, oldest first
  "tasques": [{ "id": "3f9a…", "titol": "El drac petit", "conte": "drac-petit", "data": "2026-12-18",
                "grup": null, "pagines": 4, "alumne": "Aya", "estat": "en_curs", "pagines_llegides": 1,
                "endarrerida": false }],
  "encerts_comprensio": 3, "encallades_freq": [{ "paraula": "trist", "n": 2 }],
  "recomanacio": "Llegeix amb seguretat: pot provar un conte del nivell següent.",
  "valoracio": { "criteris": { "fluidesa": "AN" }, "nota": "…" } }
```
#### `GET /api/mestre/llista?classe=DEMO` → `{ "alumnes": ["Aya", …] }`
#### `POST /api/mestre/llista` (JSON `{ "classe", "alumnes": [nickname, …] }`) → `{ "alumnes": [...] }`
Replaces the roster (trimmed, no duplicates, ≤ 60).
#### `POST /api/mestre/valoracio` (JSON `{ "classe", "alumne", "criteris": { criterion: level }, "nota" }`) → `{ "criteris", "nota" }`
Criteria `fluidesa`, `comprensio`, `vocabulari`, `autonomia`; levels `NA`, `AS`, `AN`, `AE` (Catalan school scale);
anything else is dropped; note ≤ 1000 chars. 422 if `alumne` is empty.
#### `GET /api/mestre/grups?classe=` → `{ "grups": ["Dracs", …], "alumnes": { "Aya": "Dracs" } }`
#### `POST /api/mestre/grups` (JSON `{ "classe", "grups": [name, …], "alumnes": { nickname: group } }`) → same shape
Replaces the class's groups (≤ 8 names of ≤ 30 chars) and members (≤ 80 entries; unknown groups dropped). Memory only.
#### `GET /api/mestre/tasques?classe=` → `{ "tasques": [tasca, …] }` (newest first)
```jsonc
{ "id": "3f9a…", "conte": "drac-petit", "titol": "El drac petit", "grup": "Dracs" /* null = whole class */,
  "data": "2026-12-18" /* due date or null */, "nota": "…", "creada": 1765500000, "pagines": 4,
  "classroom": null /* or the Classroom history item once published */, "vencuda": false,
  "alumnes": [{ "alumne": "Aya", "estat": "fet|en_curs|pendent", "pagines_llegides": 4, "endarrerida": false }],
  "fets": 1, "total": 3 }   // done = every page of the tale read
```
#### `POST /api/mestre/tasques` (JSON `{ "classe", "conte", "grup?", "data?": "YYYY-MM-DD", "nota?" }`) → `{ "tasca" }`
`nota` trimmed to ≤ 300 chars. `data` must be a real day written exactly `YYYY-MM-DD` (blank = no due date). Also
appends the tale to the class's assigned tales. 404 unknown tale; 422 unknown group or bad date.
#### `DELETE /api/mestre/tasques/{id}?classe=` → `{ "esborrada": id }` (404 if gone)
#### `GET /api/mestre/curs?classe=` → `{ "curs": "2n"|null, "cursos": ["1r",…,"6è"], "barems": {"1r": 40, …} }`
#### `POST /api/mestre/curs` (JSON `{ "classe", "curs" }`, `""` clears) → `{ "curs" }`; 422 for anything but 1r-6è.
#### `GET /api/mestre/assignats?classe=DEMO` → `{ "contes": ["drac-petit", …], "modes": { "drac-petit": "veu", … } }`
#### `POST /api/mestre/assignats` (JSON `{ "classe", "contes": [{ "id", "mode": "veu|lliure" }, …] }`) → `{ "contes": [id, …], "modes": { id: mode } }`
Replaces the class's assigned tales (unknown ids dropped, ≤ 50) and the teacher's reading mode for each: `"veu"`
aloud, `"lliure"` on their own (any other value reads `"veu"`). The old form `{ "classe", "contes": [id, …] }` still
works and assigns every tale in `"veu"`.
Readers record with `PROGRES.registra_lectura(classe, alumne, conte, frase, res, durada_s)` (`domain/progres.py`).
Teacher settings (roster, tales, year, groups, homework) are kept for the 500 most recent class codes and
assessments for 5,000 children; older ones are forgotten (memory only). The browser's CSV export prefixes a `'` to
text cells starting with `=`, `+`, `-`, `@`, tab or CR so spreadsheets never run them as formulas.

### Classroom (`classroom`, #181, guide: `docs/classroom.md`)
Teacher's Google sign-in is server-side (cookie `sc_classroom`, tokens in memory); `CLASSROOM_PROVIDER=mock|google`.
#### `GET /api/classroom/estat?classe=DEMO` → `{ "proveidor", "configurat", "connectat", "nom", "vincle": {curs_id, nom}|null, "historial": [{tipus: tasca|informe, titol, estat: PUBLISHED|DRAFT, url, t}] }`
#### `GET /api/classroom/connecta?classe=DEMO` → sets HttpOnly `sc_classroom` cookie (8 h), 303 to Google's consent page (mock: straight to the callback)
#### `GET /api/classroom/callback?code=&state=&error=` → the ONE OAuth redirect URI (`<PUBLIC_BASE_URL>/api/classroom/callback`, or the request origin when unset) for both flows. After `connecta`: 303 to `/static/mestre/index.html?classe=…&classroom=1` (adds `&classroom_error=1` on `error` or missing `code`). After `/api/docent/google`: 303 to `/static/mestre/index.html?classroom=1`, or on `error`/failed exchange to `/static/entrar/index.html?google_error=1#docent`. 400 bad/expired state or mismatched cookie.
#### `POST /api/classroom/desconnecta` → `{ "connectat": false }`
#### `GET /api/docent/google` → one-click teacher sign-in (**Contract change**): same cookie + state as `connecta`, 303 to Google (scopes `openid email profile` + the two Classroom ones; mock: straight to the callback). Signs the teacher in AND connects Classroom. Not configured/failed start → 303 to `/static/entrar/index.html?google_error=1#docent`.
#### `GET /api/docent/jo` → `{ "connectat", "nom", "correu", "proveidor", "configurat" }` (who is signed in; memory-only session, `nom`/`correu` empty when signed out)
#### `POST /api/docent/surt` → `{ "connectat": false }` (same as `desconnecta`)
#### `GET /api/docent/classes` → `{ "classes": [{codi, nom}] }`: the teacher's classes, kept per e-mail on the server (401 not signed in, 409 no e-mail from Google)
#### `POST /api/docent/classes` (JSON `{ "classes": [{codi, nom}] }`) → same shape: replaces the list. Codes must match `^[A-Z0-9_-]{1,12}$` (lower case is upper-cased; invalid/duplicate entries are dropped), at most 50, `nom` ≤ 80. 401/409 as above.
#### `POST /api/classroom/importa` → `{ "classes": [{codi, nom, curs_id, nova}] }`: one Saltacontes class per ACTIVE course of the teacher. Reuses the code already linked to that `curs_id`; otherwise makes a short unique one from the course name (`^[A-Z0-9_-]{1,12}$`, not used by any link, teacher list or class with data), links it (as `vincula` does) and adds it to the teacher's classes (`nova: true`). Idempotent. No roster or student data is read. 401 not signed in.
#### `GET /api/classroom/cursos` → `{ "cursos": [{id, nom, seccio}] }` (401 not signed in)
#### `POST /api/classroom/vincula` (JSON `{ "classe", "curs_id", "nom?" }`) → `{ "vincle" }` (401 not signed in, 404 not one of the teacher's courses)
#### `POST /api/classroom/tasca` (JSON `{ "classe", "conte?", "titol?", "tasca?" }`) → `{ "tasca" }`: a published assignment linking to the tale with the class code (401 not signed in, 404 unknown tale or homework id, 409 class not linked). With `tasca` (a mestre homework id), the homework's tale, group (title prefix «Grup X ·») and note go to Classroom with its **due date** (`dueDate`, end of day), and the homework records the Classroom item.
#### `POST /api/classroom/informe` (JSON `{ "classe" }`) → `{ "informe" }`: the follow-up report as a **draft** assignment (teachers only; 401 not signed in, 409 class not linked). Upstream Classroom API errors propagate their HTTP status.

### Família (`familia`)
Read-only view for a parent: the child's nickname + class code show the child's `Alumne.resum()` metrics (same as
`/api/mestre/informe`, without teacher-only fields), plus the tales read. GET only; never creates a pupil and never
returns another child or the class.
#### `GET /api/familia/informe?alumne=Aya&classe=DEMO`
```jsonc
{ "alumne": "Aya", "classe": "DEMO", /* …same `Alumne.resum()` fields as /api/mestre/informe, without teacher-only `alertes`/`a_la_llista`/`fluidesa_banda`/`grup`/`tasques_*`… */
  "contes": [{ "id": "drac-petit", "titol": "El drac petit", "pagines_llegides": 1, "pagines": 4 }] }
```
404 `{"detail"}` (kind Catalan text) when that nickname has no reading in that class, or either field is empty.

### Corpus (`corpus`)
Read-only explorer of the pinned scraped corpus of Catalan children's tales for ages 3–8 (`backend/app/data/corpus_contes.json`, harvested offline by `scripts/scrape_corpus_contes.py` with uniform 400×400 WebP covers generated by `scripts/genera_portades.py`). Every tale is pre-structured into Saltacontes reading levels (`nivell`), clean sentences (`frases`) and 1–3 sentence pages (`pagines`). Used by `frontend/playground/`.
Corpus entries expose their source URL in `font` and `font_url`, and their text licence status in `llicencia`.
#### `GET /api/corpus/contes`
Query params (all optional): `q` (accent-insensitive text search), `edat` (`3`–`8`, inclusive match), `edat_min` / `edat_max` (`3`–`8`), `nivell` (`0`–`4`), `tipus`, `genere`, `epoca`, `font`, `ordena` (`edat|titol|curts|llargs|epoca`).
```jsonc
{ "generat_a": "2026-12-11T21:00:00Z", "total": 218, "filtrats": 42, "edats": [3, 4, 5, 6, 7, 8],
  "catalegs": { "tipus": { "faula": "Faula", … }, "generes": { … }, "epoques": { … }, "nivells": { "0": "…", … } },
  "fonts": [{ "id": "racodecontes", "nom": "Racó de Contes", "url": "https://racodecontes.cat" }],
  "faceta": { "tipus": { … }, "generes": { … }, "epoques": { … }, "fonts": { … }, "nivells": { … }, "edats": { "3": 48, … } },
  "contes": [{ "id", "titol", "autor", "edat_min", "edat_max", "nivell", "tipus", "genere", "generes", "epoca",
               "font_id", "font_nom", "font_url", "font", "llicencia", "portada", "portada_origen", "resum", "paraules",
               "temps_lectura_min", "etiquetes", "n_frases", "n_pagines", "escenes_detectades",
               "lloc_principal", "personatges_detectats" }] }
```
#### `GET /api/corpus/contes/{id}`
Returns one tale with the fields above plus `"portada_font_url"` and Saltacontes-ready `"frases": [{ "text": "...", "escena": {…}|null }]`, `"pagines": [{ "frases": [0, 1], "text": "...", "escena": {…}|null }]`, `"paragrafs": ["...", ...]`, `"preguntes": [{ "tipus", "pregunta", "opcions", "correcta" }]` and `"glossari": { "drac": { "es": "dragón", … } }`; 404 when unknown.
# Input safety

API requests reject HTML tags and control characters in submitted text, query parameters and form fields. Individual
strings are limited to 10,000 characters, and `nom`, `alumne` and `classe` fields to 128 characters; endpoint-specific
limits still apply. Invalid inputs return a generic 422 without echoing the submitted value. Malformed forms may return
400, and the existing request-body limits return 413. Line breaks and tabs remain valid in text. An unexpected server error returns
a generic 500 `{"error"}` (never the exception text or a traceback); `/api/tts` and `/api/transcriu` turn any provider
failure into their 503. A `veu` that is not a short token is ignored (default voice). Classroom bodies cap `classe` at
40, `curs_id`/`tasca` at 100 and `conte`/`titol`/`nom` at 200 characters (422 above); a malformed homework due date is
sent to Classroom without a due date.
