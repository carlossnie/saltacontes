"""Escriure draws anything: emoji stickers from Catalan CLDR names, model-drawn SVG for the rest (#90)."""
import pytest
from fastapi.testclient import TestClient

from app.domain.dibuixos import emoji_de, neteja_svg
from app.features.escriure import DIBUIXOS, escenes
from app.main import app, ctx
from conftest import ScriptedLLM


def extres_de(llm, text):
    return [(e.get("extres") or []) for e in escenes(llm, text)["escenes"]]


@pytest.mark.parametrize("paraula, emoji", [("barret", "👒"), ("barrets", "👒"), ("unicorn", "🦄"),
                                            ("paraigua", "☂"), ("pastís", "🎂"), ("pilota", "⚽")])
def test_catalan_words_find_their_emoji(paraula, emoji):
    from app.domain.text import tokens
    assert emoji_de(tokens(paraula), 0)[0] == emoji


def test_multi_word_names_win(mock_models):
    [[x]] = extres_de(mock_models.llm, "La bruixa tenia una vareta màgica.")
    assert (x["paraula"], x["emoji"], x["qui"], x["on"]) == ("vareta màgica", "🪄", "bruixa", "ma")


def test_a_hat_goes_on_the_head_of_who_wears_it(mock_models):
    [[x]] = extres_de(mock_models.llm, "La nena que portava barret.")
    assert x == {"paraula": "barret", "emoji": "👒", "qui": "nena", "on": "cap"}


def test_implicit_wearer_comes_from_the_previous_sentence(mock_models):
    escenes_ = escenes(mock_models.llm, "El drac vola per sobre del castell. Portava una corona.")["escenes"]
    assert escenes_[1]["extres"] == [{"paraula": "corona", "emoji": "👑", "qui": "drac", "on": "cap"}]
    assert [p["id"] for p in escenes_[1]["personatges"]] == ["drac"]


def test_coordinated_things_share_the_wearer(mock_models):
    [ex] = extres_de(mock_models.llm, "La nena tenia un gran paraigua i una pilota.")
    assert [(x["paraula"], x["qui"]) for x in ex] == [("paraigua", "nena"), ("pilota", "nena")]


def test_a_thing_on_its_own_gets_a_scene_and_stands_on_the_ground(mock_models):
    r = escenes(mock_models.llm, "Hi havia un unicorn al bosc.")
    [e] = r["escenes"]
    assert e["lloc"] == "bosc" and e["extres"] == [{"paraula": "unicorn", "emoji": "🦄", "qui": None, "on": "terra"}]
    assert r["no_entes"] == []


def test_word_without_emoji_becomes_a_sign_to_draw(mock_models):
    [[x]] = extres_de(mock_models.llm, "Un flumpi ballava.")
    assert x["emoji"] is None and x["paraula"] == "flumpi"


@pytest.mark.parametrize("text", ["El gat tenia por.", "Un gran drac dorm.", "El drac portava barret."])
def test_verbs_adjectives_and_feelings_are_not_drawn(mock_models, text):
    paraules = [x["paraula"] for ex in extres_de(mock_models.llm, text) for x in ex]
    assert not {"por", "gran", "portava"} & set(paraules)


def test_sanitiser_keeps_only_plain_shapes():
    brut = ('<svg viewBox="0 0 100 100"><script>alert(1)</script><path d="M0 0 L10 10" fill="#f00" onclick="x()"/>'
            '<g transform="translate(1 2)"><circle cx="5" cy="5" r="3" fill="url(#a)"/><image href="http://x/y.png"/></g>'
            '<foreignObject><div>hi</div></foreignObject><text>hola</text></svg>')
    net = neteja_svg(f"Aquí el tens: {brut} Gràcies")
    assert "script" not in net and "onclick" not in net and "url" not in net and "image" not in net
    assert "foreignObject" not in net and "text" not in net
    assert '<path d="M0 0 L10 10" fill="#f00"/>' in net and "<circle" in net
    assert neteja_svg("no svg here") is None and neteja_svg("<svg><script/></svg>") is None


def test_dibuix_endpoint_draws_once_with_the_model_and_keeps_the_sign_without_it(mock_models, monkeypatch):
    client = TestClient(app)
    DIBUIXOS.clear()
    monkeypatch.setattr(ctx.models, "llm", mock_models.llm)
    assert client.post("/api/escriure/dibuix", json={"paraula": "flumpi"}).json()["svg"] is None
    DIBUIXOS.clear()
    llm = ScriptedLLM({"escriure_dibuix": '<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="40" fill="#8E5BA8"/></svg>'})
    monkeypatch.setattr(ctx.models, "llm", llm)
    for _ in range(2):
        r = client.post("/api/escriure/dibuix", json={"paraula": "Flumpi"}).json()
        assert r["svg"] == '<circle cx="50" cy="50" r="40" fill="#8E5BA8"/>'
    assert llm.calls == ["escriure_dibuix"]  # cached per word
    assert client.post("/api/escriure/dibuix", json={"paraula": "imbecil"}).status_code == 400
    DIBUIXOS.clear()
