"""Rules of the multi-agent queue (scripts/agentes/modelo.py): pure functions, no network."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "agentes"))
import despachador  # noqa: E402
import modelo as m  # noqa: E402

T = datetime(2026, 12, 10, 16, 0, tzinfo=timezone.utc)


def issue(n, *labels, body="", updated=T):
    return {"number": n, "title": f"t{n}", "labels": [{"name": l} for l in labels], "body": body,
            "updated_at": m.iso(updated)}


def agente(id, herr="claude", estado="libre", hace=1, persona="ana", tipos=None):
    return m.Agente(id=id, herramienta=herr, persona=persona, tipos=tipos if tipos is not None else [herr, "cualquiera"],
                    estado=estado, ts=T - timedelta(minutes=hace))


def pr(n=50, issue_n=1, autor="C1", herr="claude", sha="abc", login="ana", labels=(), revs=(), checks="ok"):
    return m.PR(number=n, rama=f"tarea/{issue_n}-x", sha=sha, login=login, labels=set(labels),
                cuerpo=m.marca("autor", {"agente": autor, "herramienta": herr, "issue": issue_n}),
                revisiones=list(revs), checks=checks)


def etq(acc, n):
    return [(a.poner, a.quitar) for a in acc if a.tipo == "etiquetas" and a.numero == n]


def test_dependencias_y_marcas():
    assert m.dependencias("bla\nDepende de: #3, #5\n**Depende de:** #7") == [3, 5, 7]
    assert m.dependencias("no deps") == []
    c = m.poner_marca("hola", "autor", {"agente": "C1"})
    assert m.leer_autor(c) == {"agente": "C1"}
    assert m.leer_autor(m.poner_marca(c, "autor", {"agente": "X1"})) == {"agente": "X1"}
    assert m.veredicto("bla\nVEREDICTO: **aprueba**") == "aprueba"
    assert m.veredicto("VEREDICTO: cambios") == "cambios"
    assert m.slug("Hola, Món! 2026") == "hola-m-n-2026"


def test_limite_de_uso():
    assert m.limite_agotado("...\nYou've hit your session limit · resets 3pm")
    assert m.limite_agotado("Error: 429 RESOURCE_EXHAUSTED quota")
    assert not m.limite_agotado("all tests passed")
    r = m.hora_reset("nothing", T)
    assert r == T + timedelta(minutes=30)
    assert m.hora_reset("resets 3pm", T) > T


def test_asigna_por_tipo_y_prioridad():
    issues = [issue(1, m.LIBRE, "tipo:codex"), issue(2, m.LIBRE, "tipo:claude"), issue(3, m.LIBRE, m.ALTA)]
    acc = m.planificar(issues, [], [agente("C1"), agente("X1", "codex")], T)
    assert ([m.ASIGNADA, "agente:C1"], [m.LIBRE]) in etq(acc, 3)  # high priority first, any type
    assert ([m.ASIGNADA, "agente:X1"], [m.LIBRE]) in etq(acc, 1)
    assert etq(acc, 2) == []  # nobody left


def test_otro_tipo_solo_tras_espera_y_sin_agente_del_tipo():
    reciente = [issue(1, m.LIBRE, "tipo:gemini", updated=T - timedelta(minutes=5))]
    assert etq(m.planificar(reciente, [], [agente("C1")], T), 1) == []
    viejo = [issue(1, m.LIBRE, "tipo:gemini", updated=T - timedelta(minutes=20))]
    assert etq(m.planificar(viejo, [], [agente("C1")], T), 1)
    # a gemini agent exists but is busy: wait for it instead of giving it away
    ocupado = viejo + [issue(2, m.ASIGNADA, "agente:G1")]
    assert etq(m.planificar(ocupado, [], [agente("C1"), agente("G1", "gemini")], T), 1) == []


def test_no_asigna_a_desconectados_sin_uso_ni_maestro_ni_humano():
    issues = [issue(1, m.LIBRE), issue(2, m.LIBRE, m.HUMANO)]
    ags = [agente("C1", hace=30), agente("X1", "codex", estado="sin-uso"), agente("M", tipos=[])]
    ags[1].hasta = T + timedelta(hours=1)
    assert m.planificar(issues, [], ags, T) == []


def test_dependencias_bloquean_y_desbloquean():
    issues = [issue(1, m.LIBRE, body="Depende de: #2"), issue(2, m.ASIGNADA, "agente:C1"),
              issue(3, m.BLOQUEADA, "agente:X1", body="Depende de: #9")]
    acc = m.planificar(issues, [], [agente("C1")], T)
    assert ([m.BLOQUEADA], [m.LIBRE]) in etq(acc, 1)
    assert ([m.LIBRE], [m.BLOQUEADA, "agente:X1"]) in etq(acc, 3)  # #9 is closed


def test_libera_trabajo_de_agente_caido():
    acc = m.planificar([issue(1, m.ASIGNADA, "agente:C1")], [], [agente("C1", hace=11)], T)
    assert ([m.LIBRE], [m.ASIGNADA, "agente:C1"]) in etq(acc, 1)
    assert any(a.tipo == "comentar" and a.numero == 1 for a in acc)


def test_revision_cruzada_prefiere_otra_herramienta():
    issues = [issue(1, m.EN_REVIEW, "agente:C1")]
    ags = [agente("C1"), agente("C2"), agente("X1", "codex")]
    acc = m.planificar(issues, [pr()], ags, T)
    assert (["revisa:X1"], []) in etq(acc, 50)
    # only same-tool agents: another person's claude is fine, the same person's is not
    acc = m.planificar(issues, [pr()], [agente("C1"), agente("C2", persona="ana")], T)
    assert etq(acc, 50) == []
    acc = m.planificar(issues, [pr()], [agente("C1"), agente("C2", persona="bea")], T)
    assert (["revisa:C2"], []) in etq(acc, 50)


def test_fusiona_con_revision_valida_y_ci_ok():
    rev = m.Revision("bea", "X1", "codex", "aprueba", "abc")
    acc = m.planificar([issue(1, m.EN_REVIEW, "agente:C1")], [pr(revs=[rev])], [], T)
    assert [a.tipo for a in acc] == ["fusionar"]
    # stale review (older commit), or self-review with the same tool and person: no merge
    viejo = m.Revision("bea", "X1", "codex", "aprueba", "old")
    propio = m.Revision("ana", "C2", "claude", "aprueba", "abc")
    for r in (viejo, propio):
        assert not any(a.tipo == "fusionar" for a in m.planificar([issue(1, m.EN_REVIEW)], [pr(revs=[r])], [], T))
    # pending CI waits
    assert m.planificar([issue(1, m.EN_REVIEW)], [pr(revs=[rev], checks="pendiente")], [], T) == []


def test_riesgo_bajo_fusiona_sin_revision_cruzada():
    assert m.riesgo_bajo(["frontend/llegir/llegir.js", "docs/estat.md"])
    for malo in (None, [], ["frontend/comu/personatge.js"], ["frontend/comu/marca.css"], ["backend/app/x.py"],
                 ["frontend/llegir/a.js", "docs/API.md", "tests/t.py"], ["frontend/index.html"], ["contracts/escena.md"]):
        assert not m.riesgo_bajo(malo), malo
    iss = [issue(1, m.EN_REVIEW, "agente:C1")]
    p = pr()
    p.archivos = ["frontend/llegir/llegir.js"]
    assert [a.tipo for a in m.planificar(iss, [p], [agente("C1")], T)] == ["fusionar"]
    p.checks = "pendiente"          # CI not green yet: wait
    assert not any(a.tipo == "fusionar" for a in m.planificar(iss, [p], [agente("C1")], T))
    p = pr()
    p.archivos = ["frontend/comu/personatge.js"]   # shared file: still needs cross-review
    assert not any(a.tipo == "fusionar" for a in m.planificar(iss, [p], [agente("C1")], T))


def test_cambios_o_ci_rota_vuelven_al_autor():
    rev = m.Revision("bea", "X1", "codex", "cambios", "abc")
    acc = m.planificar([issue(1, m.EN_REVIEW, "agente:C1")], [pr(revs=[rev])], [agente("C1")], T)
    assert ([m.ASIGNADA], [m.EN_REVIEW]) in etq(acc, 1)
    acc = m.planificar([issue(1, m.EN_REVIEW, "agente:C1")], [pr(checks="falla")], [agente("C1", hace=30)], T)
    assert ([m.LIBRE], [m.EN_REVIEW, "agente:C1"]) in etq(acc, 1)  # author gone: back to the queue


def test_revisor_caido_suelta_la_pr():
    acc = m.planificar([issue(1, m.EN_REVIEW)], [pr(labels=["revisa:X1"])], [agente("X1", "codex", hace=20)], T)
    assert ([], ["revisa:X1"]) in etq(acc, 50)


def test_checks():
    assert m.checks_de([]) == "ninguno"
    assert m.checks_de([{"status": "completed", "conclusion": "success"}]) == "ok"
    assert m.checks_de([{"status": "in_progress"}]) == "pendiente"
    assert m.checks_de([{"status": "completed", "conclusion": "failure"}]) == "falla"


def test_maestro_solo_con_eventos_y_sin_repetir():
    ags = [agente("C1")]
    idea = issue(9, m.IDEA)
    mot, mem = m.motivos_maestro([idea, issue(1, m.ASIGNADA)], [], ags, T, {})
    assert mot and "#9" in mot[0]
    # throttled for 10 minutes
    assert m.motivos_maestro([idea], [], ags, T + timedelta(minutes=5), mem)[0] == []
    # idle agents with nothing to do wake it once, not every cycle
    mot, mem = m.motivos_maestro([], [], ags, T, {})
    assert mot
    assert m.motivos_maestro([], [], ags, T + timedelta(minutes=30), mem)[0] == []
    # an agent that was just assigned work is not idle even if its heartbeat still says "libre"
    assert m.motivos_maestro([issue(1, m.ASIGNADA, "agente:C1")], [], ags, T, {})[0] == []
    assert m.motivos_maestro([issue(1, m.EN_REVIEW)], [], ags, T, {}, [pr(labels=["revisa:C1"])])[0] == []
    # nothing happening: sleeps
    assert m.motivos_maestro([issue(1, m.LIBRE)], [], [agente("C1", estado="trabajando")], T, {})[0] == []
    # /goal comments, once each
    mot, mem = m.motivos_maestro([], [{"id": 1, "body": "/goal ship it"}], [], T, {})
    assert "ship it" in mot[0]
    assert m.motivos_maestro([], [{"id": 1, "body": "/goal ship it"}], [], T + timedelta(hours=1), mem)[0] == []


def test_sin_sesion():
    assert m.sin_sesion("Failed to authenticate: this login reached its time limit. Run `claude auth login`")
    assert m.sin_sesion("Error: Not logged in. Please run codex login")
    assert not m.sin_sesion("12 passed in 3.1s")


def test_corrige_listado_con_retraso():
    esperadas = {48: ({m.ASIGNADA, "agente:C1"}, T)}
    viejo = [issue(48, m.LIBRE), issue(53, m.LIBRE)]
    m.corregir_retraso(viejo, esperadas, T + timedelta(seconds=60))
    assert m.etiquetas(viejo[0]) == {m.ASIGNADA, "agente:C1"}
    # with the stale listing corrected, the same agent does not get a second task
    acc = m.planificar(viejo, [], [agente("C1")], T)
    assert etq(acc, 53) == []
    # once the listing catches up, or after a few minutes, the listing wins again
    al_dia = [issue(48, m.ASIGNADA, "agente:C1")]
    m.corregir_retraso(al_dia, esperadas, T + timedelta(seconds=90))
    assert esperadas == {}
    esperadas = {48: ({m.ASIGNADA}, T)}
    otra = [issue(48, m.LIBRE)]
    m.corregir_retraso(otra, esperadas, T + timedelta(minutes=5))
    assert m.etiquetas(otra[0]) == {m.LIBRE}


def test_repara_estados_a_medias():
    viejo = T - timedelta(minutes=5)
    acc = m.planificar([issue(1, m.ASIGNADA, "tipo:codex", updated=viejo)], [], [], T)
    assert ([m.LIBRE], [m.ASIGNADA]) in etq(acc, 1)
    # a stopped watcher was giving the task back: libre wins and the agent label goes
    acc = m.planificar([issue(2, m.LIBRE, m.ASIGNADA, "agente:C1", updated=viejo)], [], [agente("C1", estado="trabajando")], T)
    assert ([], [m.ASIGNADA, "agente:C1"]) in etq(acc, 2)
    # an agent was marking it as needing a person: bloqueada wins, the agent stays
    acc = m.planificar([issue(3, m.ASIGNADA, m.BLOQUEADA, m.HUMANO, "agente:G1", updated=viejo)], [], [], T)
    assert ([], [m.ASIGNADA]) in etq(acc, 3)
    # no state at all (the race seen on #58)
    acc = m.planificar([issue(4, "tipo:gemini", m.HUMANO, "agente:G1", updated=viejo)], [], [], T)
    assert ([m.BLOQUEADA], []) in etq(acc, 4)
    # a change in flight (updated seconds ago) is left alone
    assert m.planificar([issue(5, m.ASIGNADA, m.BLOQUEADA, m.HUMANO, "agente:G1")], [], [agente("G1")], T) == []


def test_etiqueta_de_agente_caducada():
    """An agent that handed its task to a person (`cola.py humano`) left `agente:G1` behind (#57, #58, #61)."""
    viejo = T - timedelta(minutes=5)
    acc = m.planificar([issue(1, m.BLOQUEADA, m.HUMANO, "agente:G1", updated=viejo),
                        issue(2, m.EN_REVIEW, "agente:X1", updated=viejo),
                        issue(3, m.ASIGNADA, "agente:C1", updated=viejo)], [], [agente("C1"), agente("X1", "codex")], T)
    assert ([], ["agente:G1"]) in etq(acc, 1)
    assert etq(acc, 2) == [] and etq(acc, 3) == []
    assert m.planificar([issue(4, m.BLOQUEADA, "agente:G1")], [], [], T) == []  # in flight: wait


def test_paso_humano_queda_libre_al_cerrar_dependencia():
    viejo = T - timedelta(minutes=5)
    acc = m.planificar([issue(7, m.BLOQUEADA, m.HUMANO, body="Depende de: #6", updated=viejo)], [], [agente("C1")], T)
    assert ([m.LIBRE], [m.BLOQUEADA]) in etq(acc, 7)
    assert any(a.tipo == "comentar" and "persona" in a.texto for a in acc)
    assert not any(a.tipo == "etiquetas" and "agente:C1" in a.poner for a in acc)  # never given to an agent


# ---- versions and decisions log ---------------------------------------------------------------------
def test_decisions_section_of_a_pr_body():
    cuerpo = ("Adds X.\n\n## Decisions\n- Whisper chunks of 1.5 s: lower latency\n* Dibuixat is the default style\n\n"
              "How to verify: pytest\n\n<!-- autor {\"agente\": \"C1\"} -->")
    assert m.decisiones_de(cuerpo) == ["Whisper chunks of 1.5 s: lower latency", "Dibuixat is the default style"]
    assert m.decisiones_de("## Decisions\nNone.\n\nHow to verify") == []
    assert m.decisiones_de("## Decisiones\nUsamos A.\nHow to verify") == ["Usamos A."]
    assert m.decisiones_de("No section here") == []


def test_decision_lines_and_next_version():
    assert m.lineas_decisiones(46, "#14 Tap a word", "C1", "2026-12-11T19:00:00Z", ["A", "B"]) == (
        "- 2026-12-11 · PR #46 (C1, #14 Tap a word): A\n- 2026-12-11 · PR #46 (C1, #14 Tap a word): B\n")
    assert m.siguiente_version([]) == "v1"
    assert m.siguiente_version(["v2", "v10", "beta"]) == "v11"


class _GHVersiones:
    """Fake GitHub for Despachador.version: dev is ahead of main, CI green, one merged PR with a decision."""
    repo = "o/r"

    def __init__(self, ci="success"):
        self.ci, self.escrito = ci, []

    def api(self, ruta, metodo="GET", datos=None, **_):
        self.escrito.append((metodo, ruta.split("?")[0], datos)) if metodo != "GET" else None
        if ruta.startswith("repos/{repo}/releases") and metodo == "GET":
            return [{"tag_name": "v1", "created_at": "2026-12-11T10:00:00Z"}]
        if "compare/" in ruta:
            return {"ahead_by": 2}
        if ruta.startswith("repos/{repo}/contents/") and metodo == "GET":
            hechos = [d for (mt, r, d) in self.escrito if mt == "PUT"]
            if not hechos:
                raise despachador.ErrorGH("no", 404)
            return {"content": hechos[-1]["content"], "sha": "f1"}
        if ruta.endswith("branches/dev"):
            return {"commit": {"sha": "abc123"}}
        if "check-runs" in ruta:
            return {"check_runs": [{"name": "tests", "status": "completed", "conclusion": self.ci}]}
        return {}

    def paginas(self, ruta, maximo=10):
        return [{"number": 46, "title": "#14 Tap a word", "merged_at": "2026-12-11T11:00:00Z",
                 "user": {"login": "IlyasO6"}, "body": "## Decisions\n- No limit on hints\n<!-- autor {\"agente\": \"C1\"} -->"}]


def test_version_logs_decisions_then_promotes_dev(monkeypatch):
    monkeypatch.setattr(m, "ahora", lambda: m.fecha("2026-12-11T12:00:00Z"))
    gh = _GHVersiones()
    d = despachador.Despachador(gh)
    d.version()  # first: commit the decision on dev, wait for its CI
    assert [(mt, r) for mt, r, _ in gh.escrito] == [("PUT", "repos/{repo}/contents/docs/decisiones.md")]
    import base64
    assert "PR #46 (C1, #14 Tap a word): No limit on hints" in base64.b64decode(gh.escrito[0][2]["content"]).decode()
    d.version()  # then: decision already logged -> fast-forward main and publish v2
    assert [(mt, r) for mt, r, _ in gh.escrito[1:]] == [("PATCH", "repos/{repo}/git/refs/heads/main"),
                                                        ("POST", "repos/{repo}/releases")]
    assert gh.escrito[1][2] == {"sha": "abc123", "force": False}
    assert gh.escrito[2][2]["tag_name"] == "v2"


def test_version_waits_for_green_ci(monkeypatch):
    monkeypatch.setattr(m, "ahora", lambda: m.fecha("2026-12-11T12:00:00Z"))
    gh = _GHVersiones(ci="failure")
    d = despachador.Despachador(gh)
    d.version()
    d._prox_version = None
    d.version()
    assert not any(r.endswith("heads/main") or r.endswith("/releases") for _, r, _ in gh.escrito)


def test_open_pr_of_a_closed_task_reopens_it():
    pr = m.PR(number=58, rama="tarea/17-listen", sha="s", login="ana", cuerpo="Issue #17", labels=set())
    acc = m.planificar([issue(57, m.LIBRE, m.HUMANO, "tipo:cualquiera")], [pr], [agente("C1")], T)
    assert [(a.tipo, a.numero) for a in acc[:3]] == [("reabrir", 17), ("etiquetas", 17), ("comentar", 17)]
    assert acc[1].poner == [m.LIBRE] and acc[1].quitar == [m.HECHA]


def test_non_claude_cli_never_gets_a_claude_model():
    import vigilante
    codex = {"familia": "codex", "cli": "codex", "modelo": "",
             "comando": vigilante.PRESETS["codex"]["comando"]}
    assert vigilante.comando(codex, "hi", "opus") == ["codex", "exec", "--sandbox", "danger-full-access", "hi"]
    assert vigilante.comando({**codex, "modelo": "sonnet"}, "hi") == ["codex", "exec", "--sandbox",
                                                                      "danger-full-access", "hi"]
    assert vigilante.comando(codex, "hi", "gpt-6-astra")[2:4] == ["-m", "gpt-6-astra"]
    claude = {"familia": "claude", "cli": "claude", "modelo": "sonnet",
              "comando": vigilante.PRESETS["claude"]["comando"]}
    assert vigilante.comando(claude, "hi", "opus")[3:5] == ["--model", "opus"]


def test_pregunta_no_es_tarea():
    assert not m.es_tarea({"pregunta:X1"})
