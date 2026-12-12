"""#396: edge cases a child of the target age hits, found auditing v15 with the real AINA models (12 Dec)."""
import json

import pytest
from fastapi.testclient import TestClient

from app.core.audio_conv import sense_al_lucinacio
from app.core.models import ModelError
from app.core.models.http_models import SalamandraTA, escriptura_correcta
from app.domain import contes
from app.domain.alineacio import alinea
from app.domain.dibuixos import violentes
from app.domain.ortografia import corregeix
from app.domain.progres import PROGRES
from app.features.escriure import escenes
from app.features.llegir import pista
from app.features.llegir.limiter import PreviewLimiter
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)


# ── home-language hints ──────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("text,llengua,ok", [
    ("جنگل", "ur", True), ("जंगल", "ur", False),   # SalamandraTA answered Urdu in Hindi script
    ("ጫካ", "am", True), ("غابة", "am", False),     # …and Amharic in Arabic
    ("bosque", "es", True), ("лес", "es", False), ("森林", "zh", True), ("ліс", "uk", True), ("", "es", False),
])
def test_translation_must_be_in_the_target_script(text, llengua, ok):
    assert escriptura_correcta(text, llengua) is ok


class _Gateway:
    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def chat(self, *a, **k):
        self.calls += 1
        return self.reply


def test_salamandra_refuses_wrong_script_and_never_asks_for_urdu_or_amharic():
    mt = SalamandraTA("http://x", "salamandra")
    mt.llm = _Gateway("जंगल")
    with pytest.raises(ModelError):
        mt.translate("bosc", "ca", "ar")
    for llengua in ("ur", "am"):
        with pytest.raises(ModelError):
            mt.translate("bosc", "ca", llengua)
    assert mt.llm.calls == 1  # Urdu and Amharic never reach the model
    mt.llm = _Gateway("bosque")
    assert mt.translate("bosc", "ca", "es") == "bosque"


class _MT:
    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def translate(self, text, src, tgt):
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_hint_prefers_the_pinned_glossary_and_falls_back_to_it():
    tale = contes.conte("drac-petit")
    mt = _MT("WRONG")
    assert pista(mt, tale, "trist", "ur") == {"traduccio": tale["glossari"]["trist"]["ur"], "via": "glossari"}
    assert mt.calls == 0
    assert pista(_MT(ModelError("x")), tale, "amics.", "am")["via"] == "glossari"
    # a phrase with no pinned translation goes to the model
    assert pista(_MT("Érase una vez"), tale, "Hi havia una vegada", "es") == {"traduccio": "Érase una vez", "via": "model"}


# ── Escriure: waits, cost, spelling, violence ─────────────────────────────────────────────────────────────
def _answer(*scenes):
    return json.dumps({"escenes": list(scenes)})


DRAC = {"lloc": None, "personatges": [{"id": "drac", "emocio": None}], "accions": []}


def test_escriure_asks_the_model_only_for_new_sentences():
    llm = ScriptedLLM({"escriure_escenes": _answer(DRAC)})
    escenes(llm, "El drac salta.")
    escenes(llm, "El drac salta.\nEl drac vola.")
    escenes(llm, "El drac salta.\nEl drac vola.")
    assert llm.calls.count("escriure_escenes") == 2  # the third call had nothing new


def test_escriure_never_asks_the_model_for_a_sentence_without_words():
    llm = ScriptedLLM({"escriure_escenes": _answer(DRAC)})
    for text in ("a", "...", "!!! ???"):
        escenes(llm, text)
    assert "escriure_escenes" not in llm.calls


def test_escriure_bounds_the_model_wait(monkeypatch):
    from app.core.interactive import deadline
    vist = []

    class Lent(ScriptedLLM):
        def chat(self, *a, **k):
            vist.append(deadline.get())
            raise ModelError("timeout")

    out = escenes(Lent({}), "El gat salta.")
    assert vist and vist[0] is not None  # the HTTP layer sees a budget
    assert out["via"] == "regles" and out["escenes"]


@pytest.mark.parametrize("frase,esperat", [
    ("el dra bola per sobra del castel", "el drac bola per sobre del castell"),
    ("La prinsesa i el jat", "La princesa i el gat"),
    ("El cavayer i la bruisha", "El cavaller i la bruixa"),
    ("LA PRINSESA RIU", "LA PRINCESA RIU"),
    ("la nena juga amb la bola", "la nena juga amb la bola"),  # «bola» is a real word: never «vola»
    ("La Fatima i en Yusuf juguen.", "La Fatima i en Yusuf juguen."),
])
def test_child_spelling_is_read_as_the_catalogue_word(frase, esperat):
    assert corregeix(frase)[0] == esperat


def test_misspelt_story_is_drawn_and_keeps_the_childs_text():
    r = client.post("/api/escriure/escenes", json={"text": "el dra bola per sobra del castel."}).json()
    e = r["escenes"][0]
    assert e["text"] == "el dra bola per sobra del castel."  # the page matches scenes by the sentence as written
    assert [p["id"] for p in e["personatges"]] == ["drac"] and e["lloc"] == "castell"


