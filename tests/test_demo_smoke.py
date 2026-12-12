"""Walk the Saturday demo through public HTTP routes with local mock models."""
import pytest
from fastapi.testclient import TestClient

from app.core.models import ModelError
from app.core.models.mock import silence_wav
from app.main import app, ctx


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
