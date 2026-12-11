"""Print the minimal context for an area or task, to paste into a chat AI without repo access.

  python scripts/context.py backend [file ...]      # e.g. backend backend/app/core/llm.py
  python scripts/context.py frontend

Includes the root AGENTS.md, the area's AGENTS.md, docs/API.md and the requested files
. To copy: `| clip` (Windows), `| pbcopy` (macOS), `| xclip -sel c` (Linux).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AREAS = {"backend": "backend", "frontend": "frontend", "models": "backend"}


def show(rel: str) -> None:
    p = ROOT / rel
    if p.is_file():
        print(f"\n===== {rel} =====\n{p.read_text(encoding='utf-8')}")


def main(argv: list[str]) -> None:
    if not argv:
        print(__doc__)
        sys.exit(1)
    first, extra = argv[0], argv[1:]
    files: list[str] = []
    area = first
    folder = AREAS.get(area, area)
    for rel in ["AGENTS.md", f"{folder}/AGENTS.md", "docs/API.md", *files, *extra]:
        show(rel)


if __name__ == "__main__":
    main(sys.argv[1:])