def test_no_weapon_is_drawn_or_suggested_in_a_hurting_sentence():
    r = client.post("/api/escriure/escenes", json={"text": "El llop mata la nena amb un ganivet."}).json()
    assert not any(x.get("emoji") for e in r["escenes"] for x in e.get("extres", []))
    assert r["no_entes"] == []
    assert violentes("El cavaller duia una espasa.") == set()
    r = client.post("/api/escriure/escenes", json={"text": "El cavaller duia una espasa."}).json()
    assert r["escenes"][0]["extres"]  # a knight's sword is still drawn


@pytest.mark.parametrize("text", ["El nen diu mierda.", "Ets un gilipollas."])
def test_spanish_swears_are_refused(text):
    assert client.post("/api/escriure/escenes", json={"text": text}).status_code == 422


# ── voice, readers, pupils, hallucinations ────────────────────────────────────────────────────────────────
def test_tts_of_only_emoji_is_a_400_not_a_voice_outage():
    assert client.post("/api/tts", json={"text": "🐉🔥"}).status_code == 400
    assert client.post("/api/tts", json={"text": "El drac 🐉 vola."}).status_code == 200


def test_preview_budget_is_shared_fairly_between_readers():
    t = [0.0]
    lim = PreviewLimiter(60, burst=8, clock=lambda: t[0])
    assert all(lim.take("a") == 0 for _ in range(3))  # alone: only the bucket limits
    assert lim.take("b") == 0
    assert lim.take("a") > 0  # two readers: «a» waits its turn, «b» still gets one
    t[0] += 2.5
    assert lim.take("a") == 0 and lim.take("b") == 0


def test_a_nickname_typed_in_another_case_is_the_same_child():
    PROGRES.registra_lectura("AUD396", "Aya", "drac-petit", 0, alinea("Hola.", "Hola."), None)
    PROGRES.registra_lectura("aud396", " aya ", "drac-petit", 0, alinea("Hola.", "Hola."), None)
    assert list(PROGRES.classe("AUD396")) == ["Aya"]


def test_stock_whisper_hallucinations_are_dropped_but_tale_words_stay():
    assert sense_al_lucinacio("Subtítols realitzats per la comunitat d'Amara.org") == ""
    assert sense_al_lucinacio("Moltes gràcies!") == "Moltes gràcies!"


def test_noise_sharing_only_function_words_is_never_marked_wrong():
    r = alinea("La nena va riure i el drac es va posar content.", "Ara, el seu llibre, El llibre de la lletra.")
    assert not r["llegida"] and {c["estat_visual"] for c in r["classificacio"]} == {"pendent"}
    r = alinea("El drac va volar per sobre del castell.", "El drac va")
    assert [c["estat_visual"] for c in r["classificacio"]][:3] == ["ok", "ok", "ok"]  # a real start still counts


# ── follow-up: classroom previews and the story state the model sees ────────────────────────────────────────
def test_children_without_a_nickname_are_not_grouped_by_address():
    from app.main import app as aplicacio
    c = TestClient(aplicacio)
    from app.features.llegir import limiter as mod
    vistos = []
    original = mod.PreviewLimiter.take

    def espia(self, lector=""):
        vistos.append(lector)
        return original(self, lector)

    mp = pytest.MonkeyPatch()
    mp.setattr(mod.PreviewLimiter, "take", espia)
    audio = {"audio": ("a.wav", _wav(), "audio/wav")}
    c.post("/api/llegir/segueix", data={"conte": "drac-petit", "frase": "0"}, files=audio)
    c.post("/api/llegir/segueix", data={"conte": "drac-petit", "frase": "0", "alumne": "anonim"}, files=audio)
    c.post("/api/llegir/segueix", data={"conte": "drac-petit", "frase": "0", "alumne": " Aya ", "classe": "dracs"},
           files=audio)
    mp.undo()
    assert vistos == ["", "", "DRACS\x00aya"]


def test_preview_limiter_is_off_by_default_on_the_mock_asr(monkeypatch):
    from app.core.models.mock import MockASR
    from app.features.llegir.limiter import desde_entorn
    monkeypatch.delenv("LLEGIR_PREVIEWS_PER_MIN", raising=False)
    assert desde_entorn(MockASR()).rate == 0
    assert desde_entorn(object()).rate == 40 / 60
    monkeypatch.setenv("LLEGIR_PREVIEWS_PER_MIN", "12")
    assert desde_entorn(MockASR()).rate == 12 / 60  # an explicit setting always wins


def test_model_sees_where_the_story_is_when_the_new_sentence_starts():
    llm = ScriptedLLM({"escriure_escenes": _answer(DRAC)})
    vistos = []
    chat = llm.chat

    def guarda(messages, **kw):
        vistos.append(messages[-1]["content"])
        return chat(messages, **kw)

    llm.chat = guarda
    escenes(llm, "El drac viu al castell.")
    escenes(llm, "El drac viu al castell.\nLlavors salta.")
    assert "On som ara:" in vistos[-1] and "castell" in vistos[-1].split("On som ara:")[1]


def _wav() -> bytes:
    import io
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000), w.writeframes(b"\x00\x10" * 8000)
    return b.getvalue()
