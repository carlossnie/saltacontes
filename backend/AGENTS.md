# backend/ — FastAPI API (Python 3.11+)

Run: `python scripts/serve.py --reload` (port 8000 + task number in a task worktree; `$PORT` overrides). Tests from
repo root: `python -m pytest -q tests`.

## Layout of `app/`
`core/` is idea-agnostic; `features/<name>/` is one product idea each. Features import core, never each other; core
never imports features. See `app/features/README.md` to add or drop an idea.

| File | What | Touch it when |
| --- | --- | --- |
| `main.py` | Wiring only: CORS, gzip, timing, security, static files, core router, mounts every feature in `FEATURES` | Rarely |
| `core/config.py` | `Settings` from environment variables (`.env.example`), incl. `FEATURES`; loads `.env` (a worktree borrows the main checkout's) | New variable |
| `core/context.py` | `Context(settings, models)`, built once by `get_context()`, passed to every router | New shared object |
| `core/api.py` | Endpoints every idea keeps: `/api/estat`, `/api/transcriu`, `/api/tts`; `read_audio`, `asr_unavailable` | Shared endpoint |
| `core/models/` | Swappable model layer: `base.py` (ASR/LLM/MT/TTS, `ModelError`, `MATXA_VOICES`), `mock.py` (LLM never answers → rules), `http_models.py` (gateway clients, retries, circuit breaker), `catdecide.py` (`tria`, `si_no`, `pregunta`), `build_models` per `*_PROVIDER` | Wiring AINA models |
| `core/llm.py` | `prompt(task)` loads `prompts/<task>.txt`; `ask` returns `None` on any model failure; `ask_json` extracts and validates a JSON object | Every LLM call |
| `core/audio_conv.py` | Browser webm → retried as ogg for Whisper; `a_8k` (any WAV → 8 kHz mono, phone lines) | Audio input |
| `core/security.py` | One ASGI middleware for public deploys: access code, per-IP rate limit, body caps, security headers + CSP. Features mark model endpoints with `heavy("/api/x/")` and big uploads with `upload("/api/x")` | Public-mode behaviour, CSP hosts |
| `core/perf.py` | `Server-Timing` header: `fase("nom")` around a step; every model call is timed automatically | Profiling |
| `features/exemple/` | **The pattern to copy**: `router(ctx)`, `heavy(...)`, `respon()` with `ask` + rule fallback, `PAGE` | Starting a new idea |
| `prompts/*.txt` | One system prompt per task (Catalan), flat namespace, prefixed with the feature name (`exemple_resposta`) | Tuning for the real LLM |

## Rules
- Every function that calls the LLM: `core.llm.ask`/`ask_json` → on `None` → rule-based path. Never leave the flow
  without an answer.
- Validate what the model returns (`ask_json(..., required=...)`, allowed values, lengths) before using it.
- A new idea is a new `features/<name>/` with `router(ctx)`; it gets models and settings from `ctx`, never builds its own.
- Sessions live in memory. Never persist personal data.
- New prompt: `prompts/<feature>_<task>.txt` + a test with `ScriptedLLM({task: reply})` (the mock LLM never answers,
  so `mock` always exercises the rule path).

## Tests (`tests/`)
- `conftest.py`: sets `DOTENV=0` (a real `.env` never leaks into tests), puts `backend/` on the path, fixtures
  `mock_models` and `ScriptedLLM(answers={task: reply})` to fake the LLM per task.
- One file per module: `test_<module>.py` (core) or `test_<feature>*.py` (features). Add tests to your module's file;
  avoid editing `conftest.py` (shared by everyone).
- Gateway clients are tested with a fake `httpx.post` (`test_http_models.py`, `test_model_contracts.py`): no network.
