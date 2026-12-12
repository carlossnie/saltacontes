# Multi-agent queue

First time on a machine? Step-by-step setup: [`agentes-arranque.md`](agentes-arranque.md).

Tasks live in **GitHub Issues**. A deterministic **dispatcher** (no AI) assigns them to connected agents; one
**watcher** per agent and machine runs the agent's CLI when it has work; another tool or person **cross-reviews**
every PR; the dispatcher **merges into `dev`** when the review approves and CI passes. Every 30 min, if `dev` has
news and its CI is green, the dispatcher **moves `main` to `dev` and publishes a release `vN`**: people try `main`
and give feedback as ideas (`cola.py idea "…"`), which the master turns into tasks. No human merge step.
**Review by risk:** a PR touching only one page folder (`frontend/<page>/`, not `frontend/comu/`) or `docs/` merges on green CI without cross-review (`modelo.riesgo_bajo`). CI mirrors it: those PRs run a quick frontend smoke; everything else, and anything into `main`, runs the full suite (`pytest -n auto`).
An AI **master** only wakes for a new idea, a `/goal` or when agents run out of work.

```
idea / /goal ──► master (AI, rare) ──► issues estado:libre
                                            │  dispatcher (every minute, no AI)
                                            ▼
                         estado:asignada + agente:C1 ──► watcher C1 runs claude/codex/agy
                                                              │ branch tarea/<n>-slug, PR to dev
                                                              ▼
                         estado:en-review, PR gets revisa:X1 ──► watcher X1 reviews (other tool/person)
                                                              │ comment with verdict for that commit
                                                              ▼
                         approved + CI green ──► dispatcher squash-merges into dev, closes the issue
                         changes / CI red / conflict ──► back to the author (or the queue)
```

## Pieces
| File | What |
| --- | --- |
| `vigilante`, `vigilante.ps1` | Start a watcher: `./vigilante --agente C1` (Linux/macOS/WSL) or `.\vigilante.ps1 --agente C1` (PowerShell) |
| `scripts/agentes/vigilante.py` | Watcher loop: heartbeat, picks reviews first then tasks, runs the CLI, saves and pushes work, opens the PR, detects usage limits |
| `scripts/agentes/despachador.py` | Dispatcher cycle: dependencies, release work of silent agents, assign tasks and reviewers, merge, 📊 Estado panel |
| `scripts/agentes/modelo.py` | All the rules, pure and unit-tested (`tests/test_agentes.py`) |
| `scripts/agentes/cola.py` | Queue CLI for people and agents: `preparar`, `lista`, `nueva`, `idea`, `pregunta`, `bloquear`, `humano`, `liberar` |
| `.agents/trabajador.md`, `revisor.md`, `maestro.md` | Prompts of worker, reviewer and master (every CLI gets the same ones) |
| `.agents/local.example.json` | Per-machine config template; the real one, `.agents/local.json`, is git-ignored |
| `GOAL.md` | Goal and checkable criteria; the master keeps it up to date on `dev` |
| `contracts/` | Index of shared interfaces; change them only together with the code |

## Labels
- State (exactly one): `estado:libre`, `estado:asignada`, `estado:bloqueada`, `estado:en-review`, `estado:hecha`.
- Type: `tipo:claude` (architecture, hard code), `tipo:codex` (tests, debugging, evaluation, audits), `tipo:gemini`
  (long context: data, scraping, docs, performance), `tipo:projects`, `tipo:cualquiera` (default).
- `agente:<ID>` on an issue = who works on it (only the dispatcher assigns). `revisa:<ID>` on a PR = who reviews it.
- `pregunta:<ID>` on an issue = a read-only question for that agent (`cola.py pregunta X1 "…"` or create the issue with that label by hand). Its watcher answers as a comment (no branch, no PR), swaps it for `pregunta:respondida` and closes it. Prompt: `.agents/pregunta.md`. Not a task: the dispatcher ignores it.
- `prioridad:alta`, `necesita-humano` (never assigned to agents), `idea` / `idea:procesada`, `latido` (one issue per
  agent with its heartbeat), `panel` (the 📊 Estado issue).
