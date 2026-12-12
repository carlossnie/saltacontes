"""Per-child progress, in memory only (privacy rule: nothing about a child is persisted).

Keyed by class code + nickname (children log in with a class code, no e-mail). Feeds hints, games and the teacher
report.
"""

from __future__ import annotations

import json
import time
import uuid
from collections import Counter
from dataclasses import dataclass, field, fields
from statistics import median
from threading import Lock
from typing import Optional

from . import contes
from .alineacio import ppm
from .metriques import nivell_precisio, pendent_setmanal, resum_escriptura


@dataclass
class Alumne:
    llengua: str = "es"  # home language (profile)
    accent: str = "central"  # Catalan accent (profile): central, balear, nord-occidental, valencia
    lectures: list[dict] = field(default_factory=list)  # {conte, frase, encerts, total, llegida, ppm}
    intents: set[tuple[str, int]] = field(default_factory=set)  # sentences tried at least once
    pistes: Counter = field(default_factory=Counter)  # hints used per tale
    consultades: list[str] = field(default_factory=list)  # words looked up, first time order
    respostes: list[bool] = field(default_factory=list)  # comprehension answers
    darrera: Optional[float] = None  # epoch of the last activity (reading, hint or answer)
    encallades: Counter = field(default_factory=Counter)  # words missed while reading
    # Educational observations (never clinical diagnosis; uncertain events kept separate from discrepancies).
    obs_directes: int = 0
    obs_aproximades: int = 0
    obs_substitucions: int = 0
    obs_omissions: int = 0
    obs_incompletes: int = 0
    obs_autocorreccions: int = 0
    obs_incerts: int = 0
    practicar: Counter = field(default_factory=Counter)  # expected words frequently needing practice (never raw transcripts)
    corregides_escoltant: list[str] = field(default_factory=list)  # expected words corrected after listening
    respostes_tipus: list[tuple[str, bool]] = field(default_factory=list)  # (literal|inferencia, correct)
    escrits: dict[str, dict] = field(default_factory=dict)  # Escriure page id -> counts (never the text), #181
    jocs: dict[str, dict] = field(default_factory=dict)  # game -> {partides, encerts, intents}, #203
    practicades: Counter = field(default_factory=Counter)  # game-vocabulary words practised

    def registra_joc(self, joc: str, encerts: int, intents: int, paraules: list[str]) -> None:
        j = self.jocs.setdefault(joc, {"partides": 0, "encerts": 0, "intents": 0})
        j["partides"] += 1
        j["encerts"] += encerts
        j["intents"] += intents
        self.practicades.update(paraules)
        self.darrera = time.time()

    def registra_resposta(self, tipus: str, ok: bool) -> None:
        self.respostes.append(ok)
        self.respostes_tipus.append((tipus, ok))
        self.darrera = time.time()

    def registra_escrit(self, pagina: str, mesures: dict) -> None:
        """Latest counts of one Escriure page (the page is sent again as it grows: the last version counts)."""
        if len(self.escrits) >= 200 and pagina not in self.escrits:
            return
        self.escrits[pagina[:40]] = mesures
        self.darrera = time.time()

    def comprensio_per_tipus(self) -> dict:
        out = {}
        for tipus in ("literal", "inferencia"):
            v = [ok for t, ok in self.respostes_tipus if t == tipus]
            out[tipus] = round(sum(v) / len(v), 2) if v else None
        return out

    def creixement(self) -> Optional[float]:
        """WCPM growth per week over the reading attempts (progress monitoring slope)."""
        return pendent_setmanal([(x["t"], x["ppm"]) for x in self.lectures if x.get("ppm") and x.get("t")])

    def registra_lectura(self, conte: str, frase: int, res: dict, durada_s: Optional[float]) -> Optional[float]:
        v = ppm(res["encerts"], durada_s)
        self.lectures.append({"conte": conte, "frase": frase, "encerts": res["encerts"], "total": res["total"],
                              "llegida": res["llegida"], "assistida": res.get("assistida", False),
                              "aprox": sum(p["estat"] == "aprox" for p in res["paraules"]), "ppm": v, "durada": durada_s or 0.0, "t": time.time()})
        self.intents.add((conte, frase))
        self.encallades.update(p["text"].strip(".,;:!?«»").lower() for p in res["paraules"] if p["estat"] == "falta")
        self.darrera = time.time()
        for c in res.get("classificacio", []):
            cat = c.get("categoria")
            w = c.get("text", "").strip(".,;:!?«»").lower()
            if c.get("incert"):
                self.obs_incerts += 1
            elif cat in ("correcta", "repetida", "autocorregida"):
                self.obs_directes += 1
                if c.get("autocorregida") or cat == "autocorregida":
                    self.obs_autocorreccions += 1
            elif cat in ("aproximada", "pronunciacio_possible"):
                self.obs_aproximades += 1
                if cat == "pronunciacio_possible" and w:
                    self.practicar[w] += 1
            elif cat == "substituida":
                self.obs_substitucions += 1
                if w:
                    self.practicar[w] += 1
            elif cat == "omesa":
                self.obs_omissions += 1
                if w:
                    self.practicar[w] += 1
            elif cat == "incompleta":
                self.obs_incompletes += 1
                if w:
                    self.practicar[w] += 1
        return v

    def registra_practica(self, paraula: str, *, corregida: bool, escoltada: bool, incert: bool) -> None:
        """Record voluntary single-word practice outcome (expected word only, memory only)."""
        w = paraula.strip(".,;:!?«»").lower()
        if incert:
            self.obs_incerts += 1
            return
        if corregida:
            self.obs_autocorreccions += 1
            if escoltada and w and w not in self.corregides_escoltant:
                self.corregides_escoltant.append(w)
        elif w:
            self.practicar[w] += 1

    def consulta(self, paraula: str) -> None:
        self.darrera = time.time()
        if paraula not in self.consultades:
            self.consultades.append(paraula)

    def pagines_per_conte(self) -> dict[str, int]:
        """Per tale, the pages whose sentences were all read, counted once."""
        fets = {(x["conte"], x["frase"]) for x in self.lectures if x["llegida"]}
        n = {}
        for id_ in {c for c, _ in fets}:
            t = contes.conte(id_)
            n[id_] = sum(all((id_, i) in fets for i in p["frases"]) for p in t["pagines"]) if t else 0
        return n

    def pagines_llegides(self) -> int:
        """Pages whose sentences were all read (per tale), counted once."""
        return sum(self.pagines_per_conte().values())

    def resum(self) -> dict:
        encerts = sum(x["encerts"] for x in self.lectures)
        total = sum(x["total"] for x in self.lectures)
        temps = sum(x["durada"] for x in self.lectures)
        vs = [x["ppm"] for x in self.lectures if x["ppm"]]
        return {
            "frases_llegides": len({(x["conte"], x["frase"]) for x in self.lectures if x["llegida"]}),
            "intents": len(self.lectures),
            "avancos_assistits": sum(x["assistida"] for x in self.lectures),
            "paraules_aproximades": sum(x["aprox"] for x in self.lectures),
            "ppm": round(median(vs), 1) if vs else None,
            "precisio": round(encerts / total, 2) if total else None,
            "ppm_global": ppm(encerts, temps),
            "temps_s": round(temps, 1),
            "pagines_llegides": self.pagines_llegides(),
            "paraules_encertades": encerts,
            "comprensio": round(sum(self.respostes) / len(self.respostes), 2) if self.respostes else None,
            "comprensio_tipus": self.comprensio_per_tipus(),
            "nivell_precisio": nivell_precisio(round(encerts / total, 2) if total else None),
            "creixement_setmanal": self.creixement(),
            "escriptura": resum_escriptura(list(self.escrits.values())),
            "jocs": {k: dict(v) for k, v in self.jocs.items()},
            "paraules_practicades": [w for w, _ in self.practicades.most_common(10)],
            "paraules_consultades": list(self.consultades),
            "encallades": [w for w, _ in self.encallades.most_common(5)],
            "pistes": sum(self.pistes.values()),
            "respostes": len(self.respostes),
            "darrera_activitat": round(self.darrera) if self.darrera else None,
            "observacions": {
                "coincidencies_directes": self.obs_directes,
                "coincidencies_aproximades": self.obs_aproximades,
                "possibles_substitucions": self.obs_substitucions,
                "possibles_omissions": self.obs_omissions,
                "paraules_incompletes": self.obs_incompletes,
                "autocorreccions": self.obs_autocorreccions,
                "paraules_a_practicar": [w for w, _ in self.practicar.most_common(5)],
                "corregides_despres_escoltar": list(self.corregides_escoltant),
                "reconeixements_incerts": self.obs_incerts,
                "avancos_assistits": sum(x["assistida"] for x in self.lectures),
            },
        }

    def detall(self) -> dict:
        """One child's evolution for the teacher: per tale, attempt by attempt, and the words that resist."""
        per_conte: dict[str, dict] = {}
        for x in self.lectures:
            c = per_conte.setdefault(x["conte"], {"intents": 0, "encerts": 0, "total": 0, "t": 0.0})
            c["intents"] += 1
            c["encerts"] += x["encerts"]
            c["total"] += x["total"]
            c["t"] = max(c["t"], x.get("t", 0.0))
        pagines = self.pagines_per_conte()
        llegits = []
        for id_, c in sorted(per_conte.items(), key=lambda kv: -kv[1]["t"]):
            t = contes.conte(id_)
            llegits.append({"id": id_, "titol": t["titol"] if t else id_, "nivell": (t or {}).get("nivell"),
                            "pagines_llegides": pagines.get(id_, 0), "pagines": len(t["pagines"]) if t else 0,
                            "intents": c["intents"], "precisio": round(c["encerts"] / c["total"], 2) if c["total"] else None})
        evolucio = [{"precisio": round(x["encerts"] / x["total"], 2) if x["total"] else None, "ppm": x["ppm"],
                     "t": round(x["t"]) if x.get("t") else None}
                    for x in self.lectures[-40:]]
        prec = [e["precisio"] for e in evolucio if e["precisio"] is not None]
        meitat = len(prec) // 2
        tendencia = None
        if meitat >= 2:
            abans, ara = sum(prec[:meitat]) / meitat, sum(prec[meitat:]) / (len(prec) - meitat)
            tendencia = {"abans": round(abans, 2), "ara": round(ara, 2), "canvi": round(ara - abans, 2)}
        escrits = [{k: (round(v) if k == "t" else v) for k, v in p.items()}
                   for p in sorted(self.escrits.values(), key=lambda p: p["t"])][-20:]
        return {"contes": llegits, "evolucio": evolucio, "tendencia": tendencia, "escrits": escrits,
                "encerts_comprensio": sum(self.respostes)}


