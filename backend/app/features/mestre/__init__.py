"""Mestre: the teacher's view of a class and of each child.

Per child: sentences and pages read, words correct per minute, accuracy, time, comprehension, words looked up, where
they get stuck, plus rule-based alerts and a next-step suggestion (no model: code reads the numbers). The teacher
keeps a roster (nicknames expected in the class) and a qualitative assessment per child (Catalan school scale
NA/AS/AN/AE and a note). Everything in memory only (domain.progres). API: docs/API.md#mestre.
"""

from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ...core.context import Context
from ...domain.metriques import BAREMS, CURSOS, banda
from ...domain.progres import PROGRES, Alumne

CRITERIS = ("fluidesa", "comprensio", "vocabulari", "autonomia")
NIVELLS = ("NA", "AS", "AN", "AE")  # no assolit, assolit satisfactori / notable / excel·lent
# function words: a missed «el» says little to the teacher, so word lists keep content words only
BUIDES = {"el", "la", "els", "les", "un", "una", "uns", "unes", "i", "a", "al", "als", "de", "del", "dels", "en", "que",
          "es", "va", "per", "amb", "hi", "ho", "li", "no", "ja", "mes", "més", "molt", "seu", "seva", "com"}


def _plenes(c: Counter, n: int) -> list[dict]:
    return [{"paraula": w, "n": k} for w, k in c.most_common() if w and w not in BUIDES][:n]


def alertes(r: dict) -> list[str]:
    """Kind, short flags for the teacher, from the numbers only (never shown to the child)."""
    if not r["intents"] and not r["paraules_consultades"]:
        return ["Sense lectures"]
    out = []
    if r["precisio"] is not None and r["intents"] >= 3 and r["precisio"] < 0.6:
        out.append("Coincidència baixa")
    if r["comprensio"] is not None and r["respostes"] >= 2 and r["comprensio"] < 0.5:
        out.append("Comprensió a reforçar")
    if r["avancos_assistits"] >= 3 and r["avancos_assistits"] * 2 >= r["intents"]:
        out.append("Molta ajuda")
    return out


def recomanacio(r: dict) -> str:
    """A next step for the teacher, rule-based."""
    p, c = r["precisio"], r["comprensio"]
    if not r["intents"]:
        return "Proposa-li un conte curt assignat perquè faci la primera lectura acompanyada."
    if r["intents"] < 4:
        return "Encara hi ha poques lectures: espera'n unes quantes més abans de treure conclusions."
    if p is not None and p >= 0.9 and (c is None or c >= 0.75):
        return "Llegeix amb seguretat: pot provar un conte del nivell següent."
    if p is not None and p < 0.6:
        return "Torna a contes més curts del seu nivell i feu lectura compartida de les paraules on s'encalla."
    if c is not None and c < 0.5:
        return "Després de cada pàgina, parleu del que ha passat: la comprensió encara va per darrere de la lectura."
    if len(r["paraules_consultades"]) >= 8:
        return "Consulta força paraules: treballeu el vocabulari del conte abans de llegir-lo."
    e = r.get("escriptura")
    if e and e["frases"] >= 4 and e["frases_animades"] is not None and e["frases_animades"] < 0.5:
        return "Quan escriu, poques frases es poden animar: practiqueu frases curtes amb qui fa què i on."
    if e and e["frases"] >= 4 and e["longitud_frase"] and e["longitud_frase"] < 4:
        return "Escriu frases molt curtes: proposa-li afegir on passa o com és el personatge."
    return "Va avançant bé: mantén el nivell i deixa-li triar contes que li agradin."


def _fila(nom: str, a: Alumne | None, llista: set[str], curs: str | None = None) -> dict:
    r = {"alumne": nom, **(a or Alumne()).resum()}
    r["a_la_llista"] = nom.lower() in llista
    r["fluidesa_banda"] = banda(r["ppm_global"], curs)
    r["alertes"] = alertes(r)
    return r


