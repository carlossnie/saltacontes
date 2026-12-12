"""Thin wrapper over `gh api` (REST only) and `git`. Standard library only; works on Linux, macOS and Windows."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


class ErrorGH(RuntimeError):
    def __init__(self, msg: str, estado: int | None = None):
        super().__init__(msg)
        self.estado = estado


def _bin(nombre: str) -> str:
    ruta = shutil.which(nombre)
    if not ruta:
        sys.exit(f"Falta `{nombre}` en el PATH. Instálalo (y `gh auth login` para gh).")
    return ruta


def run(cmd: list[str], *, cwd: Path | str | None = None, entrada: str | None = None,
        check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run([_bin(cmd[0]), *cmd[1:]], cwd=cwd, input=entrada, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        raise ErrorGH(f"{' '.join(cmd[:4])}…: {(p.stderr or p.stdout).strip()[:400]}")
    return p


def git(*args: str, cwd: Path | str | None = None, check: bool = True) -> str:
    return run(["git", *args], cwd=cwd or RAIZ, check=check).stdout.strip()


def repo_actual(cwd: Path | str | None = None) -> str:
    """owner/name from the `origin` remote (https or ssh)."""
    url = git("remote", "get-url", "origin", cwd=cwd)
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if not m:
        # cloud sandboxes use a local proxy URL like http://…/git/owner/name
        m = re.search(r"/git/([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if not m:
        sys.exit(f"No sé qué repo de GitHub es `{url}`: pon \"repo\": \"owner/name\" en .agents/local.json")
    return m.group(1)


class GitHub:
    def __init__(self, repo: str):
        self.repo = repo
        self.llamadas = 0

    def api(self, ruta: str, metodo: str = "GET", datos: dict | None = None, *, intentos: int = 3):
        ruta = ruta.replace("{repo}", self.repo)
        cmd = ["gh", "api", ruta, "--method", metodo, "-H", "Accept: application/vnd.github+json",
               "--include"]
        if datos is not None:
            cmd += ["--input", "-"]
        for n in range(intentos):
            self.llamadas += 1
            p = run(cmd, entrada=json.dumps(datos) if datos is not None else None, check=False)
            cabecera, _, cuerpo = p.stdout.replace("\r\n", "\n").partition("\n\n")
            m = re.match(r"HTTP/\S+\s+(\d+)", cabecera)
            estado = int(m.group(1)) if m else None
            if p.returncode == 0:
                return json.loads(cuerpo) if cuerpo.strip() else None
            reintentar = estado is None or estado >= 500 or estado == 429 or (
                estado == 403 and "rate limit" in (cuerpo + p.stderr).lower())
            if not reintentar or n == intentos - 1:
                raise ErrorGH(f"{metodo} {ruta} -> {estado}: {(cuerpo or p.stderr).strip()[:300]}", estado)
            time.sleep(2 * (n + 1) ** 2)

    def paginas(self, ruta: str, maximo: int = 10) -> list:
        sep = "&" if "?" in ruta else "?"
        out: list = []
        for page in range(1, maximo + 1):
            lote = self.api(f"{ruta}{sep}per_page=100&page={page}") or []
            out += lote
            if len(lote) < 100:
                break
        return out

    # --- helpers ---------------------------------------------------------------------------------
    def issues_abiertas(self, etiqueta: str | None = None) -> list[dict]:
        q = "repos/{repo}/issues?state=open" + (f"&labels={etiqueta}" if etiqueta else "")
        return self.paginas(q)

    def etiquetar(self, n: int, poner=(), quitar=()) -> None:
        # Add first, then remove: if this is cut halfway (Ctrl+C), the issue still has a usable state.
        if poner:
            for l in poner:
                self.crear_etiqueta(l)
            self.api(f"repos/{{repo}}/issues/{n}/labels", "POST", {"labels": list(poner)})
        for l in quitar:
            try:
                self.api(f"repos/{{repo}}/issues/{n}/labels/{_url(l)}", "DELETE")
            except ErrorGH as e:
                if e.estado != 404:
                    raise

    _etiquetas_vistas: set[str] = set()

    def crear_etiqueta(self, nombre: str, color: str | None = None) -> None:
        if nombre in self._etiquetas_vistas:
            return
        from modelo import LABEL_COLORS
        color = color or LABEL_COLORS.get(nombre) or ("bfd4f2" if nombre.startswith(("agente:", "revisa:", "pregunta:"))
                                                     else "ededed")
        try:
            self.api("repos/{repo}/labels", "POST", {"name": nombre, "color": color})
        except ErrorGH as e:
            if e.estado != 422:  # 422 = already exists
                raise
        self._etiquetas_vistas.add(nombre)

    def comentar(self, n: int, texto: str) -> dict:
        return self.api(f"repos/{{repo}}/issues/{n}/comments", "POST", {"body": texto})

    def editar(self, n: int, **campos) -> dict:
        return self.api(f"repos/{{repo}}/issues/{n}", "PATCH", campos)

    def crear_issue(self, titulo: str, cuerpo: str, etiquetas: list[str]) -> dict:
        for l in etiquetas:
            self.crear_etiqueta(l)
        return self.api("repos/{repo}/issues", "POST", {"title": titulo, "body": cuerpo, "labels": etiquetas})

    def login(self) -> str:
        return self.api("user")["login"]


def _url(s: str) -> str:
    from urllib.parse import quote
    return quote(s, safe="")
