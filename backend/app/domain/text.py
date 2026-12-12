"""Catalan text helpers: normalise words, split words and sentences."""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

_SPLIT = re.compile(r"[\s'’\-]+")


def sense_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


@lru_cache(maxsize=65536)  # pure, called for every word of every tale: words repeat a lot
def normalitza(paraula: str) -> str:
    """Lower case, no accents, letters and digits only ("L'àvia," -> "lavia", "col·legi" -> "collegi")."""
    return re.sub(r"[^a-z0-9]", "", sense_accents(paraula.lower()))


def parells(text: str) -> list[tuple[str, str]]:
    """(normalised, as written) per word; apostrophes and hyphens split ("l'home" -> l, home)."""
    out = []
    for w in _SPLIT.split(text):
        n = normalitza(w)
        if n:
            out.append((n, w.strip(".,;:!?¡¿«»\"()")))
    return out


def tokens(text: str) -> list[str]:
    return [n for n, _ in parells(text)]


def frases(text: str) -> list[str]:
    """Sentences, split at . ! ? or a line break."""
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n+", text) if f.strip()]
