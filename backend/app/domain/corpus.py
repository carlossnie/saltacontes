"""Scraped corpus of Catalan children's tales (ages 3-8) pinned in data/corpus_contes.json.

Read-only loader and filter engine for the corpus playground (`features/corpus`).
Each tale is structured into Saltacontes-ready sentences (`frases`), pages of 1-3 sentences
(`pagines`), reading level (`nivell`) and uniform 400x400 storybook covers (`portada`),
while remaining separate from `domain/contes.py` so the strict 2D demo library stays isolated.
"""

from __future__ import annotations

import copy
import json
from functools import lru_cache
from typing import Any, Optional

from ..core.config import DATA_DIR
from .escena import continua, escena_de
from .text import normalitza

CORPUS_PATH = DATA_DIR / "corpus_contes.json"

ERA_ORDER = {
    "antiguitat": 0,
    "tradicio_oral": 1,
    "segle_xvii_xviii": 2,
    "segle_xix": 3,
    "segle_xx": 4,
    "contemporani": 5,
}

EMPTY_CORPUS: dict[str, Any] = {
    "generat_a": "",
    "edats": [3, 4, 5, 6, 7, 8],
    "catalegs": {"tipus": {}, "generes": {}, "epoques": {}, "nivells": {}},
    "fonts": [],
    "contes": [],
}

_HEAVY_FIELDS = {"paragrafs", "frases", "pagines", "portada_font_url"}


@lru_cache(maxsize=1)
def _dades() -> dict[str, Any]:
    if not CORPUS_PATH.is_file():
        return copy.deepcopy(EMPTY_CORPUS)
    raw = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    for c in raw.get("contes", []):
        text_parts = [f.get("text", "") for f in c.get("frases", [])] or c.get("paragrafs", [])
        blob = " ".join([
            c.get("titol", ""),
            c.get("autor", ""),
            c.get("resum", ""),
            " ".join(c.get("etiquetes", [])),
            " ".join(c.get("personatges_detectats", [])),
            " ".join(text_parts),
        ])
        c["_cerca"] = normalitza(blob)
        c["_titol_norm"] = normalitza(c.get("titol", ""))
    return raw


@lru_cache(maxsize=1)
def _per_id() -> dict[str, dict[str, Any]]:
    return {c["id"]: c for c in _dades().get("contes", [])}


def _resum_public(c: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in c.items() if k not in _HEAVY_FIELDS and not k.startswith("_")}


def _hidrata_detall(c: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy with Saltacontes-ready hydrated pages (`{frases, text, escena}`)."""
    out = copy.deepcopy({k: v for k, v in c.items() if not k.startswith("_")})
    frases = out.get("frases") or [{"text": p} for p in out.get("paragrafs", [])]
    grups = out.get("pagines") or [{"frases": [i]} for i in range(len(frases))]
    pagines_hid: list[dict[str, Any]] = []
    anterior = None
    for g in grups:
        idxs = g["frases"]
        text = " ".join(frases[i]["text"] for i in idxs if 0 <= i < len(frases))
        escena, _ = escena_de(text, anterior)
        anterior = continua(anterior, escena)
        pagines_hid.append({"frases": idxs, "text": text, "escena": escena})
    out["frases"] = frases
    out["pagines"] = pagines_hid
    return out


def _comptadors(contes: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    tipus: dict[str, int] = {}
    generes: dict[str, int] = {}
    epoques: dict[str, int] = {}
    fonts: dict[str, int] = {}
    nivells: dict[str, int] = {}
    edats: dict[str, int] = {str(a): 0 for a in range(3, 9)}

    for c in contes:
        t = c.get("tipus", "")
        if t:
            tipus[t] = tipus.get(t, 0) + 1
        for g in c.get("generes", []):
            generes[g] = generes.get(g, 0) + 1
        e = c.get("epoca", "")
        if e:
            epoques[e] = epoques.get(e, 0) + 1
        f = c.get("font_id", "")
        if f:
            fonts[f] = fonts.get(f, 0) + 1
        nv = c.get("nivell")
        if nv is not None:
            k = str(nv)
            nivells[k] = nivells.get(k, 0) + 1
        lo, hi = c.get("edat_min", 3), c.get("edat_max", 8)
        for a in range(3, 9):
            if lo <= a <= hi:
                edats[str(a)] += 1

    return {"tipus": tipus, "generes": generes, "epoques": epoques, "fonts": fonts, "nivells": nivells, "edats": edats}


def cerca(
    *,
    q: str = "",
    edat: Optional[int] = None,
    edat_min: Optional[int] = None,
    edat_max: Optional[int] = None,
    nivell: Optional[int] = None,
    tipus: str = "",
    genere: str = "",
    epoca: str = "",
    font: str = "",
    ordena: str = "edat",
) -> dict[str, Any]:
    """Filter and sort the pinned corpus, returning metadata, facet counts and tale cards."""
    data = _dades()
    tots = data.get("contes", [])
    q_norm = normalitza(q)
    termes = [t for t in q_norm.split() if t]

    filtrats: list[dict[str, Any]] = []
    for c in tots:
        if edat is not None and not (c["edat_min"] <= edat <= c["edat_max"]):
            continue
        if edat_min is not None and c["edat_max"] < edat_min:
            continue
        if edat_max is not None and c["edat_min"] > edat_max:
            continue
        if nivell is not None and c.get("nivell") != nivell:
            continue
        if tipus and c.get("tipus") != tipus:
            continue
        if genere and genere not in c.get("generes", ()):
            continue
        if epoca and c.get("epoca") != epoca:
            continue
        if font and c.get("font_id") != font:
            continue
        if termes and not all(term in c["_cerca"] for term in termes):
            continue
        filtrats.append(c)

    if ordena == "titol":
        filtrats.sort(key=lambda c: c["_titol_norm"])
    elif ordena == "curts":
        filtrats.sort(key=lambda c: (c.get("paraules", 0), c["_titol_norm"]))
    elif ordena == "llargs":
        filtrats.sort(key=lambda c: (-c.get("paraules", 0), c["_titol_norm"]))
    elif ordena == "epoca":
        filtrats.sort(key=lambda c: (ERA_ORDER.get(c.get("epoca", ""), 99), c["_titol_norm"]))
    else:
        filtrats.sort(key=lambda c: (c.get("edat_min", 3), c.get("edat_max", 8), c["_titol_norm"]))

    return {
        "generat_a": data.get("generat_a", ""),
        "total": len(tots),
        "filtrats": len(filtrats),
        "edats": data.get("edats", [3, 4, 5, 6, 7, 8]),
        "catalegs": copy.deepcopy(data.get("catalegs", {})),
        "fonts": copy.deepcopy(data.get("fonts", [])),
        "faceta": _comptadors(filtrats),
        "contes": [_resum_public(c) for c in filtrats],
    }


def conte(id_: str) -> Optional[dict[str, Any]]:
    """Return a single full Saltacontes-ready tale (hydrated pages + scenes) by id, or None."""
    c = _per_id().get(id_)
    return _hidrata_detall(c) if c else None
