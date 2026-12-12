"""Mestre: the teacher's view of a class and of each child.

Per child: sentences and pages read, words correct per minute, accuracy, time, comprehension, words looked up, where
they get stuck, plus rule-based alerts and a next-step suggestion (no model: code reads the numbers). The teacher
keeps a roster (nicknames expected in the class) and a qualitative assessment per child (Catalan school scale
NA/AS/AN/AE and a note). Everything in memory only (domain.progres). API: docs/API.md#mestre.
"""

from __future__ import annotations

from collections import Counter
from typing import Union
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ...core.context import Context
from ...domain import contes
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


def _fila(nom: str, a: Alumne | None, llista: set[str], curs: str | None = None, tasques: list[dict] | None = None,
          grup: str | None = None) -> dict:
    r = {"alumne": nom, **(a or Alumne()).resum()}
    r["a_la_llista"] = nom.lower() in llista
    r["fluidesa_banda"] = banda(r["ppm_global"], curs)
    r["grup"] = grup
    meves = [x for t in tasques or [] for x in t["alumnes"] if x["alumne"] == nom]
    r["tasques_pendents"] = sum(x["estat"] != "fet" for x in meves)
    r["tasques_endarrerides"] = sum(x["endarrerida"] for x in meves)
    r["alertes"] = alertes(r)
    if r["tasques_endarrerides"] and r["alertes"] != ["Sense lectures"]:
        r["alertes"].append("Tasca endarrerida")
    return r


def _noms(classe: str, alumnes: dict[str, Alumne]) -> list[str]:
    """Everyone in the class: children who used the app, plus roster names (matched in any case)."""
    vists = {n.lower() for n in alumnes}
    return sorted([*alumnes, *(n for n in PROGRES.llista(classe) if n.lower() not in vists)], key=str.lower)


def _estat_tasques(classe: str, alumnes: dict[str, Alumne], noms: list[str]) -> list[dict]:
    """Each homework with, per child it targets, whether the tale is done (every page read), started or pending."""
    grups = {n.lower(): g for n, g in PROGRES.grups(classe)["alumnes"].items()}
    avui = date.today().isoformat()
    pagines = {n: a.pagines_per_conte() for n, a in alumnes.items()}
    out = []
    for t in PROGRES.tasques(classe):
        c = contes.conte(t["conte"])
        total = len(c["pagines"]) if c else 0
        vencuda = bool(t["data"]) and t["data"] < avui
        files = []
        for n in noms:
            if t["grup"] and grups.get(n.lower()) != t["grup"]:
                continue
            a = alumnes.get(n)
            pag = pagines.get(n, {}).get(t["conte"], 0)
            tocat = a is not None and any(x["conte"] == t["conte"] for x in a.lectures)
            estat = "fet" if total and pag >= total else "en_curs" if tocat else "pendent"
            files.append({"alumne": n, "estat": estat, "pagines_llegides": pag,
                          "endarrerida": vencuda and estat != "fet"})
        out.append({**t, "titol": c["titol"] if c else t["conte"], "pagines": total, "vencuda": vencuda,
                    "alumnes": files, "fets": sum(x["estat"] == "fet" for x in files), "total": len(files)})
    return out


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


class ConteAssignat(BaseModel):
    id: str
    mode: str = "veu"  # the teacher's reading mode: "veu" aloud (word by word) or "lliure" on their own; else "veu"


class Assignacio(BaseModel):
    """New form `contes: [{id, mode}]`; the old form `contes: [id, …]` still works (mode "veu")."""
    classe: str = "DEMO"
    contes: list[Union[ConteAssignat, str]]

    def ids_i_modes(self) -> tuple[list[str], dict[str, str]]:
        ids, modes = [], {}
        for c in self.contes[:50]:
            i, m = (c, "veu") if isinstance(c, str) else (c.id, c.mode)
            ids.append(i)
            modes.setdefault(i, m)
        return ids, modes


class Llista(BaseModel):
    classe: str = "DEMO"
    alumnes: list[str]


class Curs(BaseModel):
    classe: str = "DEMO"
    curs: str = ""  # 1r…6è, or "" to clear


class Grups(BaseModel):
    classe: str = "DEMO"
    grups: list[str] = Field(default_factory=list)
    alumnes: dict[str, str] = Field(default_factory=dict)  # nickname -> group name


class NovaTasca(BaseModel):
    classe: str = "DEMO"
    conte: str
    grup: str = ""  # "" = the whole class
    data: str = ""  # due date, YYYY-MM-DD (optional)
    nota: str = ""  # a short instruction for the children


class Valoracio(BaseModel):
    classe: str = "DEMO"
    alumne: str
    criteris: dict[str, str] = Field(default_factory=dict)
    nota: str = ""


