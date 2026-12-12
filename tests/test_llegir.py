"""Llegir: reading a tale aloud, scenes as reward, limited hints after an attempt."""
from fastapi.testclient import TestClient

from app.features.llegir import pista
from app.domain import contes
from app.main import app

client = TestClient(app)
C = "drac-petit"


def _intent(frase, alumne, **kw):
    data = {"conte": C, "frase": str(frase), "alumne": alumne, **{k: str(v) for k, v in kw.items()}}
    return client.post("/api/llegir/intent", data=data)


def test_tale_list_and_tale():
    j = client.get("/api/llegir/contes").json()
    assert any(c["id"] == C for c in j["contes"]) and "ar" in j["llengues"]
    t = client.get(f"/api/llegir/contes/{C}").json()
    assert t["frases"][0]["escena"] and "preguntes" not in t
    assert client.get("/api/llegir/contes/no-existeix").status_code == 404


def test_reading_with_mock_asr_plays_the_scene():
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0", "alumne": "t-veu", "durada_ms": "6000"},
                    files={"audio": ("a.wav", b"RIFF....", "audio/wav")})
    j = r.json()
    assert r.status_code == 200 and j["llegida"] and j["escena"]["lloc"] == "bosc" and j["ppm"] == 110.0


def test_misread_sentence_gives_no_scene():
    j = _intent(5, "t-mal", text="el gat").json()
    assert not j["llegida"] and j["escena"] is None
    assert _intent(0, "t-mal").status_code == 400


def test_hint_any_time_no_limit_and_profile_language():
    body = {"conte": C, "frase": 1, "text": "trist", "llengua": "es", "alumne": "t-pista"}
    for _ in range(8):  # no attempt needed, no limit
        j = client.post("/api/llegir/pista", json=body)
        assert j.status_code == 200 and j.json()["traduccio"]
    assert client.post("/api/llegir/pista", json={**body, "text": "castell"}).status_code == 400  # not in sentence
    for l in ("es", "ar", "uk", "ur", "zh", "ro", "en", "fr", "am"):
        assert client.post("/api/llegir/perfil", json={"llengua": l, "alumne": "t-perfil"}).status_code == 200
    assert client.post("/api/llegir/perfil", json={"llengua": "xx"}).status_code == 400
    body2 = {"conte": C, "frase": 1, "text": "trist", "alumne": "t-perfil"}  # no llengua: uses the profile
    assert client.post("/api/llegir/pista", json=body2).json()["traduccio"]


def test_hint_falls_back_to_the_glossary():
    from app.core.models import ModelError

    class Down:
        def translate(self, *a):
            raise ModelError("down")

    c = contes.conte(C)
    assert pista(Down(), c, "Drac", "uk") == {"traduccio": "дракон", "via": "glossari"}
    assert pista(Down(), c, "elefant", "uk") == {"traduccio": None, "via": "cap"}


def test_every_page_has_a_scene_for_the_page_view():
    t = client.get(f"/api/llegir/contes/{C}").json()
    assert t["pagines"] and all(p["escena"] and p["frases"] for p in t["pagines"])
    assert sorted(i for p in t["pagines"] for i in p["frases"]) == list(range(len(t["frases"])))