def _alumne_a_json(a: Alumne) -> dict:
    out = {}
    for f in fields(a):
        v = getattr(a, f.name)
        if isinstance(v, Counter):
            v = dict(v)
        elif isinstance(v, set):
            v = sorted([list(x) for x in v])
        elif isinstance(v, list):
            v = [list(x) if isinstance(x, tuple) else x for x in v]
        out[f.name] = v
    return out


def _alumne_de_json(d: dict) -> Alumne:
    a = Alumne()
    for f in fields(a):
        if f.name not in d:
            continue
        v, base = d[f.name], getattr(a, f.name)
        if isinstance(base, Counter):
            v = Counter(v)
        elif isinstance(base, set):
            v = {tuple(x) for x in v}
        elif f.name == "respostes_tipus":
            v = [tuple(x) for x in v]
        setattr(a, f.name, v)
    return a


MODES = ("veu", "lliure")  # reading modes a teacher can set per assigned tale: aloud / on their own
MAX_CLASSES = 500  # teacher settings kept per class code; the oldest class is forgotten past this (memory bound)
MAX_VALORACIONS = 5000  # teacher assessments kept, all classes together


def _fita(d: dict, clau, maxim: int) -> None:
    """Make room for a new key: drop the oldest entries so `d` never grows past `maxim` (call under the lock)."""
    if clau not in d:
        while len(d) >= maxim:
            del d[next(iter(d))]