def router(ctx: Context) -> APIRouter:
    r = APIRouter()

    @r.get("/api/mestre/assignats")
    def assignats(classe: str = "DEMO"):
        return {"contes": PROGRES.assignats(classe), "modes": PROGRES.modes_assignats(classe)}

    @r.post("/api/mestre/assignats")
    def assigna(a: Assignacio):
        ids, modes = a.ids_i_modes()
        return {"contes": PROGRES.assigna(a.classe, ids, modes), "modes": PROGRES.modes_assignats(a.classe)}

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
        noms = _noms(classe, alumnes)
        curs = PROGRES.curs(classe)
        tasques = _estat_tasques(classe, alumnes, noms)
        rs = [_fila(nom, alumnes.get(nom), llista, curs, tasques, PROGRES.grup(classe, nom)) for nom in noms]
        return {"classe": classe.strip().upper()[:20] or "DEMO", "curs": curs, "grups": PROGRES.grups(classe)["grups"],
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
        alumnes = PROGRES.classe(classe)
        nom = next((n for n in alumnes if n.lower() == nom.lower()), nom)  # same child in any case
        a = alumnes.get(nom)
        llista = {n.lower() for n in PROGRES.llista(classe)}
        if a is None and nom.lower() not in llista:
            raise HTTPException(404, "No hi ha cap lectura d'aquest nom.")
        tasques = _estat_tasques(classe, alumnes, [nom])
        fila = _fila(nom, a, llista, PROGRES.curs(classe), tasques, PROGRES.grup(classe, nom))
        meves = [{"id": t["id"], "titol": t["titol"], "conte": t["conte"], "data": t["data"], "grup": t["grup"],
                  "pagines": t["pagines"], **x} for t in tasques for x in t["alumnes"]]
        return {**fila, **(a or Alumne()).detall(), "tasques": meves,
                "encallades_freq": _plenes(a.encallades if a else Counter(), 12),
                "recomanacio": recomanacio(fila),
                "valoracio": PROGRES.valoracio(classe, nom) or {"criteris": {}, "nota": ""}}

    @r.get("/api/mestre/grups")
    def grups(classe: str = "DEMO"):
        return PROGRES.grups(classe)

    @r.post("/api/mestre/grups")
    def posa_grups(g: Grups):
        return PROGRES.posa_grups(g.classe, g.grups, dict(list(g.alumnes.items())[:80]))

    @r.get("/api/mestre/tasques")
    def tasques(classe: str = "DEMO"):
        alumnes = PROGRES.classe(classe)
        return {"tasques": _estat_tasques(classe, alumnes, _noms(classe, alumnes))}

    @r.post("/api/mestre/tasques")
    def nova_tasca(t: NovaTasca):
        if not contes.conte(t.conte):
            raise HTTPException(404, "No trobo aquest conte.")
        if t.grup and t.grup not in PROGRES.grups(t.classe)["grups"]:
            raise HTTPException(422, "Aquest grup no existeix a la classe.")
        data = None
        if t.data.strip():
            try:  # strict YYYY-MM-DD: due dates compare as text, so «20261218» or «2026-W51» must not slip in
                data = date.fromisoformat(t.data.strip()).isoformat()
                if data != t.data.strip():
                    raise ValueError
            except ValueError:
                raise HTTPException(422, "La data ha de ser AAAA-MM-DD.") from None
        if t.conte not in PROGRES.assignats(t.classe):  # homework also shows first in the class library
            PROGRES.assigna(t.classe, [*PROGRES.assignats(t.classe), t.conte][-50:], PROGRES.modes_assignats(t.classe))
        nova = PROGRES.afegeix_tasca(t.classe, {"conte": t.conte, "grup": t.grup or None, "data": data,
                                                "nota": t.nota.strip()[:300]})
        alumnes = PROGRES.classe(t.classe)
        return {"tasca": next(x for x in _estat_tasques(t.classe, alumnes, _noms(t.classe, alumnes))
                              if x["id"] == nova["id"])}

    @r.delete("/api/mestre/tasques/{id_}")
    def esborra_tasca(id_: str, classe: str = "DEMO"):
        if not PROGRES.esborra_tasca(classe, id_):
            raise HTTPException(404, "Aquesta tasca ja no hi és.")
        return {"esborrada": id_}

    @r.post("/api/mestre/valoracio")
    def valora(v: Valoracio):
        nom = v.alumne.strip()[:40]
        if not nom:
            raise HTTPException(422, "Falta el nom de l'alumne.")
        criteris = {k: x for k, x in v.criteris.items() if k in CRITERIS and x in NIVELLS}
        return PROGRES.valora(v.classe, nom, {"criteris": criteris, "nota": v.nota.strip()[:1000]})

    return r
