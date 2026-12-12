"""The tale library: curated JSONs in data/contes/ plus the unified scraped corpus in data/corpus_contes.json.

`llista()` returns the curated tales (keeping the strict per-sentence scene contract in `tests/test_library_tales.py`),
`llista_tots()` returns the full unified catalog (curated + corpus, all with covers, levels, ages and genres), and
`conte(id)` resolves any tale from either source into the exact same Saltacontes format (`frases`, `pagines`,
`preguntes`, `glossari`, `portada`).
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Optional

from ..core.config import DATA_DIR
from . import corpus
from .escena import continua, escena_de, valida
from .rica import enriqueix

# Languages offered for hints (SalamandraTA covers all of them). Code -> name in Catalan.
LLENGUES = {"es": "castellà", "en": "anglès", "fr": "francès", "ar": "àrab", "uk": "ucraïnès", "ro": "romanès",
            "ru": "rus", "zh": "xinès", "pt": "portuguès", "ur": "urdú", "am": "amhàric"}

MAX_FRASES_PAGINA = 3
ETIQUETES = {0: "P3-P5", 1: "1r-2n", 2: "1r-2n", 3: "3r-4t", 4: "5è-6è"}  # school years of a level

_CURATED_META: dict[str, dict[str, Any]] = {
    "el-gat-al-bosc": {"edat_min": 3, "edat_max": 5, "tipus": "conte_modern", "generes": ["animals", "natura"], "epoca": "contemporani"},
    "el-peix-al-mar": {"edat_min": 3, "edat_max": 5, "tipus": "conte_modern", "generes": ["animals", "natura"], "epoca": "contemporani"},
    "drac-petit": {"edat_min": 4, "edat_max": 7, "tipus": "conte_modern", "generes": ["fantasia", "emocions_valors"], "epoca": "contemporani"},
    "el-conill-i-el-llop": {"edat_min": 4, "edat_max": 7, "tipus": "faula", "generes": ["animals", "aventura"], "epoca": "contemporani"},
    "la-princesa-i-el-pesol": {"edat_min": 4, "edat_max": 7, "tipus": "conte_classic", "generes": ["fantasia"], "epoca": "segle_xix", "autor": "Hans Christian Andersen"},
    "gat-de-la-platja": {"edat_min": 6, "edat_max": 8, "tipus": "conte_modern", "generes": ["animals", "aventura"], "epoca": "contemporani"},
    "cova-del-riu": {"edat_min": 6, "edat_max": 8, "tipus": "conte_modern", "generes": ["aventura", "natura"], "epoca": "contemporani"},
    "bruixa-de-la-muntanya": {"edat_min": 7, "edat_max": 8, "tipus": "conte_modern", "generes": ["fantasia", "emocions_valors"], "epoca": "contemporani"},
    "viatge-del-cel": {"edat_min": 7, "edat_max": 8, "tipus": "conte_modern", "generes": ["aventura", "fantasia"], "epoca": "contemporani"},
}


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
            escena = enriqueix(escena, text, anterior, conte=True)  # stickers, sizes, sky… as in Escriure (#153)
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
            f["escena"] = enriqueix(f["escena"], f["text"], anterior, conte=True)  # stickers, sizes, sky… as in Escriure (#153)
            anterior = continua(anterior, f["escena"])
        c["pagines"] = _pagines(c, c["frases"])
        c.setdefault("preguntes", [])
        c.setdefault("glossari", {})
        c.setdefault("portada", f"/static/comu/portades/{c['id']}.webp")
        out[c["id"]] = c
    return out


def _resum_curat(c: dict) -> dict[str, Any]:
    meta = _CURATED_META.get(c["id"], {})
    nivell = c.get("nivell", 1)
    generes = meta.get("generes", ["fantasia"])
    words = sum(len(f["text"].split()) for f in c["frases"])
    resum = " ".join(f["text"] for f in c["frases"][:2])
    if len(resum) > 160:
        resum = resum[:157].rsplit(" ", 1)[0] + "…"
    return {
        "id": c["id"],
        "titol": c["titol"],
        "autor": meta.get("autor") or c.get("autor") or "Saltacontes",
        "nivell": nivell,
        "nivell_etiqueta": c.get("nivell_etiqueta") or ETIQUETES.get(nivell, ""),
        "edat_min": meta.get("edat_min", 4),
        "edat_max": meta.get("edat_max", 8),
        "tipus": meta.get("tipus", "conte_modern"),
        "genere": generes[0],
        "generes": generes,
        "epoca": meta.get("epoca", "contemporani"),
        "font_nom": "Saltacontes",
        "portada": c["portada"],
        "resum": resum,
        "paraules": words,
        "temps_lectura_min": max(1, round(words / 110)),
        "frases": len(c["frases"]),
        "pagines": len(c["pagines"]),
        "escenes_detectades": len(c["pagines"]),
        "destacat": True,
    }


def _resum_corpus(c: dict[str, Any]) -> dict[str, Any]:
    nivell = c.get("nivell", 1)
    return {
        "id": c["id"],
        "titol": c["titol"],
        "autor": c.get("autor", "Anònim"),
        "nivell": nivell,
        "nivell_etiqueta": ETIQUETES.get(nivell, f"Nivell {nivell}"),
        "edat_min": c.get("edat_min", 4),
        "edat_max": c.get("edat_max", 8),
        "tipus": c.get("tipus", "conte_modern"),
        "genere": c.get("genere", "quotidia"),
        "generes": c.get("generes", [c.get("genere", "quotidia")]),
        "epoca": c.get("epoca", "contemporani"),
        "font_nom": c.get("font_nom", ""),
        "portada": c.get("portada", f"/static/comu/portades/{c['id']}.webp"),
        "resum": c.get("resum", ""),
        "paraules": c.get("paraules", 0),
        "temps_lectura_min": c.get("temps_lectura_min", 1),
        "frases": c.get("n_frases", 0),
        "pagines": c.get("n_pagines", 0),
        "escenes_detectades": c.get("escenes_detectades", 0),
        "destacat": False,
    }


@lru_cache(maxsize=1)
def _llista_base() -> tuple[dict[str, Any], ...]:
    return tuple(_resum_curat(c) for c in _tots().values())


@lru_cache(maxsize=1)
def _llista_tots_base() -> tuple[dict[str, Any], ...]:
    curats = _llista_base()
    vist = {c["id"] for c in curats}
    extres = tuple(_resum_corpus(c) for c in corpus.tots_resum() if c["id"] not in vist)
    return curats + extres


def _copia_resum(items: tuple[dict[str, Any], ...]) -> list[dict[str, Any]]:
    """Fresh shallow copies of cached summary cards so callers cannot mutate the cache."""
    return [{**c, "generes": list(c["generes"])} for c in items]


def llista() -> list[dict]:
    """Curated tales in `data/contes/` (strict 2D scene contract)."""
    return _copia_resum(_llista_base())


def llista_tots() -> list[dict]:
    """Full Saltacontes library: curated originals first, followed by all scraped corpus books."""
    return _copia_resum(_llista_tots_base())


EQUIP = "MondongoTV"  # tales the team wrote for the demo: hidden from the child's library unless assigned (#289)
# no 5è-6è level in the child's library (#289): those years start with 3r-4t
_NIVELL_CURS = {"1r": 1, "2n": 1, "3r": 3, "4t": 3, "5è": 3, "6è": 3}


def es_de_l_equip(c: dict) -> bool:
    return EQUIP in (c.get("autor") or "")


def nivell_de_curs(curs: Optional[str]) -> int:
    """The library's level for a class school year (1r…6è); newcomer classes without one start at 1r-2n."""
    return _NIVELL_CURS.get(curs or "", 1)


def catalegs() -> dict[str, dict[str, str]]:
    cats = corpus.catalegs()
    cats["nivells"] = {"0": "P3–P5 (3–5 anys)", "1": "1r–2n (5–7 anys)", "3": "3r–4t (7–8 anys)", "4": "5è–6è"}
    return cats


@lru_cache(maxsize=256)
def _conte_json(id_: str) -> Optional[str]:
    """Cache serialized JSON per tale so repeat fetches clone via C `json.loads` instead of `copy.deepcopy`."""
    c = _tots().get(id_)
    if c is None:
        c = corpus.conte(id_)
    return json.dumps(c, ensure_ascii=False) if c is not None else None


def conte(id_: str) -> Optional[dict]:
    """A deep copy of any tale (curated or scraped corpus) in Saltacontes format, or None."""
    raw = _conte_json(id_)
    return json.loads(raw) if raw is not None else None
