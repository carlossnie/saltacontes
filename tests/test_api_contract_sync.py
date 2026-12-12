"""Sync checks between the live FastAPI app / domain schemas and docs/API.md + contracts/escena.md."""

from __future__ import annotations

import re
from pathlib import Path

from app.domain.cataleg import cataleg
from app.main import app

ROOT = Path(__file__).resolve().parents[1]
API_DOC = ROOT / "docs" / "API.md"
ESCENA_CONTRACT = ROOT / "contracts" / "escena.md"

_PARAM_RE = re.compile(r"\{[^}]+\}")
_DOC_ROUTE_RE = re.compile(r"^#{3,6}\s+`(GET|POST|PUT|PATCH|DELETE)\s+(/api/[^\s?`]+)", re.MULTILINE)


def _norm(path: str) -> str:
    return _PARAM_RE.sub("{param}", path)


def _live_api_routes() -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for path, ops in app.openapi()["paths"].items():
        if not path.startswith("/api/"):
            continue
        norm = _norm(path)
        for method in ops:
            m = method.upper()
            if m in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                routes.add((m, norm))
    return routes


def _documented_api_routes() -> set[tuple[str, str]]:
    text = API_DOC.read_text(encoding="utf-8")
    return {(m.group(1), _norm(m.group(2))) for m in _DOC_ROUTE_RE.finditer(text)}


def test_every_live_api_route_is_documented_in_api_md():
    live = _live_api_routes()
    documented = _documented_api_routes()
    missing = sorted(live - documented)
    stale = sorted(documented - live)
    assert not missing, f"Live /api/* routes missing from docs/API.md: {missing}"
    assert not stale, f"Routes documented in docs/API.md not present in live app: {stale}"


def test_escena_contract_matches_catalogue_counts():
    contract = ESCENA_CONTRACT.read_text(encoding="utf-8")
    cat = cataleg()
    for kind in ("personatges", "llocs", "accions", "emocions", "relacions"):
        n = len(cat[kind])
        assert re.search(rf"`{kind}`\s*\({n}\b", contract), (
            f"contracts/escena.md catalogue count for `{kind}` out of sync with cataleg.json ({n})"
        )
