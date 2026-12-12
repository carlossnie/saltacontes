"""Walk the Saturday demo through public HTTP routes with local mock models."""
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.models import ModelError
from app.core.models.mock import silence_wav
from app.main import app, ctx

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import check_demo_smoke  # noqa: E402


@pytest.mark.parametrize("gateway_down", [False, True], ids=["mock", "gateway-down"])
def test_saturday_demo(mock_models, monkeypatch, gateway_down):
    # Core routes close over the original Models container at registration time.
    for field in ("asr", "llm", "mt", "tts", "decisor"):
        monkeypatch.setattr(ctx.models, field, getattr(mock_models, field))
    if gateway_down:
        def down(*args, **kwargs):
            raise ModelError("Simulated gateway outage")

        monkeypatch.setattr(mock_models.asr, "transcribe", down)
        monkeypatch.setattr(mock_models.llm, "chat", down)
        monkeypatch.setattr(mock_models.mt, "translate", down)
        monkeypatch.setattr(mock_models.tts, "synthesize", down)

    client = TestClient(app)

    def ok(method, path, **kwargs):
        response = client.request(method, path, **kwargs)
        assert response.status_code == 200, (method, path, response.text)
        return response.json()

    who = {"alumne": "Aya", "classe": "SMOKE-DOWN" if gateway_down else "SMOKE-MOCK"}
    assert client.get("/").status_code == 200
    profile = ok("POST", "/api/llegir/perfil", json={**who, "llengua": "uk", "accent": "valencia"})
    tale_id = "drac-petit"
    assert ok("POST", "/api/mestre/assignats", json={"classe": who["classe"], "contes": [tale_id]}) == {
        "contes": [tale_id], "modes": {tale_id: "veu"},
    }
    library = ok("GET", "/api/llegir/biblioteca", params=who)["contes"]
    assert library[0]["id"] == tale_id and library[0]["assignat"] and library[0]["pagines_llegides"] == 0
    assert library[0]["mode_assignat"] == "veu"
    tale = ok("GET", f"/api/llegir/contes/{tale_id}")
    page = tale["pagines"][0]
    first, second = page["frases"]
    sentences = tale["frases"]
    assert page["escena"]["lloc"] == "bosc"

    hint = {**who, "conte": tale_id, "frase": first, "text": "drac"}
    free_hint = ok("POST", "/api/llegir/pista", json={**hint, "lliure": True})
    assert ok("GET", "/api/jocs/repas", params=who) == {"consultades": [], "encallades": []}
    tracked_hint = ok("POST", "/api/llegir/pista", json={**hint, "frase": second, "text": "trist"})
    if gateway_down:
        assert free_hint == {"via": "glossari", "traduccio": "дракон"}
        assert tracked_hint == {"via": "glossari", "traduccio": "сумний"}
    else:
        assert free_hint["traduccio"] and tracked_hint["traduccio"]

    for text in [sentences[i]["text"] for i in page["frases"]] + ["trist"]:
        voice = client.post("/api/tts", json={"text": text, "accent": profile["accent"]})
        if gateway_down:
            assert voice.status_code == 503 and voice.json()["detail"]
        else:
            assert voice.status_code == 200 and voice.content.startswith(b"RIFF")

    reading = {**who, "conte": tale_id, "frase": first, "durada_ms": 6000}
    audio = {"audio": ("synthetic.wav", silence_wav(), "audio/wav")}
    if gateway_down:
        failed = client.post("/api/llegir/intent", data=reading, files=audio)
        assert failed.status_code == 503 and failed.json()["error"]
        result = ok("POST", "/api/llegir/intent", data={**reading, "text": sentences[first]["text"]})
    else:
        follow = ok("POST", "/api/llegir/segueix", data=reading, files=audio)
        assert follow["acabada"]
        result = ok("POST", "/api/llegir/intent", data=reading, files=audio)
    assert result["llegida"] and result["escena"]["lloc"] == "bosc" and result["ppm"] > 0
    result = ok("POST", "/api/llegir/intent", data={**reading, "frase": second, "text": sentences[second]["text"]})
    assert result["llegida"]
    assert ok("GET", "/api/llegir/biblioteca", params=who)["contes"][0]["pagines_llegides"] == 1

    story = ok("POST", "/api/escriure/escenes", json={"text": "El drac vola per sobre del castell."})
    assert story["via"] == "regles"
    assert story["escenes"][0]["accions"] == [
        {"qui": "drac", "fa": "volar", "relacio": "sobre", "desti": "castell"},
    ]

    assert ok("GET", f"/api/parlar/{tale_id}")["personatge"]["id"] == "drac"
    if gateway_down:
        failed = client.post("/api/parlar/explica", data={"conte": tale_id}, files=audio)
        # Parlar keeps the talk going: the character kindly asks again on the same step.
        assert failed.status_code == 200 and failed.json()["repeteix"] and failed.json()["resposta"]
        retelling = ok("POST", "/api/parlar/explica", data={"conte": tale_id, "text": sentences[first]["text"]})
    else:
        retelling = ok("POST", "/api/parlar/explica", data={"conte": tale_id}, files=audio)
    assert retelling["via"] == "regles" and "drac" in retelling["recordats"]
    question = retelling["preguntes"][0]["n"]
    answer = ok("POST", "/api/parlar/respon", data={"conte": tale_id, "pregunta": question, "text": "No ho sé."})
    assert answer["via"] == "regles" and answer["resposta"] and answer["escena"]

    questions = ok("GET", f"/api/jocs/preguntes/{tale_id}")["preguntes"]
    assert questions[0]["opcions"][0] == "Al bosc"
    quiz = ok("POST", "/api/jocs/resposta", json={**who, "conte": tale_id, "pregunta": 0, "opcio": 0})
    assert quiz["correcta"]
    assert ok("GET", "/api/jocs/repas", params=who)["consultades"] == ["trist"]

    report = ok("GET", "/api/mestre/informe", params={"classe": who["classe"]})
    (student,) = report["alumnes"]
    assert student["alumne"] == who["alumne"] and student["intents"] == 2
    assert student["pagines_llegides"] == 1 and student["comprensio"] == 1.0
    assert student["paraules_consultades"] == ["trist"]
    family = ok("GET", "/api/familia/informe", params=who)
    nomes_mestre = ("alertes", "a_la_llista", "fluidesa_banda", "grup", "tasques_pendents", "tasques_endarrerides")  # teacher-only flags never reach the family
    assert family == {**{k: v for k, v in student.items() if k not in nomes_mestre}, "classe": who["classe"], "contes": [
        {"id": tale_id, "titol": tale["titol"], "pagines_llegides": 1, "pagines": len(tale["pagines"])},
    ]}


