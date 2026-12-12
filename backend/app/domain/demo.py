"""Sample class for a demo server (`DEMO_SEED=1`): class DEMO with a roster, groups, homework and some reading,
game and answer history, so the teacher page has numbers, alerts and progress bars from the first minute.

Everything goes through the public `PROGRES` API; the nicknames are invented. It only fills an EMPTY class, so a
restart over saved data (`PERSIST=1`) never overwrites what a teacher changed.
"""
from __future__ import annotations

import datetime
import logging
import random
import time

from . import contes
from .alineacio import alinea
from .progres import PROGRES

log = logging.getLogger("demo")
CLASSE = "DEMO"
CURS = "3r"
ALUMNES = ("Aya", "Biel", "Carla", "Dani", "Emma", "Farid", "Gala", "Hugo")
GRUPS = ("Lectors", "Reforç")
# (nickname, group, tale, share of its sentences tried, share of words missed, assisted, comprehension hits/answers,
#  game rounds)  — tuned so the report shows a mix: confident, steady, struggling, helped and one with no reading
PERFILS = (
    ("Aya", "Lectors", ("drac-petit", "el-conill-i-el-llop", "el-gat-al-bosc"), 1.0, 0.04, 0, (5, 5), 3),
    ("Biel", "Lectors", ("drac-petit", "el-conill-i-el-llop"), 1.0, 0.10, 0, (4, 5), 2),
    ("Carla", "Lectors", ("drac-petit", "el-conill-i-el-llop"), 0.6, 0.12, 0, (3, 4), 2),
    ("Dani", "Reforç", ("drac-petit",), 1.0, 0.45, 0, (1, 4), 1),
    ("Emma", "Reforç", ("el-gat-al-bosc",), 1.0, 0.25, 4, (2, 3), 2),
    ("Farid", "Reforç", ("drac-petit",), 0.5, 0.20, 0, (2, 3), 1),
    ("Gala", None, ("el-conill-i-el-llop",), 1.0, 0.08, 0, (3, 3), 2),
)  # Hugo is on the roster but has not read yet: «Sense lectures»
JOCS = ("troba", "pont", "memory", "completa")


def _dia(dies: int) -> str:
    return (datetime.date.today() + datetime.timedelta(days=dies)).isoformat()


def _buida() -> bool:
    return not (PROGRES.llista(CLASSE) or PROGRES.classe(CLASSE) or PROGRES.tasques(CLASSE)
                or PROGRES.grups(CLASSE)["grups"] or PROGRES.assignats(CLASSE) or PROGRES.curs(CLASSE))


def _llegeix(nom: str, conte_id: str, fraccio: float, errors: float, assistit: bool, rng: random.Random) -> None:
    t = contes.conte(conte_id)
    if not t:
        return
    frases = t["frases"][: max(1, round(len(t["frases"]) * fraccio))]
    a = PROGRES.alumne(CLASSE, nom)
    for i, f in enumerate(frases):
        paraules = f["text"].split()
        sentit = " ".join(w for w in paraules if rng.random() >= errors) or paraules[0]
        res = alinea(f["text"], sentit)
        res["assistida"] = assistit and i % 2 == 0
        a.registra_lectura(conte_id, i, res, max(2.0, len(paraules) * rng.uniform(0.5, 0.9)))
        a.lectures[-1]["t"] = time.time() - rng.uniform(0.2, 6) * 86400  # spread over the last days (evolution chart)
    a.lectures.sort(key=lambda x: x["t"])
    a.darrera = a.lectures[-1]["t"]


def sembra() -> bool:
    """Fill class DEMO if it is empty; returns True when something was added."""
    if not _buida():
        return False
    rng = random.Random(2026)
    PROGRES.posa_llista(CLASSE, list(ALUMNES))
    PROGRES.posa_curs(CLASSE, CURS)
    PROGRES.posa_grups(CLASSE, list(GRUPS), {n: g for n, g, *_ in PERFILS if g})
    for nom, _g, contes_ids, fraccio, errors, ajuda, (bones, total), partides in PERFILS:
        for c in contes_ids:
            _llegeix(nom, c, fraccio, errors, bool(ajuda), rng)
        a = PROGRES.alumne(CLASSE, nom)
        for k in range(total):
            a.registra_resposta("literal" if k % 2 == 0 else "inferencia", k < bones)
        for k in range(partides):
            a.registra_joc(JOCS[k % len(JOCS)], 3 + k % 2, 4 + k % 3, [])
    ids = {c["id"] for c in contes.llista()}
    plan = (("drac-petit", "", _dia(-3), "Llegiu-lo en veu alta i feu els jocs."),  # past due, only some are done
            ("el-conill-i-el-llop", "", _dia(4), ""),  # half done
            ("el-peix-al-mar", "Reforç", _dia(10), "Amb calma: una pàgina cada dia."))  # new, nobody has started
    for conte, grup, data, nota in reversed(plan):
        if conte in ids:
            PROGRES.afegeix_tasca(CLASSE, {"conte": conte, "grup": grup or None, "data": data, "nota": nota})
    PROGRES.assigna(CLASSE, [c for c, *_ in plan if c in ids])
    log.info("Demo class %s filled with %d pupils", CLASSE, len(ALUMNES))
    return True
