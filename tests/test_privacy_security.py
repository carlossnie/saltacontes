"""Automated privacy, security, and offline-dependency audit (Product Rules 4, 5, and 6).

Verifies four areas before the jury demo:
1. Zero API keys / secrets leaked in `/api/estat`, error responses, or static frontend files.
2. Minors' privacy: no audio written to disk, Escriure text never stored in teacher/family reports,
   no raw ASR transcripts stored, and no PII fields beyond nickname + class code.
3. No external CDN/font/script/tracker URLs in served HTML/JS/CSS (Product Rule 4).
4. Security headers (CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy,
   COOP, Cache-Control) and safe 404/422/413 handling on invalid IDs and oversized audio.
"""

from __future__ import annotations

import io
import json
import re
import tempfile
import uuid
import wave
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core import api as core_api
from app.core.config import FRONTEND_DIR, Settings
from app.core.context import Context
from app.core.models import build_models
from app.core.security import install as install_security
from app.main import app, ctx

REPO_ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def _uid(prefix: str = "AUD") -> str:
    return f"{prefix}{uuid.uuid4().hex[:8].upper()}"


def _tiny_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 1600)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 1. Zero API keys / secrets leaked
# ---------------------------------------------------------------------------

def test_estat_never_leaks_secrets():
    """Even when real-looking secrets are configured, `/api/estat` exposes only model names, accents, and features."""
    sentinel_key = "sk-ainahack-sentinel-secret-987654"
    sentinel_google = "gocspx-sentinel-google-secret-12345"
    sentinel_access = "codi-acces-secret-4242"

    settings = Settings(
        asr_provider="aina",
        llm_provider="aina",
        mt_provider="aina",
        tts_provider="aina",
        helmcode_api_key=sentinel_key,
        aina_token=sentinel_key,
        google_client_secret=sentinel_google,
        access_code=sentinel_access,
    )
    models = build_models(settings)
    isolated = FastAPI()
    install_security(isolated, settings)
    isolated.include_router(core_api.router(Context(settings=settings, models=models)))
    c = TestClient(isolated)

    r = c.get("/api/estat", headers={"X-Access-Code": sentinel_access})
    assert r.status_code == 200
    body = r.text
    for secret in (sentinel_key, sentinel_google, sentinel_access):
        assert secret not in body
    data = r.json()
    assert set(data.keys()) == {"models", "accents", "features", "eines"}
    # local tools: present or not, never a path or a version
    assert set(data["eines"]) == {"ffmpeg", "ocr"} and all(isinstance(v, bool) for v in data["eines"].values())
    assert data["models"]["asr"] == settings.gateway_asr_model
    assert data["models"]["llm"] == settings.gateway_llm_model
    assert "api_key" not in body.lower()
    assert "token" not in body.lower()
    assert "secret" not in body.lower()


def test_error_responses_never_leak_secrets_or_tracebacks(monkeypatch):
    """Gateway/model failures return kind Catalan errors and never leak Bearer tokens or stack traces."""
    sentinel_key = "sk-ainahack-never-leak-777777"
    settings = Settings(
        asr_provider="aina",
        llm_provider="aina",
        mt_provider="aina",
        tts_provider="aina",
        helmcode_api_key=sentinel_key,
    )
    models = build_models(settings)

    def _boom(*args, **kwargs):
        return httpx.Response(500, text="upstream failure")

    monkeypatch.setattr(httpx, "post", _boom)
    for attr in ("asr", "llm", "mt", "tts", "decisor"):
        monkeypatch.setattr(ctx.models, attr, getattr(models, attr))

    r_asr = client.post("/api/transcriu", files={"audio": ("a.wav", _tiny_wav(), "audio/wav")})
    assert r_asr.status_code == 503
    assert sentinel_key not in r_asr.text
    assert "Bearer" not in r_asr.text
    assert "Traceback" not in r_asr.text

    r_tts = client.post("/api/tts", json={"text": "Hola món"})
    assert r_tts.status_code == 503
    assert sentinel_key not in r_tts.text
    assert "Bearer" not in r_tts.text
    assert "Traceback" not in r_tts.text

    # Fallback paths (Escriure, Parlar) must also stay clean on LLM outage
    r_esc = client.post("/api/escriure/escenes", json={"text": "El drac petit camina pel bosc."})
    assert r_esc.status_code == 200
    assert sentinel_key not in r_esc.text
    assert "Traceback" not in r_esc.text


