# backend/ — FastAPI API (Python 3.11+)

Run: `python scripts/serve.py --reload` (port 8000 + task number in a task worktree; `$PORT` overrides). Tests from
repo root: `python -m pytest -q tests`. Endpoint shapes: `docs/API.md` (read it instead of the routers).

## Layers of `app/` (imports only go left: core ← domain ← features)
- `core/` — idea-agnostic platform: config, models, LLM helper, shared endpoints, audio, security, perf. Rarely touched.
- `domain/` — Saltacontes pieces every feature shares (scene scripts, catalogue, alignment, tales, progress).
- `features/<name>/` — one screen/flow each, `router(ctx)`; never import each other. Recipe: `features/README.md`.

| File | What | Touch it when |
| --- | --- | --- |
| `domain/text.py` | `normalitza` (no accents/punctuation), `parells`, `tokens`, `frases` | Text matching |
| `domain/cataleg.py` | Loads `data/cataleg.json`; `ids(tipus)`, `formes()` (word form → ids), `resum()` for prompts | New catalogue kind |
| `domain/escena.py` | Scene scripts (`contracts/escena.md`): `regles(text)` rule parser, `escena_de`, `continua`, `valida` (ids), `ancora` (only what the sentence names) | Parser / validation |
| `domain/dibuixos.py` | Words beyond the catalogue: `extres(frase, …)` (emoji from `data/emoji_ca.json`, who wears it, where), `neteja_svg` for model drawings | Drawing anything |
| `domain/alineacio.py` | `alinea(expected, heard)` → per-word ok/aprox/falta, `llegida`; `ppm` | Reading tolerance |
| `domain/contes.py` | Tales from `data/contes/*.json` (scenes filled by rules), `llista`, `conte`, `LLENGUES` | Tale format |
| `domain/progres.py` | `PROGRES.alumne(classe, nom)`: readings, hints, looked-up words, answers, `resum()`; memory only | New metric |
| `features/llegir/` | Tales, reading attempt (audio or typed), hints (SalamandraTA → glossary) | Reading flow |
| `features/escriure/` | Story → scenes (`escriure_escenes` + `valida`, rules fallback), word filter | Writing flow |
| `features/jocs/` | Pinned questions, answers, review words | Games |
| `features/mestre/` | Class report | Teacher view |
| `features/familia/` | One child's read-only report (nickname + class code) | Family view |
| `features/parlar/` | Retell a tale to its character, 2-3 questions, kind feedback (ALIA, rules fallback) | Speaking flow |
| `data/` | `cataleg.json`, `contes/*.json` (pinned, invented by the team), `emoji_ca.json` (CLDR, `scripts/emoji_ca.py`) | Content |
| `prompts/*.txt` | One Catalan system prompt per LLM task, `<feature>_<task>.txt` | Tuning for ALIA |
| `core/llm.py` | `ask` → `None` on failure; `ask_json(..., required=...)` extracts and checks one JSON object | — |
| `core/api.py` | `/api/estat`, `/api/transcriu`, `/api/tts`; helpers `read_audio`, `asr_unavailable` | Shared endpoint |
| `core/models/` | ASR/LLM/MT/TTS/CatDecide per `*_PROVIDER` (mock, aina, local); `ModelError`; mock LLM never answers | Wiring models |
| `core/security.py` | Public-deploy middleware; features mark model endpoints with `heavy("/api/x/")` | CSP hosts |
| `core/config.py` | `Settings` from env (`.env.example`), `FEATURES`, `DATA_DIR`, `PROMPTS_DIR` | New variable |

## Rules
- Every LLM call: `core.llm.ask`/`ask_json` → on `None` → rule path. MT/ASR/TTS: catch `ModelError`. Never leave the
  child without an answer.
- Validate model output (`valida`, allowed ids, lengths) before using it. The scene never adds what the text lacks.
- Progress and audio stay in memory; never log or persist a child's audio or text.
- New prompt: `prompts/<feature>_<task>.txt` + a test with `ScriptedLLM({task: reply})`.

## Tests (`tests/`, all on mock, no network)
- `conftest.py` (don't edit: shared): `DOTENV=0`, `mock_models`, `ScriptedLLM(answers={task: reply})`.
- `test_domain.py`, `test_<feature>.py` (`test_jocs_mestre.py` for both), `test_core_api.py`, one per core module.
- Progress is global: use a unique `alumne`/`classe` per test.
