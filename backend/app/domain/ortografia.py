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


# ===========================================================================
# Kind spelling and grammar review (Escriure /api/escriure/revisa)
# ===========================================================================

"""Kind spelling and grammar review of a child's sentences (Escriure).

`revisa_regles(text)` finds what rules can be sure of (no model): a capital at the start of a sentence, a full stop at
the end, the same word twice, double spaces, and a short list of common slips of children learning Catalan (missing
accents on frequent words, Spanish words, chat spellings). `valida_model(text, propostes)` keeps only the model's
corrections that are safe to show: the original really is in the text, the fix differs, short reasons.

Each correction: {"original", "correcte", "per_que", "tipus", "inici"} with tipus in TIPUS; `inici` is the character
offset of `original` in the text, so the page can fix exactly that place. Corrections never overlap. Reasons are written for a child:
short, warm, never a score.
"""


import re
from typing import Any

TIPUS = ("ortografia", "accent", "majuscula", "puntuacio", "gramatica", "paraula")
MAX_CORRECCIONS = 6

# word (lowercase, as written) -> (correct form, why). Only words that are never right as written in Catalan.
PARAULES: dict[str, tuple[str, str, str]] = {  # (correct, tipus, why)
    # missing accents on everyday words
    "despres": ("després", "accent", "«Després» porta accent a la e."),
    "tambe": ("també", "accent", "«També» porta accent a la e."),
    "tambè": ("també", "accent", "A «també» l'accent mira cap a la dreta: é."),
    "perque": ("perquè", "accent", "«Perquè» porta accent a la e."),
    "aixo": ("això", "accent", "«Això» porta accent a la o."),
    "aixó": ("això", "accent", "A «això» l'accent mira cap a l'esquerra: ò."),
    "aqui": ("aquí", "accent", "«Aquí» porta accent a la i."),
    "alla": ("allà", "accent", "«Allà» porta accent a la a."),
    "dema": ("demà", "accent", "«Demà» porta accent a la a."),
    "ningu": ("ningú", "accent", "«Ningú» porta accent a la u."),
    "algu": ("algú", "accent", "«Algú» porta accent a la u."),
    "cami": ("camí", "accent", "«Camí» porta accent a la i."),
    "jardi": ("jardí", "accent", "«Jardí» porta accent a la i."),
    "mati": ("matí", "accent", "«Matí» porta accent a la i."),
    "lleo": ("lleó", "accent", "«Lleó» porta accent a la o."),
    "ratoli": ("ratolí", "accent", "«Ratolí» porta accent a la i."),
    "pingui": ("pingüí", "accent", "«Pingüí» porta dièresi a la u i accent a la i."),
    "pinguí": ("pingüí", "accent", "«Pingüí» porta dièresi a la u: ü."),
    "pastis": ("pastís", "accent", "«Pastís» porta accent a la i."),
    "nuvol": ("núvol", "accent", "«Núvol» porta accent a la u."),
    "musica": ("música", "accent", "«Música» porta accent a la u."),
    "pais": ("país", "accent", "«País» porta accent a la i."),
    "germa": ("germà", "accent", "«Germà» porta accent a la a."),
    "cosi": ("cosí", "accent", "«Cosí» porta accent a la i."),
    "princep": ("príncep", "accent", "«Príncep» porta accent a la i."),
    "esta": ("està", "accent", "Quan vol dir que algú està d'una manera, «està» porta accent."),
    "tambien": ("també", "paraula", "En català diem «també»."),
    # Spanish words children bring along
    "y": ("i", "paraula", "En català, per unir dues coses escrivim «i»."),
    "muy": ("molt", "paraula", "En català diem «molt»."),
    "con": ("amb", "paraula", "En català diem «amb»."),
    "pero": ("però", "accent", "«Però» porta accent a la o."),
    "luego": ("després", "paraula", "En català diem «després»."),
    "despues": ("després", "paraula", "En català diem «després», amb accent."),
    "cuando": ("quan", "paraula", "En català diem «quan»."),
    "perro": ("gos", "paraula", "En català diem «gos»."),
    "pajaro": ("ocell", "paraula", "En català diem «ocell»."),
    "pájaro": ("ocell", "paraula", "En català diem «ocell»."),
    "dragon": ("drac", "paraula", "En català diem «drac»."),
    "dragón": ("drac", "paraula", "En català diem «drac»."),
    "niña": ("nena", "paraula", "En català diem «nena»."),
    "niño": ("nen", "paraula", "En català diem «nen»."),
    "había": ("havia", "paraula", "En català escrivim «havia», sense accent."),
    "habia": ("havia", "ortografia", "«Havia» s'escriu amb v."),
    "avía": ("havia", "ortografia", "«Havia» comença amb h i s'escriu amb v."),
    # sounds written as they are heard
    "cuan": ("quan", "ortografia", "«Quan» s'escriu amb qu."),
    "cuant": ("quant", "ortografia", "«Quant» s'escriu amb qu."),
    "ke": ("que", "ortografia", "«Que» s'escriu amb qu."),
    "qe": ("que", "ortografia", "«Que» s'escriu amb qu i e."),
    "q": ("que", "ortografia", "Escriu la paraula sencera: «que»."),
    "xq": ("perquè", "ortografia", "Escriu la paraula sencera: «perquè»."),
    "voltros": ("vosaltres", "paraula", "Quan escrivim diem «vosaltres»."),
    "naltros": ("nosaltres", "paraula", "Quan escrivim diem «nosaltres»."),
}

