"""Escriure: the kind spelling and grammar review (rules on mock, model corrections checked before they are shown) and
the story context that keeps the scenes' cast and place across pages."""

import json

from fastapi.testclient import TestClient

import pytest

from app.domain.ortografia import MAX_CORRECCIONS, revisa_regles, valida_model
from app.features.escriure import REVISA_MAX, revisa
from app.main import app
from conftest import ScriptedLLM

client = TestClient(app)


def test_rules_find_capitals_accents_spanish_words_repeats_and_the_full_stop():
    text = "hi havia un drac y un gos gos. El gat estava content despres"
    c = revisa_regles(text)
    parells = [(x["original"], x["correcte"], x["tipus"]) for x in c]
    assert ("hi", "Hi", "majuscula") in parells
    assert ("y", "i", "paraula") in parells
    assert ("gos gos", "gos", "gramatica") in parells
    assert ("despres", "després.", "accent") in parells  # the missing full stop joins the same fix
    for x in c:  # every rule correction says exactly where it is
        assert text[x["inici"]:x["inici"] + len(x["original"])] == x["original"]
        assert x["per_que"]


def test_a_well_written_story_has_nothing_to_fix():
    assert revisa_regles("Hi havia una vegada un drac. El drac vola per sobre del castell!") == []


def test_endpoint_works_on_mock_with_rules_and_says_it_kindly(mock_models):
    j = client.post("/api/escriure/revisa", json={"text": "el drac vola"}).json()
    assert j["via"] == "regles"
    assert {c["correcte"] for c in j["correccions"]} >= {"El", "vola."}
    assert j["missatge"].startswith("Molt bé")
    ok = client.post("/api/escriure/revisa", json={"text": "El drac vola."}).json()
    assert ok["correccions"] == [] and "molt bé" in ok["missatge"].lower()


def test_empty_and_inappropriate_texts_are_refused():
    assert client.post("/api/escriure/revisa", json={"text": "  "}).status_code == 400
    assert client.post("/api/escriure/revisa", json={"text": "El drac imbecil."}).status_code == 422


def test_model_corrections_are_checked_and_joined_with_the_rules():
    reply = {"correccions": [
        {"original": "va anar al bosc", "correcte": "va anar al bosc", "per_que": "igual", "tipus": "gramatica"},  # no change
        {"original": "inventat", "correcte": "x", "per_que": "no hi és", "tipus": "ortografia"},  # not in the text
        {"original": "els gat", "correcte": "els gats", "per_que": "Si n'hi ha molts, gats acaba amb s.", "tipus": "gramatica"},
    ]}
    j = revisa(ScriptedLLM({"escriure_revisa": json.dumps(reply)}), "Els gat va anar al bosc.")
    assert j["via"] == "model"
    assert [(c["original"], c["correcte"]) for c in j["correccions"]] == [("Els gat", "Els gats")]  # as written, capital kept


def test_model_output_validation_rejects_junk():
    assert valida_model("El drac.", "no és una llista") == []
    assert valida_model("El drac.", [{"original": "drac", "correcte": ""}]) == []
    got = valida_model("El drac.", [{"original": "drac", "correcte": "Drac", "tipus": "res"}])
    assert got[0]["tipus"] == "ortografia" and got[0]["per_que"]


# ── #429 hardening: edge cases of the rules, the model's output and the endpoint ──

def aplica(text: str, correccions: list[dict]) -> str:
    """What the page does with «Canvia-les totes»: every fix, from the end of the text."""
    for c in sorted(correccions, key=lambda c: c["inici"], reverse=True):
        assert text[c["inici"]:c["inici"] + len(c["original"])] == c["original"], c
        text = text[:c["inici"]] + c["correcte"] + text[c["inici"] + len(c["original"]):]
    return text


def sense_solapaments(c: list[dict]) -> None:
    spans = sorted((x["inici"], x["inici"] + len(x["original"])) for x in c)
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), spans


@pytest.mark.parametrize("text", ["", "   ", "\n\t \n", "...", "!!!", "😀", "12 34", "—"])
def test_text_without_words_has_nothing_to_fix(text):
    assert revisa_regles(text) == []


@pytest.mark.parametrize("text", ["", " \n ", "...", "😀😀", "123"])
def test_endpoint_refuses_text_without_letters(text):
    assert client.post("/api/escriure/revisa", json={"text": text}).status_code == 400


def test_oversized_text_is_cut_at_the_end_of_a_sentence():
    # the public-deploy middleware already refuses giant bodies (422); `revisa` itself stays bounded and kind
    ok = "El drac vola per sobre del castell. " * 20000
    assert revisa(ScriptedLLM({}), ok)["correccions"] == []  # a well written story has nothing to fix, however long
    # a long story cut mid-sentence must not ask for a full stop where the child never stopped
    llarg = "El drac vola. " * 150 + "despres el gos corre i el gat"
    assert len(llarg) > REVISA_MAX
    got = revisa(ScriptedLLM({}), llarg)
    assert got["correccions"] == [] and got["via"] == "regles"
    assert len(revisa(ScriptedLLM({}), "x" * 5000)["correccions"][0]["original"]) == REVISA_MAX  # no sentence end: hard cut
    j = client.post("/api/escriure/revisa", json={"text": "x" * 3000 + " y"}).json()
    assert j["via"] == "regles" and j["correccions"][0]["inici"] == 0


