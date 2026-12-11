"""Compare what the child read (ASR text) with the sentence they had to read.

The event Whisper returns text only, so this is a tolerant word alignment, not acoustic forced alignment: a word
counts as read when it matches exactly ("ok") or closely ("aprox": accents, a missing letter). Kind on purpose:
the product must not frustrate children or newcomers.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Optional

from .text import normalitza

SEMBLANT = 0.75  # character similarity for "aprox"
TOLERANCIA = 0.7  # share of words read for the sentence to count (and its scene to play)


def alinea(esperat: str, sentit: str, tolerancia: float = TOLERANCIA) -> dict:
    """Per expected word: ok | aprox | falta. `llegida` when enough words were read."""
    words = [w for w in esperat.split() if normalitza(w)]
    exp = [normalitza(w) for w in words]
    heard = [n for n in (normalitza(w) for w in sentit.split()) if n]
    estat = ["falta"] * len(exp)
    for op, a1, a2, b1, b2 in SequenceMatcher(None, exp, heard, autojunk=False).get_opcodes():
        if op == "equal":
            estat[a1:a2] = ["ok"] * (a2 - a1)
        elif op == "replace":
            for k, i in enumerate(range(a1, a2)):
                cands = heard[b1:b2]
                best = max((SequenceMatcher(None, exp[i], h).ratio() for h in cands), default=0)
                if best >= SEMBLANT:
                    estat[i] = "aprox"
    encerts = sum(e != "falta" for e in estat)
    total = len(exp)
    return {
        "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
        "encerts": encerts,
        "total": total,
        "llegida": total > 0 and encerts / total >= tolerancia,
    }


def segueix(esperat: str, sentit: str) -> dict:
    """Live follow-along: align what has been heard so far with the sentence.

    Words up to the last one heard are `ok|aprox`, or `escolta` when skipped/misread (amber underline); words after
    it are `pendent`. `actual` is the index of the word to read next (== total when the sentence is finished).
    """
    res = alinea(esperat, sentit)
    ws = res["paraules"]
    last = max((i for i, w in enumerate(ws) if w["estat"] != "falta"), default=-1)
    for i, w in enumerate(ws):
        if i > last:
            w["estat"] = "pendent"
        elif w["estat"] == "falta":
            w["estat"] = "escolta"
    res["actual"] = last + 1
    res["acabada"] = bool(ws) and last == len(ws) - 1
    return res


def ppm(encerts: int, durada_s: Optional[float]) -> Optional[float]:
    """Words correct per minute (reading fluency), or None without a duration."""
    if not durada_s or durada_s <= 0:
        return None
    return round(encerts * 60 / durada_s, 1)
