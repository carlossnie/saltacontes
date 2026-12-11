# Saltacontes — agent guide

**Saltacontes** is the project of team MondongoTV (Equip 15) at AINA Hack 2026 (Fri 11 → Sat 12 Dec, COAC Barcelona). We build a Catalan product on
the AINA models. **The product idea lives in `docs/idea.md`** (and the goal in `GOAL.md`); this guide only describes
the structure, which is meant to survive a pivot.

## Architecture: core + features
- `backend/app/core/` — idea-agnostic: config (`.env`, shared with agent worktrees), the swappable model layer
  (ASR/LLM/MT/TTS + CatDecide: `mock`, the AINA gateway, or a local server), `llm.ask` / `ask_json` (prompt files,
  `None` on failure), browser-audio conversion, public-deploy security, profiling, and the endpoints every idea keeps
  (`/api/estat`, `/api/transcriu`, `/api/tts`).
- `backend/app/features/<name>/` — one product idea each (today only `exemple`, the pattern to copy). Each exposes
  `router(ctx)`; `main.py` mounts those listed in `FEATURES`.
- **Dependency rule:** features import core, never each other; core never imports features. A helper two features
  need moves to core.
- New idea = new feature folder (+ its tests, front end, prompts and tasks), switch `FEATURES`, update `docs/idea.md`.
  Recipe: `backend/app/features/README.md`.

This file is the single source of truth; `CLAUDE.md` and `GEMINI.md` only import it. Each folder has its own
`AGENTS.md`: **read only the one for the folder you work in**.

## Map
| Path | What | Doc |
| --- | --- | --- |
| `backend/app/core/` | Idea-agnostic building blocks (models, LLM helper, shared endpoints, audio, security) | `backend/AGENTS.md` |
| `backend/app/features/` | One folder per product idea, each with its own router | `backend/app/features/README.md` |
| `backend/app/prompts/` | One Catalan system prompt per LLM task (`<feature>_<task>.txt`) | `backend/AGENTS.md` |
| `frontend/` | Plain HTML/CSS/JS pages served by the backend (no build) | `frontend/AGENTS.md` |
| `tests/` | pytest, all with `mock` models, no network | `backend/AGENTS.md` |
| `video/` | Videos made with code (Remotion): teaser, plan-B demo video | `.claude/skills/demo-video/SKILL.md` |
| `docs/README.md` | Index of every doc: what to read for which job | — |
| `docs/idea.md` | The current idea: problem, users, challenge, AINA models, demo, product rules | — |
| `docs/estat.md` | What works today, how to demo it, known limits | — |
| `docs/API.md` | HTTP contract between front end and backend | — |
| `docs/aina-models.md` | Switch to the real AINA models, check them, gateway quirks and fallbacks | — |
| `docs/event/` | AinaHack 2026 rules, challenges, AINA endpoints and model catalog (digests + sources) | `docs/event/README.md` |
| `docs/entrega/` | Delivery templates: closing sheet, AI-use list, email, slides | — |
| `docs/desplegament.md` | Public deploy (Docker + Caddy or Cloudflare tunnel, access code, rate limits) | — |
| `GOAL.md`, `.agents/`, `contracts/` | Multi-agent work: the goal, the prompts of master/worker/reviewer, shared interfaces | `docs/agents.md` |
| `scripts/` | `agentes/` (task queue on GitHub Issues: watcher, dispatcher, `cola.py`), `serve.py`, `aina_check.py`, `context.py`, `fetch_event_docs.py`, `hooks/` (Claude Code) | — |

## Commands
```bash
pip install -r requirements.txt
python -m pytest -q tests                                   # always before opening a PR
python scripts/serve.py --reload                            # backend on this worktree's port (8000 + task number)
python scripts/aina_check.py --live                         # are the AINA models answering?
python scripts/agentes/cola.py lista                        # open tasks (GitHub Issues)
```
No GPU needed: everything runs with `*_PROVIDER=mock` (default). Models come from the event API.

### Real AINA models (event API)
1. `.env` at the root of the person's **main checkout** (a worktree without its own `.env` reads that one; tests
   always ignore it). If it is missing: `cp .env.example .env`, set `ASR_PROVIDER`, `LLM_PROVIDER`, `MT_PROVIDER`,
   `TTS_PROVIDER` to `aina`, and **ask the person** to paste the team key into `HELMCODE_API_KEY` themselves.
2. `python scripts/aina_check.py --live`: every line `OK`. 401 = wrong key; a piece on `mock` = a `*_PROVIDER`
   variable set in the shell wins over `.env`.
3. Never write the key in chat, code, commits, issues, PRs or logs. Gateway quirks and fallbacks: `docs/aina-models.md`.

## Product rules (never break)
1. **The intelligence comes from AINA models** (event rule): every smart step of the shipped product calls an AINA
   model through `core/models` (Whisper, ALIA/Prelude, SalamandraTA, Matxa, CatDecide). Other AI tools may help us
   write code, never run inside the product.
2. **Rule-based fallback.** Every LLM call goes through `core.llm.ask`/`ask_json` (or catches `ModelError`) and has a
   no-model path; tests run with `mock`, and a gateway outage never leaves the user without an answer.
3. **Code drives the flow**, not the model: the model fills a slot (text, JSON, a choice) that code validates.
4. **No live dependency in the demo** besides the AINA gateway: data the product needs are pinned in the repo.
5. **The key lives only in the backend's `.env`**: never in git, the browser, logs or screenshots.
6. Idea-specific rules (e.g. "never invent figures") are listed in `docs/idea.md` and bind like these.

## Language
- **Catalan:** everything end users or the jury see — UI text, spoken replies, prompts (`backend/app/prompts/`),
  `README.md`, `docs/entrega/`.
- **English:** everything else — agent docs, `docs/` (except user-facing material), task files, comments,
  identifiers, commit messages, PRs.

## Conventions
- Minimal, local changes; never reformat whole files (creates conflicts between agents).
- If you change an API response shape, update `docs/API.md` in the same PR.

## Parallel work (several people × several agents)
Tasks are **GitHub Issues** handled by the multi-agent queue; full guide: `docs/agents.md`.
1. Each agent runs under a watcher (`./vigilante --agente C1`) that gets work assigned by the dispatcher, checks out
   branch `tarea/<n>-<slug>` from `dev` in its own worktree and runs the agent with `.agents/trabajador.md`.
2. One task = one branch = one PR to `dev`. Another tool or person reviews it (`.agents/revisor.md`); the dispatcher
   merges into `dev` when the review approves and CI passes. Humans merge `dev → main`.
3. Blocked or need a person? `python scripts/agentes/cola.py bloquear|humano <n> …`. New work: `cola.py nueva …`;
   ideas for the goal: `cola.py idea "…"`.
4. Changing a shared interface? Update `contracts/` (or the doc it points to) in the same PR.
5. Run the server with `python scripts/serve.py` (port from `$PORT` or 8000 + task number).
6. One agent = one worktree. Never two agents in the same folder.
7. A task states the goal and the **Done when**, not the only way. Only the product rules above are fixed.

## Token saving
- Do not read `README.md` (it is for the jury; everything useful is here) or `*.png`.
- For the API, read `docs/API.md` instead of the routers.
- For anything about the hackathon or AINA models, read the digest in `docs/event/` (index: its README). Only `grep`
  `docs/event/sources/`; never read `aina-kit-full.md` whole.
- Chat AI without repo access: `python scripts/context.py backend|frontend [file …]` prints the minimal context to paste.