- Dependencies: a line `Depende de: #12, #14` in the issue body. Free tasks with open dependencies become
  `bloqueada`; they go back to `libre` when all are closed.

## Rules the dispatcher applies (every minute)
1. Dependencies block / unblock tasks (a `necesita-humano` step whose dependencies closed becomes `libre`: ready
   for the person, never given to an agent). An `agente:` label on a task that is neither assigned nor in review
   (the agent handed it to a person or blocked it) is removed.
2. An agent with no heartbeat for 10 min (or out of usage) loses its task: back to `libre` with a comment; the next
   agent continues from the same `tarea/<n>-…` branch.
3. PRs to `dev`: a review is valid only for the PR's current commit and only from a different tool, or a different
   GitHub account with the same tool (a Claude can review a Claude of another person). Valid approval + CI green →
   squash merge + close the issue. `cambios`, red CI or a merge conflict → back to the author (or the queue if the author
   is gone). PRs waiting for review get a free agent of another tool (reviews go before new tasks).
4. Free tasks go to free agents whose `tipos` include the task type, `prioridad:alta` first. A task whose type has no
   connected agent goes to anyone after 15 min.
5. The panel is rewritten when something changes (at least every 5 min, which doubles as the dispatcher's heartbeat).
6. The master is woken only for: an `idea` without `idea:procesada`, a `/goal …` comment on the panel, or free agents
   with nothing to do (once per situation), and never more often than every 10 min.
7. Versions (every 30 min, `version_cada_min` in `.agents/local.json`, 0 = off): the `## Decisions` of PRs merged
   since the last release are appended to `docs/decisiones.md` on `dev`; once `dev`'s CI is green, `main` is
   fast-forwarded to `dev` (merged, never forced, if someone committed to `main` directly) and a GitHub release `vN`
   lists the merged PRs. CI runs on pushes to `dev` for this.

Markers (HTML comments, written by the watcher): `<!-- latido {...} -->` in heartbeat issues, `<!-- autor {...} -->` in
the PR body (agent, tool, issue), `<!-- revision {...} -->` in review comments (agent, tool, verdict, commit sha).

## Cost
- Waiting costs no AI usage: watchers only call the GitHub API (≈2 calls/min per worker, ≈5–20 for the dispatcher;
  the limit is 5000/h per account).
- Default models are the small ones (`sonnet` for Claude workers and the master, `opus` only for a `/goal`); pick the
  cheap model of your CLI in `.agents/local.json`.
- Actions minutes: only the existing CI on PRs. The dispatcher runs on the master's machine, not in Actions.

## Limits
- Merging into `dev` needs the master's watcher (or a worker started with `--despachar`) to be running.
- No branch protection on `dev` (private repo on a free plan): the prompts forbid pushing to it.
- Codex runs with `--sandbox danger-full-access` (it needs network for `git push`/`gh`); Claude and agy with
  `--dangerously-skip-permissions`. Run them on a machine and account you are fine giving that to.
- Flags of `codex exec -m` and the model names of `agy` (`agy models`) were not run here: if one fails, set
  `"comando"` or `"modelo"` in `.agents/local.json`.
- A CLI that hangs is killed after `timeout_min` (default 60) even if it prints nothing; if the watcher itself fails
  on a task (git, disk), it gives the task back with the error, and the second time marks it `necesita-humano`.
- Watchers run unattended for hours: an interactive CLI login can expire. For Claude use `claude setup-token` and set
  the token in `CLAUDE_CODE_OAUTH_TOKEN` (PowerShell: `setx CLAUDE_CODE_OAUTH_TOKEN "<token>"`, then a new terminal).
  If a CLI has no session, the watcher gives the task back and stops with the command to run.
