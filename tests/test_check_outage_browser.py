"""Unit tests for scripts/check_outage_browser.py (no Playwright required)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "check_outage_browser.py"

spec = importlib.util.spec_from_file_location("check_outage_browser", SCRIPT_PATH)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def test_parse_args_defaults_and_overrides():
    args = mod.parse_args([])
    assert args.url is None
    assert args.port == 0
    assert args.viewport == "both"
    assert args.timeout == 15.0

    custom = mod.parse_args(["--url", "http://127.0.0.1:8000", "--viewport", "mobile", "--timeout", "20"])
    assert custom.url == "http://127.0.0.1:8000"
    assert custom.viewport == "mobile"
    assert custom.timeout == 20.0


def test_expected_outage_filters_stay_strict():
    assert mod.is_expected_outage_response(503, "http://127.0.0.1:8000/api/tts")
    assert mod.is_expected_outage_response(503, "http://127.0.0.1:8000/api/llegir/segueix")
    assert mod.is_expected_outage_response(503, "http://127.0.0.1:8000/api/llegir/intent")
    assert mod.is_expected_outage_response(502, "http://127.0.0.1:8000/api/transcriu")

    # Never ignore 500s, 404s, or 503s on fallback-protected endpoints
    assert not mod.is_expected_outage_response(500, "http://127.0.0.1:8000/api/tts")
    assert not mod.is_expected_outage_response(404, "http://127.0.0.1:8000/api/tts")
    assert not mod.is_expected_outage_response(503, "http://127.0.0.1:8000/api/escriure/escenes")
    assert not mod.is_expected_outage_response(503, "http://127.0.0.1:8000/api/llegir/pista")
    assert not mod.is_expected_outage_response(503, "http://127.0.0.1:8000/api/parlar/explica")

    assert mod.is_expected_outage_console_error(
        "Failed to load resource: the server responded with a status of 503 (Service Unavailable)",
        "http://127.0.0.1:8000/api/tts",
    )
    assert not mod.is_expected_outage_console_error(
        "TypeError: Cannot read properties of undefined",
        "http://127.0.0.1:8000/static/llegir/llegir.js",
    )
    assert not mod.is_expected_outage_console_error(
        "Failed to load resource: the server responded with a status of 500 (Internal Server Error)",
        "http://127.0.0.1:8000/api/tts",
    )
    assert not mod.is_expected_outage_console_error(
        "Failed to load resource: the server responded with a status of 503 (Service Unavailable)",
        "http://127.0.0.1:8000/api/mestre/informe",
    )


def test_start_outage_server_forces_fallbacks_and_restores_models():
    from app.main import ctx

    before = (ctx.models.asr, ctx.models.llm, ctx.models.mt, ctx.models.tts)
    base_url, stop, calls = mod.start_outage_server(port=0)
    try:
        with httpx.Client(base_url=base_url, timeout=10.0) as client:
            tts = client.post("/api/tts", json={"text": "Hola", "accent": "central"})
            assert tts.status_code == 503

            pista = client.post(
                "/api/llegir/pista",
                json={"conte": "drac-petit", "frase": 0, "text": "drac", "llengua": "es", "lliure": True},
            )
            assert pista.status_code == 200
            assert pista.json()["via"] == "glossari"
            assert pista.json()["traduccio"]
            # a phrase with no pinned translation goes to the (down) translator and still answers
            frase = client.post(
                "/api/llegir/pista",
                json={"conte": "drac-petit", "frase": 0, "text": "vivia al bosc", "llengua": "es", "lliure": True},
            )
            assert frase.status_code == 200 and frase.json()["via"] == "cap"

            esc = client.post("/api/escriure/escenes", json={"text": "El drac vola al bosc."})
            assert esc.status_code == 200
            assert esc.json()["via"] == "regles"
            assert esc.json()["escenes"]

            parlar = client.post("/api/parlar/explica", data={"conte": "drac-petit", "text": "El drac vivia al bosc."})
            assert parlar.status_code == 200
            assert parlar.json()["via"] == "regles"

            segueix = client.post(
                "/api/llegir/segueix",
                data={"conte": "drac-petit", "frase": "0", "classe": "OUTTEST"},
                files={"audio": ("veu.wav", b"RIFF0000WAVE", "audio/wav")},
            )
            assert segueix.status_code == 503

        assert all(calls[piece] >= 1 for piece in ("asr", "llm", "mt", "tts")), f"calls={calls}"
    finally:
        stop()

    after = (ctx.models.asr, ctx.models.llm, ctx.models.mt, ctx.models.tts)
    assert after == before
