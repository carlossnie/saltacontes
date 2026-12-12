# Saltacontes — agent guide

Team MondongoTV (Equip 15), AINA Hack 2026 (Fri 11 → Sat 12 Dec). **Saltacontes**: *«Contes que es mouen amb la
teva veu»*, a Catalan storybook platform where a child's reading aloud and writing make the tale move (newcomer
classes first). Product, flows and idea rules: `docs/idea.md`. Goal and criteria: `GOAL.md`.

This file is the single source of truth (`CLAUDE.md`, `GEMINI.md` import it). Each folder has its own `AGENTS.md`:
**read only the one for the folder you work in**.

## Architecture (imports only go left)
`backend/app/core/` (idea-agnostic: models, LLM helper, shared endpoints, security) ← `backend/app/domain/` (scene
scripts, catalogue, alignment, tales, progress) ← `backend/app/features/{llegir,escriure,jocs,mestre}/` (one flow
each, `router(ctx)`, never import each other). Each feature has its page in `frontend/<feature>/`, sharing
`frontend/comu/` (API helpers, 2D engine `pinta()`, sprites, CSS).

## Map
| Path | What | Doc |
| --- | --- | --- |
| `backend/` | FastAPI: core, domain, features, `data/` (catalogue, tales), `prompts/` | `backend/AGENTS.md` |
| `frontend/` | Plain HTML/CSS/JS pages served by the backend (no build) | `frontend/AGENTS.md` |
| `movil/` | Phone app (PWA at `/movil/`), independent from `frontend/` | `movil/AGENTS.md` |
| `contracts/escena.md` | Scene script, catalogue, engine and tale formats (shared by back and front) | — |
| `docs/API.md` | HTTP contract | — |
| `docs/idea.md`, `docs/estat.md` | The idea and its rules; what works today and its limits | — |
| `docs/aina-models.md` | Switch to the real AINA models, gateway quirks | — |
| `docs/event/` | Hackathon rules, challenges, endpoints, model catalog (digests) | `docs/event/README.md` |
| `docs/entrega/` | Delivery templates (closing sheet, AI-use list, email, slides) | — |
| `docs/agents.md`, `.agents/`, `GOAL.md` | Multi-agent queue on GitHub Issues | `docs/agents.md` |
| `tests/` | pytest, all on `mock` models, no network | `backend/AGENTS.md` |
| `video/` | Remotion videos (teaser, plan-B demo) | skill `demo-video` |
| `scripts/` | `serve.py`, `aina_check.py`, `context.py`, `mobil.py` (375 px touch check + screenshots), `check_escriure_browser.py` (Escriure demo flow), `check_estils_cataleg.py` (paper + ombres draw the whole catalogue natively), `check_movil_botons.py` (phone app: taps every button of every screen over https, fails on a dead or erroring one), `check_ocr_foto.py` (phone photo → text: real cleanup in Chromium + Tesseract on test photos), `check_micro_gir.py` (one mic tap right after a Llegir page turn records, desktop + touch), `check_motor_escenes.py` (plays every tale headless through the scene engine: overlaps, camera cuts, facing; dev-only jsdom), `check_so_browser.py` + `so_cobertura.py` (sound levels, every book sounds), `check_paper_mestre_familia.py` (Mestres + Famílies in every theme, 1280/375 px, print: overflow, JS errors, contrast), `agentes/` (queue), `hooks/` | — |

## Commands
```bash
pip install -r requirements.txt
python -m pytest -q tests                 # always before opening a PR
python scripts/serve.py --reload          # http://127.0.0.1:8000 (port 8000 + task number in a task worktree)
python scripts/aina_check.py --live       # are the AINA models answering?
python scripts/agentes/cola.py lista      # open tasks
./probar  (Windows: .\probar.ps1)         # people: run the newest of release/main in ../<repo>-prova
```
Everything runs on `*_PROVIDER=mock` (default, no GPU, no network). Real models: `.env` in the person's main checkout
(`cp .env.example .env`, providers `aina`; **the person pastes the key** into `HELMCODE_API_KEY`), then
`aina_check.py --live`. Details: `docs/aina-models.md`.

## Product rules (never break)
1. **Intelligence comes from AINA models** through `core/models` (Whisper, ALIA/Prelude, SalamandraTA, Matxa,
   CatDecide). Other AI tools may help write code, never run inside the product.
2. **Rule-based fallback**: every LLM call goes through `core.llm.ask`/`ask_json` (or catches `ModelError`) and has a
   no-model path; a gateway outage never leaves the child without an answer.
3. **Code drives the flow**: the model fills a slot (a scene, a translation) that code validates.
4. **No live dependency** in the demo besides the AINA gateway: tales, catalogue and assets are pinned in the repo.
5. **The key lives only in the backend's `.env`**: never in git, the browser, logs, chats or screenshots.
6. **Idea rules** in `docs/idea.md` bind too: the scene shows exactly what the text says; kind to the child; home-language
   help on any word, any time; minors' privacy (nickname + class code, memory only, audio never stored).

## Language
- **Catalan:** everything children, teachers or the jury see — UI text, spoken replies, prompts, tales, `README.md`,
  `docs/entrega/`.
- **English:** everything else — agent docs, `docs/`, comments, commit messages, PRs. Identifiers follow the code
  around them (domain words are Catalan: `escena`, `conte`, `alumne`).

## Conventions and parallel work
- Minimal, local changes; never reformat whole files. One task = one branch `tarea/<n>-<slug>` = one PR to `dev`
  (worker prompt: `.agents/trabajador.md`). One agent = one worktree.
- Changing an API shape or a shared format? Update `docs/API.md` / `contracts/` in the same PR ("Contract change").
- Blocked or need a person: `python scripts/agentes/cola.py bloquear|humano <n> …`; new work: `cola.py nueva …`.

## Manual sessions (Ilyas's own Claude Code, outside the queue)
Applies only to sessions a person drives by hand; queue agents follow `.agents/*.md` instead.
1. Start from `dev` (`git checkout dev && git pull`). Locally: `git checkout -b ilyas/<short-task>`. In the cloud use the
   auto-created `claude/...` branch.
2. Make the change and run `python -m pytest -q tests` (and the front checks if you touched `frontend/`).
3. Commit, `git push -u origin HEAD`, `gh pr create --base dev --fill`.
4. `gh pr checks --watch`; when CI is green: `gh pr merge --squash --delete-branch`.
5. Promote only when asked (to test with `.\probar.ps1`): `gh pr create --base main --head dev --title "dev → main" --fill`,
   wait for CI, then `gh pr merge --merge` (no squash).
6. Do not touch queue issues or restart watchers. On conflicts: `git pull --rebase origin dev` before pushing.

## Skills
Manuals for a kind of work (scene animation, visual styles, demo video…) live in `.claude/skills/<name>/SKILL.md`.
Run `python scripts/skills.py` to list them; **before design, web, animation or video work, read the SKILL.md that
fits** (and any skill the task names). Never edit a skill inside a task. Adding one: `docs/skills.md`.

## Token saving
- Do not read `README.md` (for the jury), `docs/idea-original.pdf` (digested in `docs/idea.md`), `*.png`,
  `video/src/mapa/geo.json` or lock files.
- For the API read `docs/API.md`, not the routers. For the event read the digests in `docs/event/`; only `grep`
  `docs/event/sources/`.
- Chat AI without repo access: `python scripts/context.py backend|frontend [file …]` prints the minimal context.