@pytest.mark.parametrize("text", [
    "L'ocell vola i s'amaga al bosc.",
    "La nena porta d'aigua. L'ocell s'amaga.",
    "L’ocell s’amaga d’aquí.",  # typographic apostrophes
    "S'amaga l'ocell.",
    "Dona-li l'aigua!",
])
def test_catalan_elisions_are_whole_words_and_never_flagged(text):
    assert revisa_regles(text) == []


def test_elided_words_keep_their_apostrophe_when_fixed():
    c = revisa_regles("l'ocell s'amaga. d’aigua")
    assert [(x["original"], x["correcte"]) for x in c] == [("l'ocell", "L'ocell"), ("d’aigua", "D’aigua.")]
    assert aplica("l'ocell s'amaga. d’aigua", c) == "L'ocell s'amaga. D’aigua."


def test_punctuation_edges():
    assert revisa_regles("Hola!!") == [] and revisa_regles("Què fas?...") == []
    assert revisa_regles("Va dir «hola».") == [] and revisa_regles('Va dir "hola."') == []
    c = revisa_regles("El gos  vola.")
    assert [(x["original"], x["correcte"], x["tipus"]) for x in c] == [("  ", " ", "puntuacio")]
    c = revisa_regles("El drac\nel gos")  # every line is a sentence of its own
    assert [x["correcte"] for x in c] == ["El", "gos."]


def test_every_rule_fix_lies_inside_the_text_and_none_overlap():
    for text in ["ke ke ke", "gos gos gos", "y y y", "Despres. Despres", "el el", "Y y y", "gos  gos", "dragon dragon",
                 "perque aixo y despres  tambe tambe", "A. a. a", "El gat... y el gos", "hola\n\nhola hola"]:
        c = revisa_regles(text)
        assert len(c) <= MAX_CORRECCIONS
        sense_solapaments(c)
        aplica(text, c)  # asserts each original sits at its inici


def test_a_repeated_slip_keeps_its_fix_on_the_last_word():
    t = "Despres. Despres"
    assert aplica(t, revisa_regles(t)) == "Després. Després."
    t = "ke ke ke"
    assert aplica(t, revisa_regles(t)) == "Que ke."  # the repeat and the full stop do not fight over the same word


def test_a_triple_word_gets_one_note_and_the_full_stop_survives():
    c = revisa_regles("hi ha un gos gos gos")
    sense_solapaments(c)
    fixed = aplica("hi ha un gos gos gos", c)
    assert fixed.endswith("gos.") and fixed.startswith("Hi ")


def test_real_words_that_look_like_slips_are_left_alone():
    assert revisa_regles("Els dons de la fada són bonics.") == []


def test_rude_and_markup_texts_never_reach_the_model(mock_models):
    class Espia(ScriptedLLM):
        crides = 0

        def chat(self, messages, **kw):
            Espia.crides += 1
            return super().chat(messages, **kw)

    assert client.post("/api/escriure/revisa", json={"text": "El drac és un idiota."}).status_code == 422
    assert client.post("/api/escriure/revisa", json={"text": "<b>idiota</b>"}).status_code == 422
    assert Espia.crides == 0


def test_markup_in_the_text_is_refused_before_anything_reads_it(mock_models):
    r = client.post("/api/escriure/revisa", json={"text": "<script>alert(1)</script> el drac"})
    assert r.status_code == 422 and "<" not in r.text
    # and if markup ever got past that, the rules treat it as plain words and the page sets text with textContent
    c = revisa_regles("<b>drac</b> vola")
    assert all(isinstance(x["per_que"], str) for x in c)


@pytest.mark.parametrize("junk", [
    None, "res", 7, {"correccions": []}, [None, 3, "x", [1], {}],
    [{"original": 5, "correcte": "x"}, {"original": ["drac"], "correcte": "gos"}, {"original": "drac", "correcte": None}],
    [{"original": "drac", "correcte": {"a": 1}}],
])
def test_model_junk_is_ignored(junk):
    assert valida_model("El drac vola.", junk) == []


def test_model_corrections_must_be_whole_words_as_written_in_the_text():
    t = "El drac vola."
    assert valida_model(t, [{"original": "ra", "correcte": "xa"}]) == []  # a piece of «drac»
    assert valida_model(t, [{"original": "dr", "correcte": "gr"}]) == []
    got = valida_model(t, [{"original": "DRAC", "correcte": "gos"}])  # as written: «drac»
    assert got[0]["original"] == "drac" and got[0]["inici"] == 3
    got = valida_model("Els gat dorm.", [{"original": "els gat", "correcte": "els gats"}])
    assert (got[0]["original"], got[0]["correcte"]) == ("Els gat", "Els gats")
    # elisions: «l'ocell» is one word, «ocell» alone is not a free-standing piece of it
    assert valida_model("Veig l'ocell.", [{"original": "ocell", "correcte": "ocells"}]) == []
    assert valida_model("Veig l'ocell.", [{"original": "l'ocell", "correcte": "els ocells"}])[0]["inici"] == 5