def test_library_shows_level_progress_and_assigned_first():
    from app.domain.progres import PROGRES
    q = {"alumne": "t-biblio", "classe": "BIB"}
    r = client.get("/api/llegir/biblioteca", params=q).json()
    cs = r["contes"]
    assert C not in {c["id"] for c in cs}  # the team's demo tales stay hidden until the teacher assigns them (#289)
    assert not any("MondongoTV" in c["autor"] for c in cs)
    assert r["curs"] is None and r["nivell_recomanat"] == 1  # no school year: newcomer level 1r-2n first
    assert cs[0]["nivell"] == 1
    assert "t-biblio" not in PROGRES.classe("BIB")  # browsing the library adds no pupil to the teacher's report
    t = client.get(f"/api/llegir/contes/{C}").json()
    for i in t["pagines"][0]["frases"]:
        assert client.post("/api/llegir/intent", data={"conte": C, "frase": str(i), "text": t["frases"][i]["text"],
                                                       **q}).json()["llegida"]
    r = client.post("/api/mestre/assignats", json={"classe": "bib", "contes": ["el-peix-al-mar", "no-existeix", C]})
    assert r.json()["contes"] == ["el-peix-al-mar", C]
    cs = client.get("/api/llegir/biblioteca", params=q).json()["contes"]
    assert [c["id"] for c in cs[:2]] == ["el-peix-al-mar", C] and all(c["assignat"] for c in cs[:2])
    assert [c["mode_assignat"] for c in cs[:2]] == ["veu", "veu"]  # the old form reads aloud
    assert all(c["mode_assignat"] is None for c in cs[2:])
    d = next(c for c in cs if c["id"] == C)
    assert d["pagines_llegides"] == 1 and d["nivell_etiqueta"] == "1r-2n"
    assert client.get("/api/mestre/assignats", params={"classe": "BIB"}).json()["contes"] == ["el-peix-al-mar", C]
    PROGRES.assigna("BIB", [])


def test_library_sorts_by_the_class_school_year():
    from app.domain.progres import PROGRES
    PROGRES.posa_curs("CURS5", "5è")
    r = client.get("/api/llegir/biblioteca", params={"classe": "CURS5"}).json()
    assert r["curs"] == "5è" and r["nivell_recomanat"] == 3  # no 5è-6è level in the library: 3r-4t first
    nivells = [c["nivell"] for c in r["contes"]]
    assert 4 not in nivells and nivells[0] == 3 and nivells == sorted(nivells, key=lambda n: abs(n - 3))
    PROGRES.posa_curs("CURS5", "")


def test_assign_with_reading_mode_new_and_old_form():
    """Contract change: `contes: [{id, mode}]` sets the teacher's mode per tale; `contes: [id]` still works."""
    from app.domain.progres import PROGRES
    nou = {"classe": "modes", "contes": [{"id": C, "mode": "lliure"}, {"id": "el-peix-al-mar", "mode": "veu"},
                                          {"id": "no-existeix", "mode": "lliure"}, {"id": "cova-del-riu", "mode": "?"}]}
    r = client.post("/api/mestre/assignats", json=nou).json()
    assert r["contes"] == [C, "el-peix-al-mar", "cova-del-riu"]
    assert r["modes"] == {C: "lliure", "el-peix-al-mar": "veu", "cova-del-riu": "veu"}  # an unknown mode reads aloud
    assert client.get("/api/mestre/assignats", params={"classe": "MODES"}).json()["modes"][C] == "lliure"
    cs = client.get("/api/llegir/biblioteca", params={"classe": "MODES"}).json()["contes"]
    assert [(c["id"], c["mode_assignat"]) for c in cs[:3]] == [(C, "lliure"), ("el-peix-al-mar", "veu"),
                                                               ("cova-del-riu", "veu")]
    assert all(c["mode_assignat"] is None and not c["assignat"] for c in cs[3:])
    vell = client.post("/api/mestre/assignats", json={"classe": "modes", "contes": [C]}).json()
    assert vell == {"contes": [C], "modes": {C: "veu"}}  # the old form replaces the list and resets the mode
    PROGRES.assigna("MODES", [])


def test_follow_along_alignment_marks_current_and_misread_words():
    from app.domain.alineacio import segueix
    r = segueix("el drac petit vola", "el petit")
    assert [w["estat"] for w in r["paraules"]] == ["ok", "escolta", "ok", "pendent"]
    assert r["actual"] == 3 and not r["acabada"]
    assert segueix("el drac", "")["actual"] == 0
    assert segueix("el drac", "el drac")["acabada"]


def test_follow_endpoint_stores_nothing():
    d = {"conte": C, "frase": "0", "alumne": "t-segueix", "text": "hi ha"}
    j = client.post("/api/llegir/segueix", data=d).json()
    assert j["actual"] >= 1 and j["paraules"][-1]["estat"] in ("pendent", "ok", "aprox")
    assert client.post("/api/llegir/segueix", data={"conte": C, "frase": "0"}).status_code == 400
    r = client.post("/api/llegir/segueix", data={"conte": C, "frase": "0"},
                    files={"audio": ("a.wav", b"RIFF....", "audio/wav")})
    assert r.status_code == 200 and r.json()["acabada"]  # mock ASR hears the sentence


