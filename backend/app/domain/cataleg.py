"""The scene library (data/cataleg.json): the ids a scene may use and the Catalan words that name them.

Language side only; how each id looks lives in frontend/comu/sprites.json (a test keeps both in sync).
"""

from __future__ import annotations

import json
from functools import lru_cache

from ..core.config import DATA_DIR
from .text import tokens

TIPUS = ("personatges", "llocs", "accions", "emocions", "relacions")


@lru_cache(maxsize=1)
def cataleg() -> dict[str, dict[str, list[str]]]:
    data = json.loads((DATA_DIR / "cataleg.json").read_text(encoding="utf-8"))
    return {t: data[t] for t in TIPUS}


@lru_cache(maxsize=None)
def _ids_frozen(tipus: str) -> frozenset[str]:
    return frozenset(cataleg()[tipus])


def ids(tipus: str) -> set[str]:
    return set(_ids_frozen(tipus))


@lru_cache(maxsize=1)
def formes() -> dict[tuple[str, ...], list[tuple[str, str]]]:
    """Normalised word form (tuple of tokens, multi-word allowed) -> candidates (tipus, id).

    A form can name two things ("riu": river or laughs); the parser picks by context."""
    idx: dict[tuple[str, ...], list[tuple[str, str]]] = {}
    for tipus in TIPUS:
        for id_, fs in cataleg()[tipus].items():
            for f in {id_.replace("_", " "), *fs}:
                cands = idx.setdefault(tuple(tokens(f)), [])
                if (tipus, id_) not in cands:
                    cands.append((tipus, id_))
    return idx


@lru_cache(maxsize=1)
def resum() -> str:
    """The catalogue as short lines for an LLM prompt."""
    return "\n".join(f"{t}: {', '.join(cataleg()[t])}" for t in TIPUS)
