"""Per-child progress, in memory only (privacy rule: nothing about a child is persisted).

Keyed by class code + nickname (children log in with a class code, no e-mail). Feeds hints, games and the teacher
report.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from statistics import median
from threading import Lock
from typing import Optional

from . import contes
from .alineacio import ppm


@dataclass
class Alumne:
    llengua: str = "es"  # home language (profile)
    accent: str = "central"  # Catalan accent (profile): central, balear, nord-occidental, valencia
    lectures: list[dict] = field(default_factory=list)  # {conte, frase, encerts, total, llegida, ppm}
    intents: set[tuple[str, int]] = field(default_factory=set)  # sentences tried at least once
    pistes: Counter = field(default_factory=Counter)  # hints used per tale
    consultades: list[str] = field(default_factory=list)  # words looked up, first time order
    respostes: list[bool] = field(default_factory=list)  # comprehension answers
    encallades: Counter = field(default_factory=Counter)  # words missed while reading

    def registra_lectura(self, conte: str, frase: int, res: dict, durada_s: Optional[float]) -> Optional[float]:
        v = ppm(res["encerts"], durada_s)
        self.lectures.append({"conte": conte, "frase": frase, "encerts": res["encerts"], "total": res["total"],
                              "llegida": res["llegida"], "assistida": res.get("assistida", False),
                              "aprox": sum(p["estat"] == "aprox" for p in res["paraules"]), "ppm": v, "durada": durada_s or 0.0})
        self.intents.add((conte, frase))
        self.encallades.update(p["text"].strip(".,;:!?«»").lower() for p in res["paraules"] if p["estat"] == "falta")
        return v

    def consulta(self, paraula: str) -> None:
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
            "paraules_consultades": list(self.consultades),
            "encallades": [w for w, _ in self.encallades.most_common(5)],
        }


class Progres:
    def __init__(self) -> None:
        self._d: dict[tuple[str, str], Alumne] = {}
        self._assignats: dict[str, list[str]] = {}  # class code -> tale ids the teacher assigned
        self._lock = Lock()

    @staticmethod
    def _clau(classe: str, alumne: str) -> tuple[str, str]:
        return (classe.strip().upper()[:20] or "DEMO", alumne.strip()[:40] or "anonim")

    def alumne(self, classe: str, alumne: str) -> Alumne:
        with self._lock:
            return self._d.setdefault(self._clau(classe, alumne), Alumne())

    def busca(self, classe: str, alumne: str) -> Optional[Alumne]:
        """The pupil's record if it exists; never creates one (read-only views must not add pupils)."""
        with self._lock:
            return self._d.get(self._clau(classe, alumne))

    def registra_lectura(self, classe: str, alumne: str, conte: str, frase: int, res: dict,
                         durada_s: Optional[float]) -> Optional[float]:
        """Record one reading attempt (`res` = `alinea` result); returns words correct per minute."""
        return self.alumne(classe, alumne).registra_lectura(conte, frase, res, durada_s)

    def classe(self, classe: str) -> dict[str, Alumne]:
        c = self._clau(classe, "x")[0]
        with self._lock:
            return {k[1]: v for k, v in self._d.items() if k[0] == c}

    def assigna(self, classe: str, ids: list[str]) -> list[str]:
        """Replace the tales assigned to a class (unknown ids dropped, order kept); returns the stored list."""
        c = self._clau(classe, "x")[0]
        ok = [i for i in dict.fromkeys(ids) if contes.conte(i)]
        with self._lock:
            self._assignats[c] = ok
        return list(ok)

    def assignats(self, classe: str) -> list[str]:
        with self._lock:
            return list(self._assignats.get(self._clau(classe, "x")[0], []))

    def esborra(self) -> None:
        with self._lock:
            self._d.clear()
            self._assignats.clear()


PROGRES = Progres()