def test_listen_mode_page_and_voice_on_mock():
    """«Escolta el conte»: the page has the button and every sentence of a page gets a WAV from the voice (mock)."""
    html = client.get("/static/llegir/index.html").text
    assert 'id="escolta"' in html and "Escolta el conte" in html
    assert "escoltaPagina" in client.get("/static/llegir/llegir.js").text
    t = client.get(f"/api/llegir/contes/{C}").json()
    for j in t["pagines"][0]["frases"]:
        r = client.post("/api/tts", json={"text": t["frases"][j]["text"]})
        assert r.status_code == 200 and r.content[:4] == b"RIFF"


def test_profile_stores_accent_and_tts_accepts_every_accent():
    from app.domain.progres import PROGRES

    for acc in ("central", "balear", "nord-occidental", "valencia"):
        r = client.post("/api/llegir/perfil", json={"accent": acc, "alumne": "t-accent", "classe": "ACC"})
        assert r.status_code == 200 and r.json()["accent"] == acc
        assert PROGRES.alumne("ACC", "t-accent").accent == acc
        wav = client.post("/api/tts", json={"text": "Bon dia", "accent": acc})
        assert wav.status_code == 200 and wav.content[:4] == b"RIFF"
    # updating language preserves stored accent, and unknown accent is rejected
    r = client.post("/api/llegir/perfil", json={"llengua": "ar", "alumne": "t-accent", "classe": "ACC"})
    assert r.status_code == 200 and r.json() == {"llengua": "ar", "accent": "valencia"}
    assert client.post("/api/llegir/perfil", json={"accent": "inventat", "alumne": "t-accent"}).status_code == 400
    assert 'id="accent"' in client.get("/static/index.html").text  # the profile form (old home; settings page next)
    assert "accent" in client.get("/static/comu/api.js").text


def test_free_mode_records_nothing():
    who = {"alumne": "lliure-nen", "classe": "LLIU1"}
    assert client.get(f"/api/llegir/contes/{C}").status_code == 200
    f = contes.conte(C)["frases"][0]["text"]
    r = client.post("/api/llegir/pista", json={"conte": C, "frase": 0, "text": f.split()[0], "llengua": "es",
                                               "lliure": True, **who})
    assert r.status_code == 200
    from app.domain.progres import PROGRES
    a = PROGRES.alumne(who["classe"], who["alumne"])
    assert not a.lectures and not a.intents and not a.encallades and not a.pistes and not a.consultades
    assert a.resum()["pagines_llegides"] == 0 if "pagines_llegides" in a.resum() else True
    # the same hint outside free mode is recorded
    client.post("/api/llegir/pista", json={"conte": C, "frase": 0, "text": f.split()[0], "llengua": "es", **who})
    assert a.pistes[C] == 1


def test_targeted_retry_with_fetes_completes_sentence_and_live_follow():
    frase_text = contes.conte(C)["frases"][0]["text"]
    words = frase_text.split()
    assert len(words) >= 4
    # Simulate child already read every word except indices 1 and -1
    missing = [1, len(words) - 1]
    fetes = ",".join(str(k) for k in range(len(words)) if k not in missing)

    # Live follow with only the first missing word advances cursor to the second missing word
    r_live1 = client.post("/api/llegir/segueix", data={"conte": C, "frase": 0, "text": words[missing[0]], "fetes": fetes})
    assert r_live1.status_code == 200
    d1 = r_live1.json()
    assert d1["paraules"][missing[0]]["estat"] in ("ok", "aprox")
    assert d1["actual"] == missing[1]
    assert d1["acabada"] is False

    # Live follow with both missing words finishes the sentence
    r_live2 = client.post(
        "/api/llegir/segueix",
        data={"conte": C, "frase": 0, "text": f"{words[missing[0]]} {words[missing[1]]}", "fetes": fetes},
    )
    assert r_live2.status_code == 200
    d2 = r_live2.json()
    assert d2["acabada"] is True
    assert d2["llegida"] is True

    # Final intent with only 1 of the 2 missing words stays incomplete (does not unlock yet)
    r_part = client.post(
        "/api/llegir/intent",
        data={"conte": C, "frase": 0, "text": words[missing[0]], "fetes": fetes, "alumne": "repas", "classe": "REP"},
    )
    assert r_part.status_code == 200
    assert r_part.json()["llegida"] is False

    # Final intent with both missing words marks the whole sentence read and returns the scene
    r_done = client.post(
        "/api/llegir/intent",
        data={
            "conte": C,
            "frase": 0,
            "text": f"{words[missing[0]]} {words[missing[1]]}",
            "fetes": fetes,
            "alumne": "repas",
            "classe": "REP",
        },
    )
    assert r_done.status_code == 200
    done = r_done.json()
    assert done["llegida"] is True
    assert all(w["estat"] in ("ok", "aprox") for w in done["paraules"])


