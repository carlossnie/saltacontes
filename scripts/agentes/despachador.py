"""Deterministic dispatcher (no AI): one cycle reads GitHub, plans with `modelo.planificar` and applies it.

Normally the master's watcher runs it every minute (`vigilante --agente M`). By hand:
  python scripts/agentes/despachador.py              # one cycle
  python scripts/agentes/despachador.py --simular    # print what it would do, change nothing
"""
from __future__ import annotations

import argparse
import base64
import re
import sys
from datetime import timedelta

import modelo as m
from gh import ErrorGH, GitHub, repo_actual

BASE = "dev"
TITULO_PANEL = "📊 Estado"


class Despachador:
    def __init__(self, gh: GitHub, base: str = BASE):
        self.gh = gh
        self.base = base
        self._comentarios: dict[int, tuple[str, list]] = {}   # pr -> (updated_at, comments)
        self._checks: dict[str, str] = {}                      # sha -> final result
        self._goal: tuple = (None, "")
        self._panel_ts = None
        self._esperadas: dict[int, tuple[set[str], object]] = {}  # labels we just wrote (listing lags)
        self.login = ""

    # --- read ------------------------------------------------------------------------------------
    def leer(self):
        todo = self.gh.issues_abiertas()
        m.corregir_retraso(todo, self._esperadas, m.ahora())
        issues = [i for i in todo if "pull_request" not in i]
        actualizado = {i["number"]: i["updated_at"] for i in todo if "pull_request" in i}
        agentes = [a for a in (m.agente_desde_issue(i) for i in issues if m.LATIDO in m.etiquetas(i)) if a]
        prs = []
        for p in self.gh.paginas(f"repos/{{repo}}/pulls?state=open&base={self.base}", maximo=2):
            if p["number"] in self._esperadas:
                m.corregir_retraso([p], self._esperadas, m.ahora())
            pr = m.PR(number=p["number"], rama=p["head"]["ref"], sha=p["head"]["sha"],
                      login=p["user"]["login"], cuerpo=p.get("body") or "", labels=m.etiquetas(p))
            if pr.issue is None:
                continue
            pr.revisiones = self._revisiones(pr.number, actualizado.get(pr.number, p["updated_at"]))
            pr.checks = self._estado_checks(pr.sha)
            prs.append(pr)
        return issues, prs, agentes

    def _revisiones(self, n: int, updated: str) -> list[m.Revision]:
        cache = self._comentarios.get(n)
        if not cache or cache[0] != updated:
            cache = (updated, self.gh.paginas(f"repos/{{repo}}/issues/{n}/comments", maximo=3))
            self._comentarios[n] = cache
        out = []
        for c in cache[1]:
            d = m.leer_revision(c.get("body"))
            if d and d.get("veredicto") in ("aprueba", "cambios"):
                out.append(m.Revision(login=c["user"]["login"], agente=d.get("agente", "?"),
                                      herramienta=d.get("herramienta", "?"), veredicto=d["veredicto"],
                                      sha=d.get("sha", "")))
        return out

    def _estado_checks(self, sha: str) -> str:
        if sha in self._checks:
            return self._checks[sha]
        runs = (self.gh.api(f"repos/{{repo}}/commits/{sha}/check-runs?per_page=100") or {}).get("check_runs", [])
        r = m.checks_de(runs)
        if r in ("ok", "falla"):
            self._checks[sha] = r
        return r

    def comentarios_goal(self, issues: list[dict]) -> list[dict]:
        """`/goal …` comments on the status panel (the master memory remembers which ones it saw)."""
        panel = next((i for i in issues if m.PANEL in m.etiquetas(i)), None)
        if panel is None or not panel.get("comments"):
            return []
        cs = self.gh.paginas(f"repos/{{repo}}/issues/{panel['number']}/comments", maximo=3)
        return [{"id": c["id"], "body": c["body"]} for c in cs
                if (c.get("body") or "").lstrip().lower().startswith("/goal")]

    # --- write -----------------------------------------------------------------------------------
    def aplicar(self, acciones: list[m.Accion], issues: list[dict], prs: list[m.PR]) -> None:
        por_pr = {p.number: p for p in prs}
        actuales = {i["number"]: set(m.etiquetas(i)) for i in issues}
        actuales.update({p.number: set(p.labels) for p in prs})
        for a in acciones:
            try:
                if a.tipo == "etiquetas":
                    self.gh.etiquetar(a.numero, a.poner, a.quitar)
                    nuevas = (actuales.get(a.numero, set()) - set(a.quitar)) | set(a.poner)
                    actuales[a.numero] = nuevas
                    self._esperadas[a.numero] = (nuevas, m.ahora())
                elif a.tipo == "comentar":
                    self.gh.comentar(a.numero, a.texto)
                elif a.tipo == "fusionar":
                    self._fusionar(por_pr[a.numero], issues)
            except ErrorGH as e:
                print(f"[despachador] {a!r} falló: {e}", file=sys.stderr)

    def _fusionar(self, pr: m.PR, issues: list[dict]) -> None:
        n = pr.issue
        try:
            self.gh.api(f"repos/{{repo}}/pulls/{pr.number}/merge", "PUT",
                        {"merge_method": "squash", "sha": pr.sha})
        except ErrorGH as e:
            if e.estado in (405, 409):
                autor = pr.autor.get("agente")
                ls = next((m.etiquetas(i) for i in issues if i["number"] == n), set())
                if m.EN_REVIEW in ls:
                    self.gh.etiquetar(n, [m.ASIGNADA] + ([f"agente:{autor}"] if autor else []), [m.EN_REVIEW])
                    self.gh.comentar(n, f"⚠️ La PR #{pr.number} está aprobada pero no se puede fusionar "
                                        f"(conflicto con `{self.base}`): actualiza la rama con `{self.base}`.")
                return
            raise
        ls = next((m.etiquetas(i) for i in issues if i["number"] == n), set())
        self.gh.etiquetar(n, [m.HECHA], [e for e in m.ESTADOS if e in ls and e != m.HECHA])
        self.gh.comentar(n, f"✅ PR #{pr.number} fusionada en `{self.base}` tras revisión cruzada y CI.")
        self.gh.editar(n, state="closed", state_reason="completed")
        print(f"[despachador] fusionada PR #{pr.number} (issue #{n})")

    # --- status panel ----------------------------------------------------------------------------
    def _goal_md(self) -> str:
        ts, texto = self._goal
        t = m.ahora()
        if ts and t - ts < timedelta(minutes=5):
            return texto
        try:
            d = self.gh.api(f"repos/{{repo}}/contents/GOAL.md?ref={self.base}")
            texto = base64.b64decode(d["content"]).decode("utf-8")
        except ErrorGH:
            texto = ""
        self._goal = (t, texto)
        return texto

    def panel(self, issues: list[dict], prs: list[m.PR], agentes: list[m.Agente]) -> None:
        t = m.ahora()
        tareas = [i for i in issues if m.estado_de(m.etiquetas(i)) and not m.etiquetas(i) & {m.LATIDO, m.PANEL}]

        def lista(filtro) -> str:
            sel = [i for i in tareas if filtro(m.etiquetas(i))]
            if not sel:
                return "_ninguna_"
            return "\n".join(f"- #{i['number']} {i['title']}"
                             + (f" — `{m.agente_de(m.etiquetas(i))}`" if m.agente_de(m.etiquetas(i)) else "")
                             for i in sel[:25]) + (f"\n- … y {len(sel) - 25} más" if len(sel) > 25 else "")

        filas = []
        for a in sorted(agentes, key=lambda a: a.id):
            hace = int((t - a.ts).total_seconds() // 60) if a.ts else None
            est = a.estado if a.conectado(t) else ("sin uso" if a.estado == "sin-uso" else "desconectado")
            filas.append(f"| `{a.id}` | {a.herramienta} | {a.persona} | {est} | "
                         f"{'hace ' + str(hace) + ' min' if hace is not None else '—'} |")
        goal = self._goal_md()
        hechos, total = goal.count("- [x]"), goal.count("- [x]") + goal.count("- [ ]")
        prs_txt = "\n".join(
            f"- PR #{p.number} (#{p.issue}) · CI {p.checks} · "
            + (f"revisa `{next(l[7:] for l in p.labels if l.startswith('revisa:'))}`"
               if any(l.startswith("revisa:") for l in p.labels)
               else (f"revisión: {p.revision_valida().veredicto}" if p.revision_valida() else "sin revisión"))
            for p in prs) or "_ninguna_"
        cuerpo = f"""Panel automático (lo reescribe el despachador; no lo edites a mano). Comenta `/goal …` aquí para cambiar el objetivo.

## Agentes
| Agente | Herramienta | Persona | Estado | Último latido |
| --- | --- | --- | --- | --- |
{chr(10).join(filas) or '| — | | | | |'}

## Goal: {hechos}/{total} criterios cumplidos (`GOAL.md` en `{self.base}`)

## En curso
{lista(lambda l: m.ASIGNADA in l)}

## En revisión
{prs_txt}

## Necesitan a una persona
{lista(lambda l: m.HUMANO in l)}

## Bloqueadas por dependencias
{lista(lambda l: m.BLOQUEADA in l and m.HUMANO not in l)}

## Libres
{lista(lambda l: m.LIBRE in l and m.HUMANO not in l)}
"""
        panel = next((i for i in issues if m.PANEL in m.etiquetas(i)), None)
        sello = f"\n---\n_Actualizado {m.iso(t)} por el despachador ({self.login or '?'})._\n"
        if panel is None:
            self.gh.crear_issue(TITULO_PANEL, cuerpo + sello, [m.PANEL])
            return
        viejo = re.split(r"\n---\n_Actualizado", panel.get("body") or "")[0]
        caducado = self._panel_ts is None or t - self._panel_ts > timedelta(minutes=5)
        if viejo.strip() != cuerpo.strip() or caducado:
            self.gh.editar(panel["number"], body=cuerpo + sello)
            self._panel_ts = t

    # --- one cycle -------------------------------------------------------------------------------
    def ciclo(self, memoria: dict | None = None, *, simular: bool = False) -> tuple[list[str], dict, list]:
        """Returns (reasons to wake the master, new master memory, issues)."""
        issues, prs, agentes = self.leer()
        t = m.ahora()
        acciones = m.planificar(issues, prs, agentes, t)
        for a in acciones:
            print(f"[despachador] {a!r}")
        if simular:
            return [], memoria or {}, issues
        self.aplicar(acciones, issues, prs)
        if acciones:  # labels changed: re-read so the panel and the master see the new state
            issues, prs, agentes = self.leer()
        self.panel(issues, prs, agentes)
        if memoria is None:
            return [], {}, issues
        goals = self.comentarios_goal(issues)
        motivos, nueva = m.motivos_maestro(issues, goals, agentes, m.ahora(), memoria, prs)
        return motivos, nueva, issues


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--repo")
    ap.add_argument("--base", default=BASE)
    a = ap.parse_args()
    gh = GitHub(a.repo or repo_actual())
    d = Despachador(gh, a.base)
    d.login = gh.login()
    d.ciclo(simular=a.simular)
    print(f"[despachador] {gh.llamadas} llamadas a la API")


if __name__ == "__main__":
    main()