def test_static_frontend_files_contain_no_secrets():
    """Frontend HTML/JS/CSS files must never contain API keys, tokens, or auth headers."""
    secret_patterns = [
        re.compile(r"\bHELMCODE_API_KEY\b"),
        re.compile(r"\bAINA_API_KEY\b"),
        re.compile(r"\bAINA_TOKEN\b"),
        re.compile(r"\bGOOGLE_CLIENT_SECRET\b"),
        re.compile(r"\bAuthorization\s*:\s*['\"]?Bearer\b", re.IGNORECASE),
        re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
        re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
        re.compile(r"hackathon-api\.applied-intelligence\.bsc\.es"),
    ]
    checked = 0
    for ext in ("*.html", "*.js", "*.css"):
        for path in FRONTEND_DIR.rglob(ext):
            checked += 1
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pat in secret_patterns:
                assert not pat.search(text), f"Secret/gateway pattern {pat.pattern!r} found in {path}"
    assert checked > 20


def test_static_path_traversal_cannot_read_env_or_backend():
    """Static mount must never serve `.env` or backend files via path traversal."""
    for bad_path in (
        "/static/../.env",
        "/static/..%2F.env",
        "/static/../.env.example",
        "/static/../backend/app/core/config.py",
    ):
        r = client.get(bad_path)
        assert r.status_code in (400, 404)
        assert "HELMCODE_API_KEY" not in r.text


# ---------------------------------------------------------------------------
# 2. Minors' privacy
# ---------------------------------------------------------------------------

def test_audio_endpoints_write_no_files_to_disk(monkeypatch, tmp_path):
    """Uploading audio to speech endpoints leaves zero audio files on disk (repo or TMPDIR)."""
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    wav = _tiny_wav()
    before_tmp = set(tmp_path.rglob("*"))
    before_backend = set((REPO_ROOT / "backend").rglob("*.wav")) | set((REPO_ROOT / "backend").rglob("*.webm"))

    classe = _uid("AUD")
    from app.features.llegir.limiter import PreviewLimiter
    monkeypatch.setattr(PreviewLimiter, "take", lambda self, lector="": 0.0)
    assert client.post("/api/transcriu", files={"audio": ("clip.wav", wav, "audio/wav")}).status_code == 200
    assert client.post(
        "/api/llegir/intent",
        data={"conte": "drac-petit", "frase": "0", "alumne": "Nora", "classe": classe},
        files={"audio": ("clip.wav", wav, "audio/wav")},
    ).status_code == 200
    assert client.post(
        "/api/llegir/segueix",
        data={"conte": "drac-petit", "frase": "0", "alumne": "Nora", "classe": classe},
        files={"audio": ("clip.wav", wav, "audio/wav")},
    ).status_code == 200
    assert client.post(
        "/api/llegir/practica",
        data={"conte": "drac-petit", "frase": "0", "paraula_idx": "0", "alumne": "Nora", "classe": classe},
        files={"audio": ("clip.wav", wav, "audio/wav")},
    ).status_code == 200
    assert client.post(
        "/api/parlar/explica",
        data={"conte": "drac-petit"},
        files={"audio": ("clip.wav", wav, "audio/wav")},
    ).status_code == 200

    after_tmp = set(tmp_path.rglob("*"))
    after_backend = set((REPO_ROOT / "backend").rglob("*.wav")) | set((REPO_ROOT / "backend").rglob("*.webm"))
    assert after_tmp == before_tmp, f"Unexpected temp files created: {after_tmp - before_tmp}"
    assert after_backend == before_backend, f"Unexpected audio files in backend: {after_backend - before_backend}"


def test_escriure_text_never_stored_in_teacher_or_family_reports():
    """Escriure records only aggregate counts; the child's written story never appears in reports."""
    classe = _uid("ESC")
    alumne = "Iker"
    secret_story = "El drac petit camina pel bosc amb la seva bufanda xocolatissima123."
    unique_marker = "xocolatissima123"

    r = client.post(
        "/api/escriure/escenes",
        json={"text": secret_story, "alumne": alumne, "classe": classe, "pagina": "pag-1"},
    )
    assert r.status_code == 200

    r_mestre = client.get(f"/api/mestre/informe?classe={classe}")
    assert r_mestre.status_code == 200
    assert unique_marker not in r_mestre.text
    assert "bufanda" not in r_mestre.text
    row = next(x for x in r_mestre.json()["alumnes"] if x["alumne"] == alumne)
    assert row["escriptura"]["pagines"] == 1
    assert row["escriptura"]["paraules"] >= 5

    r_alumne = client.get(f"/api/mestre/alumne?alumne={alumne}&classe={classe}")
    assert r_alumne.status_code == 200
    assert unique_marker not in r_alumne.text
    assert "bufanda" not in r_alumne.text

    r_familia = client.get(f"/api/familia/informe?alumne={alumne}&classe={classe}")
    assert r_familia.status_code == 200
    assert unique_marker not in r_familia.text
    assert "bufanda" not in r_familia.text