class Progres:
    def __init__(self) -> None:
        self._d: dict[tuple[str, str], Alumne] = {}
        self._assignats: dict[str, list[str]] = {}  # class code -> tale ids the teacher assigned
        self._modes: dict[str, dict[str, str]] = {}  # class code -> tale id -> reading mode ("veu" | "lliure")
        self._llistes: dict[str, list[str]] = {}  # class code -> nicknames the teacher expects (roster)
        self._valoracions: dict[tuple[str, str], dict] = {}  # (class, nickname) -> teacher's assessment
        self._cursos: dict[str, str] = {}  # class code -> school year (1r…6è), for the orientative benchmarks
        self._grups: dict[str, dict] = {}  # class code -> {"grups": [name, …], "alumnes": {nickname: group}}
        self._tasques: dict[str, list[dict]] = {}  # class code -> homework: a tale for the class or a group, due date
        self._lock = Lock()

    @staticmethod
    def _clau(classe: str, alumne: str) -> tuple[str, str]:
        return (classe.strip().upper()[:20] or "DEMO", " ".join(alumne.split())[:40] or "anonim")

    def _existent(self, classe: str, alumne: str) -> tuple[str, str]:
        """The key of this child's record: «Aya», «aya» and « AYA » are the same child (a 6-year-old types their name
        differently each day; the first spelling stays as shown). Call with the lock held."""
        k = self._clau(classe, alumne)
        if k in self._d:
            return k
        nom = k[1].casefold()
        return next((x for x in self._d if x[0] == k[0] and x[1].casefold() == nom), k)

    def alumne(self, classe: str, alumne: str) -> Alumne:
        with self._lock:
            return self._d.setdefault(self._existent(classe, alumne), Alumne())

    def busca(self, classe: str, alumne: str) -> Optional[Alumne]:
        """The pupil's record if it exists; never creates one (read-only views must not add pupils)."""
        with self._lock:
            return self._d.get(self._existent(classe, alumne))

    def registra_lectura(self, classe: str, alumne: str, conte: str, frase: int, res: dict,
                         durada_s: Optional[float]) -> Optional[float]:
        """Record one reading attempt (`res` = `alinea` result); returns words correct per minute."""
        return self.alumne(classe, alumne).registra_lectura(conte, frase, res, durada_s)

    def classe(self, classe: str) -> dict[str, Alumne]:
        c = self._clau(classe, "x")[0]
        with self._lock:
            return {k[1]: v for k, v in self._d.items() if k[0] == c}

    def assigna(self, classe: str, ids: list[str], modes: Optional[dict[str, str]] = None) -> list[str]:
        """Replace the tales assigned to a class (unknown ids dropped, order kept); returns the stored list.

        `modes` maps a tale id to the reading mode the teacher wants ("veu" aloud, "lliure" on their own); a tale
        without a valid mode reads aloud ("veu"), as before modes existed."""
        c = self._clau(classe, "x")[0]
        ok = [i for i in dict.fromkeys(ids) if contes.conte(i)]
        modes = modes or {}
        with self._lock:
            _fita(self._assignats, c, MAX_CLASSES)
            _fita(self._modes, c, MAX_CLASSES)
            self._assignats[c] = ok
            self._modes[c] = {i: modes.get(i) if modes.get(i) in MODES else "veu" for i in ok}
        return list(ok)

    def assignats(self, classe: str) -> list[str]:
        with self._lock:
            return list(self._assignats.get(self._clau(classe, "x")[0], []))

    def modes_assignats(self, classe: str) -> dict[str, str]:
        """Tale id -> the teacher's reading mode ("veu" | "lliure") for every tale assigned to the class."""
        with self._lock:
            return dict(self._modes.get(self._clau(classe, "x")[0], {}))

    def posa_llista(self, classe: str, noms: list[str]) -> list[str]:
        """Replace the class roster (nicknames, trimmed, no duplicates, ≤ 60); returns the stored list."""
        c = self._clau(classe, "x")[0]
        ok = [n for n in dict.fromkeys(self._clau(c, n)[1] for n in noms if n.strip())][:60]
        with self._lock:
            _fita(self._llistes, c, MAX_CLASSES)
            self._llistes[c] = ok
        return list(ok)

    def llista(self, classe: str) -> list[str]:
        with self._lock:
            return list(self._llistes.get(self._clau(classe, "x")[0], []))

    def valora(self, classe: str, alumne: str, valoracio: dict) -> dict:
        clau = self._clau(classe, alumne)
        with self._lock:
            _fita(self._valoracions, clau, MAX_VALORACIONS)
            self._valoracions[clau] = valoracio
        return dict(valoracio)

    def valoracio(self, classe: str, alumne: str) -> Optional[dict]:
        with self._lock:
            v = self._valoracions.get(self._clau(classe, alumne))
            return dict(v) if v else None

    def posa_curs(self, classe: str, curs: str) -> str:
        c = self._clau(classe, "x")[0]
        with self._lock:
            if curs:
                _fita(self._cursos, c, MAX_CLASSES)
                self._cursos[c] = curs
            else:
                self._cursos.pop(c, None)
        return curs

    def curs(self, classe: str) -> Optional[str]:
        with self._lock:
            return self._cursos.get(self._clau(classe, "x")[0])

    def posa_grups(self, classe: str, grups: list[str], alumnes: dict[str, str]) -> dict:
        """Replace the class's groups (≤ 8 names) and who is in each (unknown groups dropped)."""
        c = self._clau(classe, "x")[0]
        noms = [g for g in dict.fromkeys(g.strip()[:30] for g in grups) if g][:8]
        membres = {self._clau(c, n)[1]: g.strip()[:30] for n, g in alumnes.items() if n.strip() and g.strip()[:30] in noms}
        with self._lock:
            _fita(self._grups, c, MAX_CLASSES)
            self._grups[c] = {"grups": noms, "alumnes": membres}
        return {"grups": list(noms), "alumnes": dict(membres)}

    def grups(self, classe: str) -> dict:
        with self._lock:
            g = self._grups.get(self._clau(classe, "x")[0], {"grups": [], "alumnes": {}})
            return {"grups": list(g["grups"]), "alumnes": dict(g["alumnes"])}

    def grup(self, classe: str, alumne: str) -> Optional[str]:
        """The child's group, matching the nickname in any case."""
        nom = self._clau(classe, alumne)[1].lower()
        return next((g for n, g in self.grups(classe)["alumnes"].items() if n.lower() == nom), None)

    def afegeix_tasca(self, classe: str, tasca: dict) -> dict:
        c = self._clau(classe, "x")[0]
        with self._lock:
            _fita(self._tasques, c, MAX_CLASSES)
            ll = self._tasques.setdefault(c, [])
            t = {**tasca, "id": uuid.uuid4().hex[:10], "creada": round(time.time()),
                 "classroom": None}
            ll.insert(0, t)
            del ll[60:]
            return dict(t)

    def tasques(self, classe: str) -> list[dict]:
        with self._lock:
            return [dict(t) for t in self._tasques.get(self._clau(classe, "x")[0], [])]

    def actualitza_tasca(self, classe: str, id_: str, **canvis) -> Optional[dict]:
        with self._lock:
            for t in self._tasques.get(self._clau(classe, "x")[0], []):
                if t["id"] == id_:
                    t.update(canvis)
                    return dict(t)
        return None

    def esborra_tasca(self, classe: str, id_: str) -> bool:
        c = self._clau(classe, "x")[0]
        with self._lock:
            ll = self._tasques.get(c)
            if not ll:  # an unknown class code must not leave an empty entry behind
                return False
            n = len(ll)
            self._tasques[c] = [t for t in ll if t["id"] != id_]
            return len(self._tasques[c]) < n

    def codis(self) -> set[str]:
        """Every class code that already holds teacher data or children's records (to avoid reusing one)."""
        with self._lock:
            tots = {c for c, _ in self._d} | {c for c, _ in self._valoracions}
            for d in (self._assignats, self._llistes, self._cursos, self._grups, self._tasques):
                tots |= set(d)
            return tots

    # ---- optional demo persistence (core/persist.py): plain JSON, never audio or raw text ----
    def instantania(self, progres: bool = False) -> dict:
        """Teacher data as JSON-able data; the children's own records only when `progres` is True."""
        with self._lock:
            out = {"assignats": {k: list(v) for k, v in self._assignats.items()},
                   "modes": {k: dict(v) for k, v in self._modes.items()},
                   "llistes": {k: list(v) for k, v in self._llistes.items()},
                   "valoracions": [[c, n, dict(v)] for (c, n), v in self._valoracions.items()],
                   "cursos": dict(self._cursos),
                   "grups": {k: {"grups": list(v["grups"]), "alumnes": dict(v["alumnes"])} for k, v in self._grups.items()},
                   "tasques": {k: [dict(t) for t in v] for k, v in self._tasques.items()}}
            if progres:
                out["alumnes"] = [[c, n, _alumne_a_json(a)] for (c, n), a in self._d.items()]
            return json.loads(json.dumps(out))

    def restaura(self, dades: dict) -> None:
        """Load what `instantania` produced (merging over what is there); malformed parts are skipped."""
        if not isinstance(dades, dict):
            return
        with self._lock:
            for nom, desti in (("assignats", self._assignats), ("modes", self._modes), ("llistes", self._llistes),
                               ("cursos", self._cursos), ("grups", self._grups), ("tasques", self._tasques)):
                if isinstance(dades.get(nom), dict):
                    desti.update(dades[nom])
            for c, n, v in dades.get("valoracions") or []:
                self._valoracions[(c, n)] = v
            for c, n, a in dades.get("alumnes") or []:
                self._d[(c, n)] = _alumne_de_json(a)

    def esborra(self) -> None:
        with self._lock:
            self._grups.clear()
            self._tasques.clear()
            self._cursos.clear()
            self._d.clear()
            self._assignats.clear()
            self._modes.clear()
            self._llistes.clear()
            self._valoracions.clear()


PROGRES = Progres()