def test_smoke_extract_static_assets():
    html = """
    <html>
      <head>
        <link rel="stylesheet" href="/static/comu/marca.css">
        <link rel="preload" href="/static/comu/fonts/bagel-latin.woff2" as="font">
        <link rel="canonical" href="https://example.com/ignored">
        <script src="/static/comu/tema.js"></script>
        <script src="https://cdn.example.com/external.js"></script>
      </head>
      <body>
        <img src="logo.svg">
        <img src="data:image/png;base64,AAAA">
        <script type="module" src="/static/comu/tema.js#dup"></script>
      </body>
    </html>
    """
    assets = check_demo_smoke.extract_static_assets(html, "http://127.0.0.1:8000/static/demo/index.html")
    assert assets == [
        "http://127.0.0.1:8000/static/comu/marca.css",
        "http://127.0.0.1:8000/static/comu/fonts/bagel-latin.woff2",
        "http://127.0.0.1:8000/static/comu/tema.js",
        "http://127.0.0.1:8000/static/demo/logo.svg",
    ]


def test_smoke_walkthrough_routes_cover_all_screens():
    labels = {label for label, _path, _session in check_demo_smoke.WALKTHROUGH_ROUTES}
    expected = {
        "benvinguda",
        "entrar",
        "inici",
        "configuracio",
        "llegir/biblioteca",
        "llegir",
        "escriure",
        "jocs",
        "parlar",
        "mestre",
        "familia",
    }
    assert expected.issubset(labels)
    assert labels.issubset(set(check_demo_smoke._BROWSER_UI_CHECKS))


def test_smoke_script_http_only_passes_under_5s(capsys):
    t0 = time.monotonic()
    rc = check_demo_smoke.main(["--http-only"])
    elapsed = time.monotonic() - t0
    out = capsys.readouterr().out
    assert rc == 0, out
    assert elapsed < 5.0, f"HTTP-only smoke took {elapsed:.2f}s (expected < 5s)"
    assert "Summary (http-only):" in out
    assert "FAIL" not in out


def test_smoke_script_url_mode_and_unreachable_error(capsys):
    base_url, stop = check_demo_smoke.start_local_mock_server()
    try:
        rc = check_demo_smoke.main(["--url", base_url, "--http-only"])
        out = capsys.readouterr().out
        assert rc == 0, out
        assert "GET /api/familia/informe" in out
    finally:
        stop()

    dead_port = check_demo_smoke._free_port()
    rc_fail = check_demo_smoke.main(
        ["--url", f"http://127.0.0.1:{dead_port}", "--http-only", "--timeout", "0.3"]
    )
    err = capsys.readouterr().err
    assert rc_fail == 1
    assert "FAIL startup:" in err