PARAULA = re.compile(r"[\wÀ-ÿ·'’-]+", re.UNICODE)
FRASE = re.compile(r"[^.!?…\n]+[.!?…]*", re.UNICODE)


def _casa(model: str, original: str) -> str:
    """The fix with the original's capital (Y → I at the start of a sentence)."""
    return model[:1].upper() + model[1:] if original[:1].isupper() else model


def revisa_regles(text: str) -> list[dict[str, str]]:
    """Corrections rules are sure about, in text order, at most MAX_CORRECCIONS."""
    out: list[dict[str, str]] = []
    vistos: set[tuple[str, str]] = set()
    ocults: dict[int, tuple[str, str, str, str]] = {}  # fixes skipped as repeats: (original, correct, why, tipus)

    per_inici: dict[int, dict[str, Any]] = {}

    def solapa(inici: int, fi: int) -> bool:
        return any(inici < c["inici"] + len(c["original"]) and c["inici"] < fi for c in out)

    def afegeix(original: str, correcte: str, per_que: str, tipus: str, inici: int) -> None:
        clau = (original.lower(), correcte.lower())
        if original == correcte or inici in per_inici or solapa(inici, inici + len(original)):
            return
        if clau in vistos:  # the same slip again: one note is enough, but the full stop may still need it
            ocults[inici] = (original, correcte, per_que, tipus)
            return
        vistos.add(clau)
        c = {"original": original, "correcte": correcte, "per_que": per_que, "tipus": tipus, "inici": inici}
        per_inici[inici] = c
        out.append(c)

    for m in FRASE.finditer(text):
        if not PARAULA.search(m.group(0)):
            continue
        paraules = list(PARAULA.finditer(text, m.start(), m.end()))
        anterior = None
        for k, pm in enumerate(paraules):
            w, baix = pm.group(0), pm.group(0).lower()
            if baix in PARAULES:
                correcte, tipus, per_que = PARAULES[baix]
                correcte = _casa(correcte, w)
                if k == 0 and correcte[:1].islower():
                    correcte, per_que = correcte[:1].upper() + correcte[1:], f"{per_que} I comença la frase: majúscula."
                afegeix(w, correcte, per_que, tipus, pm.start())
            elif k == 0 and w[:1].islower():
                afegeix(w, w[:1].upper() + w[1:], "Les frases comencen amb majúscula.", "majuscula", pm.start())
            if anterior is not None and baix == anterior.group(0).lower() and len(baix) > 1 \
                    and text[anterior.end():pm.start()].strip() == "":
                afegeix(text[anterior.start():pm.end()], anterior.group(0), "Has escrit la mateixa paraula dues vegades.",
                        "gramatica", anterior.start())
            anterior = pm
    final = text.rstrip()
    if final and any(ch.isalpha() for ch in final) and not re.search(r"[.!?…][\"»”')]*$", final):
        darrera = list(PARAULA.finditer(final))[-1]
        fi = darrera.end()
        # a fix that already ends on the last word takes the full stop (even one that starts earlier: «gos gos»)
        ja = next((c for c in out if c["inici"] + len(c["original"]) == fi), None)
        if ja:
            ja["correcte"] += "."
            ja["per_que"] += " I al final de la frase hi va un punt."
        elif darrera.start() in ocults:  # a repeated slip on the last word: its fix with the full stop
            o, c, per_que, tipus = ocults[darrera.start()]
            afegeix(o, c + ".", per_que + " I al final de la frase hi va un punt.", tipus, darrera.start())
        else:
            afegeix(darrera.group(0), f"{darrera.group(0)}.", "Quan acaba una frase hi posem un punt.", "puntuacio", darrera.start())
    doble = re.search(r"(?<=\S)  +(?=\S)", text)
    if doble:
        afegeix(doble.group(0), " ", "Entre paraula i paraula n'hi ha prou amb un espai.", "puntuacio", doble.start())
    out.sort(key=lambda c: c["inici"])
    return out[:MAX_CORRECCIONS]


