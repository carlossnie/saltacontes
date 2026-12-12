"""Sound coverage of every book (#283), offline: which reader pages would play no effect at all.

  python scripts/so_cobertura.py [--abans] [--llista]

For every page of every book (curated + corpus) in Llegir, mirrors what the browser plays (comu/so_accions.js and
comu/escena.js): a page sounds when a character pops in, an action has a sound, or (since #283) through the soft page
cue the engine and the reader play on otherwise silent pages, including pages with no scene (`escena: null`, the cover
is shown). `--abans` measures the rules before #283 (no cue, the old action table). Exit 1 when any page is silent.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.domain import contes  # noqa: E402

JS = (ROOT / "frontend/comu/so_accions.js").read_text(encoding="utf-8")
ESCENA = (ROOT / "frontend/comu/escena.js").read_text(encoding="utf-8")


def taula(nom: str, text: str) -> dict[str, str]:
    cos = re.search(nom + r"\s*=\s*\{(.*?)\};", text, re.S).group(1)
    return dict(re.findall(r"(\w+):\s*\"([^\"]+)\"", cos))


SO_ACCIO = taula("SO_ACCIO", JS)
ICONES = set(taula("ICONES", ESCENA))
# the table before #283 (comu/so.js at 8853342)
SO_ACCIO_ABANS = set("""volar saltar pujar jugar baixar caure menjar nedar rentar pescar ballar cantar musica celebrar
abracar donar saludar dormir arribar caminar correr entrar sortir riure plorar empenyer agafar pensar buscar""".split())


def sona_accio(a: dict, abans: bool) -> bool:
    return bool(a.get("no")) or a.get("fa") in (SO_ACCIO_ABANS if abans else SO_ACCIO) or a.get("fa") in ICONES


def causa(escena: dict | None, presents: set[str], abans: bool) -> str | None:
    """Why this page would be silent, or None when it sounds."""
    if escena is None:
        return None if not abans else "sense escena (es mostra la portada)"
    nous = {p["id"] for p in escena.get("personatges", [])} - presents
    if nous or any(sona_accio(a, abans) for a in escena.get("accions", [])):
        return None
    if not abans:
        return None  # the page cue
    if not escena.get("accions"):
        return "cap acció i cap personatge nou"
    return "acció sense so: " + ", ".join(sorted({a["fa"] for a in escena["accions"]}))


def recorre(abans: bool):
    for r in contes.llista_tots():
        c = contes.conte(r["id"])
        presents: set[str] = set()
        lloc = None
        for n, p in enumerate(c.get("pagines", [])):
            e = p.get("escena")
            if e is not None and e.get("lloc") and e["lloc"] != lloc:
                presents, lloc = set(), e["lloc"]
            yield c, n, causa(e, presents, abans)
            if e is not None:
                presents |= {x["id"] for x in e.get("personatges", [])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--abans", action="store_true", help="rules before #283")
    ap.add_argument("--llista", action="store_true", help="list every affected book")
    a = ap.parse_args()
    pagines, muts, causes, llibres = 0, 0, Counter(), Counter()
    for c, _, k in recorre(a.abans):
        pagines += 1
        if k:
            muts += 1
            causes[k.split(":")[0]] += 1
            llibres[c["titol"]] += 1
    print(f"{'abans' if a.abans else 'ara'}: {muts}/{pagines} pàgines sense cap so, a {len(llibres)} llibres")
    for k, n in causes.most_common():
        print(f"  {n:5}  {k}")
    if a.llista:
        for t, n in llibres.most_common():
            print(f"  {n:4}  {t}")
    return 1 if muts else 0


if __name__ == "__main__":
    sys.exit(main())
