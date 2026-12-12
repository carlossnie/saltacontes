"""Deterministic offline regression tests for inclusive pronunciation practice (issue #152).

All cases use synthetic transcripts to verify conservative transcript-based word classification,
Catalan dialectal tolerance, uncertainty handling, self-correction, single-word practice, and
teacher observation reporting. They are not proof of acoustic recognition.
"""
import uuid

from fastapi.testclient import TestClient

from app.domain.alineacio import alinea, avalua_paraula, segueix
from app.main import app

client = TestClient(app)


def _cats(res: dict) -> list[str]:
    return [c["categoria"] for c in res["classificacio"]]


def _vis(res: dict) -> list[str]:
    return [c["estat_visual"] for c in res["classificacio"]]


def test_perfect_reading_marks_all_correct():
    r = alinea("La princesa camina pel bosc.", "La princesa camina pel bosc.")
    assert _cats(r) == ["correcta"] * 5
    assert _vis(r) == ["ok"] * 5
    assert all(not c["incert"] for c in r["classificacio"])


def test_representative_catalan_synthetic_examples():
    # 1. Possible pronunciation difference (missing r in consonant cluster) -> orange aprox
    r1 = alinea("La princesa camina pel bosc.", "La pincesa camina pel bosc.")
    assert r1["classificacio"][1]["categoria"] == "pronunciacio_possible"
    assert r1["classificacio"][1]["estat_visual"] == "aprox"
    assert _vis(r1) == ["ok", "aprox", "ok", "ok", "ok"]

    # 2. Incomplete word with surrounding context -> soft red incorrecta
    r2 = alinea("El castell és molt gran.", "El caste és molt gran.")
    assert r2["classificacio"][1]["categoria"] == "incompleta"
    assert r2["classificacio"][1]["estat_visual"] == "incorrecta"
    assert _vis(r2) == ["ok", "incorrecta", "ok", "ok", "ok"]

    # 3. Substituted word with surrounding context -> soft red incorrecta
    r3 = alinea("El gat juga amb la pilota.", "El gos juga amb la pilota.")
    assert r3["classificacio"][1]["categoria"] == "substituida"
    assert r3["classificacio"][1]["estat_visual"] == "incorrecta"
    assert _vis(r3) == ["ok", "incorrecta", "ok", "ok", "ok", "ok"]

    # 4. Incomplete attempt followed by immediate self-correction -> green ok (autocorregida)
    r4 = alinea("La papallona vola.", "La papa papallona vola.")
    assert r4["classificacio"][1]["categoria"] == "autocorregida"
    assert r4["classificacio"][1]["autocorregida"] is True
    assert _vis(r4) == ["ok", "ok", "ok"]

    # 5. Another self-correction example -> green ok (autocorregida)
    r5 = alinea("El conill corre.", "El coni conill corre.")
    assert r5["classificacio"][1]["categoria"] == "autocorregida"
    assert r5["classificacio"][1]["autocorregida"] is True
    assert _vis(r5) == ["ok", "ok", "ok"]


def test_omissions_missing_syllables_and_repetitions():
    # Omitted word between confirmed words
    om = alinea("El gat juga amb la pilota.", "El gat amb la pilota.")
    assert om["classificacio"][2]["categoria"] == "omesa"
    assert om["classificacio"][2]["estat_visual"] == "incorrecta"

    # Missing syllable (prefix truncation)
    inc = alinea("La papallona vola alt.", "La papa vola alt.")
    assert inc["classificacio"][1]["categoria"] == "incompleta"
    assert inc["classificacio"][1]["estat_visual"] == "incorrecta"

    # Repeated word stays green (ok)
    rep = alinea("El gat juga.", "El gat gat juga.")
    assert rep["classificacio"][1]["categoria"] == "repetida"
    assert rep["classificacio"][1]["repetida"] is True
    assert _vis(rep) == ["ok", "ok", "ok"]


def test_catalan_dialectal_and_orthographic_variants_never_incorrect():
    variants = [
        ("El drac viu al bosc.", "El drag biu al bosc."),           # b/v + final devoicing
        ("La lluna brilla.", "La yuna brilla."),                      # ll/y ieisme
        ("La muntanya és alta.", "La muntana és alta."),              # ny ~ n (ñ after NFD)
        ("El cotxe passa pel passeig.", "El coche passa pel passetx."),  # tx/ch/ig
        ("El carro corre molt.", "El caro core mol."),                # r/rr + silent final -t after l
        ("Hi havia un pont.", "Hi avia un pon."),                     # silent h + silent final -t after n
        ("Vol cantar i dormir.", "Vol canta i durmir."),              # silent final -r + unstressed o/u
        ("A l'escola del poble.", "A l escola del poble."),           # apostrophe split
        ("La princesa dorm a casa.", "La princese dorm a case."),     # unstressed a/e neutralisation
    ]
    for expected, heard in variants:
        r = alinea(expected, heard)
        assert "incorrecta" not in _vis(r), (expected, heard, r["classificacio"])
        assert r["llegida"], (expected, heard)


