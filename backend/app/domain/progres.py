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

from .alineacio import ppm


@dataclass
class Alumne:
    lectures: list[dict] = field(default_factory=list)  # {conte, frase, encerts, total, llegida, ppm}
    intents: set[tuple[str, int]] = field(default_factory=set)  # sentences tried at least once
    pistes: Counter = field(default_factory=Counter)  # hints used per tale
    consultades: list[str] = field(default_factory=list)  # words looked up, first time order
    respostes: list[bool] = field(default_factory=list)  # comprehension answers
    encallades: Counter = field(default_factory=Counter)  # words missed while reading

    def registra_lectura(self, conte: str, frase: int, res: dict, durada_s: Optional[float]) -> Optional[float]:
        v = ppm(res["encerts"], durada_s)
        self.lectures.append({"conte": conte, "frase": frase, "encerts": res["encerts"], "total": res["total"],
                              "llegida": res["llegida"], "ppm": v})
        self.intents.add((conte, frase))
        self.encallades.update(p["text"].strip(".,;:!?«»").lower() for p in res["paraules"] if p["estat"] == "falta")
        return v

    def consulta(self, paraula: str) -> None:
        if paraula not in self.consultades:
            self.consultades.append(paraula)

    def resum(self) -> dict:
        vs = [x["ppm"] for x in self.lectures if x["ppm"]]
        return {
            "frases_llegides": len({(x["conte"], x["frase"]) for x in self.lectures if x["llegida"]}),
            "intents": len(self.lectures),
            "ppm": round(median(vs), 1) if vs else None,
            "comprensio": round(sum(self.respostes) / len(self.respostes), 2) if self.respostes else None,
            "paraules_consultades": list(self.consultades),
            "encallades": [w for w, _ in self.encallades.most_common(5)],
        }


class Progres:
    def __init__(self) -> None:
        self._d: dict[tuple[str, str], Alumne] = {}
        self._lock = Lock()

    @staticmethod
    def _clau(classe: str, alumne: str) -> tuple[str, str]:
        return (classe.strip().upper()[:20] or "DEMO", alumne.strip()[:40] or "anonim")

    def alumne(self, classe: str, alumne: str) -> Alumne:
        with self._lock:
            return self._d.setdefault(self._clau(classe, alumne), Alumne())

    def classe(self, classe: str) -> dict[str, Alumne]:
        c = self._clau(classe, "x")[0]
        with self._lock:
            return {k[1]: v for k, v in self._d.items() if k[0] == c}

    def esborra(self) -> None:
        with self._lock:
            self._d.clear()


PROGRES = Progres()
