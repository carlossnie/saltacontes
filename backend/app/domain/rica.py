"""The full scene of a sentence (#153): what the rules or the model found, plus what Escriure first learnt to draw —
things beyond the catalogue as stickers (`dibuixos.extres`), stickers that act or are targets (`dibuixos.lliga`), and
size, colour, number, negation, time and weather (`atributs`). Shared by Escriure and every tale in Llegir, so a
sentence animates the same wherever a child meets it. Code only: nothing the sentence does not say is added."""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

from .atributs import atributs
from .cataleg import formes
from .dibuixos import extres, id_extra, lliga
from .escena import regles


MAX_EXTRES_CONTE = 3  # a tale's page stays readable: the catalogue characters first, a few things around them


@lru_cache(maxsize=1)
def _formes_personatge() -> dict[str, str]:
    """Normalised one-word form -> character id (built once: the catalogue has thousands of forms)."""
    return {k[0]: c[1] for k, cs in formes().items() if len(k) == 1 for c in cs if c[0] == "personatges"}


def enriqueix(e: Optional[dict], frase: str, anterior: Optional[dict], conte: bool = False) -> Optional[dict]:
    """`e` (a catalogue scene or None) with stickers, sticker actions and attributes; None if nothing is drawable.

    `conte=True` (a tale in Llegir, written by adults, longer sentences): only things with a picture (no word signs:
    those are for the child's own words in Escriure) and at most MAX_EXTRES_CONTE of them."""
    e = amb_extres(e, frase, anterior, nomes_emoji=conte)
    if conte and e and e.get("extres"):
        ex = [x for x in e["extres"] if x["emoji"]][:MAX_EXTRES_CONTE]
        e = {**e, "extres": ex} if ex else {k: v for k, v in e.items() if k != "extres"}
    e = sense_extres_orfes(atributs(frase, e or buida(frase)))
    if e and not (e["lloc"] or e["personatges"] or e.get("extres") or e.get("ambient")):
        return None  # nothing to draw («I llavors...»)
    return e


def buida(frase: str) -> dict:
    """A scene with nothing yet: what the sentence says about the sky («Era de nit.») may still fill it."""
    return {"text": frase[:300], "lloc": None, "personatges": [], "accions": []}


def sense_extres_orfes(e: Optional[dict]) -> Optional[dict]:
    """Drop actions whose `extra:` subject or target has no sticker in the scene (a model naming a word the sticker
    finder did not take as a thing)."""
    if not e:
        return e
    hi_son = {id_extra(x) for x in e.get("extres") or []}
    ok = lambda x: not (isinstance(x, str) and x.startswith("extra:")) or x in hi_son
    accions = [a if ok(a["desti"]) else {**a, "desti": None, "relacio": None} for a in e["accions"] if ok(a["qui"])]
    return {**e, "accions": accions}


def amb_extres(e: Optional[dict], frase: str, anterior: Optional[dict], nomes_emoji: bool = False) -> Optional[dict]:
    """Add what the sentence names beyond the catalogue (`domain.dibuixos.extres`): worn, held or on its own.
    A sentence with only such things still gets a scene; a worn thing's implicit wearer comes from the previous
    scene («Portava un barret.»)."""
    _, no = regles(frase)
    if not no:
        return e
    pers = [p["id"] for p in (e or {}).get("personatges", [])] or [p["id"] for p in (anterior or {}).get("personatges", [])]
    formes_pers = _formes_personatge()
    ex = extres(frase, no, pers, formes_pers, nomes_emoji=nomes_emoji)
    if not ex:
        return e
    e = dict(e) if e else {"text": frase[:300], "lloc": None, "personatges": [], "accions": []}
    ids = [p["id"] for p in e["personatges"]]
    for x in ex:
        if x["qui"] and x["qui"] not in ids:
            e["personatges"] = [*e["personatges"], {"id": x["qui"], "emocio": None}]
            ids.append(x["qui"])
    e["extres"] = ex
    return lliga(frase, e)
