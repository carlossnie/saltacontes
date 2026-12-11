# HTTP contract (backend ↔ web)

Source: `backend/app/core/api.py` (`/api/estat`, `/api/transcriu`, `/api/tts`), `backend/app/main.py` (`/api/salut`)
and each feature's router in `backend/app/features/<name>/__init__.py`. A feature's endpoints exist only if it is
listed in `FEATURES`. If you change a shape, update this file in the same PR ("Contract change" in the PR body).

Field names are Catalan (they are part of the code). Errors: `{"detail": "..."}` (HTTPException) or
`{"error": "..."}` with 503 when a model fails.

**Public-mode errors (any `/api` call, `{"error": "..."}`):** 401 access code missing/wrong (send `X-Access-Code` or
log in at `/acces`), 413 body over the cap (JSON 2 MB, audio/multipart 12 MB, endpoints marked `upload()`:
`MAX_UPLOAD_MB` + 1), 429 rate limit (`Retry-After` seconds). Details: `docs/desplegament.md`.

## Core (every idea)
### `GET /api/salut` → `{ "ok": true }`
Health check; open even behind the access code.

### `GET /api/estat`
```jsonc
{ "models": { "asr": "whisper-large-v3-ca|mock", "llm": "alia-40b|mock", "mt": "salamandra-ta-7b|mock",
              "tts": "matxa-tts-ca|mock", "decisor": "catdecide-1|regles" },
  "accents": ["central", "nord-occidental", "valencia", "balear"],
  "features": ["exemple"] }
```
Any `"mock"` means that piece answers without a model (the page says «Models de proves»).

### `POST /api/transcriu` (multipart `audio`, ≤ 10 MB) → `{ "text", "temps_asr_ms" }`
Browser `audio/webm` is sent as is and retried once remuxed to OGG if Whisper refuses it. 400 empty audio, 413 too
long, 503 `{"error"}` when the ASR is down (the page should offer to type).

### `POST /api/tts` (JSON `{ "text", "accent?", "veu?" }`) → `audio/wav`
Text cut at 2,000 characters. `accent` only matters with a local multi-accent Matxa (`TTS_PROVIDER=local`); the event
voice is central, `veu` `"0"`–`"7"` picks its speaker. 503 when the voice is down (show the text anyway).

## Example (`exemple`)
### `POST /api/exemple/pregunta` (JSON `{ "text" }`) → `{ "resposta", "via": "model|regles" }`
`via: "regles"` = the LLM did not answer (mock or outage) and the rule-based reply was used. 400 on empty text.
