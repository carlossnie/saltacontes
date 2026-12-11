"""The tale library: pinned JSON files in data/contes/ (format: contracts/escena.md#tales).

Sentences without a pinned `escena` get one from the rule parser at load time, carrying place and protagonist.
"""

from __future__ import annotations

import copy
import json
from functools import lru_cache
from typing import Optional

from ..core.config import DATA_DIR
from .escena import continua, escena_de, valida

# Languages offered for hints (SalamandraTA covers all of them). Code -> name in Catalan.
LLENGUES = {"es": "castellà", "en": "anglès", "fr": "francès", "ar": "àrab", "uk": "ucraïnès", "ro": "romanès",
            "ru": "rus", "zh": "xinès", "pt": "portuguès"}


@lru_cache(maxsize=1)
def _tots() -> dict[str, dict]:
    out = {}
    for p in sorted((DATA_DIR / "contes").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        anterior = None
        for f in c["frases"]:
            f["escena"] = valida(f["escena"], f["text"]) if f.get("escena") else escena_de(f["text"], anterior)[0]
            anterior = continua(anterior, f["escena"])
        c.setdefault("preguntes", [])
        c.setdefault("glossari", {})
        out[c["id"]] = c
    return out


def llista() -> list[dict]:
    return [{"id": c["id"], "titol": c["titol"], "nivell": c.get("nivell", 1), "frases": len(c["frases"])}
            for c in _tots().values()]


def conte(id_: str) -> Optional[dict]:
    """A deep copy of a tale (callers may trim it), or None."""
    c = _tots().get(id_)
    return copy.deepcopy(c) if c else None
