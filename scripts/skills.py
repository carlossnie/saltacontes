"""List and check the project's skills (`.claude/skills/<name>/SKILL.md`), for every agent and person.

  python scripts/skills.py            # name, when to use it, path (read the SKILL.md of the one that fits)
  python scripts/skills.py --check    # validate every skill (CI runs it through tests/test_skills.py)

Claude Code loads these skills by itself; Codex and Antigravity read the SKILL.md a task names. Guide: docs/skills.md.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / ".claude" / "skills"
NOMBRE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def leer(skill_md: Path) -> dict:
    texto = skill_md.read_text(encoding="utf-8")
    mt = re.match(r"^---\s*\n(.*?)\n---\s*\n", texto, re.S)
    meta = {}
    for linea in (mt.group(1) if mt else "").splitlines():
        if ":" in linea and not linea.startswith(" "):
            k, v = linea.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return {"carpeta": skill_md.parent.name, "ruta": skill_md.relative_to(RAIZ).as_posix(),
            "name": meta.get("name", ""), "description": meta.get("description", ""), "cuerpo": bool(mt)}


def skills() -> list[dict]:
    return [leer(p) for p in sorted(CARPETA.glob("*/SKILL.md"))]


def errores(lista: list[dict]) -> list[str]:
    out = []
    for s in lista:
        donde = s["ruta"]
        if not s["cuerpo"]:
            out.append(f"{donde}: falta la cabecera `---` con name y description")
            continue
        if s["name"] != s["carpeta"]:
            out.append(f"{donde}: name `{s['name']}` debe ser igual que la carpeta `{s['carpeta']}`")
        if not NOMBRE_RE.match(s["carpeta"]):
            out.append(f"{donde}: la carpeta debe ir en minúsculas-con-guiones")
        if len(s["description"]) < 20:
            out.append(f"{donde}: falta description (di qué hace y cuándo usarla)")
    return out


def corto(texto: str, n: int = 110) -> str:
    texto = re.split(r" — |\. ", texto, maxsplit=1)[0]
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    lista = skills()
    if a.check:
        errs = errores(lista)
        for s in lista:
            if len(s["description"]) > 1024:
                print(f"aviso: {s['ruta']}: description de {len(s['description'])} caracteres; "
                      "algunas herramientas solo leen los primeros 1024")
        print("\n".join(errs) if errs else f"OK: {len(lista)} skills")
        sys.exit(1 if errs else 0)
    for s in lista:
        print(f"{s['name']:<24} {corto(s['description'])}\n{'':<24} {s['ruta']}")


if __name__ == "__main__":
    main()
