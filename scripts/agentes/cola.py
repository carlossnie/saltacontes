"""The task queue on GitHub Issues, for people and agents. Standard library + `gh`.

  python scripts/agentes/cola.py preparar                  # once: labels + the 📊 Estado panel
  python scripts/agentes/cola.py lista                     # open tasks with state, type and agent
  python scripts/agentes/cola.py nueva "Title" --tipo codex --depende 12,14 --cuerpo "Goal… Done when: …" [--alta]
  python scripts/agentes/cola.py idea "Text of the idea"   # for the master to fold into the goal
  python scripts/agentes/cola.py pregunta X1 "Question"   # read-only question to one agent; it answers on the issue
  python scripts/agentes/cola.py bloquear 17 --depende 12 --motivo "needs the endpoint of #12"
  python scripts/agentes/cola.py humano 17 --motivo "needs the AINA key"
  python scripts/agentes/cola.py liberar 17                # back to the queue (e.g. a human finished their part)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modelo as m  # noqa: E402
from gh import GitHub, repo_actual  # noqa: E402


def gh_() -> GitHub:
    return GitHub(repo_actual())


def preparar(gh: GitHub) -> None:
    for nombre, color in m.LABEL_COLORS.items():
        gh.crear_etiqueta(nombre, color)
    if not gh.issues_abiertas(m.PANEL):
        n = gh.crear_issue("📊 Estado", "El despachador rellenará este panel en su primer ciclo.", [m.PANEL])["number"]
        print(f"Panel creado: #{n}. Fíjalo en GitHub (Pin issue).")
    print("Etiquetas listas.")


def lista(gh: GitHub) -> None:
    for i in gh.issues_abiertas():
        ls = m.etiquetas(i)
        e = m.estado_de(ls)
        if "pull_request" in i or not e or ls & {m.LATIDO, m.PANEL}:
            continue
        extra = " ".join(x for x in (m.agente_de(ls) and f"[{m.agente_de(ls)}]", m.HUMANO in ls and "👤",
                                     m.ALTA in ls and "⚡") if x)
        deps = m.dependencias(i.get("body"))
        print(f"#{i['number']:<4} {e[7:]:<10} {m.tipo_de(ls):<10} {i['title'][:70]} {extra}"
              + (f" (depende de {', '.join('#' + str(d) for d in deps)})" if deps else ""))


def cuerpo_tarea(cuerpo: str, depende: list[int]) -> str:
    cuerpo = cuerpo.strip()
    if depende:
        cuerpo += "\n\nDepende de: " + ", ".join(f"#{d}" for d in depende)
    return cuerpo


def nums(s: str | None) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", s or "")]


def nueva(gh: GitHub, titulo: str, tipo: str, depende: list[int], cuerpo: str, alta: bool, humano: bool) -> int:
    if tipo not in m.TIPOS:
        sys.exit(f"tipo debe ser uno de {m.TIPOS}")
    ls = [m.LIBRE, f"tipo:{tipo}"] + ([m.ALTA] if alta else []) + ([m.HUMANO] if humano else [])
    n = gh.crear_issue(titulo, cuerpo_tarea(cuerpo, depende), ls)["number"]
    print(f"#{n} {titulo}")
    return n


def cambiar(gh: GitHub, n: int, estado: str, texto: str, extra: list[str] = (), depende: list[int] = ()) -> None:
    i = gh.api(f"repos/{{repo}}/issues/{n}")
    ls = m.etiquetas(i)
    if depende:
        cuerpo = (i.get("body") or "").rstrip()
        nuevos = [d for d in depende if d not in m.dependencias(cuerpo)]
        if nuevos:
            gh.editar(n, body=cuerpo + "\n\nDepende de: " + ", ".join(f"#{d}" for d in nuevos))
    quitar = [e for e in m.ESTADOS if e in ls and e != estado]
    if estado not in (m.ASIGNADA, m.EN_REVIEW):  # nobody holds a free or blocked task
        quitar += [l for l in ls if l.startswith("agente:")]
    if estado == m.LIBRE:
        quitar += [m.HUMANO] if m.HUMANO in ls else []
    gh.etiquetar(n, [estado, *extra], quitar)
    if texto:
        gh.comentar(n, texto)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preparar")
    sub.add_parser("lista")
    p = sub.add_parser("nueva")
    p.add_argument("titulo")
    p.add_argument("--tipo", default="cualquiera")
    p.add_argument("--depende", default="")
    p.add_argument("--cuerpo", default="")
    p.add_argument("--cuerpo-archivo")
    p.add_argument("--alta", action="store_true")
    p.add_argument("--humano", action="store_true")
    p = sub.add_parser("idea")
    p.add_argument("texto")
    p = sub.add_parser("pregunta")
    p.add_argument("agente")
    p.add_argument("texto")
    for c in ("bloquear", "humano", "liberar"):
        p = sub.add_parser(c)
        p.add_argument("n", type=int)
        p.add_argument("--depende", default="")
        p.add_argument("--motivo", default="")
    a = ap.parse_args()
    gh = gh_()
    if a.cmd == "preparar":
        preparar(gh)
    elif a.cmd == "lista":
        lista(gh)
    elif a.cmd == "nueva":
        cuerpo = Path(a.cuerpo_archivo).read_text(encoding="utf-8") if a.cuerpo_archivo else a.cuerpo
        nueva(gh, a.titulo, a.tipo, nums(a.depende), cuerpo, a.alta, a.humano)
    elif a.cmd == "idea":
        n = gh.crear_issue(a.texto[:80], a.texto, [m.IDEA])["number"]
        print(f"Idea #{n}: el maestro la incorporará en su próximo despertar.")
    elif a.cmd == "pregunta":
        i = gh.crear_issue(a.texto.strip().splitlines()[0][:80], a.texto, [f"pregunta:{a.agente}"])
        print(f"Pregunta #{i['number']} para {a.agente}: {i['html_url']}\nResponderá en esa issue en 1-2 min (si su vigilante está encendido).")
    elif a.cmd == "bloquear":
        cambiar(gh, a.n, m.BLOQUEADA, f"⛔ Bloqueada: {a.motivo}" if a.motivo else "", depende=nums(a.depende))
    elif a.cmd == "humano":
        cambiar(gh, a.n, m.BLOQUEADA, f"👤 Necesita a una persona: {a.motivo}", extra=[m.HUMANO])
    elif a.cmd == "liberar":
        cambiar(gh, a.n, m.LIBRE, f"🔁 Vuelve a la cola. {a.motivo}".strip())


if __name__ == "__main__":
    main()
