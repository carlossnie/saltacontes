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
            "ru": "rus", "zh": "xinès", "pt": "portuguès", "ur": "urdú", "am": "amhàric"}


MAX_FRASES_PAGINA = 3


def _pagines(c: dict, frases: list[dict]) -> list[dict]:
    """Group sentences into pages of 1-3 (`pagines: [{"frases": [i, ...], "escena"?}]`; default one page per sentence).

    Each page carries one scene: the pinned `escena` or the rule parser's reading of the whole page text.
    """
    grups = c.get("pagines") or [{"frases": [i]} for i in range(len(frases))]
    ordre = [i for g in grups for i in g["frases"]]
    if ordre != list(range(len(frases))) or not all(1 <= len(g["frases"]) <= MAX_FRASES_PAGINA for g in grups):
        raise ValueError(f"{c['id']}: pages must cover the sentences in order, 1-{MAX_FRASES_PAGINA} each")
    out, anterior = [], None
    for g in grups:
        text = " ".join(frases[i]["text"] for i in g["frases"])
        if len(g["frases"]) == 1:
            escena = frases[g["frases"][0]]["escena"]
        else:
            escena = valida(g["escena"], text) if g.get("escena") else escena_de(text, anterior)[0]
        anterior = continua(anterior, escena)
        out.append({"text": text, "frases": g["frases"], "escena": escena})
    return out


@lru_cache(maxsize=1)
def _tots() -> dict[str, dict]:
    out = {}
    for p in sorted((DATA_DIR / "contes").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        anterior = None
        for f in c["frases"]:
            f["escena"] = valida(f["escena"], f["text"]) if f.get("escena") else escena_de(f["text"], anterior)[0]
            anterior = continua(anterior, f["escena"])
        c["pagines"] = _pagines(c, c["frases"])
        c.setdefault("preguntes", [])
        c.setdefault("glossari", {})
        out[c["id"]] = c
    return out


ETIQUETES = {0: "P3-P5", 1: "1r-2n", 2: "1r-2n", 3: "3r-4t", 4: "5è-6è"}  # school years of a level


def llista() -> list[dict]:
    return [{"id": c["id"], "titol": c["titol"], "nivell": c.get("nivell", 1),
             "nivell_etiqueta": c.get("nivell_etiqueta") or ETIQUETES.get(c.get("nivell", 1), ""),
             "frases": len(c["frases"]), "pagines": len(c["pagines"])}
            for c in _tots().values()]


def conte(id_: str) -> Optional[dict]:
    """A deep copy of a tale (callers may trim it), or None."""
    c = _tots().get(id_)
    return copy.deepcopy(c) if c else None
