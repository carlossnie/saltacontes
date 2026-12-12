"""Tests for developer profiling (`core.perf` and `Server-Timing` headers)."""

import time

from fastapi.testclient import TestClient

from app.core import perf


def test_phases_sum_and_noop_outside_scope():
    # Outside a request scope: must be a safe no-op.
    perf._fases.set(None)
    with perf.fase("fora"):
        pass

    d = perf.inicia()
    with perf.fase("pas"):
        time.sleep(0.005)
    perf.registra("pas", 10.0)
    assert "pas" in d
    tot, n = d["pas"]
    assert n == 2 and tot >= 10.0

    hdr = perf.capcalera(d, 25.4)
    assert hdr.startswith("total;dur=25.4")
    assert 'pas;dur=' in hdr and 'desc="pas x2"' in hdr


def test_instrumenta_models_is_idempotent(mock_models):
    perf.instrumenta(mock_models)
    perf.instrumenta(mock_models)
    assert getattr(mock_models.tts.synthesize, "_perf", False)

    d = perf.inicia()
    mock_models.tts.synthesize("Hola", accent="central")
    assert "tts.synthesize" in d
    assert d["tts.synthesize"][1] == 1


def test_server_timing_header_on_a_feature():
    from app.main import app

    r = TestClient(app).post("/api/escriure/escenes", json={"text": "El drac vola."})
    assert r.status_code == 200
    st = r.headers.get("server-timing", "")
    assert "total;dur=" in st and "llm-chat;dur=" in st  # the model call is timed even when it fails (mock)


def test_server_timing_header_on_llegir_endpoints():
    from app.main import app

    c = TestClient(app)
    r_prev = c.post("/api/llegir/segueix", data={"conte": "drac-petit", "frase": "0", "text": "Hi havia una vegada"})
    assert r_prev.status_code == 200
    st_prev = r_prev.headers.get("server-timing", "")
    assert "total;dur=" in st_prev and "alineacio;dur=" in st_prev

    r_fin = c.post("/api/llegir/intent", data={"conte": "drac-petit", "frase": "0", "text": "Hi havia una vegada", "classe": "PERF177"})
    assert r_fin.status_code == 200
    st_fin = r_fin.headers.get("server-timing", "")
    assert "total;dur=" in st_fin and "alineacio;dur=" in st_fin


def test_server_timing_hidden_in_public_mode(monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pub", True)
    r = TestClient(main_mod.app).post("/api/escriure/escenes", json={"text": "El drac vola."})
    assert r.status_code == 200
    assert "server-timing" not in {k.lower() for k in r.headers}