def _troba(text: str, original: str) -> int:
    """Offset of `original` in `text` as whole words (exact case first), or -1: never a piece of a longer word."""
    for flags in (0, re.IGNORECASE):
        for m in re.finditer(re.escape(original), text, flags):
            davant = text[m.start() - 1:m.start()] if m.start() else ""
            darrere = text[m.end():m.end() + 1]
            if (not (original[0].isalnum() and davant and (davant.isalnum() or davant in "'’·-"))
                    and not (original[-1].isalnum() and darrere and (darrere.isalnum() or darrere in "'’·-"))):
                return m.start()
    return -1


def valida_model(text: str, propostes: Any, ocupat: list[tuple[int, int]] | None = None) -> list[dict[str, Any]]:
    """The model's corrections that are safe to show: the original is really in the text (whole words, as written there,
    with its place in `inici`), the fix is a real, short, plain-text change, and it does not overlap another one
    (`ocupat` = spans already taken, e.g. by the rules)."""
    if not isinstance(propostes, list):
        return []
    out: list[dict[str, Any]] = []
    vistos: set[tuple[str, str]] = set()
    pres = list(ocupat or [])
    for p in propostes:
        if not isinstance(p, dict) or not isinstance(p.get("original"), str) or not isinstance(p.get("correcte"), str):
            continue
        original, correcte = p["original"].strip(), p["correcte"].strip()
        per_que = " ".join(str(p.get("per_que") or "").split())[:160]
        tipus = p.get("tipus") if p.get("tipus") in TIPUS else "ortografia"
        if not original or not correcte or len(original) > 60 or len(correcte) > 80:
            continue
        if any(ch in correcte + per_que for ch in "<>") or not all(ch.isprintable() for ch in correcte):
            continue  # markup or control characters never reach the child's sheet
        inici = _troba(text, original)
        if inici < 0:
            continue
        original = text[inici:inici + len(original)]  # as the child wrote it (the model may change the capital)
        if original[:1].isupper() and correcte[:1].islower():
            correcte = correcte[:1].upper() + correcte[1:]
        if original == correcte or (original, correcte) in vistos:
            continue
        fi = inici + len(original)
        if any(inici < b and a < fi for a, b in pres):
            continue
        vistos.add((original, correcte))
        pres.append((inici, fi))
        out.append({"original": original, "correcte": correcte, "per_que": per_que or "Així s'escriu en català.",
                    "tipus": tipus, "inici": inici})
        if len(out) >= MAX_CORRECCIONS:
            break
    return out


def missatge(correccions: list[dict[str, str]]) -> str:
    """What the boy says first: warm, and how many little things there are to look at."""
    n = len(correccions)
    if not n:
        return "Ho has escrit molt bé! No he trobat res per canviar."
    if n == 1:
        return "Molt bé! Només he vist una cosa petita per millorar:"
    return f"Molt bé! He vist {n} coses petites per millorar:"
