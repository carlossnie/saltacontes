#!/usr/bin/env bash
# Claude Code SessionStart hook: cloud sessions start from a fresh clone, so install dependencies.
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
pip install -q -r requirements.txt >/dev/null 2>&1 || echo "pip install -r requirements.txt failed; run it by hand." >&2
exit 0