def test_model_cannot_slip_markup_or_control_characters_into_the_sheet():
    t = "El drac vola."
    for correcte in ("<img src=x onerror=alert(1)>", "a<b", "x>y", "gos\x00", "gos\u202e"):
        assert valida_model(t, [{"original": "drac", "correcte": correcte}]) == []
    got = valida_model(t, [{"original": "drac", "correcte": "gos", "per_que": "<script>x</script>"}])
    assert got == []  # markup in the explanation is dropped too
    got = valida_model(t, [{"original": "drac", "correcte": "gos", "per_que": "  molt   llarg " + "x" * 400}])
    assert len(got[0]["per_que"]) <= 160


def test_model_duplicates_overlaps_and_limits():
    t = "El gat gat dorm al bosc i la nena va al parc."
    reply = [
        {"original": "gat gat", "correcte": "gat"},
        {"original": "gat gat", "correcte": "gat"},  # exact duplicate
        {"original": "El gat", "correcte": "Els gats"},  # overlaps the first
        {"original": "bosc", "correcte": "boscos"},
    ]
    got = valida_model(t, reply)
    assert [c["original"] for c in got] == ["gat gat", "bosc"]
    many = [{"original": w, "correcte": w + "s"} for w in "El gat dorm al bosc i la nena va al parc".split()]
    assert len(valida_model(t, many)) == MAX_CORRECCIONS
    assert valida_model(t, [{"original": "bosc", "correcte": "bosc"}, {"original": "x" * 61, "correcte": "y"},
                            {"original": "bosc", "correcte": "y" * 81}]) == []


def test_hallucinated_model_corrections_fall_back_to_the_rules_only():
    t = "el drac vola"
    inventat = {"correccions": [{"original": "castell", "correcte": "Castell", "per_que": "no hi és"},
                                {"original": "dra", "correcte": "gos", "per_que": "mig mot"},
                                {"original": "vola", "correcte": "vola"}]}
    j = revisa(ScriptedLLM({"escriure_revisa": json.dumps(inventat)}), t)
    assert j["via"] == "model"
    assert [c["correcte"] for c in j["correccions"]] == ["El", "vola."]  # exactly what the rules found
    for reply in ("això no és JSON", "[]", '{"correccions": "res"}', '{"altra": 1}', ""):
        j = revisa(ScriptedLLM({"escriure_revisa": reply}), t)
        assert [c["correcte"] for c in j["correccions"]] == ["El", "vola."]
    assert revisa(ScriptedLLM({}), t)["via"] == "regles"


def test_model_and_rules_never_fix_the_same_words_twice():
    t = "el drac vola despres"
    reply = {"correccions": [{"original": "despres", "correcte": "després", "per_que": "accent", "tipus": "accent"},
                             {"original": "el drac", "correcte": "El drac", "per_que": "majúscula"},
                             {"original": "drac vola", "correcte": "drac vol", "per_que": "x"}]}
    j = revisa(ScriptedLLM({"escriure_revisa": json.dumps(reply)}), t)
    sense_solapaments(j["correccions"])
    assert aplica(t, j["correccions"]).startswith("El drac vol")  # the model's third note fits where the rules left room


# ── #animation context: the story so far keeps the cast and the place across pages ──

def test_earlier_pages_keep_place_and_protagonist_on_mock(mock_models):
    from app.features.escriure import escenes
    sense = escenes(ScriptedLLM({}), "Salta molt alt.")
    amb = escenes(ScriptedLLM({}), "Salta molt alt.", context="El drac és al castell. El drac està content.")
    assert not sense["escenes"] or not any(p["id"] == "drac" for p in sense["escenes"][0]["personatges"])
    e = amb["escenes"][0]
    assert any(p["id"] == "drac" for p in e["personatges"])
    assert e["lloc"] == "castell"


def test_the_model_reads_the_story_so_far():
    from app.features.escriure import escenes

    class Espia(ScriptedLLM):
        def chat(self, messages, **kw):
            self.peticio = messages[-1]["content"]
            return super().chat(messages, **kw)

    llm = Espia({})
    escenes(llm, "Llavors vola.", context="Hi havia una vegada un drac al castell.")
    assert "Història fins ara" in llm.peticio and "drac al castell" in llm.peticio
    assert "On som ara: lloc: castell" in llm.peticio


def test_context_travels_through_the_endpoint(mock_models):
    j = client.post("/api/escriure/escenes", json={"text": "Salta.", "context": "La nena és al bosc."}).json()
    assert j["escenes"] and j["escenes"][0]["lloc"] == "bosc"
