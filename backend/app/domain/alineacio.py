"""Compare what the child read (ASR text) with the sentence they had to read.

The event Whisper returns text only, so this is a tolerant word alignment, not acoustic forced alignment: a word
counts as read when it matches exactly ("ok") or closely ("aprox": accents, a missing letter). Kind on purpose:
the product must not frustrate children or newcomers.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Optional

from .text import normalitza

TOLERANCIA = 0.7


def _so(w: str) -> str:
    """Approximate spelling variants, never a pronunciation assessment."""
    w = re.sub("qu(?=[ei])|c(?=[aou])", "k", w)
    w = re.sub("c(?=[ei])|ss|z", "s", w)
    return w.replace("tx", "ch").replace("v", "b").replace("rr", "r").removeprefix("h")


def _alineats(exp: list[str], heard: list[str]) -> list[str]:
    """Ordered matches. Consume each token once, favour early matches for live previews."""
    n, m = len(exp), len(heard)
    sounds = [_so(h) for h in heard]
    steps = [bytearray(m) for _ in exp]
    nxt = after = [0] * (m + 1)
    for i in reversed(range(n)):
        w = exp[i]
        key = _so(w)
        row = [0] * (m + 1)
        for j in reversed(range(m)):
            h = heard[j]
            # Skip a missing expected word (0) or an extra heard token (1).
            best, op = (row[j + 1], 1) if row[j + 1] >= nxt[j] else (nxt[j], 0)
            score = 0
            if w == h:
                score = 5
            elif min(len(w), len(h)) >= 3 and max(len(w), len(h)) <= 48 and (
                key == sounds[j] or (abs(len(w) - len(h)) <= 2 and SequenceMatcher(None, w, h).ratio() >= 0.75)
            ):
                score = 2
            if score and score + nxt[j + 1] >= best:
                best, op = score + nxt[j + 1], 2
            # A split or joined spelling must account for every letter.
            if j + 1 < m and w == h + heard[j + 1] and 4 + nxt[j + 2] > best:
                best, op = 4 + nxt[j + 2], 3
            if i + 1 < n and h == w + exp[i + 1] and 8 + after[j + 1] > best:
                best, op = 8 + after[j + 1], 4
            row[j], steps[i][j] = best, op
        after, nxt = nxt, row
    marks = ["falta"] * n
    i = j = 0
    while i < n and j < m:
        op = steps[i][j]
        if op >= 2:
            marks[i] = "ok" if exp[i] == heard[j] else "aprox"
            if op == 4:
                marks[i + 1] = "aprox"
        i += (1, 0, 1, 1, 2)[op]
        j += (0, 1, 1, 2, 1)[op]
    return marks


def alinea(esperat: str, sentit: str, tolerancia: float = TOLERANCIA, suport: str = "estandard") -> dict:
    words = [w for w in esperat.split() if normalitza(w)]
    exp = [normalitza(w) for w in words]
    heard = [n for w in sentit.split() if (n := normalitza(w))][:3 * len(exp) + 12]
    estat = _alineats(exp, heard)
    encerts = sum(e != "falta" for e in estat)
    total = len(exp)
    ratio = encerts / total if total else 0
    llegida = total > 0 and ratio >= tolerancia
    limit = {"flexible": 2 / 3, "acompanyat": 0.5}.get(suport, 1)
    anchor = any(e == "ok" and len(w) >= 3 for w, e in zip(exp, estat))
    assistida = not llegida and encerts >= 2 and anchor and ratio >= limit
    return {
        "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
        "encerts": encerts,
        "total": total,
        "llegida": llegida, "assistida": assistida,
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