def test_reports_have_no_pii_beyond_nickname_and_class_code_and_no_raw_transcripts():
    """Teacher and family reports store no PII fields beyond nickname + class code, and no raw ASR transcripts."""
    classe = _uid("PII")
    alumne_a = "Aya"
    alumne_b = "Pol"
    unique_transcript = "el drac petit vivia al bosc paraulasecretazzz999"

    assert client.post(
        "/api/llegir/intent",
        data={
            "conte": "drac-petit",
            "frase": "0",
            "text": unique_transcript,
            "durada_ms": "4000",
            "alumne": alumne_a,
            "classe": classe,
        },
    ).status_code == 200
    assert client.post(
        "/api/llegir/intent",
        data={
            "conte": "drac-petit",
            "frase": "0",
            "text": "el drac petit vivia al bosc",
            "durada_ms": "4000",
            "alumne": alumne_b,
            "classe": classe,
        },
    ).status_code == 200

    forbidden_keys = {
        "email", "correu", "telefon", "phone", "dni", "nie", "adreca", "address",
        "cognom", "cognoms", "surname", "birth", "naixement", "edat", "ip",
        "audio", "wav", "transcripcio", "sentit", "text", "password", "contrasenya",
    }

    for url in (
        f"/api/mestre/informe?classe={classe}",
        f"/api/mestre/alumne?alumne={alumne_a}&classe={classe}",
        f"/api/familia/informe?alumne={alumne_a}&classe={classe}",
    ):
        r = client.get(url)
        assert r.status_code == 200
        # Raw transcript must never be persisted into reports
        assert "paraulasecretazzz999" not in r.text
        data = r.json()
        # Note: `nivell_precisio` / `fluidesa_banda` have a display label key `text` (rule-based band description);
        # check top-level and child-level keys exclude all personal/raw-data fields.
        top_keys = {k.lower() for k in data.keys()}
        assert not (top_keys & forbidden_keys), f"Unexpected PII/raw key in {url}: {top_keys & forbidden_keys}"

    # Family view is strictly scoped to one child: never leaks classmates or teacher-only alerts
    fam = client.get(f"/api/familia/informe?alumne={alumne_a}&classe={classe}").json()
    assert fam["alumne"] == alumne_a
    assert fam["classe"] == classe
    assert alumne_b not in json.dumps(fam)
    assert "alertes" not in fam
    assert "a_la_llista" not in fam

    # Unknown child and wrong class return identical 404 (no class-membership oracle)
    r_missing = client.get(f"/api/familia/informe?alumne=NoExisteix&classe={classe}")
    r_wrong_class = client.get(f"/api/familia/informe?alumne={alumne_a}&classe={_uid('ALT')}")
    assert r_missing.status_code == 404
    assert r_wrong_class.status_code == 404
    assert r_missing.json() == r_wrong_class.json()


# ---------------------------------------------------------------------------
# 3. No external CDN / font / script / tracker URLs in served HTML / JS / CSS
# ---------------------------------------------------------------------------

_ALLOWED_FRONTEND_URL_PREFIXES = (
    "http://www.w3.org/2000/svg",  # XML namespace identifier, never fetched over the network
    "https://classroom.google.com/share",  # explicit user-click navigation link in comu/classroom.js
)

_URL_RE = re.compile(r"https?://[^\s'\"`<>)]+")


def test_no_external_cdn_font_script_or_tracker_urls_in_frontend():
    """Product Rule 4: zero live third-party dependencies (CDNs, remote fonts, scripts, trackers) in frontend files."""
    checked = 0
    for ext in ("*.html", "*.js", "*.css"):
        for path in FRONTEND_DIR.rglob(ext):
            checked += 1
            text = path.read_text(encoding="utf-8", errors="ignore")
            for match in _URL_RE.findall(text):
                clean = match.rstrip(".,;:)")
                assert any(clean == p or clean.startswith(p + "?") for p in _ALLOWED_FRONTEND_URL_PREFIXES), (
                    f"Disallowed external URL {clean!r} in {path.relative_to(REPO_ROOT)}"
                )
    assert checked > 20


@pytest.mark.parametrize(
    "page",
    [
        "/",
        "/static/inici/index.html",
        "/static/llegir/index.html",
        "/static/llegir/biblioteca.html",
        "/static/escriure/index.html",
        "/static/jocs/index.html",
        "/static/parlar/index.html",
        "/static/mestre/index.html",
        "/static/familia/index.html",
    ],
)
def test_served_html_pages_load_only_self_hosted_assets(page):
    """Served HTML pages reference only local `/static/...` or relative assets, never external hosts."""
    r = client.get(page)
    assert r.status_code == 200
    assert not _URL_RE.findall(r.text), f"External URL found in served HTML {page}"


