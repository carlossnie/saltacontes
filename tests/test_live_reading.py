"""Deterministic offline regression tests for live guided reading (`segueix` vs final `intent`)."""
import uuid

from fastapi.testclient import TestClient

from app.domain import contes
from app.domain.alineacio import alinea, segueix
from app.main import app

client = TestClient(app)
PRINCESA_ID = "la-princesa-i-el-pesol"
PRINCESA_0 = contes.conte(PRINCESA_ID)["frases"][0]["text"]
# 19 words:
# 0:Una 1:vegada 2:era 3:un 4:príncep. 5:Volia 6:casar-se 7:amb 8:una 9:princesa,
# 10:però 11:tenia 12:de 13:ser 14:una 15:princesa 16:perfecta 17:i 18:veritable.


def test_isolated_distant_function_word_does_not_jump_or_amber():
    r = segueix(PRINCESA_0, "Una i")
    estats = [w["estat"] for w in r["paraules"]]
    assert r["actual"] == 1
    assert not r["acabada"]
    assert estats[0] == "ok"
    assert all(e == "pendent" for e in estats[1:])
    assert "escolta" not in estats

    for noise in ("i", "veritable", "una princesa", "de"):
        r2 = segueix(PRINCESA_0, noise)
        assert r2["actual"] <= 1
        assert "escolta" not in [w["estat"] for w in r2["paraules"]]


def test_both_princesa_occurrences_align_in_order_and_contiguously():
    first = segueix(PRINCESA_0, "Una vegada era un príncep. Volia casar-se amb una princesa")
    assert first["actual"] == 10 and not first["acabada"]
    assert all(w["estat"] == "ok" for w in first["paraules"][:10])
    assert all(w["estat"] == "pendent" for w in first["paraules"][10:])

    second = segueix(
        PRINCESA_0,
        "Una vegada era un príncep. Volia casar-se amb una princesa, però tenia de ser una princesa",
    )
    assert second["actual"] == 16 and not second["acabada"]
    assert all(w["estat"] == "ok" for w in second["paraules"][:16])
    assert all(w["estat"] == "pendent" for w in second["paraules"][16:])

    # A contiguous suffix around the second "princesa" must match indices 14..18, not split across 8..9 and 16..18.
    suffix = segueix(PRINCESA_0, "una princesa perfecta i veritable")
    assert suffix["actual"] == 19 and suffix["acabada"]
    assert all(w["estat"] == "pendent" for w in suffix["paraules"][:14])
    assert all(w["estat"] == "ok" for w in suffix["paraules"][14:])


def test_short_skip_with_context_and_big_gap_recovery():
    # 1-word skip between matched words marks only the skipped word as escolta.
    short = segueix(PRINCESA_0, "Una vegada un príncep")
    assert short["actual"] == 5
    assert [w["estat"] for w in short["paraules"][:5]] == ["ok", "ok", "escolta", "ok", "ok"]
    assert all(w["estat"] == "pendent" for w in short["paraules"][5:])

    # Big gap without convincing consecutive matches must NOT jump.
    no_jump = segueix(PRINCESA_0, "Una vegada era un príncep perfecta")
    assert no_jump["actual"] == 5
    assert all(w["estat"] == "pendent" for w in no_jump["paraules"][5:])

    # Big gap WITH convincing consecutive matches recovers, keeping uncertain gap words neutral (pendent).
    recovered = segueix(PRINCESA_0, "Una vegada era un príncep però tenia de ser una princesa")
    assert recovered["actual"] == 16
    assert all(w["estat"] == "ok" for w in recovered["paraules"][:5])
    assert all(w["estat"] == "pendent" for w in recovered["paraules"][5:10])
    assert all(w["estat"] == "ok" for w in recovered["paraules"][10:16])


def test_slow_and_fast_contiguous_readers_are_not_capped():
    words = PRINCESA_0.split()
    # Slow reader: one word at a time.
    for k in range(1, len(words) + 1):
        r = segueix(PRINCESA_0, " ".join(words[:k]))
        assert r["actual"] == k
        assert r["acabada"] == (k == len(words))
        assert all(w["estat"] == "ok" for w in r["paraules"][:k])

    # Fast reader: full 19-word sentence in a single preview (no artificial cap).
    fast = segueix(PRINCESA_0, PRINCESA_0)
    assert fast["actual"] == len(words)
    assert fast["acabada"]
    assert fast["encerts"] == len(words)


def test_wrong_final_word_and_authoritative_final_intent_without_carryover():
    wrong_end = "Una vegada era un príncep. Volia casar-se amb una princesa, però tenia de ser una princesa perfecta i gat"
    live = segueix(PRINCESA_0, wrong_end)
    assert live["actual"] == 18 and not live["acabada"]
    assert live["paraules"][-1]["estat"] == "pendent"

    final = alinea(PRINCESA_0, wrong_end)
    assert final["paraules"][-1]["estat"] == "falta"
    assert final["encerts"] == 18 and final["total"] == 19

    # HTTP flow: noisy + complete previews never carry over into final intent scoring or teacher report.
    classe = "L" + uuid.uuid4().hex[:7].upper()
    for partial in ("Una i", "Una vegada era un", "Una vegada", PRINCESA_0):
        res = client.post("/api/llegir/segueix", data={"conte": PRINCESA_ID, "frase": "0", "text": partial})
        assert res.status_code == 200
    assert client.get("/api/mestre/alumne", params={"alumne": "Nora", "classe": classe}).status_code == 404

    fin = client.post(
        "/api/llegir/intent",
        data={"conte": PRINCESA_ID, "frase": "0", "text": wrong_end, "alumne": "Nora", "classe": classe},
    ).json()
    assert fin["paraules"][-1]["estat"] == "falta"
    assert fin["encerts"] == 18
    rep = client.get("/api/mestre/alumne", params={"alumne": "Nora", "classe": classe}).json()
    assert rep["intents"] == 1
    assert rep["paraules_encertades"] == 18
    assert "veritable" in rep["encallades"]
