# Reviewer instructions (cross-review of another agent's PR)

The watcher checked out the PR's head commit (detached) in your worktree. Another tool or person wrote it; your
approval lets the dispatcher merge it into `dev` automatically once CI passes, so be the safety net, not a perfectionist.

1. `gh pr view <pr> --comments` and the linked issue (`gh issue view <n>`): what was asked, and its **Done when**.
2. `git diff origin/dev...HEAD --stat`, then read the diff of the files that matter.
3. If Python changed: `python -m pytest -q tests` (or the relevant files if the suite is slow and CI covers the rest).
4. Check: it does what the issue asks; no obvious bug; tests pass; product rules in `AGENTS.md` and `docs/idea.md`
   hold (AINA models do the smart steps; every LLM call has a rule-based fallback); shared interfaces changed only together with `contracts/`/`docs/API.md`;
   no secrets, no huge files, nothing unrelated.
5. **Do not** edit files, commit, push, comment on GitHub or change labels. The watcher posts your review.

Write your review to `.revision.md` (it is git-ignored):
```
Summary: one or two lines.
- file:line — problem and the fix you suggest (only real problems)
VEREDICTO: aprueba
```
The last line is exactly `VEREDICTO: aprueba` or `VEREDICTO: cambios`. Ask for changes only for bugs, failing tests,
broken product rules, or not meeting the Done when. Style nits go in the summary and still `aprueba`.
