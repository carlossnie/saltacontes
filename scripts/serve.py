"""Start the backend on this worktree's own port, so parallel worktrees never collide.

  python scripts/serve.py [--reload]

Reads `.env` at the repo root (as the app itself does). Port: $PORT if set (environment or .env), otherwise 8000 + issue number of the task branch (tarea/9-… → 8009),
8000 elsewhere.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import DOTENV_LOADED  # noqa: E402  (loads .env from the repo root: PORT, providers, key)


def current_task_id() -> str | None:
    """Issue number of the task branch (tarea/<n>-slug) checked out here, if any."""
    try:
        p = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    except OSError:  # no git on PATH (a zip download started with iniciar.bat)
        return None
    m = re.match(r"tarea/(\d+)-", p.stdout.strip())
    return m.group(1) if m else None


def server_port(tid: str | None = None) -> int:
    if os.environ.get("PORT"):
        return int(os.environ["PORT"])
    tid = tid or current_task_id()
    return 8000 + int(tid) % 1000 if tid else 8000


def main() -> None:
    tid = current_task_id()
    port = server_port(tid)
    if DOTENV_LOADED:
        print(f"Settings from .env: {len(DOTENV_LOADED)} (real environment variables win)")
    print(f"Backend for {('#' + tid) if tid else 'this checkout'}: http://127.0.0.1:{port}")
    cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port),
           "--no-server-header", *sys.argv[1:]]  # same as the Docker image: no «server: uvicorn» banner
    sys.exit(subprocess.call(cmd, cwd=ROOT / "backend"))


if __name__ == "__main__":
    main()
