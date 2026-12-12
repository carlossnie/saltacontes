"""Watcher: one per agent and machine. Waits without spending AI usage, runs the agent's CLI when the
queue gives it work, and keeps its heartbeat on GitHub.

  python scripts/agentes/vigilante.py --agente C1        # worker (config in .agents/local.json)
  python scripts/agentes/vigilante.py --agente M         # master: dispatcher every minute + AI only on events
  python scripts/agentes/vigilante.py --agente C1 --despachar   # worker that also runs the dispatcher (no master)
  python scripts/agentes/vigilante.py --agente C1 --una-vez     # one cycle, for testing

Needs: git, `gh` logged in (`gh auth login`), Python 3.9+, and the agent's CLI (claude / codex / gemini / agy).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modelo as m  # noqa: E402
from despachador import BASE, Despachador  # noqa: E402
from gh import RAIZ, ErrorGH, GitHub, _bin, git, repo_actual, run  # noqa: E402

DIR = RAIZ / ".agents"
CONFIG = DIR / "local.json"

# Command presets per CLI. {prompt} and {modelo} are filled in; a flag whose value is empty is dropped.
# Verified 2026-12-10: claude -p/--model/--dangerously-skip-permissions (code.claude.com/docs);
# agy -p/--model/--dangerously-skip-permissions (`agy --help` from a teammate; flags first, Go-style parser);
# codex exec --sandbox danger-full-access (docs; -m is the long-standing model flag, check `codex exec --help`);
# gemini -p/-m/--yolo (gemini-cli). Override any of them with "comando" in .agents/local.json.
PRESETS = {
    "claude": {"familia": "claude", "modelo": "sonnet",
               "comando": ["claude", "-p", "{prompt}", "--model", "{modelo}", "--dangerously-skip-permissions"]},
    "codex": {"familia": "codex", "modelo": "",
              "comando": ["codex", "exec", "-m", "{modelo}", "--sandbox", "danger-full-access", "{prompt}"]},
    "gemini": {"familia": "gemini", "modelo": "",
               "comando": ["gemini", "-p", "{prompt}", "-m", "{modelo}", "--yolo"]},
    "agy": {"familia": "gemini", "modelo": "",
            "comando": ["agy", "--dangerously-skip-permissions", "--model", "{modelo}", "-p", "{prompt}"]},
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def cargar_config(agente: str) -> dict:
    if not CONFIG.exists():
        sys.exit(f"Falta {CONFIG.relative_to(RAIZ)}: copia .agents/local.example.json y edítalo.")
    todo = json.loads(CONFIG.read_text(encoding="utf-8"))
    if agente not in todo.get("agentes", {}):
        sys.exit(f"El agente {agente} no está en {CONFIG.relative_to(RAIZ)} (hay: {', '.join(todo.get('agentes', {}))}).")
    c = {"intervalo_s": 60, "timeout_min": 60, "base": BASE, **{k: v for k, v in todo.items() if k != "agentes"},
         **todo["agentes"][agente]}
    cli = c.get("cli", "claude")
    if cli not in PRESETS and "comando" not in c:
        sys.exit(f"cli `{cli}` desconocido: usa {', '.join(PRESETS)} o define \"comando\".")
    pre = PRESETS.get(cli, {})
    c.setdefault("familia", pre.get("familia", cli))
    c.setdefault("modelo", pre.get("modelo", ""))
    c.setdefault("comando", pre.get("comando"))
    c.setdefault("maestro", agente == "M")
    c.setdefault("tipos", [] if c["maestro"] else [c["familia"], "cualquiera"])
    return c


CLAUDE_MODELO_RE = re.compile(r"^(opus|sonnet|haiku|claude)", re.I)


def comando(c: dict, prompt: str, modelo: str | None = None) -> list[str]:
    modelo = c["modelo"] if modelo is None else modelo
    if c.get("familia", "claude") != "claude" and CLAUDE_MODELO_RE.match(modelo or ""):
        log(f"aviso: `{modelo}` es un modelo de Claude y este agente usa {c.get('cli')}: uso el modelo por defecto "
            f"de {c.get('cli')} (revisa `modelo`/`modelo_grande` en .agents/local.json)")
        modelo = ""
    out: list[str] = []
    for parte in c["comando"]:
        if parte == "{modelo}" and not modelo:
            if out and out[-1].startswith("-"):
                out.pop()
            continue
        out.append(parte.replace("{prompt}", prompt).replace("{modelo}", modelo))
    return out


class Vigilante:
    def __init__(self, agente: str, c: dict, *, despachar: bool = False):
        self.id, self.c = agente, c
        self.gh = GitHub(c.get("repo") or repo_actual())
        self.base = c["base"]
        self.login = self.gh.login()
        self.estado, self.trabajo, self.hasta = "libre", None, None
        self.latido_issue: int | None = None
        self.ultimo_latido = None
        self.despachador = Despachador(self.gh, self.base, c.get("version_cada_min", 30)) if (c["maestro"] or despachar) else None
        if self.despachador:
            self.despachador.login = self.login
        self.mem_path = DIR / f"estado-{agente}.json"
        self.mem = json.loads(self.mem_path.read_text(encoding="utf-8")) if self.mem_path.exists() else {}
        self.wt = Path(c.get("trabajo") or RAIZ.parent / f"{RAIZ.name}-{agente}")
        (DIR / "logs").mkdir(parents=True, exist_ok=True)

    def guardar_mem(self) -> None:
        self.mem_path.write_text(json.dumps(self.mem, indent=1), encoding="utf-8")

    # --- heartbeat -------------------------------------------------------------------------------
    def latir(self, forzar: bool = False) -> None:
        t = m.ahora()
        if not forzar and self.ultimo_latido and t - self.ultimo_latido < timedelta(minutes=3):
            return
        datos = {"agente": self.id, "herramienta": self.c["familia"], "cli": self.c.get("cli", "claude"),
                 "modelo": self.c["modelo"], "persona": self.login, "tipos": self.c["tipos"],
                 "estado": self.estado, "trabajo": self.trabajo, "ts": m.iso(t),
                 "hasta": m.iso(self.hasta) if self.hasta else None}
        cuerpo = (f"Latido del agente **{self.id}** ({self.c['familia']}, de @{self.login}). "
                  f"Lo actualiza su vigilante; no lo edites ni lo cierres.\n\n" + m.marca("latido", datos))
        try:
            if self.latido_issue is None:
                titulo = f"🤖 Agente {self.id}"
                existente = next((i for i in self.gh.issues_abiertas(m.LATIDO) if i["title"] == titulo), None)
                if existente:
                    self.latido_issue = existente["number"]
                else:
                    self.latido_issue = self.gh.crear_issue(titulo, cuerpo, [m.LATIDO])["number"]
                    self.ultimo_latido = t
                    return
            self.gh.editar(self.latido_issue, body=cuerpo)
            self.ultimo_latido = t
        except ErrorGH as e:
            log(f"latido falló: {e}")

    def poner_estado(self, estado: str, trabajo=None, hasta=None) -> None:
        self.estado, self.trabajo, self.hasta = estado, trabajo, hasta
        self.latir(forzar=True)

    # --- worktree --------------------------------------------------------------------------------
    def preparar_wt(self, ref: str, rama: str | None = None) -> None:
        """Clean worktree for this agent at `ref` (on branch `rama` if given, detached otherwise)."""
        git("fetch", "-q", "origin", self.base)
        if not (self.wt / ".git").exists():
            git("worktree", "prune")
            git("worktree", "add", "-q", "--detach", str(self.wt), f"origin/{self.base}")
        git("reset", "-q", "--hard", cwd=self.wt)
        git("clean", "-qfd", cwd=self.wt)
        if rama:
            git("checkout", "-q", "-B", rama, ref, cwd=self.wt)
        else:
            git("checkout", "-q", "--detach", ref, cwd=self.wt)

    # --- running a CLI ---------------------------------------------------------------------------
    def ejecutar(self, prompt: str, etiqueta: str, modelo: str | None = None) -> tuple[int, str]:
        cmd = comando(self.c, prompt, modelo)
        ruta_log = DIR / "logs" / f"{self.id}-{etiqueta}-{time.strftime('%m%d-%H%M%S')}.log"
        log(f"lanzo {cmd[0]} ({etiqueta}); log en {ruta_log.relative_to(RAIZ)}")
        env = {**os.environ, "AGENTE_ID": self.id, "AGENTE_HERRAMIENTA": self.c["familia"]}
        lineas: list[str] = []
        with open(ruta_log, "w", encoding="utf-8") as f:
            p = subprocess.Popen([_bin(cmd[0]), *cmd[1:]], cwd=self.wt, env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True,
                                 encoding="utf-8", errors="replace")
            parar = threading.Event()
            limite = time.monotonic() + 60 * self.c["timeout_min"]
            agotado = threading.Event()

            def latidos():  # keep the heartbeat alive during long runs, and enforce the time limit even when the
                ultimo = time.monotonic()  # CLI prints nothing until the end (`claude -p` does exactly that)
                while not parar.wait(15):
                    if time.monotonic() > limite and p.poll() is None:
                        agotado.set()
                        p.kill()
                        return
                    if time.monotonic() - ultimo >= 120:
                        self.latir()
                        ultimo = time.monotonic()
            hilo = threading.Thread(target=latidos, daemon=True)
            hilo.start()
            try:
                for linea in p.stdout:
                    f.write(linea)
                    f.flush()
                    print("   │ " + linea.rstrip()[:300], flush=True)
                    lineas.append(linea)
                    if len(lineas) > 400:
                        del lineas[:200]
                code = p.wait()
                if agotado.is_set():
                    lineas.append(f"\n[vigilante] tiempo máximo ({self.c['timeout_min']} min) agotado\n")
                    f.write(lineas[-1])
            finally:
                parar.set()
                if p.poll() is None:
                    p.kill()
        return code, "".join(lineas)

    def sin_login(self) -> None:
        cli = self.c.get("cli", "claude")
        ayuda = {"claude": "`claude auth login` (o, para que no caduque, `claude setup-token` y guarda el token en la "
                           "variable CLAUDE_CODE_OAUTH_TOKEN)",
                 "codex": "`codex login`", "agy": "`agy` y entra con tu cuenta", "gemini": "`gemini` y entra"}
        self.poner_estado("desconectado")
        sys.exit(f"\n✋ {cli} no tiene sesión iniciada. Ejecuta {ayuda.get(cli, 'el login de tu CLI')} y vuelve a "
                 f"lanzar el vigilante. He devuelto la tarea a la cola.")

    def sin_uso(self, salida: str) -> bool:
        return m.limite_agotado(salida, extra=self.c.get("limite_regex"))

    def entrar_sin_uso(self, salida: str) -> None:
        hasta = m.hora_reset(salida, m.ahora(), por_defecto_min=self.c.get("espera_sin_uso_min", 30))
        log(f"sin uso hasta {hasta.astimezone():%H:%M}")
        self.poner_estado("sin-uso", hasta=hasta)

    # --- worker: task ----------------------------------------------------------------------------
    def rama_de(self, n: int, titulo: str) -> tuple[str, bool]:
        out = git("ls-remote", "--heads", "origin", f"tarea/{n}-*")
        if out:
            return out.split()[1].removeprefix("refs/heads/"), True
        return f"tarea/{n}-{m.slug(titulo)}", False

    def tarea(self, issue: dict) -> None:
        n, titulo = issue["number"], issue["title"]
        rama, existe = self.rama_de(n, titulo)
        antes = None
        if existe:
            git("fetch", "-q", "origin", rama)
            antes = git("rev-parse", f"origin/{rama}")
        self.preparar_wt(f"origin/{rama}" if existe else f"origin/{self.base}", rama)
        self.poner_estado("trabajando", trabajo=f"#{n}")
        prompt = (f"You are agent {self.id} ({self.c['familia']}) of the multi-agent queue of {self.gh.repo}. "
                  f"Read .agents/trabajador.md and follow it to do GitHub issue #{n} on the already checked out "
                  f"branch {rama} (base {self.base}).")
        code, salida, interrumpido = 1, "", False
        try:
            code, salida = self.ejecutar(prompt, f"issue{n}")
        except KeyboardInterrupt:
            interrumpido = True
        sin_uso = not interrumpido and code != 0 and self.sin_uso(salida)
        empujado = self.guardar_rama(rama, n)
        ls = m.etiquetas(self.gh.api(f"repos/{{repo}}/issues/{n}"))
        if interrumpido or sin_uso:
            motivo = "se detuvo a mano" if interrumpido else "se quedó sin uso de su suscripción"
            self.soltar(n, ls, f"⏸️ `{self.id}` {motivo}. "
                        + (f"El trabajo está guardado en la rama `{rama}`: quien la coja sigue desde ahí."
                           if empujado else "No había cambios que guardar."))
            if interrumpido:
                raise KeyboardInterrupt
            self.entrar_sin_uso(salida)
            return
        if not interrumpido and (code != 0 or not empujado) and m.sin_sesion(salida):
            self.soltar(n, ls, f"🔑 El CLI de `{self.id}` no tiene sesión iniciada: la tarea vuelve a la cola.")
            self.sin_login()
        sin_avance = antes is not None and git("rev-parse", "HEAD", cwd=self.wt) == antes
        if m.HUMANO in ls and empujado and not sin_avance:
            self.separar_humano(n, titulo, rama, ls)
            return
        if m.ASIGNADA not in ls or f"agente:{self.id}" not in ls:
            log(f"#{n}: el agente cambió el estado ({', '.join(sorted(ls))}); no toco nada más")
            if f"agente:{self.id}" in ls and not ls & {m.ASIGNADA, m.EN_REVIEW}:  # handed to a person / blocked
                self.gh.etiquetar(n, quitar=[f"agente:{self.id}"])
            return
        pr = self.asegurar_pr(rama, n, titulo) if empujado and not sin_avance else None
        if pr:
            self.mem.pop(f"fallos-{n}", None)
            self.gh.etiquetar(n, [m.EN_REVIEW], [m.ASIGNADA])
            log(f"#{n}: PR #{pr} lista para revisión cruzada")
        else:
            fallos = self.mem.get(f"fallos-{n}", 0) + 1
            self.mem[f"fallos-{n}"] = fallos
            cola = "\n".join(salida.strip().splitlines()[-15:])
            extra = [m.HUMANO] if fallos >= 2 else []
            self.soltar(n, ls, f"⚠️ `{self.id}` terminó (código {code}) sin commits nuevos"
                        + (" por segunda vez: **necesita a una persona**." if extra else ".")
                        + f"\n\n<details><summary>Últimas líneas</summary>\n\n```\n{cola[-2500:]}\n```\n</details>",
                        extra)
        self.guardar_mem()

    def separar_humano(self, n: int, titulo: str, rama: str, ls: set[str]) -> None:
        """The agent did its part and marked the rest for a person: the code goes to review as usual and the
        human step becomes its own issue (it waits until this one is merged)."""
        pr = self.asegurar_pr(rama, n, titulo)
        if not pr:
            return
        comentarios = self.gh.paginas(f"repos/{{repo}}/issues/{n}/comments", maximo=3)
        motivo = next((c["body"] for c in reversed(comentarios) if "👤" in (c.get("body") or "")),
                      "See the last comments of the task.")
        nueva = self.gh.crear_issue(
            f"👤 {titulo} (comprobación humana)",
            f"Human part of #{n}; the agent's work is in PR #{pr}.\n\n{motivo}\n\nDepende de: #{n}",
            [m.LIBRE, m.HUMANO, "tipo:cualquiera"])["number"]
        self.gh.etiquetar(n, [m.EN_REVIEW], [l for l in (m.BLOQUEADA, m.ASIGNADA, m.HUMANO) if l in ls])
        self.gh.comentar(n, f"🔀 La parte del agente va a revisión en la PR #{pr}; la parte humana sigue en #{nueva}.")
        log(f"#{n}: PR #{pr} a revisión; parte humana en #{nueva}")

    def soltar(self, n: int, ls: set[str], texto: str, extra: list[str] | None = None) -> None:
        self.gh.etiquetar(n, [m.LIBRE] + (extra or []),
                          [l for l in ls if l in (m.ASIGNADA, m.EN_REVIEW) or l == f"agente:{self.id}"])
        self.gh.comentar(n, texto)

    def guardar_rama(self, rama: str, n: int) -> bool:
        """Commit leftovers and push. True if the branch has commits that `dev` lacks."""
        if git("status", "--porcelain", cwd=self.wt):
            git("add", "-A", cwd=self.wt)
            git("commit", "-q", "-m", f"wip(#{n}): autosave by the watcher of {self.id}", cwd=self.wt, check=False)
        if git("rev-parse", "--abbrev-ref", "HEAD", cwd=self.wt) != rama:
            log(f"el agente cambió de rama; vuelvo a {rama}")
            git("checkout", "-q", rama, cwd=self.wt, check=False)
        delante = git("rev-list", "--count", f"origin/{self.base}..HEAD", cwd=self.wt, check=False)
        if not delante or delante == "0":
            return False
        for intento in range(3):
            p = run(["git", "push", "-q", "-u", "origin", f"HEAD:refs/heads/{rama}"], cwd=self.wt, check=False)
            if p.returncode == 0:
                return True
            log(f"push falló ({p.stderr.strip()[:200]}); reintento")
            time.sleep(5 * (intento + 1))
        return False

    def asegurar_pr(self, rama: str, n: int, titulo: str) -> int | None:
        owner = self.gh.repo.split("/")[0]
        prs = self.gh.api(f"repos/{{repo}}/pulls?state=open&head={owner}:{rama}")
        autor = {"agente": self.id, "herramienta": self.c["familia"], "issue": n}
        try:
            if prs:
                pr = prs[0]
                if pr["base"]["ref"] != self.base:
                    self.gh.api(f"repos/{{repo}}/pulls/{pr['number']}", "PATCH", {"base": self.base})
                cuerpo = m.poner_marca(pr.get("body") or "", "autor", autor)
                if f"#{n}" not in cuerpo:
                    cuerpo = f"Issue #{n}\n\n" + cuerpo
                if cuerpo != (pr.get("body") or ""):
                    self.gh.api(f"repos/{{repo}}/pulls/{pr['number']}", "PATCH", {"body": cuerpo})
                return pr["number"]
            commits = git("log", "--format=- %s", f"origin/{self.base}..HEAD", cwd=self.wt)
            cuerpo = (f"Issue #{n} (the watcher merges it into `{self.base}` after cross-review and CI).\n\n"
                      f"## Commits\n{commits}\n\n" + m.marca("autor", autor))
            pr = self.gh.api("repos/{repo}/pulls", "POST",
                             {"title": f"#{n} {titulo}", "head": rama, "base": self.base, "body": cuerpo})
            return pr["number"]
        except ErrorGH as e:
            log(f"no pude abrir/actualizar la PR: {e}")
            return None

    # --- worker: review --------------------------------------------------------------------------
    def preguntar(self, issue: dict) -> None:
        """Answer a question issue (`pregunta:<id>`): read-only, the answer goes back as a comment, then close."""
        n = issue["number"]
        etiqueta = f"pregunta:{self.id}"
        self.preparar_wt(f"origin/{self.base}")
        self.poner_estado("trabajando", trabajo=f"pregunta #{n}")
        (self.wt / ".pregunta.md").write_text(f"# {issue['title']}\n\n{issue.get('body') or ''}\n", encoding="utf-8")
        salida_md = self.wt / ".respuesta.md"
        prompt = (f"You are agent {self.id} ({self.c['familia']}) of {self.gh.repo}. Read .agents/pregunta.md and "
                  f"follow it to answer the question in .pregunta.md (GitHub issue #{n}).")
        code, salida, interrumpido = 1, "", False
        try:
            code, salida = self.ejecutar(prompt, f"pregunta{n}")
        except KeyboardInterrupt:
            interrumpido = True
        texto = salida_md.read_text(encoding="utf-8", errors="replace").strip() if salida_md.exists() else ""
        texto = texto or (salida.strip() if code == 0 else "")
        if interrumpido or (not texto and code != 0 and self.sin_uso(salida)):
            if interrumpido:
                raise KeyboardInterrupt  # the label stays: it is answered on the next start
            self.entrar_sin_uso(salida)
            return
        if not texto:
            if m.sin_sesion(salida):
                self.sin_login()
            texto = f"⚠️ `{self.id}` no pudo responder (código {code}). Vuelve a lanzar la pregunta cuando quieras."
        else:
            texto = f"💬 **Respuesta de `{self.id}`** ({self.c['familia']})\n\n{texto[:60000]}"
        self.gh.comentar(n, texto)
        self.gh.etiquetar(n, [m.RESPONDIDA], [etiqueta])
        self.gh.editar(n, state="closed")
        log(f"pregunta #{n}: respondida")

    def revisar(self, issue_pr: dict) -> None:
        n = issue_pr["number"]
        pr = self.gh.api(f"repos/{{repo}}/pulls/{n}")
        sha, rama = pr["head"]["sha"], pr["head"]["ref"]
        etiqueta = f"revisa:{self.id}"
        if pr["state"] != "open":
            self.gh.etiquetar(n, quitar=[etiqueta])
            return
        git("fetch", "-q", "origin", rama)
        self.preparar_wt(sha)
        self.poner_estado("revisando", trabajo=f"PR #{n}")
        salida_md = self.wt / ".revision.md"
        prompt = (f"You are agent {self.id} ({self.c['familia']}) reviewing pull request #{n} of {self.gh.repo}, "
                  f"checked out at {sha[:10]}. Read .agents/revisor.md and follow it; write your review to "
                  f".revision.md ending with the verdict line.")
        code, salida, interrumpido = 1, "", False
        try:
            code, salida = self.ejecutar(prompt, f"pr{n}")
        except KeyboardInterrupt:
            interrumpido = True
        texto = salida_md.read_text(encoding="utf-8", errors="replace") if salida_md.exists() else ""
        ver = m.veredicto(texto) or m.veredicto(salida)
        if interrumpido or (not ver and code != 0 and self.sin_uso(salida)):
            self.gh.etiquetar(n, quitar=[etiqueta])
            if interrumpido:
                raise KeyboardInterrupt
            self.entrar_sin_uso(salida)
            return
        if not ver and m.sin_sesion(salida):
            self.gh.etiquetar(n, quitar=[etiqueta])
            self.sin_login()
        if not ver:
            log(f"PR #{n}: la revisión no dio veredicto (código {code}); la devuelvo")
            self.gh.etiquetar(n, quitar=[etiqueta])
            return
        datos = {"agente": self.id, "herramienta": self.c["familia"], "veredicto": ver, "sha": sha}
        icono = "✅" if ver == "aprueba" else "✍️"
        cuerpo = (f"{icono} **Revisión de `{self.id}`** ({self.c['familia']}, @{self.login}) sobre `{sha[:10]}`: "
                  f"**{ver}**\n\n{(texto or salida[-3000:]).strip()[:60000]}\n\n" + m.marca("revision", datos))
        self.gh.comentar(n, cuerpo)
        self.gh.etiquetar(n, quitar=[etiqueta])
        log(f"PR #{n}: {ver}")

    # --- master ----------------------------------------------------------------------------------
    def maestro(self, motivos: list[str], issues: list[dict]) -> bool:
        grande = any(x.startswith("Nuevo /goal") for x in motivos)
        mg = self.c.get("modelo_grande")
        if mg is None:  # Claude's big model by default; other CLIs keep their own model unless told
            mg = "opus" if self.c["familia"] == "claude" else self.c["modelo"]
        modelo = mg if grande else self.c["modelo"]
        self.preparar_wt(f"origin/{self.base}")
        self.poner_estado("trabajando", trabajo="planificar")
        prompt = (f"You are the master M of the multi-agent queue of {self.gh.repo}. Read .agents/maestro.md and "
                  f"act on these events, then stop: " + " ; ".join(motivos))
        prompt = re.sub(r'[\r\n"%^&|<>`$]', " ", prompt)  # one safe line for every shell, also cmd.exe
        code, salida = self.ejecutar(prompt[:6000], "maestro", modelo)
        if code != 0:
            if m.sin_sesion(salida):
                self.sin_login()
            if self.sin_uso(salida):
                self.entrar_sin_uso(salida)
            return False
        for i in issues:
            ls = m.etiquetas(i)
            if m.IDEA in ls and m.IDEA_PROCESADA not in ls:
                self.gh.etiquetar(i["number"], [m.IDEA_PROCESADA])
        return True

    # --- loop ------------------------------------------------------------------------------------
    def buscar_trabajo(self) -> tuple[str, dict] | None:
        qs = [i for i in self.gh.issues_abiertas(f"pregunta:{self.id}") if "pull_request" not in i]
        if qs:
            return "pregunta", sorted(qs, key=lambda i: i["number"])[0]
        revs = self.gh.issues_abiertas(f"revisa:{self.id}")
        if revs:
            return "revision", revs[0]
        tareas = [i for i in self.gh.issues_abiertas(f"agente:{self.id}")
                  if m.ASIGNADA in m.etiquetas(i) and "pull_request" not in i]
        if tareas:
            return "tarea", sorted(tareas, key=lambda i: i["number"])[0]
        return None

    def ciclo(self) -> None:
        t = m.ahora()
        if self.estado == "sin-uso":
            if self.hasta and t < self.hasta:
                self.latir()
                return
            log("vuelvo a intentarlo tras el límite de uso")
            self.poner_estado("libre")
        if self.estado != "libre":
            self.poner_estado("libre")
        self.latir()
        if self.despachador:
            memoria = self.mem.get("maestro", {}) if self.c["maestro"] else None
            motivos, nueva, issues = self.despachador.ciclo(memoria)
            if self.c["maestro"]:
                if motivos:
                    log("despierto al maestro: " + " | ".join(motivos))
                    ok = self.maestro(motivos, issues)
                    if not ok:  # keep the events for the next try, but wait the minimum gap
                        nueva = {**(memoria or {}), "ultima": m.iso(m.ahora())}
                    self.poner_estado("libre")
                self.mem["maestro"] = nueva
                self.guardar_mem()
        trabajo = self.buscar_trabajo()
        if self.c["maestro"] and not (trabajo and trabajo[0] == "pregunta"):
            return
        if not trabajo:
            if not self.mem.get("_avisado") or t - m.fecha(self.mem["_avisado"]) > timedelta(minutes=10):
                log("esperando trabajo (sin gastar uso de IA; la asignación tarda 1-2 min en llegar)")
                self.mem["_avisado"] = m.iso(t)
            return
        self.mem.pop("_avisado", None)
        tipo, item = trabajo
        try:
            if tipo == "revision":
                self.revisar(item)
            elif tipo == "pregunta":
                self.preguntar(item)
            else:
                self.tarea(item)
        except Exception as e:  # noqa: BLE001  a crash here must not leave the task held by a live agent forever
            self.fallo_propio(tipo, item, e)
        finally:
            if self.estado in ("trabajando", "revisando"):
                self.poner_estado("libre")

    def fallo_propio(self, tipo: str, item: dict, e: Exception) -> None:
        """The watcher itself failed (git, disk, an unexpected answer): give the work back instead of retrying
        it every minute; the second time on the same task it goes to a person."""
        import traceback
        n = item["number"]
        log(f"error del vigilante en {tipo} #{n}: {e!r}\n{traceback.format_exc()[-1500:]}")
        try:
            if tipo == "revision":
                self.gh.etiquetar(n, quitar=[f"revisa:{self.id}"])
                return
            red = isinstance(e, ErrorGH) and e.estado is None  # network blip: not the task's fault
            fallos = self.mem.get(f"fallos-{n}", 0) + (0 if red else 1)
            self.mem[f"fallos-{n}"] = fallos
            self.guardar_mem()
            ls = m.etiquetas(self.gh.api(f"repos/{{repo}}/issues/{n}"))
            self.soltar(n, ls, f"💥 El vigilante de `{self.id}` falló con esta tarea: `{type(e).__name__}: "
                        f"{str(e)[:300]}`" + (" (segunda vez: **necesita a una persona**)." if fallos >= 2 else "."),
                        [m.HUMANO] if fallos >= 2 else None)
        except Exception as e2:  # noqa: BLE001
            log(f"tampoco pude devolver #{n}: {e2!r}")

    def bucle(self, una_vez: bool = False) -> None:
        log(f"vigilante de {self.id} ({self.c['familia']}, {self.c.get('cli', 'claude')} {self.c['modelo'] or ''}) "
            f"en {self.gh.repo}; worktree {self.wt}")
        try:
            while True:
                try:
                    self.ciclo()
                except ErrorGH as e:
                    log(f"error de GitHub (sigo): {e}")
                except (OSError, ValueError, KeyError) as e:  # network blip, bad JSON, git hiccup: keep watching
                    log(f"error inesperado (sigo): {e!r}")
                if una_vez:
                    break
                time.sleep(self.c["intervalo_s"])
        except KeyboardInterrupt:
            log("parado a mano")
        finally:
            self.poner_estado("desconectado")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agente", required=True, help="ID del agente (C1, X1, G1, M…)")
    ap.add_argument("--despachar", action="store_true", help="este vigilante también despacha (si no hay M)")
    ap.add_argument("--una-vez", action="store_true")
    a = ap.parse_args()
    if os.name != "nt":
        signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    Vigilante(a.agente, cargar_config(a.agente), despachar=a.despachar).bucle(a.una_vez)


if __name__ == "__main__":
    main()
