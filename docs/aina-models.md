# AINA models: switch on, check, quirks

Everything runs on `mock` by default. The event gives **one key** for the HelmCode gateway
(`docs/event/aina-endpoints.md`). `*_PROVIDER=aina` + the key in `.env` is the whole switch. `.env` at the repo root is
read by every way of starting the app (`python scripts/serve.py`, `iniciar.bat`, `scripts/aina_check.py`, Docker); a
real environment variable wins over the file; an agent worktree without its own `.env` reads the main checkout's.

## 1. Connect (5 minutes)
1. `cp .env.example .env` (PowerShell: `Copy-Item .env.example .env`) in your main checkout and edit it (never commit
   `.env`; it is git-ignored and the key lives only on the backend):
   ```
   HELMCODE_API_KEY=<key from the organisers>
   ASR_PROVIDER=aina
   LLM_PROVIDER=aina
   MT_PROVIDER=aina
   TTS_PROVIDER=aina
   ```
   `HELMCODE_BASE_URL` defaults to `https://hackathon-api.applied-intelligence.bsc.es/v1`. Do not also set
   `*_PROVIDER` in your shell (`export`, `$env:`, `setx`): a real environment variable wins over `.env`.
2. `python scripts/aina_check.py` (offline: which `.env` it read and which client each piece uses), then
   `python scripts/aina_check.py --live` (`GET /models`, then one tiny request per piece, with timings). Exit code 1
   means a piece is still on mock or a call failed.
   If a model id is not in `GET /models`, override it in `.env`: `GATEWAY_ASR_MODEL`, `GATEWAY_LLM_MODEL`,
   `GATEWAY_MT_MODEL`, `GATEWAY_TTS_MODEL`, `GATEWAY_TTS_VOICE` (`"0"`–`"7"`), `GATEWAY_DECIDE_MODEL` (`""` = off).
   Defaults: `whisper-large-v3-ca`, `alia-40b`, `salamandra-ta-7b`, `matxa-tts-ca`, `0`, `catdecide-1`.
3. Restart the server (`python scripts/serve.py`); `GET /api/estat` shows the real model names (every page
   says «Models de proves» only on mock).

## What each piece does on the gateway (already coded in `backend/app/core/models/`)
| Piece | Client | Gateway call | Notes |
| --- | --- | --- | --- |
| ASR | `GatewayASR` | multipart `POST /audio/transcriptions` (`file`, `model`, `language=ca`) | Text only (`verbose_json` returns empty text): no timestamps. ≤ ~10 min per file: chunk longer audio. Browser webm is retried as OGG (`core/audio_conv.py`, needs `ffmpeg`) |
| LLM | `OpenAICompatLLM` | `POST /chat/completions` | Sends `chat_template_kwargs: {enable_thinking: false}` (ALIA/Prelude reason by default and eat the token budget). `prelude-9b` is faster; switch with `GATEWAY_LLM_MODEL` |
| MT | `SalamandraTA` | `POST /chat/completions` with SalamandraTA's fixed prompt | `translate(text, src, tgt)` with ISO codes (`ca`, `es`, `en`, `fr`, `ar`, …) |
| TTS | `GatewayTTS` | `POST /audio/speech` (`model`, `input`, `voice`, `response_format=wav`) | Central accent only, voices `"0"`–`"7"`. Other accents need a local multi-accent Matxa (`TTS_PROVIDER=local`, `LOCAL_TTS_URL`) |
| Decide | `CatDecide` | `/systemone`, else `/chat/completions` text form | **Seen on 11 Dec:** the gateway has no `/systemone` (404); the client switches to the text form (`Text: … / Pregunta: … / Opcions: a; b`) for good and sets `decided` when the top option reaches 0.8. Use `tria(state, {id: words})`, `si_no(state, question)` |

An explicit `AINA_<PIECE>_URL` (older per-model endpoints) still wins over the gateway for that piece.

## Multi-accent TTS (`TTS_PROVIDER=local`)
The child's profile stores their Catalan accent (`central`, `balear`, `nord-occidental`, `valencia`), and every
`POST /api/tts` call (listen mode, tapped words, games) sends that `accent` (default `DEFAULT_ACCENT=central`).

`TTS_PROVIDER` selects how `/api/tts` synthesises audio:
- `mock` (default): `MockTTS` returns silent WAV bytes with no network.
- `aina`: `GatewayTTS` calls the event gateway (`matxa-tts-ca`, voices `"0"`–`"7"` via `GATEWAY_TTS_VOICE`). The
  gateway only speaks the **central** accent; any other `accent` in the request is accepted and read in central.
