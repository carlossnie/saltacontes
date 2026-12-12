"""A child's spelling → the catalogue word they meant, so «el dra bola per sobre del castel» still draws a dragon
flying over a castle (12 Dec audit: newcomer children write by ear and nothing was drawn).

Conservative by design: a word is only rewritten when it is NOT a real word (absent from every Catalan text pinned in
the repo: the tales, the corpus, the catalogue, the emoji names, the game vocabulary) and exactly one catalogue word is
reachable through a known sound-alike spelling (b/v, a dropped final consonant, l/ll, s/ss, h, g/j, x/ix…) or, for
words of five letters or more, one typo. «bola» (a ball) is a real word, so it is never turned into «vola».
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from ..core.config import DATA_DIR
from .cataleg import formes
from .text import normalitza

MIN_LLETRES = 3
LLETRES = "abcdefghijklmnopqrstuvwxyz"
_PARAULA = re.compile(r"[^\W\d_]+(?:·[^\W\d_]+)?", re.UNICODE)


@lru_cache(maxsize=1)
def cataleg_paraules() -> frozenset[str]:
    """Single-word catalogue forms (normalised): what a correction may land on."""
    return frozenset(k[0] for k in formes() if len(k) == 1)


def _paraules_de(text: str, out: set[str]) -> None:
    out.update(normalitza(w) for w in _PARAULA.findall(text))


@lru_cache(maxsize=1)
def lexic() -> frozenset[str]:
    """Every word of the Catalan texts pinned in the repo (normalised): real words, never corrected."""
    out: set[str] = set(cataleg_paraules())
    corpus = json.loads((DATA_DIR / "corpus_contes.json").read_text(encoding="utf-8"))
    for c in corpus.get("contes", []):
        for camp in ("titol", "resum"):
            _paraules_de(str(c.get(camp) or ""), out)
        for p in c.get("paragrafs") or []:
            _paraules_de(str(p), out)
        for f in c.get("frases") or []:
            _paraules_de(f.get("text", "") if isinstance(f, dict) else str(f), out)
    for path in (DATA_DIR / "contes").glob("*.json"):  # Catalan text only: glossaries hold other languages
        c = json.loads(path.read_text(encoding="utf-8"))
        _paraules_de(str(c.get("titol") or ""), out)
        for f in c.get("frases") or []:
            _paraules_de(f.get("text", "") if isinstance(f, dict) else str(f), out)
    # emoji names include short spoken forms («dra» for 🐉): one that sounds like a catalogue word is not trusted
    emoji: set[str] = set()
    for k in json.loads((DATA_DIR / "emoji_ca.json").read_text(encoding="utf-8")):
        _paraules_de(k, emoji)
    out |= {w for w in emoji if w in out or not (_sons(w) & cataleg_paraules())}
    for p in json.loads((DATA_DIR / "vocabulari.json").read_text(encoding="utf-8"))["paraules"]:
        _paraules_de(p["paraula"], out)
    out.discard("")
    return frozenset(out)


def _sons(w: str) -> set[str]:
    """Spellings a child who writes by ear may use for `w` (and the other way round)."""
    v = set()
    for a, b in (("b", "v"), ("v", "b"), ("ll", "l"), ("l", "ll"), ("ss", "s"), ("s", "ss"), ("j", "g"), ("g", "j"),
                 ("x", "ix"), ("ix", "x"), ("ny", "n"), ("c", "qu"), ("qu", "c"), ("y", "i"), ("i", "y"), ("k", "c"),
                 ("z", "s"), ("s", "z"), ("rr", "r"), ("r", "rr"), ("tx", "ch"), ("ch", "tx"), ("y", "ll"),
                 ("ll", "y"), ("sh", "x"), ("sh", "ix"), ("tj", "j"), ("j", "tj"), ("tg", "g"), ("g", "tg")):
        i = w.find(a)
        while i >= 0:
            v.add(w[:i] + b + w[i + len(a):])
            i = w.find(a, i + 1)
    v |= {w + c for c in "ctgl"}  # «dra» → drac, «castel» → castell
    v |= {w[1:]} if w.startswith("h") else {"h" + w}
    v |= {w[:i] + w[i + 1:] for i in range(1, len(w)) if w[i] == w[i - 1]}  # doubled letter
    return v


def _errades(w: str) -> set[str]:
    """One typo away: a letter dropped, added, changed or two swapped."""
    parts = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    return ({a + b[1:] for a, b in parts if b} | {a + b[1] + b[0] + b[2:] for a, b in parts if len(b) > 1}
            | {a + c + b[1:] for a, b in parts if b for c in LLETRES} | {a + c + b for a, b in parts for c in LLETRES})


@lru_cache(maxsize=4096)
def corregeix_paraula(n: str) -> str | None:
    """The catalogue word a misspelt normalised word means, or None (a real word, or no single answer)."""
    if len(n) < MIN_LLETRES or n in lexic():
        return None
    cat = cataleg_paraules()
    cands = _sons(n) & cat
    if not cands:
        cands = {s2 for s in _sons(n) for s2 in _sons(s)} & cat  # two sound-alike slips: «bolaba» → volava
    if not cands and len(n) >= 5:
        cands = _errades(n) & cat
    return next(iter(cands)) if len(cands) == 1 else None


def corregeix(frase: str) -> tuple[str, dict[str, str]]:
    """The sentence with misspelt words replaced by the catalogue word they mean, and {as written: corrected}."""
    canvis: dict[str, str] = {}

    def subst(m: re.Match) -> str:
        w = m.group(0)
        c = corregeix_paraula(normalitza(w))
        if not c:
            return w
        canvis[w] = c
        return c.upper() if w.isupper() and len(w) > 1 else c.capitalize() if w[:1].isupper() else c

    return _PARAULA.sub(subst, frase), canvis