def test_missed_words_said_out_of_order_count_445():
    """#445: a child who reaches the end and then says the skipped words, or says missed words in any order during a
    targeted retry, gets them counted; `fetes` covering every word (live already confirmed them) completes."""
    from backend.app.domain.alineacio import alinea, segueix

    s = "El drac petit vola sobre el castell gran."
    r = alinea(s, "El drac sobre el castell gran petit vola")
    assert all(w["estat"] == "ok" for w in r["paraules"])
    # short function words at the tail are never rescued in a whole reading (could be the next sentence)
    r = alinea("El gat i el gos juguen al parc.", "El gat gos juguen al parc el")
    assert r["paraules"][3]["estat"] == "falta"
    fetes = {0, 1, 4, 5, 6, 7}
    for heard in ("vola petit", "petit, vola.", "el drac petit vola"):
        assert alinea(s, heard, fetes=fetes)["llegida"] is True
        assert segueix(s, heard, fetes=fetes)["acabada"] is True
    assert alinea(s, "", fetes=fetes)["llegida"] is False
    tot = set(range(8))
    assert alinea(s, "", fetes=tot)["llegida"] is True
    assert segueix(s, "", fetes=tot)["acabada"] is True


def test_segueix_retry_tail_rescue_and_middle_word_completion_487():
    """#487: live follow confirms a single pending middle word with `fetes`, and rescues skipped content words said
    at the tail during a full-sentence retry without touching unread words ahead of `actual`."""
    # 1) Full-sentence retry (no fetes): child skips "drac" (idx 5), reaches the end, then says "drac"
    r_miss = client.post(
        "/api/llegir/segueix",
        data={"conte": C, "frase": "0", "text": "Hi havia una vegada un petit que vivia al bosc"},
    ).json()
    assert r_miss["paraules"][5]["estat"] == "escolta"

    r_rescued = client.post(
        "/api/llegir/segueix",
        data={"conte": C, "frase": "0", "text": "Hi havia una vegada un petit que vivia al bosc drac"},
    ).json()
    assert r_rescued["acabada"] is True
    assert all(w["estat"] in ("ok", "aprox") for w in r_rescued["paraules"])

    # Unread words ahead of `actual` are never rescued prematurely
    r_mid = client.post(
        "/api/llegir/segueix",
        data={"conte": C, "frase": "0", "text": "Hi havia una vegada bosc"},
    ).json()
    assert r_mid["acabada"] is False
    assert r_mid["paraules"][-1]["estat"] == "pendent"

    # 2) Single pending middle word with fetes: unrelated speech stays incomplete; saying the word finishes
    fetes = ",".join(str(k) for k in range(11) if k != 5)
    r_nope = client.post(
        "/api/llegir/segueix",
        data={"conte": C, "frase": "0", "text": "bosc", "fetes": fetes},
    ).json()
    assert r_nope["acabada"] is False and r_nope["actual"] == 5

    r_ok = client.post(
        "/api/llegir/segueix",
        data={"conte": C, "frase": "0", "text": "drac", "fetes": fetes},
    ).json()
    assert r_ok["acabada"] is True and r_ok["llegida"] is True
    assert all(w["estat"] in ("ok", "aprox") for w in r_ok["paraules"])
