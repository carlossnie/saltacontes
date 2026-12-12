"""Deterministic dispatcher (no AI): one cycle reads GitHub, plans with `modelo.planificar` and applies it.

Normally the master's watcher runs it every minute (`vigilante --agente M`). Every `version_cada_min` (30) it also
copies the `## Decisions` of merged PRs into `docs/decisiones.md` and, when `dev` is ahead of `main` and its CI is
green, moves `main` to `dev` and publishes a GitHub release `vN` (people try `main` and give feedback as `idea`s).
By hand:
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
PRINCIPAL = "main"
TITULO_PANEL = "📊 Estado"
DECISIONES = "docs/decisiones.md"
CABECERA_DECISIONES = """# Decisions log

_Written by the dispatcher from the `## Decisions` section of each merged PR (newest last). Do not edit by hand in a
task branch; to correct a decision, open a task. Format: date · PR (agent, title): decision._

"""


class Despachador:
    def __init__(self, gh: GitHub, base: str = BASE, version_cada_min: int = 30):
        self.gh = gh
        self.base = base
        self.version_cada = timedelta(minutes=version_cada_min)
        self._prox_version = None      # next time to look at versions (saves API calls in between)
        self._ultima_version: dict = {}  # {"tag", "t"} of the latest release
        self._comentarios: dict[int, tuple[str, list]] = {}   # pr -> (updated_at, comments)
        self._cache_archivos: dict[int, tuple[str, list[str] | None]] = {}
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
            if m.EN_REVIEW in pr.labels or m.EN_REVIEW in self._etq_issue(issues, pr.issue):
                pr.archivos = self._archivos(pr.number, pr.sha)
            prs.append(pr)
        return issues, prs, agentes

    @staticmethod
    def _etq_issue(issues: list[dict], n: int | None) -> set[str]:
        return next((m.etiquetas(i) for i in issues if i["number"] == n), set())

    def _archivos(self, n: int, sha: str) -> list[str] | None:
        """Paths changed by a PR (cached per commit); None if the API fails or the list is truncated."""
        if self._cache_archivos.get(n, (None,))[0] == sha:
            return self._cache_archivos[n][1]
        try:
            fs = self.gh.paginas(f"repos/{{repo}}/pulls/{n}/files", maximo=1)
        except Exception:
            return None
        res = [f["filename"] for f in fs] if len(fs) < 100 else None
        if res is not None:
            res += [f["previous_filename"] for f in fs if f.get("previous_filename")]
        self._cache_archivos[n] = (sha, res)
        return res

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
                elif a.tipo == "reabrir":
                    self.gh.editar(a.numero, state="open")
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

    # --- versions ---------------------------------------------------------------------------------
    def version(self) -> None:
        """Log decisions of merged PRs, then promote `dev` to `main` as release vN (at most every `version_cada`)."""
        t = m.ahora()
        if self.version_cada <= timedelta(0) or (self._prox_version and t < self._prox_version):
            return
        rels = self.gh.api("repos/{repo}/releases?per_page=20") or []
        ult = max(rels, key=lambda r: r.get("created_at") or "", default=None)
        desde = m.fecha(ult["created_at"]) if ult else None
        self._ultima_version = {"tag": ult["tag_name"], "t": desde} if ult else {}
        if desde and t - desde < self.version_cada:
            self._prox_version = desde + self.version_cada
            return
        cmp = self.gh.api(f"repos/{{repo}}/compare/{PRINCIPAL}...{self.base}")
        if not cmp or not cmp.get("ahead_by"):
            self._prox_version = t + timedelta(minutes=5)
            return
        fusionadas = [p for p in self.gh.paginas(f"repos/{{repo}}/pulls?state=closed&base={self.base}"
                                                 "&sort=updated&direction=desc", maximo=1)
                      if p.get("merged_at") and (not desde or m.fecha(p["merged_at"]) > desde)]
        if self._registrar_decisiones(fusionadas):
            return  # new commit on dev: promote once its CI is green (next cycles)
        sha = (self.gh.api(f"repos/{{repo}}/branches/{self.base}") or {}).get("commit", {}).get("sha")
        if not sha:
            return
        ci = self._estado_checks(sha)
        if ci != "ok":
            self._prox_version = t + timedelta(minutes=2)
            if ci == "falla":
                print(f"[despachador] no publico versión: CI de {self.base} en rojo ({sha[:8]})", file=sys.stderr)
            return
        try:
            self.gh.api(f"repos/{{repo}}/git/refs/heads/{PRINCIPAL}", "PATCH", {"sha": sha, "force": False})
        except ErrorGH as e:
            if e.estado != 422:
                raise
            # someone committed straight to main: merge instead of fast-forwarding (never force)
            r = self.gh.api("repos/{repo}/merges", "POST", {"base": PRINCIPAL, "head": sha,
                                                          "commit_message": f"Merge {self.base} into {PRINCIPAL}"})
            sha = (r or {}).get("sha") or sha
        tag = m.siguiente_version([r.get("tag_name") for r in rels])
        cambios = "\n".join(f"- #{p['number']} {p['title']}" for p in sorted(fusionadas, key=lambda p: p["merged_at"]))
        cuerpo = (f"Versión automática de `{self.base}` (CI en verde). Probadla en `{PRINCIPAL}` y dejad feedback con "
                  f"`python scripts/agentes/cola.py idea \"…\"`.\n\n## Cambios\n{cambios or '_(commits directos)_'}\n\n"
                  f"Decisiones: [`{DECISIONES}`](https://github.com/{self.gh.repo}/blob/{PRINCIPAL}/{DECISIONES}).")
        self.gh.api("repos/{repo}/releases", "POST", {"tag_name": tag, "target_commitish": sha,
                                                     "name": f"{tag} · {m.iso(t)[:16].replace('T', ' ')} UTC",
                                                     "body": cuerpo})
        self._ultima_version = {"tag": tag, "t": t}
        self._prox_version = t + self.version_cada
        print(f"[despachador] versión {tag} publicada en {PRINCIPAL} ({sha[:8]})")

    def _registrar_decisiones(self, prs: list[dict]) -> bool:
        """Append the decisions of these merged PRs to docs/decisiones.md on dev. True if it wrote a commit."""
        try:
            d = self.gh.api(f"repos/{{repo}}/contents/{DECISIONES}?ref={self.base}")
            texto, sha_f = base64.b64decode(d["content"]).decode("utf-8"), d["sha"]
        except ErrorGH as e:
            if e.estado != 404:
                raise
            texto, sha_f = CABECERA_DECISIONES, None
        nuevo = ""
        for p in sorted(prs, key=lambda p: p["merged_at"]):
            ds = m.decisiones_de(p.get("body"))
            if ds and f"PR #{p['number']} " not in texto:
                agente = (m.leer_autor(p.get("body")) or {}).get("agente", p["user"]["login"])
                nuevo += m.lineas_decisiones(p["number"], p["title"], agente, p["merged_at"], ds)
        if not nuevo:
            return False
        datos = {"message": f"Log decisions of PR {', '.join('#' + str(p['number']) for p in prs)}",
                 "content": base64.b64encode((texto.rstrip("\n") + "\n" + nuevo).encode("utf-8")).decode(),
                 "branch": self.base}
        if sha_f:
            datos["sha"] = sha_f
        self.gh.api(f"repos/{{repo}}/contents/{DECISIONES}", "PUT", datos)
        print(f"[despachador] {nuevo.count(chr(10))} decisiones añadidas a {DECISIONES}")
        return True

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
        uv = self._ultima_version
        version = (f"Última versión: **{uv['tag']}** en `{PRINCIPAL}` ({m.iso(uv['t'])[11:16]} UTC); la siguiente, "
                   f"cada {int(self.version_cada.total_seconds() // 60)} min si hay cambios y CI en verde."
                   if uv else f"Versiones automáticas `{self.base}` → `{PRINCIPAL}` cada "
                              f"{int(self.version_cada.total_seconds() // 60)} min (aún ninguna).")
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
{version}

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
        try:
            self.version()
        except ErrorGH as e:
            print(f"[despachador] versión falló: {e}", file=sys.stderr)
            self._prox_version = m.ahora() + timedelta(minutes=5)
        self.panel(issues, prs, agentes)
        if memoria is None:
            return [], {}, issues
        goals = self.comentarios_goal(issues)
        if "goals" not in memoria:  # a master starting fresh (e.g. moved to another machine): old /goal are done
            memoria = {**memoria, "goals": [c["id"] for c in goals]}
        motivos, nueva = m.motivos_maestro(issues, goals, agentes, m.ahora(), memoria, prs)
        return motivos, nueva, issues


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--repo")
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--version-cada-min", type=int, default=30, help="0 = never publish versions")
    a = ap.parse_args()
    gh = GitHub(a.repo or repo_actual())
    d = Despachador(gh, a.base, a.version_cada_min)
    d.login = gh.login()
    d.ciclo(simular=a.simular)
    print(f"[despachador] {gh.llamadas} llamadas a la API")


if __name__ == "__main__":
    main()
