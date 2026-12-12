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


_REPETIDES = re.compile(r"([^\W\d_])\1{2,}")  # Catalan never writes a letter three times: "holaaaa", "siii"
_SIGNES = re.compile(r"([!?¡¿])[!?¡¿]+")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def per_al_model(text: str) -> str:
    """A child's text (typed or heard by Whisper) tidied for an LLM prompt, never for display or matching:
    stretched letters ("siiii" -> "si"), stacked signs ("!!!?" -> "!"), shouting in capitals and stray control
    characters confuse the model more than they carry meaning. Emoji and spelling stay: they are the child's."""
    t = _CONTROL.sub("", text)
    t = _REPETIDES.sub(r"\1", t)
    t = _SIGNES.sub(r"\1", t)
    lletres = [c for c in t if c.isalpha()]
    if len(lletres) >= 4 and sum(c.isupper() for c in lletres) >= 0.7 * len(lletres):
        t = t.lower()
        t = t[:1].upper() + t[1:]
    return " ".join(t.split())
