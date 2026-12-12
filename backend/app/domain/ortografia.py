"""Kind spelling and grammar review of a child's sentences (Escriure).

`revisa_regles(text)` finds what rules can be sure of (no model): a capital at the start of a sentence, a full stop at
the end, the same word twice, double spaces, and a short list of common slips of children learning Catalan (missing
accents on frequent words, Spanish words, chat spellings). `valida_model(text, propostes)` keeps only the model's
corrections that are safe to show: the original really is in the text, the fix differs, short reasons.

Each correction: {"original", "correcte", "per_que", "tipus", "inici"?} with tipus in TIPUS; `inici` (rules only) is
the character offset of `original` in the text, so the page can fix exactly that place. Reasons are written for a child:
short, warm, never a score.
"""

from __future__ import annotations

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
    "musica": ("música", "accent", "«Música» porta accent a la u."),  # placeholder never used (kept out below)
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
    "dons": ("doncs", "ortografia", "«Doncs» acaba amb -ncs."),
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

    per_inici: dict[int, dict[str, Any]] = {}

    def afegeix(original: str, correcte: str, per_que: str, tipus: str, inici: int) -> None:
        clau = (original.lower(), correcte.lower())
        if clau in vistos or original == correcte or inici in per_inici:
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
    if final and PARAULA.search(final) and not re.search(r"[.!?…][\"»”')]*$", final):
        darrera = list(PARAULA.finditer(final))[-1]
        ja = per_inici.get(darrera.start())
        if ja:  # the last word already has a fix: add the full stop to it
            ja["correcte"] += "."
            ja["per_que"] += " I al final de la frase hi va un punt."
        else:
            afegeix(darrera.group(0), f"{darrera.group(0)}.", "Quan acaba una frase hi posem un punt.", "puntuacio", darrera.start())
    doble = re.search(r"(?<=\S)  +(?=\S)", text)
    if doble:
        afegeix(doble.group(0), " ", "Entre paraula i paraula n'hi ha prou amb un espai.", "puntuacio", doble.start())
    out.sort(key=lambda c: c["inici"])
    return out[:MAX_CORRECCIONS]


def valida_model(text: str, propostes: Any) -> list[dict[str, str]]:
    """The model's corrections that are safe to show (each original found in the text, a real change, short)."""
    if not isinstance(propostes, list):
        return []
    baix = text.lower()
    out, vistos = [], set()
    for p in propostes:
        if not isinstance(p, dict):
            continue
        original = str(p.get("original") or "").strip()
        correcte = str(p.get("correcte") or "").strip()
        per_que = " ".join(str(p.get("per_que") or "").split())[:160]
        tipus = p.get("tipus") if p.get("tipus") in TIPUS else "ortografia"
        if not original or not correcte or original == correcte or len(original) > 60 or len(correcte) > 80:
            continue
        if original.lower() not in baix or (original, correcte) in vistos:
            continue
        vistos.add((original, correcte))
        out.append({"original": original, "correcte": correcte, "per_que": per_que or "Així s'escriu en català.", "tipus": tipus})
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
