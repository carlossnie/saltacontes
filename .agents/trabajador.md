# Worker instructions (any agent: Claude, Codex, Gemini/Antigravity)

The watcher (`scripts/agentes/vigilante.py`) started you inside your own git worktree, already on the task branch
`tarea/<n>-<slug>` (based on `dev`). The prompt gave you the issue number. You work alone and nobody is watching:
finish, or leave a clear trail, then stop.

## Steps
1. **Read the task:** `gh issue view <n> --comments`. The body has the goal and a **Done when**; comments may hold
   review feedback, a CI failure or where a previous agent stopped.
2. **Is there already a PR for this branch?** `gh pr view --comments` (fails if none). If there is, your job is to
   address what it asks: review comments marked `cambios`, failing CI (`gh pr checks`), or a conflict
   (`git fetch origin dev && git merge origin/dev`, resolve, commit).
3. **Read only what you need:** root `AGENTS.md` (rules, map), the `AGENTS.md` of the folder you touch, and
   `contracts/` if you touch a shared interface. If the issue names a **Skill**, or the work is design, web,
   animation or video, read that `SKILL.md` first (`python scripts/skills.py` lists them). Do not explore unrelated folders; do not read big data files whole.
4. **Do the work** in small steps. Commit often (`git add -A && git commit -m "..."`, English messages) and
   push (`git push -u origin HEAD`) so nothing is lost if the session stops.
5. **Test:** the relevant tests first, then `python -m pytest -q tests` before opening the PR. All tests run with
   mock models, no network.
6. **Open the PR to `dev`** (skip if it exists; just push):
   `gh pr create --base dev --title "#<n> <short title>" --body "<what changed>\n\n## Decisions\n- <decision>: <why>\n\nHow to verify: <commands>\n\nIssue #<n>"`.
   **`## Decisions` is required**: one bullet per technical or product choice you made and why (a library, a
   threshold, a format, something left out), or `None`. The dispatcher copies it into `docs/decisiones.md` (never
   edit that file yourself). Read it before choosing something another task may already have decided.
   Do not write "Closes #n": the dispatcher closes the issue when it merges.
7. Stop with a one-line summary. The watcher marks the issue `estado:en-review`; another tool reviews it and the
   dispatcher merges into `dev` when the review approves and CI passes.

## When you cannot finish
- **Needs another task first:** `python scripts/agentes/cola.py bloquear <n> --depende <m> --motivo "what is missing"`,
  push what you have, stop. The dispatcher unblocks it when #m closes.
- **Needs a person** (a decision, a secret, a key, real users, a device, a recording):
  - If you could not do anything useful: `python scripts/agentes/cola.py humano <n> --motivo "..."` and stop.
  - If you did the part an agent can do and only a human check is left: **finish normally** (push, PR to `dev`) and
    create the human step as its own task:
    `python scripts/agentes/cola.py nueva "👤 <what to check>" --humano --depende <n> --cuerpo "<how to check it>"`.
    Do not mark this issue as human (if you do, the watcher splits it for you).
  - If the task needs nothing from you (already done in the repo, or only a person can do it): say so with
    `cola.py humano <n> --motivo "..."` naming the files that already cover it.
- **Found extra work** that is not this task: `python scripts/agentes/cola.py nueva "Title" --tipo cualquiera --cuerpo "Goal… Done when: …"`.
  Do it yourself only if it is tiny and needed for this task.

## Rules
- The product rules in `AGENTS.md` and `docs/idea.md` are fixed (AINA models do the smart steps, rule-based fallback).
- Changing a shared interface (HTTP API, model layer, feature contract)? Update `contracts/` / `docs/API.md` in the
  same PR and add a "Contract change" line to the PR body.
- Never merge PRs, never push to `dev` or `main`, never touch another agent's branch, never edit labels by hand
  (use `cola.py`), never commit secrets or `.agents/local.json`.
- Save usage: no repeated full-repo searches, no re-reading files you already read, subagents only for truly
  parallel subwork.
