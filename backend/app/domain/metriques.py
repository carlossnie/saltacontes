"""Classic literacy progress metrics for the teacher report (#181). Pure functions, no model.

Reading (curriculum-based measurement, CBM): oral reading fluency as words correct per minute (WCPM: words read
minus errors, per minute; the XTEC fluency dossiers use the same count), accuracy (correct / expected words) read as
the classic independent / instructional / frustration levels, the growth of WCPM per week (progress monitoring looks at
the slope, not one score), and comprehension split into literal and inferential questions.

Writing (CBM of written expression): total words written, sentences, mean sentence length, distinct words (lexical
variety), connectors (cohesion), and the share of sentences the app could animate (a rough proxy of a sentence being
well formed). Correct word sequences and spelling need a Catalan speller and grammar the app does not have: not
measured, and the report says so.

Benchmarks are the orientative end-of-year figures of the XTEC teacher training (Departament d'Educació): they guide,
they do not label a child, and the app's per-sentence timing is not a one-minute passage test.
"""
from __future__ import annotations

import time
from typing import Optional

from .text import frases, tokens

# Orientative WCPM at the end of each primary year (XTEC «Dificultats en l'aprenentatge de la lectura», mòdul 3;
# 5è-6è from the XTEC fluency dossier, Mallart 1994). Course ids as the teacher picks them.
BAREMS = {"1r": 40, "2n": 70, "3r": 100, "4t": 120, "5è": 140, "6è": 160}
CURSOS = tuple(BAREMS)

# Accuracy levels (Betts' reading levels, as used with running records): ≥ 97 % reads on their own, 90-96 % with
# support, < 90 % the text is too hard for now.
NIVELLS_PRECISIO = ((0.97, "autonom", "Llegeix sol"), (0.90, "amb_suport", "Amb suport"),
                    (0.0, "massa_dificil", "Text massa difícil"))

CONNECTORS = {
    "i", "pero", "perque", "llavors", "despres", "aleshores", "quan", "mentre", "finalment", "primer", "doncs",
    "tambe", "sino", "encara", "per", "aixi", "com", "si", "fins", "abans", "despres", "derepent", "mentrestant",
}

SETMANA_S = 7 * 24 * 3600


def nivell_precisio(precisio: Optional[float]) -> Optional[dict]:
    if precisio is None:
        return None
    for llindar, id_, text in NIVELLS_PRECISIO:
        if precisio >= llindar:
            return {"id": id_, "text": text}
    return None


def banda(ppm: Optional[float], curs: Optional[str]) -> Optional[dict]:
    """Where a WCPM sits against the orientative end-of-year figure of the class's course."""
    if ppm is None or curs not in BAREMS:
        return None
    ref = BAREMS[curs]
    if ppm >= ref:
        id_, text = "en_linia", "En línia amb el curs"
    elif ppm >= 0.8 * ref:
        id_, text = "a_prop", "A prop del referent"
    else:
        id_, text = "per_sota", "Per sota del referent"
    return {"id": id_, "text": text, "referent": ref, "curs": curs}


def pendent_setmanal(punts: list[tuple[float, float]]) -> Optional[float]:
    """Least-squares slope of (epoch seconds, WCPM), in WCPM per week; None with fewer than 4 points or under a day."""
    if len(punts) < 4:
        return None
    xs = [t for t, _ in punts]
    if max(xs) - min(xs) < 24 * 3600:
        return None
    n = len(punts)
    mx = sum(xs) / n
    my = sum(v for _, v in punts) / n
    den = sum((x - mx) ** 2 for x in xs)
    if not den:
        return None
    return round(sum((x - mx) * (v - my) for x, v in punts) / den * SETMANA_S, 1)


def mesures_escrit(text: str, frases_animades: int, paraules_no_enteses: int) -> dict:
    """Counts for one page a child wrote (never the text itself)."""
    fr = frases(text)
    paraules = [t for t in tokens(text) if t]
    diferents = len(set(paraules))
    return {
        "paraules": len(paraules),
        "frases": len(fr),
        "diferents": diferents,
        "connectors": sum(1 for p in paraules if p in CONNECTORS),
        "frases_animades": min(frases_animades, len(fr)),
        "no_enteses": paraules_no_enteses,
        "t": time.time(),
    }


def resum_escriptura(pagines: list[dict]) -> Optional[dict]:
    """Writing summary over the pages a child wrote."""
    if not pagines:
        return None
    paraules = sum(p["paraules"] for p in pagines)
    fr = sum(p["frases"] for p in pagines)
    return {
        "pagines": len(pagines),
        "paraules": paraules,
        "frases": fr,
        "longitud_frase": round(paraules / fr, 1) if fr else None,
        # mean per page: a longer text always has a lower type/token ratio, so pages are compared one by one
        "varietat": round(sum(p["diferents"] / p["paraules"] for p in pagines if p["paraules"]) / len(pagines), 2),
        "connectors": sum(p["connectors"] for p in pagines),
        "frases_animades": round(sum(p["frases_animades"] for p in pagines) / fr, 2) if fr else None,
        "paraules_no_enteses": sum(p["no_enteses"] for p in pagines),
    }
