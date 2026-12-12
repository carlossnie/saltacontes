"""Compare what the child read (ASR text) with the sentence they had to read.

The event Whisper returns text only, so this is a tolerant word alignment, not acoustic forced alignment: a word
counts as read when it matches exactly ("ok") or closely ("aprox": accents, a missing letter). Kind on purpose:
the product must not frustrate children or newcomers.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from functools import lru_cache
from typing import Optional

from .text import normalitza

TOLERANCIA = 0.7
# Short words every sentence shares: matching only these proves nothing about what the child read.
_FUNCIONALS = {"per", "amb", "del", "dels", "els", "les", "que", "una", "uns", "unes", "van", "vaig", "seu", "seva",
               "pel", "als", "mes", "molt", "tot", "com", "hi", "ha", "era", "son", "est", "ara", "pero", "sense"}

_RE_K = re.compile(r"qu(?=[ei])|c(?=[aou])")
_RE_S = re.compile(r"c(?=[ei])|ss|z")
_RE_IG = re.compile(r"ig$")


@lru_cache(maxsize=4096)
def _so(w: str) -> str:
    """Approximate spelling variants, never a pronunciation assessment."""
    w = _RE_K.sub("k", w)
    w = _RE_S.sub("s", w)
    return w.replace("tx", "ch").replace("v", "b").replace("rr", "r").removeprefix("h")


@lru_cache(maxsize=4096)
def _so_catala(w: str) -> str:
    """Conservative Catalan orthographic and dialectal normaliser (never a clinical pronunciation score).

    Covers documented Catalan phenomena:
    - b/v betacism (viu ~ biu)
    - ll/y ieisme (lluna ~ yuna)
    - tx/ig/ch palatal affricate (cotxe ~ coche, passeig ~ passetx)
    - r/rr tap/trill and silent word-final -r in polysyllables (cantar ~ canta)
    - silent h (havia ~ avia)
    - silent word-final -t after n/l (molt ~ mol, pont ~ pon), -p/-b after m (camp ~ cam), -c after n (blanc ~ blan)
    - word-final obstruent devoicing (drac ~ drag, fred ~ fret, verd ~ vert, corb ~ corp)
    """
    if len(w) < 3:
        return w
    s = w.replace("h", "")
    s = _RE_IG.sub("ch", s)
    s = _RE_K.sub("k", s)
    s = _RE_S.sub("s", s)
    s = s.replace("tx", "ch").replace("v", "b").replace("rr", "r").replace("ll", "y")
    if len(s) >= 4:
        # Silent final -r in infinitives and -er/-or/-ar/-ir words; silent final -t/-p/-b/-k in -nt/-lt/-mp/-nc
        if s.endswith(("ar", "er", "ir", "or")):
            s = s[:-1]
        elif s.endswith(("nt", "lt", "mp", "mb", "nk")):
            s = s[:-1]
    # Word-final obstruent devoicing (Catalan neutralises voiced/voiceless stops word-finally)
    if s.endswith(("g", "c")):
        s = s[:-1] + "k"
    elif s.endswith("d"):
        s = s[:-1] + "t"
    elif s.endswith("b"):
        s = s[:-1] + "p"
    return s


def _es_variant_vocal_o_ny(w: str, h: str) -> bool:
    """Fast checks for Eastern/Western unstressed vowel neutralisation and palatal nasal ny <-> n/ni."""
    lw, lh = len(w), len(h)
    # Eastern vs Western Catalan unstressed vowel neutralisation (a<->e, o<->u)
    if lw == lh >= 4:
        diff: Optional[tuple[str, str]] = None
        for a, b in zip(w, h):
            if a != b:
                if diff is not None:
                    diff = None
                    break
                diff = (a, b)
        if diff is not None and (
            diff == ("a", "e") or diff == ("e", "a") or diff == ("o", "u") or diff == ("u", "o")
        ):
            return True
    # Palatal nasal ny <-> n / ni (NFD strips tilde on ñ -> n)
    if lw >= 4 and lh >= 4 and ("ny" in w or "ny" in h) and (
        w.replace("ny", "n") == h.replace("ny", "n")
        or w.replace("ny", "ni") == h.replace("ny", "ni")
    ):
        return True
    return False


def _es_h_elidida(w: str, h: str) -> bool:
    """Elision before a silent h written without it: "sa" for s'ha, "lome" for l'home."""
    return len(w) == len(h) + 1 and len(h) >= 2 and w[1] == "h" and w[0] in "ldsmtn" and h == w[0] + w[2:]


def _es_variant_dialectal(w: str, h: str) -> bool:
    """True when `h` is a legitimate Catalan dialectal or orthographic variant of `w`."""
    if _es_h_elidida(w, h):
        return True
    if w == h or min(len(w), len(h)) < 3:
        return w == h
    if _so(w) == _so(h) or _so_catala(w) == _so_catala(h):
        return True
    return _es_variant_vocal_o_ny(w, h)


# Small numbers Whisper may write as digits ("3") while the tale says the word ("tres"), or the reverse.
_NOMBRES = {
    "1": ("un", "una"), "2": ("dos", "dues"), "3": ("tres",), "4": ("quatre",), "5": ("cinc",), "6": ("sis",),
    "7": ("set",), "8": ("vuit",), "9": ("nou",), "10": ("deu",), "11": ("onze",), "12": ("dotze",),
    "13": ("tretze",), "14": ("catorze",), "15": ("quinze",), "16": ("setze",), "17": ("disset",),
    "18": ("divuit",), "19": ("dinou",), "20": ("vint",), "30": ("trenta",), "40": ("quaranta",),
    "50": ("cinquanta",), "100": ("cent",),
}
_NOMBRE_DE = {p: d for d, ps in _NOMBRES.items() for p in ps}

# Whisper often splits Catalan elisions and contractions: "la aigua" / "l aigua" for l'aigua, "de el" for del.
_ELIDEIX = {"el": "l", "la": "l", "lo": "l", "de": "d", "es": "s", "se": "s", "em": "m", "me": "m",
            "et": "t", "te": "t", "en": "n", "ne": "n", "l": "l", "d": "d", "s": "s", "m": "m", "t": "t", "n": "n"}
_CONTRACCIONS = {("a", "el"): "al", ("a", "els"): "als", ("de", "el"): "del", ("de", "els"): "dels",
                 ("per", "el"): "pel", ("per", "els"): "pels", ("ca", "el"): "cal", ("ca", "els"): "cals"}
_RE_FARCIT = re.compile(r"^(?:e+h+m*|u+[hm]+|a+h+|h+m+|m{2,})$")


def _es_nombre(w: str, h: str) -> bool:
    """True when one side is a small number in digits and the other its Catalan word ("3" ~ "tres")."""
    if h.isdigit():
        return _NOMBRE_DE.get(w) == h
    return w.isdigit() and _NOMBRE_DE.get(h) == w


@lru_cache(maxsize=65536)
def _parell(w: str, h: str) -> int:
    """How `h` (heard) matches `w` (expected): 2 the same word, 1 close (spelling/dialect/ASR), 0 different."""
    if w == h or _es_nombre(w, h):
        return 2
    lw, lh = len(w), len(h)
    if lw >= 3 and lh >= 3 and lw <= 48 and lh <= 48:
        hs = frozenset(h)
        if (
            _so(w) == _so(h)
            or _so_catala(w) == _so_catala(h)
            or _es_variant_vocal_o_ny(w, h)
            or (
                -2 <= lw - lh <= 2
                and 8 * sum(1 for ch in w if ch in hs) >= 3 * (lw + lh)
                and SequenceMatcher(None, w, h).ratio() >= 0.75
            )
        ):
            return 1
    return 1 if _es_h_elidida(w, h) else 0


@lru_cache(maxsize=16384)
def _fusio(a: str, b: str) -> tuple[str, Optional[str]]:
    """Two heard tokens as one written word: plain concatenation and, if any, the Catalan elision/contraction."""
    contr = _CONTRACCIONS.get((a, b))
    if contr is None and a in _ELIDEIX and b[:1] in "aeiouh":
        contr = _ELIDEIX[a] + b
    return a + b, contr


def _sentits(sentit: str, exp: list[str]) -> list[str]:
    """Normalised heard tokens without hesitation fillers ("eh", "mmm") unless the sentence has them."""
    paraules = set(exp)
    out = [n for w in sentit.split() if (n := normalitza(w)) and (n in paraules or not _RE_FARCIT.match(n))]
    return out[:3 * len(exp) + 12]


def _es_incompleta(w: str, h: str) -> bool:
    """True when `h` is a clear truncated prefix of `w` (not a silent Catalan final consonant)."""
    if len(h) < 2 or len(w) < 4 or not w.startswith(h):
        return False
    if _es_variant_dialectal(w, h):
        return False
    return len(w) - len(h) >= 2


def _alinea_detall(exp: list[str], heard: list[str], *, viu: bool = False) -> tuple[list[str], list[Optional[tuple[int, int]]]]:
    """Ordered DP returning per-word marks and the consumed `(j_start, j_end)` slice in `heard`."""
    n, m = len(exp), len(heard)
    if not n or not m:
        return ["falta"] * n, [None] * n
    # fused[j]: (concatenation, contraction) of heard[j] + heard[j + 1]
    fused = [_fusio(heard[j], heard[j + 1]) for j in range(m - 1)]
    if not viu:
        steps = [bytearray(m) for _ in exp]
        nxt = after = [0] * (m + 1)
        for i in reversed(range(n)):
            w = exp[i]
            row = [0] * (m + 1)
            for j in reversed(range(m)):
                h = heard[j]
                best, op = (row[j + 1], 1) if row[j + 1] >= nxt[j] else (nxt[j], 0)
                score = (0, 2, 5)[_parell(w, h)]
                if score and score + nxt[j + 1] >= best:
                    best, op = score + nxt[j + 1], 2
                if j + 1 < m and w in fused[j] and 4 + nxt[j + 2] > best:
                    best, op = 4 + nxt[j + 2], 3
                if i + 1 < n and h == w + exp[i + 1] and 8 + after[j + 1] > best:
                    best, op = 8 + after[j + 1], 4
                row[j], steps[i][j] = best, op
            after, nxt = nxt, row
        marks = ["falta"] * n
        spans: list[Optional[tuple[int, int]]] = [None] * n
        i = j = 0
        while i < n and j < m:
            op = steps[i][j]
            if op == 2:
                marks[i] = "ok" if _parell(exp[i], heard[j]) == 2 else "aprox"
                spans[i] = (j, j + 1)
            elif op == 3:
                marks[i] = "ok" if exp[i] == fused[j][1] else "aprox"
                spans[i] = (j, j + 2)
            elif op == 4:
                marks[i] = "aprox"
                marks[i + 1] = "aprox"
                spans[i] = (j, j + 1)
                spans[i + 1] = (j, j + 1)
            i += (1, 0, 1, 1, 2)[op]
            j += (0, 1, 1, 2, 1)[op]
        return marks, spans

    steps2 = ([bytearray(m) for _ in exp], [bytearray(m) for _ in exp])
    nxt_g = nxt_c = after_c = [0] * (m + 1)
    for i in reversed(range(n)):
        w = exp[i]
        row_g, row_c = [0] * (m + 1), [0] * (m + 1)
        for j in reversed(range(m)):
            h = heard[j]
            score = (0, 4, 10)[_parell(w, h)]
            can_split = j + 1 < m and w in fused[j]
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
                row[j], steps2[cont][i][j] = best, op
        after_c, nxt_g, nxt_c = nxt_c, row_g, row_c
    marks = ["falta"] * n
    spans = [None] * n
    i = j = cont = 0
    while i < n and j < m:
        op = steps2[cont][i][j]
        if op == 2:
            marks[i] = "ok" if _parell(exp[i], heard[j]) == 2 else "aprox"
            spans[i] = (j, j + 1)
            cont = 1
        elif op == 3:
            marks[i] = "ok" if exp[i] == fused[j][1] else "aprox"
            spans[i] = (j, j + 2)
            cont = 1
        elif op == 4:
            marks[i] = "aprox"
            marks[i + 1] = "aprox"
            spans[i] = (j, j + 1)
            spans[i + 1] = (j, j + 1)
            cont = 1
        elif op == 0:
            cont = 0
        i += (1, 0, 1, 1, 2)[op]
        j += (0, 1, 1, 2, 1)[op]
    return marks, spans


def _classifica(
    words: list[str],
    exp: list[str],
    heard: list[str],
    marks: list[str],
    spans: list[Optional[tuple[int, int]]],
    *,
    viu: bool = False,
    acceptats: Optional[list[str]] = None,
) -> list[dict]:
    """Conservative transcript-based word classification for inclusive pronunciation practice.

    Maps each word to an internal `categoria` and one of four per-word visual states (`pendent`, `ok`, `aprox`,
    `incorrecta`; the fifth visual state is the single `actual` cursor). Uncertain words always map to `pendent`
    visually (`incert=True`) so ASR uncertainty is never shown as a user mistake.
    """
    n = len(exp)
    active_marks = acceptats if acceptats is not None else marks
    eff_spans: list[Optional[tuple[int, int]]] = [
        spans[k] if active_marks[k] in ("ok", "aprox") else None for k in range(n)
    ]
    confirmed = [k for k in range(n) if eff_spans[k] is not None]
    # Only a few short function words matched («el», «va», «per la») and no content word: noise or a hallucination
    # that happens to share them (12 Dec audit: a silent child saw «drac» marked wrong). Nothing is marked incorrect.
    weak_hallucination = (
        n >= 3
        and len(heard) >= 2
        and all(len(exp[k]) <= 2 or exp[k] in _FUNCIONALS for k in confirmed)
        and len(confirmed) <= max(1, n // 3)
    )

    if not confirmed or weak_hallucination:
        # Empty/silent or completely unaligned (hallucination/noise): never mark as incorrect.
        incert = bool(heard) or not viu
        cat = "incerta" if incert else "pendent"
        return [
            {"text": w, "categoria": cat, "estat_visual": "pendent", "incert": incert,
             "autocorregida": False, "repetida": False}
            for w in words
        ]

    out: list[dict] = []
    ci = 0
    n_conf = len(confirmed)
    for i in range(n):
        w = exp[i]
        m = active_marks[i]
        sp = eff_spans[i]
        while ci < n_conf and confirmed[ci] < i:
            ci += 1
        prev_m = confirmed[ci - 1] if ci > 0 else None
        next_ci = ci + 1 if ci < n_conf and confirmed[ci] == i else ci
        next_m = confirmed[next_ci] if next_ci < n_conf else None

        if sp is not None:
            j0, j1 = sp
            # Check unused heard tokens immediately before/after this match for repetition or self-correction.
            prev_end = eff_spans[prev_m][1] if prev_m is not None and eff_spans[prev_m] is not None else 0
            next_start = eff_spans[next_m][0] if next_m is not None and eff_spans[next_m] is not None else len(heard)
            # Only attribute preceding unused tokens to word `i` when there is no unmatched expected word between prev_m and i.
            contiguous_prev = (prev_m == i - 1) or (prev_m is None and i == 0)
            contiguous_next = (next_m == i + 1) or (next_m is None and i == n - 1)
            preceding = heard[prev_end:j0][-2:] if contiguous_prev and j0 > prev_end else []
            following = heard[j1:next_start][:2] if contiguous_next and next_start > j1 else []
            # Drop tokens in `preceding` that are actually a repetition of the previous expected word.
            if prev_m == i - 1 and preceding:
                prev_w = exp[prev_m]
                preceding = [u for u in preceding if not (u == prev_w or _es_variant_dialectal(prev_w, u))]
            repetida = any(u == w or _es_variant_dialectal(w, u) for u in preceding + following)
            autocorregida = False
            if not repetida and preceding:
                for u in preceding:
                    if (
                        (len(u) >= 2 and w.startswith(u) and len(u) < len(w))
                        or (len(u) >= 2 and SequenceMatcher(None, w, u).ratio() >= 0.45)
                        or (len(preceding) == 1 and m == "ok")
                    ):
                        autocorregida = True
                        break

            if m == "ok":
                cat = "autocorregida" if autocorregida else ("repetida" if repetida else "correcta")
                out.append({"text": words[i], "categoria": cat, "estat_visual": "ok", "incert": False,
                            "autocorregida": autocorregida, "repetida": repetida})
                continue

            # Approximate match: check if it is actually an incomplete word (e.g. "caste" for "castell").
            h_single = heard[j0] if j1 - j0 == 1 else None
            if h_single is not None and _es_incompleta(w, h_single):
                bounded = prev_m is not None and next_m is not None
                trailing_final = (not viu) and next_m is None and prev_m is not None and i == n - 1 and len(confirmed) >= 2
                if bounded or trailing_final:
                    out.append({"text": words[i], "categoria": "incompleta", "estat_visual": "incorrecta",
                                "incert": False, "autocorregida": False, "repetida": False})
                else:
                    out.append({"text": words[i], "categoria": "incerta", "estat_visual": "pendent",
                                "incert": True, "autocorregida": False, "repetida": False})
                continue

            if autocorregida:
                cat = "autocorregida"
            elif repetida:
                cat = "repetida"
            elif h_single is None or _es_variant_dialectal(w, h_single):
                cat = "aproximada"
            else:
                cat = "pronunciacio_possible"
            out.append({"text": words[i], "categoria": cat, "estat_visual": "aprox", "incert": False,
                        "autocorregida": autocorregida, "repetida": repetida})
            continue

        # Unmatched word: require reliable contextual evidence before marking incorrect.
        if prev_m is not None and next_m is not None:
            gap_len = next_m - prev_m - 1
            u_start = eff_spans[prev_m][1]
            u_end = eff_spans[next_m][0]
            unused = heard[u_start:u_end] if u_end >= u_start else []
            if gap_len <= 2:
                if unused:
                    u = unused[min(i - prev_m - 1, len(unused) - 1)]
                    cat = "incompleta" if _es_incompleta(w, u) else "substituida"
                else:
                    cat = "omesa"
                out.append({"text": words[i], "categoria": cat, "estat_visual": "incorrecta",
                            "incert": False, "autocorregida": False, "repetida": False})
            else:
                out.append({"text": words[i], "categoria": "incerta", "estat_visual": "pendent",
                            "incert": True, "autocorregida": False, "repetida": False})
        elif prev_m is None and next_m is not None:
            if next_m == 1 and len(confirmed) >= 2:
                unused = heard[:eff_spans[next_m][0]]
                if unused:
                    u = unused[-1]
                    cat = "incompleta" if _es_incompleta(w, u) else "substituida"
                else:
                    cat = "omesa"
                out.append({"text": words[i], "categoria": cat, "estat_visual": "incorrecta",
                            "incert": False, "autocorregida": False, "repetida": False})
            else:
                out.append({"text": words[i], "categoria": "incerta", "estat_visual": "pendent",
                            "incert": True, "autocorregida": False, "repetida": False})
        else:
            # Trailing word after last confirmed match.
            if viu:
                out.append({"text": words[i], "categoria": "pendent", "estat_visual": "pendent",
                            "incert": False, "autocorregida": False, "repetida": False})
            else:
                rem_exp = n - 1 - prev_m
                unused = heard[eff_spans[prev_m][1]:]
                if not unused:
                    # Reader paused or stopped early: never mark remaining words as incorrect.
                    out.append({"text": words[i], "categoria": "pendent", "estat_visual": "pendent",
                                "incert": False, "autocorregida": False, "repetida": False})
                elif rem_exp == 1 and len(confirmed) >= 2 and 1 <= len(unused) <= 2:
                    u = unused[0]
                    cat = "incompleta" if _es_incompleta(w, u) else "substituida"
                    out.append({"text": words[i], "categoria": cat, "estat_visual": "incorrecta",
                                "incert": False, "autocorregida": False, "repetida": False})
                else:
                    out.append({"text": words[i], "categoria": "incerta", "estat_visual": "pendent",
                                "incert": True, "autocorregida": False, "repetida": False})
    return out


def avalua_paraula(esperada: str, sentit: str) -> dict:
    """Evaluate a single-word practice retry (voluntary repetition after listening)."""
    exp = normalitza(esperada)
    heard = [n for w in sentit.split() if (n := normalitza(w))][:6]
    if not exp or not heard:
        return {"paraula": esperada, "categoria": "incerta", "estat_visual": "pendent",
                "incert": True, "corregida": False}
    if exp in heard:
        cat = "autocorregida" if len(heard) > 1 else "correcta"
        return {"paraula": esperada, "categoria": cat, "estat_visual": "ok",
                "incert": False, "corregida": True}
    joined = "".join(heard)
    if joined == exp or any(_es_variant_dialectal(exp, h) for h in heard):
        return {"paraula": esperada, "categoria": "aproximada", "estat_visual": "aprox",
                "incert": False, "corregida": True}
    if any(_es_incompleta(exp, h) for h in heard):
        return {"paraula": esperada, "categoria": "incompleta", "estat_visual": "incorrecta",
                "incert": False, "corregida": False}
    if any(min(len(exp), len(h)) >= 3 and abs(len(exp) - len(h)) <= 2
           and SequenceMatcher(None, exp, h).ratio() >= 0.75 for h in heard):
        return {"paraula": esperada, "categoria": "pronunciacio_possible", "estat_visual": "aprox",
                "incert": False, "corregida": False}
    if len(heard) <= 2:
        return {"paraula": esperada, "categoria": "substituida", "estat_visual": "incorrecta",
                "incert": False, "corregida": False}
    return {"paraula": esperada, "categoria": "incerta", "estat_visual": "pendent",
            "incert": True, "corregida": False}


def _alineats(exp: list[str], heard: list[str]) -> list[str]:
    """Ordered matches. Consume each token once, favour early matches for live previews."""
    return _alinea_detall(exp, heard, viu=False)[0]


def _fetes_valides(fetes: Optional[set[int] | list[int] | tuple[int, ...]], total: int) -> set[int]:
    if not fetes or total <= 0:
        return set()
    return {k for k in fetes if isinstance(k, int) and 0 <= k < total}


def _recupera(exp: list[str], heard: list[str], estat: list[str], spans: list, *, nomes_cua: bool) -> tuple[list[str], list]:
    """Missed words the child said again out of order (#445): each still-unused heard token can rescue one `falta`.

    `nomes_cua`: a whole-sentence reading only rescues content words said after the last matched word (a child who
    reaches the end and then says the skipped words); a targeted retry (only the missed words are expected) takes any
    unused token, short words only when heard exactly."""
    usats = {j for sp in spans if sp for j in range(sp[0], sp[1])}  # spans are half-open heard slices
    inici = max((sp[1] for sp in spans if sp), default=0) if nomes_cua else 0
    lliures = [j for j in range(inici, len(heard)) if j not in usats]
    if not lliures or "falta" not in estat:
        return estat, spans
    estat, spans = list(estat), list(spans)
    for k, e in enumerate(estat):
        if e != "falta":
            continue
        curta = len(exp[k]) < 3 or exp[k] in _FUNCIONALS
        if nomes_cua and curta:
            continue
        for j in lliures:
            p = _parell(exp[k], heard[j])
            if p == 2 or (p == 1 and not curta):
                estat[k], spans[k] = ("ok" if p == 2 else "aprox"), (j, j + 1)
                lliures.remove(j)
                break
    return estat, spans


def alinea(
    esperat: str,
    sentit: str,
    tolerancia: float = TOLERANCIA,
    suport: str = "estandard",
    fetes: Optional[set[int] | list[int] | tuple[int, ...]] = None,
) -> dict:
    pairs = [(w, n) for w in esperat.split() if (n := normalitza(w))]
    words = [w for w, _ in pairs]
    exp = [n for _, n in pairs]
    total = len(exp)
    fetes_set = _fetes_valides(fetes, total)
    if fetes_set:
        missing = [k for k in range(total) if k not in fetes_set]
        m_words = [words[k] for k in missing]
        m_exp = [exp[k] for k in missing]
        heard = _sentits(sentit, m_exp) if missing else []
        m_estat, m_spans = _alinea_detall(m_exp, heard, viu=False)
        m_estat, m_spans = _recupera(m_exp, heard, m_estat, m_spans, nomes_cua=False)
        m_cls = _classifica(m_words, m_exp, heard, m_estat, m_spans, viu=False) if missing else []
        estat = ["ok"] * total
        classificacio = [
            {"text": words[k], "categoria": "correcta", "estat_visual": "ok",
             "incert": False, "autocorregida": False, "repetida": False}
            for k in range(total)
        ]
        for pos, orig in enumerate(missing):
            estat[orig] = m_estat[pos]
            classificacio[orig] = m_cls[pos]
        encerts = sum(e != "falta" for e in estat)
        llegida = total > 0 and all(e != "falta" for e in estat)
        return {
            "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
            "classificacio": classificacio,
            "encerts": encerts,
            "total": total,
            "llegida": llegida, "assistida": False,
        }
    heard = _sentits(sentit, exp)
    estat, spans = _alinea_detall(exp, heard, viu=False)
    estat, spans = _recupera(exp, heard, estat, spans, nomes_cua=True)
    encerts = sum(e != "falta" for e in estat)
    ratio = encerts / total if total else 0
    llegida = total > 0 and ratio >= tolerancia
    limit = {"flexible": 2 / 3, "acompanyat": 0.5}.get(suport, 1)
    anchor = any(e == "ok" and len(w) >= 3 for w, e in zip(exp, estat))
    assistida = not llegida and encerts >= 2 and anchor and ratio >= limit
    classificacio = _classifica(words, exp, heard, estat, spans, viu=False)
    return {
        "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
        "classificacio": classificacio,
        "encerts": encerts,
        "total": total,
        "llegida": llegida, "assistida": assistida,
    }


def _alineats_viu(exp: list[str], heard: list[str]) -> list[str]:
    """Ordered live alignment: same word matching as `_alineats` with a contiguity bonus so nearby runs win."""
    return _alinea_detall(exp, heard, viu=True)[0]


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


def segueix(
    esperat: str,
    sentit: str,
    fetes: Optional[set[int] | list[int] | tuple[int, ...]] = None,
) -> dict:
    """Live follow-along: align what has been heard so far with the sentence.

    Anchors on the reliable contiguous prefix, allows short contextual skips (`escolta` on a 1-word skip between
    matches), recovers larger gaps only on convincing consecutive runs, and keeps uncertain/unmatched words `pendent`.
    When `fetes` is given (targeted retry of specific missed words), only the remaining words are aligned against
    `sentit` while already-confirmed positions stay `ok`.
    `actual` is the index of the word to read next (== total when the sentence is finished).
    """
    pairs = [(w, n) for w in esperat.split() if (n := normalitza(w))]
    words = [w for w, _ in pairs]
    exp = [n for _, n in pairs]
    total = len(exp)
    fetes_set = _fetes_valides(fetes, total)
    if fetes_set:
        missing = [k for k in range(total) if k not in fetes_set]
        m_words = [words[k] for k in missing]
        m_exp = [exp[k] for k in missing]
        heard = _sentits(sentit, m_exp) if missing else []
        m_marks, m_spans = _alinea_detall(m_exp, heard, viu=True)
        m_marks, m_spans = _recupera(m_exp, heard, m_marks, m_spans, nomes_cua=False)
        m_acc = [e if e in ("ok", "aprox") else "pendent" for e in m_marks]
        m_cls = _classifica(m_words, m_exp, heard, m_marks, m_spans, viu=True, acceptats=m_acc) if missing else []
        estat = ["ok"] * total
        classificacio = [
            {"text": words[k], "categoria": "correcta", "estat_visual": "ok",
             "incert": False, "autocorregida": False, "repetida": False}
            for k in range(total)
        ]
        for pos, orig in enumerate(missing):
            estat[orig] = m_acc[pos]
            classificacio[orig] = m_cls[pos]
        encerts = sum(e in ("ok", "aprox") for e in estat)
        actual = next((k for k, e in enumerate(estat) if e not in ("ok", "aprox")), total)
        acabada = bool(words) and actual >= total
        return {
            "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
            "classificacio": classificacio,
            "encerts": encerts,
            "total": total,
            "llegida": acabada,
            "assistida": False,
            "actual": actual,
            "acabada": acabada,
        }
    heard = _sentits(sentit, exp)
    marks, spans = _alinea_detall(exp, heard, viu=True)
    estat, last = _accepta_runs(exp, marks)
    if last >= 0:
        # Rescue skipped content words said after reaching a later word (mirrors `alinea`'s tail rescue, #445/#487)
        # without ever touching unread words after `last` or advancing `last` prematurely.
        prefix_marks = [estat[k] if estat[k] in ("ok", "aprox") else "falta" for k in range(last + 1)]
        prefix_spans = [spans[k] if estat[k] in ("ok", "aprox") else None for k in range(last + 1)]
        if "falta" in prefix_marks:
            rec_marks, rec_spans = _recupera(exp[:last + 1], heard, prefix_marks, prefix_spans, nomes_cua=True)
            for k in range(last + 1):
                if rec_marks[k] in ("ok", "aprox") and estat[k] not in ("ok", "aprox"):
                    estat[k] = rec_marks[k]
                    spans[k] = rec_spans[k]
    encerts = sum(e in ("ok", "aprox") for e in estat)
    llegida = total > 0 and (encerts / total) >= TOLERANCIA
    classificacio = _classifica(words, exp, heard, marks, spans, viu=True, acceptats=estat)
    return {
        "paraules": [{"text": w, "estat": e} for w, e in zip(words, estat)],
        "classificacio": classificacio,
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
