#!/usr/bin/env bash
# Claude Code Stop hook: if Python files changed, the turn only ends once the tests pass.
# Exit 2 sends the failures back to Claude; Claude Code stops blocking after 8 tries in a row.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
git status --porcelain 2>/dev/null | grep -qE '\.py$' || exit 0
py=python3; [ -x .venv/bin/python ] && py=.venv/bin/python  # the project venv has the deps; system python may not
[ -x .venv/Scripts/python.exe ] && py=.venv/Scripts/python.exe  # Windows venv layout
out=$("$py" -m pytest -q -x tests 2>&1) && exit 0
echo "Tests fail after your changes (python -m pytest -q tests):" >&2
echo "$out" | tail -n 30 >&2
exit 2