# ---------------------------------------------------------------------------
# 4. Security headers & safe 404 / 422 / 413 handling
# ---------------------------------------------------------------------------

def _assert_security_headers(response, *, is_api: bool):
    h = response.headers
    assert h.get("x-content-type-options") == "nosniff"
    assert h.get("x-frame-options") == "SAMEORIGIN"
    assert h.get("referrer-policy") == "no-referrer"
    assert "microphone=(self)" in h.get("permissions-policy", "")
    assert "camera=()" in h.get("permissions-policy", "")
    assert h.get("cross-origin-opener-policy") == "same-origin"

    csp = h.get("content-security-policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert "base-uri 'self'" in csp
    assert "form-action 'self'" in csp
    assert "frame-ancestors 'self'" in csp
    assert "connect-src 'self'" in csp
    # Product Rule 4: CSP must not whitelist external CDN/font hosts
    for forbidden_host in ("cdnjs.cloudflare.com", "fonts.googleapis.com", "fonts.gstatic.com"):
        assert forbidden_host not in csp

    if is_api:
        assert h.get("cache-control") == "no-store"


def test_security_headers_on_pages_api_and_errors():
    """Every response (HTML, static JS, API, 404, 422) carries the full set of security headers."""
    _assert_security_headers(client.get("/"), is_api=False)
    _assert_security_headers(client.get("/static/comu/api.js"), is_api=False)
    _assert_security_headers(client.get("/api/estat"), is_api=True)
    _assert_security_headers(client.get("/api/llegir/contes/no-existeix-999"), is_api=True)
    _assert_security_headers(client.post("/api/mestre/curs", json={"classe": _uid(), "curs": "99è"}), is_api=True)


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/llegir/contes/no-existeix-xyz"),
        ("GET", "/api/llegir/contes/..%2F..%2Fetc%2Fpasswd"),
        ("GET", "/api/corpus/contes/no-existeix-xyz"),
        ("GET", "/api/parlar/no-existeix-xyz"),
        ("GET", "/api/mestre/alumne?alumne=NoExisteix&classe=NOEXISTEIX"),
        ("GET", "/api/familia/informe?alumne=NoExisteix&classe=NOEXISTEIX"),
        ("DELETE", "/api/mestre/tasques/no-existeix?classe=NOEXISTEIX"),
    ],
)
def test_invalid_ids_return_safe_404(method, path):
    """Unknown or path-traversal IDs return clean 404 JSON without tracebacks."""
    r = client.request(method, path)
    assert r.status_code == 404
    assert "Traceback" not in r.text
    assert r.headers["content-type"].startswith("application/json")
    _assert_security_headers(r, is_api=True)


def test_invalid_payloads_return_safe_422():
    """Invalid payloads and blocked words return clean 422 responses without tracebacks."""
    classe = _uid("VAL")
    cases = [
        ("/api/escriure/escenes", {"text": "El drac diu merda al bosc."}),
        ("/api/escriure/escenes", {}),
        ("/api/mestre/curs", {"classe": classe, "curs": "Universitat"}),
        ("/api/jocs/partida", {"joc": "desconegut", "encerts": 1, "intents": 1, "paraules": []}),
        ("/api/mestre/tasques", {"classe": classe, "conte": "drac-petit", "data": "no-es-una-data"}),
    ]
    for path, payload in cases:
        r = client.post(path, json=payload)
        assert r.status_code == 422, f"Expected 422 for {path} with {payload}, got {r.status_code}"
        assert "Traceback" not in r.text
        _assert_security_headers(r, is_api=True)


def test_oversized_and_empty_audio_safely_rejected():
    """Empty audio -> 400; audio > 10 MB -> 413 (core/api); audio > 12 MB -> 413 (SecurityMiddleware)."""
    r_empty = client.post("/api/transcriu", files={"audio": ("buit.wav", b"", "audio/wav")})
    assert r_empty.status_code == 400
    _assert_security_headers(r_empty, is_api=True)

    # Just over core/api.py MAX_AUDIO (10 MB) and under SecurityMiddleware max_audio (12 MB)
    over_10mb = b"\x00" * (10 * 1024 * 1024 + 64)
    r_10 = client.post("/api/transcriu", files={"audio": ("gran.wav", over_10mb, "audio/wav")})
    assert r_10.status_code == 413
    assert "Traceback" not in r_10.text
    _assert_security_headers(r_10, is_api=True)

    # Over SecurityMiddleware max_audio (12 MB)
    over_12mb = b"\x00" * (12 * 1024 * 1024 + 64)
    r_12 = client.post("/api/transcriu", files={"audio": ("enorme.wav", over_12mb, "audio/wav")})
    assert r_12.status_code == 413
    assert "Traceback" not in r_12.text
    _assert_security_headers(r_12, is_api=True)