def test_silence_hallucinations_pauses_and_slow_reading_never_false_red():
    # Silent recording -> uncertain internally, pending visually
    silent = alinea("El gat juga amb la pilota.", "")
    assert all(c["estat_visual"] == "pendent" and c["incert"] for c in silent["classificacio"])

    # Whisper hallucination / unrelated noise -> uncertain internally, pending visually
    halluc = alinea("El gat juga amb la pilota.", "Subtítols realitzats per la comunitat")
    assert all(c["estat_visual"] == "pendent" and c["incert"] for c in halluc["classificacio"])

    # Long pause / stopped halfway -> trailing unreached words stay pendent, NEVER incorrecta
    paused = alinea("El gat juga amb la pilota.", "El gat")
    assert _vis(paused) == ["ok", "ok", "pendent", "pendent", "pendent", "pendent"]
    assert all(c["categoria"] == "pendent" for c in paused["classificacio"][2:])

    # Live slow reading one word at a time: unfinished words never marked incorrecta
    live_slow = segueix("El castell és molt gran.", "El caste")
    assert live_slow["classificacio"][1]["estat_visual"] == "pendent"
    assert live_slow["classificacio"][1]["incert"] is True
    assert "incorrecta" not in _vis(live_slow)


def test_repeated_words_in_long_sentence_and_final_word_substitution():
    sent = "Una vegada era un príncep. Volia casar-se amb una princesa, però tenia de ser una princesa perfecta i veritable."
    # Wrong final word after full confirmed prefix -> substituida (incorrecta)
    wrong_end = "Una vegada era un príncep. Volia casar-se amb una princesa, però tenia de ser una princesa perfecta i gat"
    r = alinea(sent, wrong_end)
    assert r["classificacio"][-1]["categoria"] == "substituida"
    assert r["classificacio"][-1]["estat_visual"] == "incorrecta"
    assert all(c["estat_visual"] == "ok" for c in r["classificacio"][:-1])

    # Live preview must NOT mark trailing unfinished word incorrecta
    live = segueix(sent, wrong_end)
    assert live["classificacio"][-1]["estat_visual"] == "pendent"


def test_word_practice_endpoint_and_teacher_observations_separation():
    classe = "P" + uuid.uuid4().hex[:7].upper()
    alumne = "Lia"
    conte = "drac-petit"

    # Attempt 1: sentence 0 ("Hi havia una vegada un drac petit.") with one substitution ("gos" instead of "drac")
    r1 = client.post(
        "/api/llegir/intent",
        data={"conte": conte, "frase": "0", "text": "Hi havia una vegada un gos petit",
              "alumne": alumne, "classe": classe, "durada_ms": "4000"},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["classificacio"][5]["categoria"] == "substituida"
    assert d1["classificacio"][5]["estat_visual"] == "incorrecta"

    # Attempt 2: noisy/hallucinated recording -> uncertain events counted separately
    r2 = client.post(
        "/api/llegir/intent",
        data={"conte": conte, "frase": "0", "text": "zzzz qqqq wwww",
              "alumne": alumne, "classe": classe, "durada_ms": "2000"},
    )
    assert r2.status_code == 200
    assert all(c["incert"] and c["estat_visual"] == "pendent" for c in r2.json()["classificacio"])

    # Voluntary single-word practice after listening to Matxa: first incomplete, then corrected
    p_bad = client.post(
        "/api/llegir/practica",
        data={"conte": conte, "frase": "0", "paraula_idx": "5", "text": "dra",
              "escoltada": "true", "alumne": alumne, "classe": classe},
    )
    assert p_bad.status_code == 200
    assert not p_bad.json()["corregida"]
    assert p_bad.json()["missatge"] == "Vols tornar-ho a provar?"

    p_ok = client.post(
        "/api/llegir/practica",
        data={"conte": conte, "frase": "0", "paraula_idx": "5", "text": "drac",
              "escoltada": "true", "alumne": alumne, "classe": classe},
    )
    assert p_ok.status_code == 200
    assert p_ok.json()["corregida"] is True
    assert p_ok.json()["estat_visual"] == "ok"
    assert p_ok.json()["missatge"] == "Molt bé, ho has aconseguit!"

    # Teacher report distinguishes confirmed observations from uncertainty and does not inflate reading metrics
    rep = client.get("/api/mestre/alumne", params={"alumne": alumne, "classe": classe}).json()
    assert rep["intents"] == 2  # single-word practice does NOT inflate sentence attempts
    obs = rep["observacions"]
    assert obs["possibles_substitucions"] == 1
    assert obs["reconeixements_incerts"] == len(r2.json()["paraules"])  # all words from noisy attempt 2
    assert obs["autocorreccions"] == 1
    assert "drac" in obs["paraules_a_practicar"]
    assert "drac" in obs["corregides_despres_escoltar"]
    # Privacy: raw transcript words ("gos", "zzzz") must NEVER appear in stored report fields
    rep_str = str(rep)
    assert "gos" not in rep_str and "zzzz" not in rep_str


def test_avalua_paraula_handles_dialect_and_uncertainty():
    assert avalua_paraula("drac", "drag")["corregida"] is True
    assert avalua_paraula("princesa", "pincesa")["estat_visual"] == "aprox"
    assert avalua_paraula("princesa", "pincesa")["corregida"] is False
    assert avalua_paraula("castell", "caste")["estat_visual"] == "incorrecta"
    assert avalua_paraula("castell", "")["incert"] is True
    assert avalua_paraula("castell", "")["estat_visual"] == "pendent"