- `local`: `HTTPMatxaTTS` calls a local `projecte-aina/matxa-tts-cat-multiaccent` server at `LOCAL_TTS_URL` (default
  `http://localhost:8082/tts`). Set in `.env`:
  ```
  TTS_PROVIDER=local
  LOCAL_TTS_URL=http://localhost:8082/tts
  DEFAULT_ACCENT=central
  ```
  `HTTPMatxaTTS` sends `POST <LOCAL_TTS_URL>` with JSON `{"text", "voice", "accent", "type": "text"}` and expects WAV
  bytes (`RIFF...`). Default Matxa speakers per accent (`MATXA_VOICES`):
  - `central` → `grau`
  - `balear` → `quim`
  - `nord-occidental` → `pere`
  - `valencia` → `lluc`

If `TTS_PROVIDER=local` has an empty `LOCAL_TTS_URL`, `build_models` falls back to `MockTTS` with a warning. If the
local server is unreachable or returns an error, `HTTPMatxaTTS` raises `ModelError`, `/api/tts` answers 503, and listen
mode falls back to silent word-by-word highlighting.

## Calling the LLM from a feature
`core.llm.ask(llm, "<feature>_<task>", user_text)` loads `backend/app/prompts/<feature>_<task>.txt` as the system
prompt and returns `None` on any failure; `ask_json(..., required=(...))` also extracts and validates one JSON object.
Always write the rule-based path for `None` first; test the model path with `ScriptedLLM` (`tests/conftest.py`).

## Quirks seen live (11 Dec)
- ALIA sometimes ends a JSON answer without its last `}`: `core.llm.ask_json` closes open brackets and retries.
- ALIA may add scene content the sentence does not state: `domain.escena.ancora` keeps only what the sentence names.

## Limits from the official models guide (11 Dec)
- **Per team: 60 requests/min and 20 concurrent**, shared by every agent, test run and the demo itself. Word-by-word
  reading with short Whisper chunks spends one request per chunk: keep chunks ≥ 1.5 s, one in flight per child, and
  keep the agents off the gateway while the demo runs.
- The key **expires on 14 Dec**. The official guide calls it `AINA_API_KEY`; our config accepts that name too.
- SalamandraTA: the guide documents Catalan, Spanish and English; other languages are listed on the model card only
  (check each home language live before showing it). Context 8 192 tokens.
- Matxa speaks only Catalan (no other languages); write dates in words; send long texts sentence by sentence.
- Whisper: up to 10 min per file; `verbose_json` returns empty text (no timestamps).
- The platform also serves general models (`glm*`, `qwen*`, `deepseek*`, `gemma4`, multilingual `whisper`, `kokoro`):
  they are **not AINA models**, so product rule 1 keeps them out of the product.

## If something fails
- 401 bad key · 404 `model_not_found` (wrong id) · 400 prompt + `max_tokens` over the context · 524 after ~2 min
  (chunk the audio, cap the tokens) · 429 quota (fewer parallel calls).
- Every client raises only `ModelError`; callers fall back to rules, so a model outage never breaks a flow. When the
  gateway cannot even be reached, calls to that host fail at once for 30 s (circuit breaker in `http_models.py`)
  instead of waiting for retries each time.
- Demo laptop without network at the venue: set the providers back to `mock`, restart, and use the plan-B video.
- Never paste the key in a chat, a commit or a screenshot; `aina_check.py` never prints it.

## Parallel samples and vote (`core/consens.py`)
Child-facing ALIA calls ask `LLM_CONSENS` samples (default 3; `1` turns it off) **at the same time**, at temperatures
`t, t+0.25, t+0.5`, validate each, and decide:

| Call | Mode | What votes |
| --- | --- | --- |
| `parlar_respon` | vote | `encert` (true/false); a tie goes to the rule judgement of the child's words |
| `parlar_explica` | vote | the set of questions to ask |
| `escriure_escenes` | merge | per sentence, the scene most samples agree on after `valida` |
| `escriure_dibuix` | race | the first SVG that survives `neteja_svg` |

Speed: a vote returns as soon as a majority agrees; otherwise it waits at most 0.6–2.5 s (half the first answer's
time) after the first valid sample. A race never waits past the first valid one. Load: with more than 12 samples in
flight, or more than `LLM_CONSENS_EXTRES_MIN` (24) extra samples in the last minute, a call uses one sample (the
gateway allows ~60 requests/min and 20 concurrent per team). Prompts get the child's text through
`domain.text.per_al_model` (stretched letters, stacked signs and all-caps tidied; spelling and emoji kept).