def _agrega(rs: list[dict], alumnes: dict[str, Alumne]) -> dict:
    """Class totals: sums, and the mean of the children's non-empty rates."""
    def mitjana(k):
        v = [x[k] for x in rs if x[k] is not None]
        return round(sum(v) / len(v), 2) if v else None
    dificils, consultades = Counter(), Counter()
    for a in alumnes.values():
        dificils.update(a.encallades)
        consultades.update(a.consultades)
    escriptors = [x["escriptura"] for x in rs if x.get("escriptura")]
    def tipus(k):
        v = [x["comprensio_tipus"][k] for x in rs if x["comprensio_tipus"][k] is not None]
        return round(sum(v) / len(v), 2) if v else None
    bandes = Counter(x["fluidesa_banda"]["id"] for x in rs if x.get("fluidesa_banda"))
    return {"alumnes": len(rs), "pagines_llegides": sum(x["pagines_llegides"] for x in rs),
            "comprensio_literal": tipus("literal"), "comprensio_inferencial": tipus("inferencia"),
            "fluidesa_bandes": dict(bandes),
            "escriptura": {"escriptors": len(escriptors), "paraules": sum(e["paraules"] for e in escriptors),
                           "frases": sum(e["frases"] for e in escriptors),
                           "longitud_frase": round(sum(e["longitud_frase"] or 0 for e in escriptors) / len(escriptors), 1)
                           if escriptors else None} if escriptors else None,
            "temps_s": round(sum(x["temps_s"] for x in rs), 1),
            "paraules_consultades": sum(len(x["paraules_consultades"]) for x in rs),
            "ppm_global": mitjana("ppm_global"), "precisio": mitjana("precisio"), "comprensio": mitjana("comprensio"),
            "actius": sum(1 for x in rs if x["intents"]),
            "amb_alertes": sum(1 for x in rs if x["alertes"] and x["intents"]),
            "paraules_dificils": _plenes(dificils, 10), "mes_consultades": _plenes(consultades, 10)}


class Assignacio(BaseModel):
    classe: str = "DEMO"
    contes: list[str]


class Llista(BaseModel):
    classe: str = "DEMO"
    alumnes: list[str]


class Curs(BaseModel):
    classe: str = "DEMO"
    curs: str = ""  # 1r…6è, or "" to clear


class Valoracio(BaseModel):
    classe: str = "DEMO"
    alumne: str
    criteris: dict[str, str] = Field(default_factory=dict)
    nota: str = ""


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/mestre/assignats")
    def assignats(classe: str = "DEMO"):
        return {"contes": PROGRES.assignats(classe)}

    @r.post("/api/mestre/assignats")
    def assigna(a: Assignacio):
        return {"contes": PROGRES.assigna(a.classe, a.contes[:50])}

    @r.get("/api/mestre/llista")
    def llista(classe: str = "DEMO"):
        return {"alumnes": PROGRES.llista(classe)}

    @r.post("/api/mestre/llista")
    def posa_llista(l: Llista):
        return {"alumnes": PROGRES.posa_llista(l.classe, l.alumnes[:60])}

    @r.get("/api/mestre/informe")
    def informe(classe: str = "DEMO"):
        alumnes = PROGRES.classe(classe)
        llista = {n.lower() for n in PROGRES.llista(classe)}
        vists = {n.lower() for n in alumnes}  # a roster name matches a child who typed it in any case
        noms = sorted([*alumnes, *(n for n in PROGRES.llista(classe) if n.lower() not in vists)], key=str.lower)
        curs = PROGRES.curs(classe)
        rs = [_fila(nom, alumnes.get(nom), llista, curs) for nom in noms]
        return {"classe": classe.strip().upper() or "DEMO", "curs": curs,
                "barem": {"curs": curs, "ppm": BAREMS.get(curs), "font": "XTEC, orientatiu (final de curs)"} if curs else None,
                "alumnes": rs, "classe_resum": _agrega(rs, alumnes)}

    @r.get("/api/mestre/curs")
    def curs_classe(classe: str = "DEMO"):
        return {"curs": PROGRES.curs(classe), "cursos": list(CURSOS), "barems": BAREMS}

    @r.post("/api/mestre/curs")
    def posa_curs(c: Curs):
        if c.curs and c.curs not in BAREMS:
            raise HTTPException(422, "Tria un curs de 1r a 6è.")
        return {"curs": PROGRES.posa_curs(c.classe, c.curs) or None}

    @r.get("/api/mestre/alumne")
    def alumne(alumne: str, classe: str = "DEMO"):
        nom = alumne.strip()[:40]
        a = PROGRES.classe(classe).get(nom)
        llista = {n.lower() for n in PROGRES.llista(classe)}
        if a is None and nom.lower() not in llista:
            raise HTTPException(404, "No hi ha cap lectura d'aquest nom.")
        fila = _fila(nom, a, llista, PROGRES.curs(classe))
        return {**fila, **(a or Alumne()).detall(), "encallades_freq": _plenes(a.encallades if a else Counter(), 12),
                "recomanacio": recomanacio(fila),
                "valoracio": PROGRES.valoracio(classe, nom) or {"criteris": {}, "nota": ""}}

    @r.post("/api/mestre/valoracio")
    def valora(v: Valoracio):
        nom = v.alumne.strip()[:40]
        if not nom:
            raise HTTPException(422, "Falta el nom de l'alumne.")
        criteris = {k: x for k, x in v.criteris.items() if k in CRITERIS and x in NIVELLS}
        return PROGRES.valora(v.classe, nom, {"criteris": criteris, "nota": v.nota.strip()[:1000]})

    return r
