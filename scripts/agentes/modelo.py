"""Pure rules of the multi-agent queue: no network, no git, fully unit-tested (tests/test_agentes.py).

The dispatcher reads GitHub into plain dicts, calls `planificar()` and applies the actions it returns.
Everything here is deterministic: same state + same time -> same actions.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

# ---- labels -------------------------------------------------------------------------------------
LIBRE, ASIGNADA, BLOQUEADA, EN_REVIEW, HECHA = (
    "estado:libre", "estado:asignada", "estado:bloqueada", "estado:en-review", "estado:hecha")
ESTADOS = (LIBRE, ASIGNADA, BLOQUEADA, EN_REVIEW, HECHA)
TIPOS = ("claude", "codex", "gemini", "projects", "cualquiera")
IDEA, IDEA_PROCESADA, HUMANO, LATIDO, PANEL, ALTA = (
    "idea", "idea:procesada", "necesita-humano", "latido", "panel", "prioridad:alta")

RESPONDIDA = "pregunta:respondida"  # a question issue (`pregunta:<agent>`) the agent has answered and closed

LABEL_COLORS = {
    RESPONDIDA: "c2e0c6",  # created by `cola.py preparar`
    LIBRE: "0e8a16", ASIGNADA: "1d76db", BLOQUEADA: "b60205", EN_REVIEW: "fbca04", HECHA: "5319e7",
    **{f"tipo:{t}": "c5def5" for t in TIPOS},
    IDEA: "d4c5f9", IDEA_PROCESADA: "ededed", HUMANO: "e99695", LATIDO: "bfdadc", PANEL: "000000",
    ALTA: "d93f0b",
}

# ---- tunables (minutes) ---------------------------------------------------------------------------
LATIDO_MAX = 10          # no heartbeat for this long -> agent offline, its work goes back to the queue
OTRO_TIPO_TRAS = 15      # a free task with no agent of its type online goes to any type after this
MAESTRO_MIN_ENTRE = 10   # minimum gap between two master runs

DEPENDE_RE = re.compile(r"^\s*(?:\*\*)?Depende de:?(?:\*\*)?:?\s*(.*)$", re.I | re.M)
NUM_RE = re.compile(r"#(\d+)")
RAMA_RE = re.compile(r"^tarea/(\d+)-")
LATIDO_RE = re.compile(r"<!--\s*latido\s+(\{.*?\})\s*-->", re.S)
AUTOR_RE = re.compile(r"<!--\s*autor\s+(\{.*?\})\s*-->", re.S)
REVISION_RE = re.compile(r"<!--\s*revision\s+(\{.*?\})\s*-->", re.S)
VEREDICTO_RE = re.compile(r"VEREDICTO:\s*\**\s*(aprueba|cambios)", re.I)

# What each CLI prints when the subscription runs out (matched case-insensitively on the last lines).
LIMITE_RE = re.compile(
    r"(hit your (session|weekly|opus|sonnet|usage)? ?limit|usage limit|limit reached|rate.?limit"
    r"|quota|resource.?exhausted|too many requests|\b429\b|out of credits|insufficient.?credit"
    r"|try again (at|in|later))", re.I)
# The CLI cannot log in: stop the watcher instead of failing every task in the queue.
AUTH_RE = re.compile(
    r"(failed to authenticate|auth(entication)? (error|failed)|not logged in|please (log|sign) ?in|run `?\w+ (auth )?login"
    r"|invalid api key|invalid_api_key)", re.I)
RESET_RE = re.compile(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", re.I)


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def fecha(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slug(texto: str, n: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")
    return s[:n].strip("-") or "tarea"


def dependencias(cuerpo: str | None) -> list[int]:
    """Issue numbers in every `Depende de: #3, #5` line of an issue body."""
    out: list[int] = []
    for linea in DEPENDE_RE.findall(cuerpo or ""):
        out += [int(x) for x in NUM_RE.findall(linea)]
    return sorted(set(out))


def _json_marca(regex: re.Pattern, texto: str | None) -> dict | None:
    ms = regex.findall(texto or "")
    if not ms:
        return None
    try:
        return json.loads(ms[-1])
    except json.JSONDecodeError:
        return None


def marca(nombre: str, datos: dict) -> str:
    return f"<!-- {nombre} {json.dumps(datos, ensure_ascii=False, sort_keys=True)} -->"


def leer_latido(cuerpo: str | None) -> dict | None:
    return _json_marca(LATIDO_RE, cuerpo)


def leer_autor(cuerpo: str | None) -> dict | None:
    return _json_marca(AUTOR_RE, cuerpo)


def leer_revision(cuerpo: str | None) -> dict | None:
    return _json_marca(REVISION_RE, cuerpo)


def poner_marca(cuerpo: str | None, nombre: str, datos: dict) -> str:
    """Replace (or append) the `<!-- nombre {...} -->` marker in a body."""
    rx = re.compile(r"<!--\s*" + nombre + r"\s+\{.*?\}\s*-->", re.S)
    nueva = marca(nombre, datos)
    cuerpo = cuerpo or ""
    if rx.search(cuerpo):
        return rx.sub(lambda _: nueva, cuerpo)
    return (cuerpo.rstrip() + "\n\n" + nueva).lstrip()


def veredicto(texto: str | None) -> str | None:
    ms = VEREDICTO_RE.findall(texto or "")
    return ms[-1].lower() if ms else None


def limite_agotado(salida: str, *, extra: str | None = None) -> bool:
    cola = "\n".join((salida or "").splitlines()[-60:])
    if extra and re.search(extra, cola, re.I):
        return True
    return bool(LIMITE_RE.search(cola))


def sin_sesion(salida: str) -> bool:
    return bool(AUTH_RE.search("\n".join((salida or "").splitlines()[-60:])))


RETRASO_LISTADO = timedelta(minutes=3)


def corregir_retraso(items: list[dict], esperadas: dict[int, tuple[set[str], datetime]], t: datetime) -> None:
    """GitHub's issue listing can lag a minute behind a label change. For a few minutes after the dispatcher
    changes labels, trust what it wrote over what the listing returns (in place); forget entries once they show."""
    for n in [k for k, (_, ts) in esperadas.items() if t - ts > RETRASO_LISTADO]:
        del esperadas[n]
    for i in items:
        e = esperadas.get(i["number"])
        if not e:
            continue
        if etiquetas(i) == e[0]:
            del esperadas[i["number"]]
        else:
            i["labels"] = [{"name": l} for l in sorted(e[0])]


def hora_reset(salida: str, t: datetime, *, por_defecto_min: int = 30) -> datetime:
    """When to try again after a usage limit: the `resets 3pm` hint if any (local time), else +30 min."""
    m = RESET_RE.search("\n".join((salida or "").splitlines()[-60:]))
    if m:
        h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
        if ap == "pm" and h < 12:
            h += 12
        if ap == "am" and h == 12:
            h = 0
        if 0 <= h < 24:
            local = t.astimezone()
            r = local.replace(hour=h, minute=mi, second=0, microsecond=0)
            if r <= local:
                r += timedelta(days=1)
            return r.astimezone(timezone.utc) + timedelta(minutes=2)
    return t + timedelta(minutes=por_defecto_min)


# ---- state ----------------------------------------------------------------------------------------
@dataclass
class Agente:
    id: str
    herramienta: str
    persona: str
    tipos: list[str]
    estado: str              # libre | trabajando | revisando | sin-uso | desconectado
    ts: datetime | None
    issue: int = 0           # number of the heartbeat issue
    hasta: datetime | None = None

    def conectado(self, t: datetime) -> bool:
        if self.estado in ("desconectado",) or self.ts is None:
            return False
        if self.estado == "sin-uso" and (self.hasta is None or self.hasta > t):
            return False
        return t - self.ts <= timedelta(minutes=LATIDO_MAX)

    def acepta(self, tipo: str) -> bool:
        return tipo in self.tipos or (tipo == "cualquiera" and bool(self.tipos))


def agente_desde_issue(issue: dict) -> Agente | None:
    d = leer_latido(issue.get("body"))
    if not d or not d.get("agente"):
        return None
    herr = d.get("herramienta", "?")
    return Agente(
        id=d["agente"], herramienta=herr, persona=d.get("persona", "?"),
        tipos=list(d["tipos"] if "tipos" in d else [herr, "cualquiera"]), estado=d.get("estado", "libre"),
        ts=fecha(d.get("ts")), issue=issue.get("number", 0), hasta=fecha(d.get("hasta")))


QUIETO = timedelta(minutes=2)
# When a cut left two states: the one the interrupted step was moving to wins.
REPARAR = (HECHA, EN_REVIEW, BLOQUEADA, LIBRE, ASIGNADA)


def es_tarea(ls: set[str]) -> bool:
    if ls & {LATIDO, PANEL, IDEA}:
        return False
    return bool(estado_de(ls)) or any(l.startswith(("tipo:", "agente:")) for l in ls)


def etiquetas(issue: dict) -> set[str]:
    return {(l["name"] if isinstance(l, dict) else l) for l in issue.get("labels", [])}


def estado_de(labels: set[str]) -> str | None:
    return next((e for e in ESTADOS if e in labels), None)


def agente_de(labels: set[str], prefijo: str = "agente:") -> str | None:
    return next((l[len(prefijo):] for l in sorted(labels) if l.startswith(prefijo)), None)


def tipo_de(labels: set[str]) -> str:
    return next((l[5:] for l in sorted(labels) if l.startswith("tipo:")), "cualquiera")


@dataclass
class Revision:
    login: str
    agente: str
    herramienta: str
    veredicto: str
    sha: str


@dataclass
class PR:
    number: int
    rama: str
    sha: str
    login: str               # GitHub user who opened it
    cuerpo: str
    labels: set[str]
    revisiones: list[Revision] = field(default_factory=list)
    checks: str = "pendiente"   # pendiente | ok | falla | ninguno
    archivos: list[str] | None = None   # changed paths; None = unknown (then cross-review is required)

    @property
    def riesgo_bajo(self) -> bool:
        return riesgo_bajo(self.archivos)

    @property
    def autor(self) -> dict:
        return leer_autor(self.cuerpo) or {}

    @property
    def issue(self) -> int | None:
        if self.autor.get("issue"):
            return int(self.autor["issue"])
        m = RAMA_RE.match(self.rama)
        return int(m.group(1)) if m else None

    def revision_valida(self) -> Revision | None:
        """Latest review of the current commit by a different tool or a different person."""
        a = self.autor
        for r in reversed(self.revisiones):
            if r.sha != self.sha or r.agente == a.get("agente"):
                continue
            if r.herramienta != a.get("herramienta") or r.login != self.login:
                return r
        return None


# Review by risk: a PR that only touches one page folder (or docs) may merge on green CI without cross-review.
# Shared frontend (`frontend/comu/`), backend, tests, contracts, CI, scripts and root files always need review.
RIESGO_BAJO_RE = re.compile(r"^(?:frontend/(?!comu/)[^/]+/|docs/)")


def riesgo_bajo(archivos: list[str] | None) -> bool:
    return bool(archivos) and all(RIESGO_BAJO_RE.match(f) for f in archivos)


def checks_de(check_runs: list[dict]) -> str:
    runs = [c for c in check_runs if c.get("name") != "automerge"]
    if not runs:
        return "ninguno"
    if any(c.get("status") != "completed" for c in runs):
        return "pendiente"
    if all(c.get("conclusion") in ("success", "skipped", "neutral") for c in runs):
        return "ok"
    return "falla"


@dataclass
class Accion:
    tipo: str                # etiquetas | comentar | fusionar | reabrir | cerrar | maestro
    numero: int = 0
    poner: list[str] = field(default_factory=list)
    quitar: list[str] = field(default_factory=list)
    texto: str = ""

    def __repr__(self) -> str:
        bits = [self.tipo, f"#{self.numero}" if self.numero else ""]
        if self.poner:
            bits.append("+" + ",".join(self.poner))
        if self.quitar:
            bits.append("-" + ",".join(self.quitar))
        if self.texto:
            bits.append(repr(self.texto[:60]))
        return " ".join(b for b in bits if b)


def _etq(n: int, poner=(), quitar=()) -> Accion:
    return Accion("etiquetas", n, list(poner), list(quitar))


def _com(n: int, texto: str) -> Accion:
    return Accion("comentar", n, texto=texto)


def planificar(issues: list[dict], prs: list[PR], agentes: list[Agente], t: datetime) -> list[Accion]:
    """One dispatcher cycle. `issues` are the open issues (not PRs) with labels/body/updated_at."""
    acc: list[Accion] = []
    abiertas = {i["number"] for i in issues}
    tareas = [i for i in issues if es_tarea(etiquetas(i))]
    por_num = {i["number"]: i for i in tareas}
    labels = {i["number"]: set(etiquetas(i)) for i in tareas}  # mutated as we plan
    ag = {a.id: a for a in agentes}
    online = {a.id for a in agentes if a.conectado(t)}

    def mover(n: int, nuevo: str, agente: str | None = None, quitar_agente: bool = True) -> None:
        ls = labels[n]
        quitar = [e for e in ESTADOS if e in ls and e != nuevo]
        if quitar_agente:
            quitar += [l for l in ls if l.startswith("agente:") and l != f"agente:{agente}"]
        poner = [x for x in (nuevo, f"agente:{agente}" if agente else None) if x and x not in ls]
        if poner or quitar:
            acc.append(_etq(n, poner, quitar))
            ls.difference_update(quitar)
            ls.update(poner)

    # 0. repair half-written states (a watcher stopped in the middle of a label change). Only issues that
    #    have been quiet for a while: a change in flight also shows two states for a second.
    for n, i in por_num.items():
        ls = labels[n]
        if t - (fecha(i.get("updated_at")) or t) < QUIETO:
            continue
        estados = [e for e in ESTADOS if e in ls]
        quien = agente_de(ls)
        if len(estados) == 1 and not (estados[0] == ASIGNADA and not quien):
            continue
        if not estados:
            nuevo = BLOQUEADA if HUMANO in ls else LIBRE
        elif ASIGNADA in estados and len(estados) == 1:
            nuevo = LIBRE  # assigned to nobody
        else:
            nuevo = next(e for e in REPARAR if e in estados)
            if HUMANO in ls and nuevo in (LIBRE, ASIGNADA):
                nuevo = BLOQUEADA
        mover(n, nuevo, quien if nuevo != LIBRE else None, quitar_agente=nuevo == LIBRE)

    # 1. dependencies
    for n, i in por_num.items():
        ls, deps = labels[n], dependencias(i.get("body"))
        pendientes = [d for d in deps if d in abiertas]
        if pendientes and LIBRE in ls:
            mover(n, BLOQUEADA)
        elif deps and not pendientes and BLOQUEADA in ls:
            # A human step (`necesita-humano`) also becomes «libre»: ready for the person; agents never take it.
            mover(n, LIBRE)
            acc.append(_com(n, "🔓 Dependencias resueltas: " + ("lista para una persona." if HUMANO in ls
                                                                 else "vuelve a la cola.")))

    # 1b. an `agente:` label only means something while the agent holds the task (assigned or its PR in review).
    #     An agent that handed the task to a person (`cola.py humano`) or blocked it leaves a stale one behind.
    for n, i in por_num.items():
        ls = labels[n]
        viejas = [l for l in ls if l.startswith("agente:")]
        if viejas and not ls & {ASIGNADA, EN_REVIEW} and estado_de(ls) and t - (fecha(i.get("updated_at")) or t) >= QUIETO:
            acc.append(_etq(n, quitar=viejas))
            ls.difference_update(viejas)

    # 2. work held by agents that went away (or a half-written state: assigned to nobody, or two states)
    for n in por_num:
        ls = labels[n]
        quien = agente_de(ls)
        if ASIGNADA in ls and quien and quien not in online and sum(e in ls for e in ESTADOS) == 1:
            mover(n, LIBRE)
            acc.append(_com(n, f"⏏️ `{quien}` dejó de latir hace más de {LATIDO_MAX} min: la tarea vuelve "
                               f"a la cola. Si hay rama `tarea/{n}-…`, quien la coja sigue desde ahí."))

    ocupados = {agente_de(labels[n]) for n in por_num if ASIGNADA in labels[n]}
    for pr in prs:
        for l in pr.labels:
            if l.startswith("revisa:"):
                rid = l[7:]
                if rid not in online:
                    acc.append(_etq(pr.number, quitar=[l]))
                else:
                    ocupados.add(rid)

    def libres() -> list[Agente]:
        return [ag[a] for a in sorted(online)
                if a not in ocupados and ag[a].estado == "libre" and ag[a].tipos]

    def devolver(n: int, autor: str | None, motivo: str) -> None:
        if autor and autor in online and autor not in ocupados:
            mover(n, ASIGNADA, autor)
            ocupados.add(autor)
        else:
            mover(n, LIBRE)
        acc.append(_com(n, motivo))

    # 3. pull requests: merge, send back, or find a reviewer
    for pr in prs:
        n = pr.issue
        if n is None:
            continue
        if n not in abiertas:  # a follow-up PR on an already closed task would wait forever: reopen the task
            acc.append(Accion("reabrir", n))
            acc.append(_etq(n, [LIBRE], [HECHA]))
            acc.append(_com(n, f"🔁 La PR #{pr.number} sigue abierta aunque esta tarea estaba cerrada: vuelve a la "
                               "cola para terminarla (actualizar con `dev`, revisión y fusión). Si ya no hace falta, "
                               f"cierra la PR #{pr.number}."))
            continue
        en_review = n in labels and EN_REVIEW in labels[n]
        autor = pr.autor.get("agente") or (agente_de(labels[n]) if n in labels else None)
        rev = pr.revision_valida()
        if rev and rev.veredicto == "aprueba":
            if pr.checks in ("ok", "ninguno"):
                acc.append(Accion("fusionar", pr.number, texto=f"#{n}"))
            elif pr.checks == "falla" and en_review:
                devolver(n, autor, f"❌ La CI de la PR #{pr.number} falla: arréglala en la misma rama.")
            continue
        if rev and rev.veredicto == "cambios":
            if en_review:
                devolver(n, autor, f"✍️ La revisión de `{rev.agente}` pide cambios en la PR #{pr.number}: "
                                   "léela y corrige en la misma rama.")
            continue
        if not en_review:
            continue
        if pr.checks == "falla":
            devolver(n, autor, f"❌ La CI de la PR #{pr.number} falla: arréglala antes de la revisión.")
            continue
        if pr.riesgo_bajo and pr.checks in ("ok", "ninguno"):  # low risk: green CI is enough, no cross-review
            acc.append(Accion("fusionar", pr.number, texto=f"#{n}"))
            continue
        if any(l.startswith("revisa:") for l in pr.labels):
            continue
        a = pr.autor
        cands = [x for x in libres() if x.id != a.get("agente")]
        mejor = ([x for x in cands if x.herramienta != a.get("herramienta")]
                 or [x for x in cands if x.persona != pr.login])
        if mejor:
            acc.append(_etq(pr.number, [f"revisa:{mejor[0].id}"]))
            ocupados.add(mejor[0].id)

    # 4. assign free tasks
    pendientes = sorted(
        (n for n in por_num if LIBRE in labels[n] and HUMANO not in labels[n]),
        key=lambda n: (ALTA not in labels[n], n))
    for n in pendientes:
        disponibles = libres()
        if not disponibles:
            break
        tipo = tipo_de(labels[n])
        elegido = next((x for x in disponibles if x.acepta(tipo)), None)
        if elegido is None:
            alguien_del_tipo = any(ag[a].acepta(tipo) for a in online)
            espera = t - (fecha(por_num[n].get("updated_at")) or t)
            if not alguien_del_tipo and espera >= timedelta(minutes=OTRO_TIPO_TRAS):
                elegido = disponibles[0]
        if elegido:
            mover(n, ASIGNADA, elegido.id)
            ocupados.add(elegido.id)
    return acc


# ---- versions and decisions log ---------------------------------------------------------------------
DECISIONES_RE = re.compile(r"^#{1,4}\s*(?:decisions?|decisiones|decisi[oó]n)\b[^\n]*\n(.*?)(?=^#{1,4}\s|<!--|\Z)",
                           re.I | re.M | re.S)
NADA_RE = re.compile(r"^(?:-|—|n/?a|none|ninguna|ninguno|no decisions?|nothing)\.?$", re.I)
VERSION_RE = re.compile(r"^v(\d+)$")


def decisiones_de(cuerpo: str | None) -> list[str]:
    """Decision lines from the `## Decisions` section of a PR body (empty for "none")."""
    mt = DECISIONES_RE.search(cuerpo or "")
    if not mt:
        return []
    out: list[str] = []
    for linea in mt.group(1).splitlines():
        if not linea.strip():
            continue
        vineta = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", linea)
        t = linea[vineta.end():].strip() if vineta else linea.strip()
        if not vineta and out:
            break  # the list ended: what follows is the rest of the PR body
        if not NADA_RE.match(t):
            out.append(t)
        if not vineta:
            break  # a single plain line
    return out


def lineas_decisiones(pr: int, titulo: str, agente: str, fecha_iso: str, decisiones: list[str]) -> str:
    return "".join(f"- {fecha_iso[:10]} · PR #{pr} ({agente or '?'}, {titulo.strip()[:80]}): {d}\n"
                   for d in decisiones)


def siguiente_version(tags: list[str]) -> str:
    nums = [int(mt.group(1)) for t in tags if (mt := VERSION_RE.match(t or ""))]
    return f"v{max(nums, default=0) + 1}"


# ---- master wake-up ---------------------------------------------------------------------------------
def motivos_maestro(issues: list[dict], comentarios_goal: list[dict], agentes: list[Agente],
                    t: datetime, memoria: dict, prs: list[PR] = ()) -> tuple[list[str], dict]:
    """Why the AI master should run now (empty = let it sleep) and the memory to keep if it runs.

    `memoria` survives between cycles: last run time, ideas already sent, /goal comments seen and a
    fingerprint of "idle agents with nothing to do" so the same situation never wakes it twice.
    """
    ult = fecha(memoria.get("ultima"))
    if ult and t - ult < timedelta(minutes=MAESTRO_MIN_ENTRE):
        return [], memoria
    motivos: list[str] = []
    nueva = dict(memoria)
    ideas = [i for i in issues if IDEA in etiquetas(i) and IDEA_PROCESADA not in etiquetas(i)]
    if ideas:
        motivos.append("Nuevas ideas: " + ", ".join(f"#{i['number']}" for i in ideas))
        nueva["ideas"] = [i["number"] for i in ideas]
    vistos = set(memoria.get("goals", []))
    goals = [c for c in comentarios_goal if c["id"] not in vistos]
    if goals:
        motivos.append("Nuevo /goal: " + " | ".join(c["body"].strip()[:500] for c in goals))
        nueva["goals"] = sorted(vistos | {c["id"] for c in goals})[-50:]
    tareas = [i for i in issues if estado_de(etiquetas(i)) and HUMANO not in etiquetas(i)]
    cola = [i for i in tareas if etiquetas(i) & {LIBRE, ASIGNADA, EN_REVIEW}]
    libres_cola = [i for i in tareas if LIBRE in etiquetas(i)]
    ocupados = {agente_de(etiquetas(i)) for i in tareas if ASIGNADA in etiquetas(i)}
    ocupados |= {agente_de(p.labels, "revisa:") for p in prs}
    ociosos = sorted(a.id for a in agentes
                     if a.conectado(t) and a.estado == "libre" and a.tipos and a.id not in ocupados)
    huella = f"{sorted(i['number'] for i in tareas)}|{ociosos}"
    if ociosos and not libres_cola and huella != memoria.get("huella"):
        que = "la cola está vacía" if not cola else "no quedan tareas libres"
        motivos.append(f"Agentes libres sin trabajo ({', '.join(ociosos)}) y {que}: "
                       "comprueba el goal, parte tareas grandes o crea las siguientes.")
        nueva["huella"] = huella
    if motivos:
        nueva["ultima"] = iso(t)
    return motivos, nueva
