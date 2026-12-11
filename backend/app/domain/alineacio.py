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


def _alineats_viu(exp: list[str], heard: list[str]) -> list[str]:
    """Ordered live alignment: same word matching as `_alineats` with a contiguity bonus so nearby runs win."""
    n, m = len(exp), len(heard)
    if not n or not m:
        return ["falta"] * n
    sounds = [_so(h) for h in heard]
    steps = ([bytearray(m) for _ in exp], [bytearray(m) for _ in exp])
    nxt_g = nxt_c = after_c = [0] * (m + 1)
    for i in reversed(range(n)):
        w = exp[i]
        key = _so(w)
        row_g, row_c = [0] * (m + 1), [0] * (m + 1)
        for j in reversed(range(m)):
            h = heard[j]
            score = 0
            if w == h:
                score = 10
            elif min(len(w), len(h)) >= 3 and max(len(w), len(h)) <= 48 and (
                key == sounds[j] or (abs(len(w) - len(h)) <= 2 and SequenceMatcher(None, w, h).ratio() >= 0.75)
            ):
                score = 4
            can_split = j + 1 < m and w == h + heard[j + 1]
            can_join = i + 1 < n and h == w + exp[i + 1]
            for cont, row in ((0, row_g), (1, row_c)):
                bonus = 2 if cont else 0
                best, op = (row[j + 1], 1) if row[j + 1] >= nxt_g[j] else (nxt_g[j], 0)
                if score and score + bonus + nxt_c[j + 1] >= best:
                    best, op = score + bonus + nxt_c[j + 1], 2
                if can_split and 8 + bonus + nxt_c[j + 2] > best:
                    best, op = 8 + bonus + nxt_c[j + 2], 3
                if can_join and 16 + bonus + after_c[j + 1] > best:
                    best, op = 16 + bonus + after_c[j + 1], 4
                row[j], steps[cont][i][j] = best, op
        after_c, nxt_g, nxt_c = nxt_c, row_g, row_c
    marks = ["falta"] * n
    i = j = cont = 0
    while i < n and j < m:
        op = steps[cont][i][j]
        if op >= 2:
            marks[i] = "ok" if exp[i] == heard[j] else "aprox"
            if op == 4:
                marks[i + 1] = "aprox"
            cont = 1
        elif op == 0:
            cont = 0
        i += (1, 0, 1, 1, 2)[op]
        j += (0, 1, 1, 2, 1)[op]
    return marks


def _accepta_runs(exp: list[str], marks: list[str]) -> tuple[list[str], int]:
    """Accept contiguous prefix matches, short contextual skips, and convincing consecutive gap recoveries."""
    n = len(exp)
    out = ["pendent"] * n
    runs: list[tuple[int, int]] = []
    i = 0
    while i < n:
        if marks[i] == "falta":
            i += 1
            continue
        start = i
        while i < n and marks[i] != "falta":
            i += 1
        runs.append((start, i - 1))

    cursor = 0
    last = -1
    has_prefix = False
    for start, end in runs:
        gap = start - cursor
        length = end - start + 1
        substantive = sum(1 for k in range(start, end + 1) if len(exp[k]) >= 3)
        exact_substantive = sum(1 for k in range(start, end + 1) if marks[k] == "ok" and len(exp[k]) >= 3)
        accepted = (
            gap == 0
            or (gap == 1 and (length >= 2 or (has_prefix and exact_substantive >= 1)))
            or (gap == 2 and length >= 2 and substantive >= 1)
            or (gap >= 3 and length >= 3 and substantive >= 2 and exact_substantive >= 1)
        )
        if not accepted:
            continue
        if gap == 1 and has_prefix:
            out[cursor] = "escolta"
        for k in range(start, end + 1):
            out[k] = marks[k]
        has_prefix = True
        last = end
        cursor = end + 1
    return out, last


def segueix(esperat: str, sentit: str) -> dict:
    """Live follow-along: align what has been heard so far with the sentence.

    Anchors on the reliable contiguous prefix, allows short contextual skips (`escolta` on a 1-word skip between
    matches), recovers larger gaps only on convincing consecutive runs, and keeps uncertain/unmatched words `pendent`.
    `actual` is the index of the word to read next (== total when the sentence is finished).
    """
    words = [w for w in esperat.split() if normalitza(w)]
    exp = [normalitza(w) for w in words]
    heard = [n for w in sentit.split() if (n := normalitza(w))][:3 * len(exp) + 12]
    marks = _alineats_viu(exp, heard)
    estat, last = _accepta_runs(exp, marks)
    encerts = sum(e in ("ok", "aprox") for e in estat)
    total = len(exp)
    llegida = total > 0 and (encerts / total) >= TOLERANCIA
    return {
        "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
        "encerts": encerts,
        "total": total,
        "llegida": llegida,
        "assistida": False,
        "actual": last + 1,
        "acabada": bool(words) and last == len(words) - 1,
    }


def ppm(encerts: int, durada_s: Optional[float]) -> Optional[float]:
    """Words correct per minute (reading fluency), or None without a duration."""
    if not durada_s or durada_s <= 0:
        return None
    return round(encerts * 60 / durada_s, 1)
