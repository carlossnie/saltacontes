"""Playwright browser gateway-outage resilience check across all demo flows (#378).

Simulates a full AINA gateway outage (HTTP 503 / ModelBusy on ASR, TTS, MT, and ALIA)
and verifies every demo screen stays usable with its rule/glossary/silent fallback and
zero uncaught JS errors on both desktop (1280x800) and mobile (375x812):
  1. Benvinguda -> Entrar -> Inici
  2. Biblioteca
  3. Llegir (tap-a-word glossary fallback, silent Escolta highlight, failing ASR 503)
  4. Escriure (rule-based scene animation + sticker fallback)
  5. Parlar (failing ASR prompt + rule-based typed explain & answer)
  6. Jocs (pinned translations + silent TTS fallback)
  7. Mestres
  8. Famílies

Run:
    python scripts/check_outage_browser.py
    python scripts/check_outage_browser.py --viewport desktop
    python scripts/check_outage_browser.py --url http://127.0.0.1:8000

Exits 0 when every check passes, 1 otherwise.
Requires the dev-only Playwright package and Chromium.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import socket
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]

FAKE_MIC_ARGS = [
    "--use-fake-ui-for-media-stream",
    "--use-fake-device-for-media-stream",
]

# Endpoints that legitimately return HTTP 503/502 during an AINA ASR/TTS outage.
EXPECTED_OUTAGE_5XX_PATHS: frozenset[str] = frozenset({
    "/api/tts",
    "/api/transcriu",
    "/api/llegir/segueix",
    "/api/llegir/intent",
})

VIEWPORTS: dict[str, tuple[dict[str, int], bool]] = {
    "desktop": ({"width": 1280, "height": 800}, False),
    "mobile": ({"width": 375, "height": 812}, True),
}


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str = ""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_up(base_url: str, timeout: float = 15.0) -> None:
    """Wait until GET /api/salut returns 200."""
    deadline = time.monotonic() + timeout
    last_err = ""
    while time.monotonic() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/salut", timeout=1.5)
            if r.status_code == 200:
                return
            last_err = f"HTTP {r.status_code}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(0.1)
    raise RuntimeError(f"Server not answering at {base_url}/api/salut ({last_err})")


def is_expected_outage_console_error(text: str, location_url: str = "") -> bool:
    """Return True only for Chromium's automatic network error log on expected 503/502 AINA audio calls."""
    if "Failed to load resource" not in text:
        return False
    if "503" not in text and "502" not in text:
        return False
    if not location_url:
        return False
    path = urlparse(location_url).path
    return path in EXPECTED_OUTAGE_5XX_PATHS


def is_expected_outage_response(status: int, url: str) -> bool:
    """Return True only for HTTP 503/502 on endpoints that require live ASR/TTS."""
    if status not in (502, 503):
        return False
    return urlparse(url).path in EXPECTED_OUTAGE_5XX_PATHS


def start_outage_server(port: int = 0) -> tuple[str, Callable[[], None], dict[str, int]]:
    """Start the FastAPI app in-process with all 4 AINA model adapters raising ModelBusy(503)."""
    os.environ["DOTENV"] = "0"
    os.environ["PUBLIC"] = "0"
    os.environ["CLASSROOM_PROVIDER"] = "mock"
    os.environ["LLEGIR_PREVIEWS_PER_MIN"] = "0"
    for name in ("ASR", "LLM", "MT", "TTS"):
        os.environ[f"{name}_PROVIDER"] = "mock"

    backend_dir = str(ROOT / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    import uvicorn
    from app.core.models import ModelBusy
    from app.core.models.base import ASR, LLM, MT, TTS
    from app.main import app, ctx

    outage_calls: dict[str, int] = {"asr": 0, "llm": 0, "mt": 0, "tts": 0}

    class BrokenGateway(ASR, LLM, MT, TTS):
        """Simulates a 503 AINA gateway outage for one model piece."""

        def __init__(self, piece: str) -> None:
            self.piece = piece
            self.name = f"outage-{piece}"

        def _fail(self) -> None:
            outage_calls[self.piece] += 1
            raise ModelBusy(f"Simulated AINA {self.piece} outage", 503, None)

        def transcribe(self, data: bytes, mime: str = "audio/wav") -> str:
            self._fail()
            raise AssertionError("unreachable")

        def chat(self, messages, **kwargs) -> str:
            self._fail()
            raise AssertionError("unreachable")

        def translate(self, text: str, src: str, tgt: str) -> str:
            self._fail()
            raise AssertionError("unreachable")

        def synthesize(self, text: str, accent: str = "central", voice: str | None = None) -> bytes:
            self._fail()
            raise AssertionError("unreachable")

    orig_models = (ctx.models.asr, ctx.models.llm, ctx.models.mt, ctx.models.tts)
    ctx.models.asr = BrokenGateway("asr")
    ctx.models.llm = BrokenGateway("llm")
    ctx.models.mt = BrokenGateway("mt")
    ctx.models.tts = BrokenGateway("tts")

    chosen_port = port or _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=chosen_port, log_level="error")
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{chosen_port}"
    try:
        wait_up(base_url, timeout=15.0)
    except Exception:
        server.should_exit = True
        thread.join(timeout=3.0)
        ctx.models.asr, ctx.models.llm, ctx.models.mt, ctx.models.tts = orig_models
        raise

    def stop() -> None:
        server.should_exit = True
        thread.join(timeout=5.0)
        ctx.models.asr, ctx.models.llm, ctx.models.mt, ctx.models.tts = orig_models

    return base_url, stop, outage_calls


class _PageErrors:
    """Collect unexpected page errors, console errors, failed requests, and 4xx/5xx responses."""

    def __init__(self, page) -> None:
        self.page_errors: list[str] = []
        self.console_errors: list[str] = []
        self.http_errors: list[str] = []
        self.request_errors: list[str] = []
        self.expected_5xx_seen: dict[str, int] = {}

        page.on("pageerror", lambda exc: self.page_errors.append(str(exc)))
        page.on("console", self._on_console)
        page.on("response", self._on_response)
        page.on("requestfailed", self._on_request_failed)

    def _on_console(self, msg) -> None:
        if msg.type != "error":
            return
        loc_url = ""
        try:
            loc = msg.location
            if isinstance(loc, dict):
                loc_url = str(loc.get("url") or "")
        except Exception:
            loc_url = ""
        if is_expected_outage_console_error(msg.text, loc_url):
            return
        self.console_errors.append(f"{msg.text} ({loc_url})" if loc_url else msg.text)

    def _on_response(self, resp) -> None:
        if resp.status < 400:
            return
        path = urlparse(resp.url).path
        if is_expected_outage_response(resp.status, resp.url):
            self.expected_5xx_seen[path] = self.expected_5xx_seen.get(path, 0) + 1
            return
        self.http_errors.append(f"HTTP {resp.status} {path}")

    def _on_request_failed(self, req) -> None:
        failure = str(req.failure or "")
        if "ERR_ABORTED" in failure:
            return
        path = urlparse(req.url).path
        self.request_errors.append(f"{req.method} {path} ({failure})")

    def summary(self) -> list[str]:
        issues: list[str] = []
        if self.page_errors:
            issues.append(f"pageerror: {'; '.join(self.page_errors[:3])}")
        if self.console_errors:
            issues.append(f"console.error: {'; '.join(self.console_errors[:3])}")
        if self.http_errors:
            issues.append(f"unexpected HTTP: {'; '.join(self.http_errors[:5])}")
        if self.request_errors:
            issues.append(f"requestfailed: {'; '.join(self.request_errors[:3])}")
        return issues


def _install_route_interception(context) -> None:
    """When targeting an external --url server, inject 503 outage responses on AINA audio endpoints."""

    def _fail_503(route):
        path = urlparse(route.request.url).path
        if path == "/api/tts":
            route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"detail": "Ara mateix no puc parlar. Torna-ho a provar més tard."}),
            )
            return
        if path == "/api/llegir/intent":
            ct = route.request.headers.get("content-type", "")
            # Allow typed text fallback; only fail audio uploads.
            if "multipart/form-data" in ct and b'name="audio"' in (route.request.post_data_buffer or b""):
                route.fulfill(
                    status=503,
                    content_type="application/json",
                    body=json.dumps({"error": "No t'he pogut escoltar ara mateix. Pots tornar-ho a provar o escriure."}),
                )
                return
            route.continue_()
            return
        route.fulfill(
            status=503,
            content_type="application/json",
            body=json.dumps({"error": "Servei temporalment no disponible."}),
        )

    for pattern in ("**/api/tts", "**/api/transcriu", "**/api/llegir/segueix", "**/api/llegir/intent"):
        context.route(pattern, _fail_503)


def _press(locator, mobile: bool) -> None:
    if mobile:
        locator.tap()
    else:
        locator.click()


def _run_viewport_suite(
    browser,
    base_url: str,
    *,
    vp_name: str,
    viewport: dict[str, int],
    mobile: bool,
    timeout_ms: int,
    intercept_routes: bool,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    pupil = "OutageAya"
    classe = f"OUT{uuid.uuid4().hex[:6].upper()}"
    prefix = f"[{vp_name}]"

    def record(step: str, ok: bool, detail: str = "") -> None:
        results.append(CheckResult(f"{prefix} {step}", ok, detail))

    # 1. Benvinguda -> Entrar -> Inici (starts without session)
    pub_ctx = browser.new_context(
        viewport=viewport,
        is_mobile=mobile,
        has_touch=mobile,
        permissions=["microphone"],
    )
    if intercept_routes:
        _install_route_interception(pub_ctx)
    try:
        page = pub_ctx.new_page()
        watcher = _PageErrors(page)
        try:
            resp = page.goto(f"{base_url}/static/benvinguda/index.html", wait_until="networkidle", timeout=timeout_ms)
            issues: list[str] = []
            if not resp or resp.status != 200:
                issues.append(f"benvinguda HTTP {resp.status if resp else 0}")
            if not page.locator("h1").first.is_visible():
                issues.append("benvinguda h1 not visible")

            resp2 = page.goto(f"{base_url}/static/entrar/index.html", wait_until="networkidle", timeout=timeout_ms)
            if not resp2 or resp2.status != 200:
                issues.append(f"entrar HTTP {resp2.status if resp2 else 0}")
            page.locator("#alumne").fill(pupil)
            page.locator("#classe").fill(classe)
            _press(page.locator("#boto-entra"), mobile)
            page.wait_for_url(lambda u: urlparse(u).path == "/", timeout=timeout_ms)
            page.wait_for_selector(".porta", timeout=timeout_ms)
            if page.locator(".porta").count() < 1:
                issues.append("inici doors (.porta) missing")
            issues.extend(watcher.summary())
            record("Benvinguda -> Entrar -> Inici", not issues, " | ".join(issues))
        except Exception as exc:
            record("Benvinguda -> Entrar -> Inici", False, str(exc))
        finally:
            page.close()
    finally:
        pub_ctx.close()

    # Authenticated context for the remaining demo flows
    ctx = browser.new_context(
        viewport=viewport,
        is_mobile=mobile,
        has_touch=mobile,
        permissions=["microphone"],
    )
    ctx.add_init_script(
        f"localStorage.setItem('sessio', '1');"
        f"localStorage.setItem('alumne', {json.dumps(pupil)});"
        f"localStorage.setItem('classe', {json.dumps(classe)});"
        f"localStorage.setItem('llengua', 'es');"
        f"localStorage.setItem('accent', 'central');"
    )
    if intercept_routes:
        _install_route_interception(ctx)

    try:
        # 2. Biblioteca
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            resp = page.goto(f"{base_url}/static/llegir/biblioteca.html", wait_until="load", timeout=timeout_ms)
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            page.wait_for_selector("#coleccions button[data-coleccio='nous']", timeout=timeout_ms)
            # Ephemeral class has no teacher-assigned tales yet: switch to «Nous» to inspect the carousel.
            _press(page.locator("#coleccions button[data-coleccio='nous']"), mobile)
            page.wait_for_selector("#pista > li", timeout=timeout_ms)
            if page.locator("#pista > li").count() < 1:
                issues.append("carousel #pista has no tales")
            for sel in ("#sala", "#coleccions", "#obre-filtres"):
                if not page.locator(sel).is_visible():
                    issues.append(f"{sel} not visible")
            issues.extend(watcher.summary())
            record("Biblioteca", not issues, " | ".join(issues))
        except Exception as exc:
            record("Biblioteca", False, str(exc))
        finally:
            page.close()

        # 3. Llegir: tap-a-word glossary fallback + silent Escolta highlight + failing ASR 503
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            resp = page.goto(
                f"{base_url}/static/llegir/index.html?conte=drac-petit",
                wait_until="networkidle",
                timeout=timeout_ms,
            )
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            page.wait_for_selector("#frase span", timeout=timeout_ms)
            page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=timeout_ms)
            page.wait_for_timeout(300)

            # 3a. Tap-a-word glossary hint (pinned first -> via: glossari, TTS -> 503)
            drac_span = page.locator("#frase span", has_text="drac").first
            with page.expect_response("**/api/llegir/pista", timeout=timeout_ms) as pista_resp:
                _press(drac_span, mobile)
            if pista_resp.value.status != 200:
                issues.append(f"pista HTTP {pista_resp.value.status}")
            else:
                pista_data = pista_resp.value.json()
                if not intercept_routes and pista_data.get("via") != "glossari":
                    issues.append(f"expected pista via='glossari', got {pista_data.get('via')!r}")
                if not pista_data.get("traduccio"):
                    issues.append("empty glossary translation")
            page.wait_for_selector(".bombolla-paper.pista .pista-trad:not(.carregant)", timeout=timeout_ms)
            trad_text = (page.locator(".bombolla-paper.pista .pista-trad").text_content() or "").strip()
            if not trad_text or "Encara no tinc" in trad_text:
                issues.append(f"unexpected glossary bubble text: {trad_text!r}")
            page.keyboard.press("Escape")

            # 3a-bis. Tap an unpinned word so MT is exercised and degrades gracefully (MT -> 503 -> via: cap)
            havia_span = page.locator("#frase span", has_text="havia").first
            with page.expect_response("**/api/llegir/pista", timeout=timeout_ms) as mt_resp:
                _press(havia_span, mobile)
            if mt_resp.value.status != 200:
                issues.append(f"unpinned pista HTTP {mt_resp.value.status}")
            else:
                mt_data = mt_resp.value.json()
                if not intercept_routes and mt_data.get("via") != "cap":
                    issues.append(f"expected unpinned pista via='cap', got {mt_data.get('via')!r}")
            page.wait_for_selector(".bombolla-paper.pista .pista-trad:not(.carregant)", timeout=timeout_ms)
            page.keyboard.press("Escape")

            # 3b. Silent Escolta highlight (TTS -> 503, words still highlight silently)
            _press(page.locator("#escolta"), mobile)
            page.wait_for_selector('#escolta[aria-pressed="true"]', timeout=timeout_ms)
            page.wait_for_selector("#frase.escoltant", timeout=timeout_ms)
            page.wait_for_selector("#frase span.actual", timeout=timeout_ms)
            if watcher.expected_5xx_seen.get("/api/tts", 0) < 1:
                issues.append("expected /api/tts 503 during Escolta")
            _press(page.locator("#escolta"), mobile)
            page.wait_for_selector('#escolta[aria-pressed="false"]', timeout=timeout_ms)

            # 3c. Failing ASR during reading aloud (/api/llegir/segueix & /api/llegir/intent -> 503)
            _press(page.locator("#llegeix"), mobile)
            page.wait_for_timeout(1800)
            with page.expect_response("**/api/llegir/intent", timeout=timeout_ms) as intent_resp:
                _press(page.locator("#llegeix"), mobile)
            if intent_resp.value.status != 503:
                issues.append(f"expected /api/llegir/intent 503, got {intent_resp.value.status}")
            page.wait_for_function(
                "() => /no et puc escoltar|altaveu/i.test((document.getElementById('missatge')?.textContent) || '')",
                timeout=timeout_ms,
            )
            ok_words = page.locator("#frase span.ok").count()
            if ok_words != 0:
                issues.append(f"expected 0 confirmed words after 503 ASR, got {ok_words}")

            issues.extend(watcher.summary())
            record("Llegir (glossary fallback + silent Escolta + ASR 503)", not issues, " | ".join(issues))
        except Exception as exc:
            record("Llegir (glossary fallback + silent Escolta + ASR 503)", False, str(exc))
        finally:
            page.close()

        # Seed one typed reading attempt (no ASR needed) so Mestres & Famílies show real progress.
        tale = httpx.get(f"{base_url}/api/llegir/contes/drac-petit", timeout=timeout_ms / 1000).json()
        httpx.post(
            f"{base_url}/api/llegir/intent",
            data={
                "alumne": pupil,
                "classe": classe,
                "conte": "drac-petit",
                "frase": "0",
                "text": tale["frases"][0]["text"],
                "durada_ms": "3500",
            },
            timeout=timeout_ms / 1000,
        )

        # 4. Escriure: rule-based scene animation + sticker fallback
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            resp = page.goto(
                f"{base_url}/static/escriure/index.html?moviment=ple",
                wait_until="networkidle",
                timeout=timeout_ms,
            )
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            page.wait_for_selector("#text", timeout=timeout_ms)
            with page.expect_response("**/api/escriure/escenes", timeout=timeout_ms) as esc_resp:
                _press(page.locator("#text"), mobile)
                page.keyboard.type("El drac vola per sobre del castell. ", delay=6)
            if esc_resp.value.status != 200:
                issues.append(f"escriure/escenes HTTP {esc_resp.value.status}")
            else:
                esc_data = esc_resp.value.json()
                if esc_data.get("via") != "regles":
                    issues.append(f"expected escriure via='regles', got {esc_data.get('via')!r}")
                if not esc_data.get("escenes"):
                    issues.append("escriure returned empty escenes")
            page.wait_for_selector('#escenari .actor[data-id="drac"]', timeout=timeout_ms)

            # Unknown word sticker fallback (/api/escriure/dibuix -> svg: null, emoji sticker renders)
            page.keyboard.type("Hi havia un unicorn. ", delay=6)
            page.wait_for_selector('#escenari .actor[data-id="extra:unicorn"]', timeout=timeout_ms)

            issues.extend(watcher.summary())
            record("Escriure (rule-based scene animation)", not issues, " | ".join(issues))
        except Exception as exc:
            record("Escriure (rule-based scene animation)", False, str(exc))
        finally:
            page.close()

        # 5. Parlar: failing ASR kind prompt + rule-based typed explain & answer
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            resp = page.goto(
                f"{base_url}/static/parlar/index.html?conte=drac-petit",
                wait_until="load",
                timeout=timeout_ms,
            )
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            page.wait_for_function(
                "() => /expliques/i.test(document.getElementById('diu')?.textContent || '')",
                timeout=timeout_ms,
            )

            # 5a. Failing ASR on voice recording -> 200 with repeteix=true & kind prompt to write
            if not intercept_routes:
                with page.expect_response("**/api/parlar/explica", timeout=timeout_ms) as voice_resp:
                    _press(page.locator("#parla"), mobile)
                    page.wait_for_timeout(1600)
                    _press(page.locator("#parla"), mobile)
                if voice_resp.value.status != 200:
                    issues.append(f"parlar voice HTTP {voice_resp.value.status}")
                else:
                    vdata = voice_resp.value.json()
                    if not vdata.get("repeteix") or vdata.get("via") != "regles":
                        issues.append(f"unexpected parlar voice outage payload: {vdata}")

            # 5b. Typed explain -> 200 with via='regles' and questions
            if not page.locator("#text").is_visible():
                _press(page.locator("details summary").first, mobile)
            page.locator("#text").fill("El drac vivia al bosc.")
            with page.expect_response("**/api/parlar/explica", timeout=timeout_ms) as exp_resp:
                _press(page.locator("#escrit button"), mobile)
            if exp_resp.value.status != 200:
                issues.append(f"parlar/explica HTTP {exp_resp.value.status}")
            else:
                edata = exp_resp.value.json()
                if edata.get("via") != "regles" or not edata.get("resposta") or not edata.get("preguntes"):
                    issues.append(f"unexpected parlar/explica payload: {edata}")
                else:
                    q0 = edata["preguntes"][0]["pregunta"]
                    page.wait_for_function(
                        "(txt) => (document.getElementById('diu')?.textContent || '').includes(txt)",
                        arg=q0,
                        timeout=timeout_ms,
                    )

            # 5c. Typed answer -> 200 with via='regles'
            # Wait past tactil.js's 400 ms accidental double-tap guard before tapping #escrit button again on touch.
            if mobile:
                page.wait_for_timeout(450)
            page.locator("#text").fill("Al bosc")
            with page.expect_response("**/api/parlar/respon", timeout=timeout_ms) as ans_resp:
                _press(page.locator("#escrit button"), mobile)
            if ans_resp.value.status != 200:
                issues.append(f"parlar/respon HTTP {ans_resp.value.status}")
            else:
                adata = ans_resp.value.json()
                if adata.get("via") != "regles" or not adata.get("resposta"):
                    issues.append(f"unexpected parlar/respon payload: {adata}")

            issues.extend(watcher.summary())
            record("Parlar (rule-based reply + ASR fallback)", not issues, " | ".join(issues))
        except Exception as exc:
            record("Parlar (rule-based reply + ASR fallback)", False, str(exc))
        finally:
            page.close()

        # 6. Jocs: pinned translations + silent TTS fallback
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            with page.expect_response("**/api/jocs/vocabulari*", timeout=timeout_ms) as vocab_resp:
                resp = page.goto(f"{base_url}/static/jocs/index.html", wait_until="networkidle", timeout=timeout_ms)
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            if vocab_resp.value.status != 200:
                issues.append(f"vocabulari HTTP {vocab_resp.value.status}")
            else:
                paraules = vocab_resp.value.json().get("paraules") or []
                if not paraules or not all(w.get("traduccio") for w in paraules):
                    issues.append("missing pinned translations in /api/jocs/vocabulari")

            # Play Pont de llengües (verifies pinned translations render in cards)
            _press(page.locator('button[data-joc="pont"]'), mobile)
            page.wait_for_selector("#contingut button", timeout=timeout_ms)
            if page.locator("#contingut button").count() < 4:
                issues.append("Pont de llengües cards did not render")

            # Return to menu and open Troba-la a l'escena to test home-language hint + silent TTS 503
            _press(page.locator("#torna"), mobile)
            _press(page.locator('button[data-joc="troba"]'), mobile)
            # Wait for pintaJoc() to finish and posa() to wire the hint and voice buttons.
            page.wait_for_function(
                "() => /«.+»/.test(document.querySelector('#contingut .consigna span')?.textContent || '')",
                timeout=timeout_ms,
            )
            hint_btn = page.get_by_role("button", name="En la meva llengua", exact=False)
            _press(hint_btn, mobile)
            hint_txt = (page.locator("#avis-joc").text_content() or "").strip()
            if not hint_txt:
                issues.append("Jocs home-language hint is empty")
            tts_btn = page.get_by_role("button", name="Escolta la paraula")
            _press(tts_btn, mobile)
            page.wait_for_timeout(300)

            issues.extend(watcher.summary())
            record("Jocs (pinned translations + silent TTS)", not issues, " | ".join(issues))
        except Exception as exc:
            record("Jocs (pinned translations + silent TTS)", False, str(exc))
        finally:
            page.close()

        # 7. Mestres
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            resp = page.goto(f"{base_url}/static/mestre/index.html", wait_until="networkidle", timeout=timeout_ms)
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            _press(page.locator("#tria-classe"), mobile)
            _press(page.locator("#nova-classe"), mobile)
            page.locator("#nova-nom").fill("Outage 3r")
            page.locator("#nova-codi").fill(classe)
            with page.expect_response(lambda r: f"/api/mestre/informe?classe={classe}" in r.url, timeout=timeout_ms) as inf_resp:
                _press(page.locator("#form-nova button.boto-contorn").first, mobile)
            if inf_resp.value.status != 200:
                issues.append(f"mestre/informe HTTP {inf_resp.value.status}")
            page.wait_for_function(
                "(c) => (document.getElementById('codi')?.textContent || '').trim() === c",
                arg=classe,
                timeout=timeout_ms,
            )
            if pupil not in (page.locator("main").text_content() or ""):
                issues.append(f"pupil {pupil} not rendered in Mestres report")
            issues.extend(watcher.summary())
            record("Mestres", not issues, " | ".join(issues))
        except Exception as exc:
            record("Mestres", False, str(exc))
        finally:
            page.close()

        # 8. Famílies
        page = ctx.new_page()
        watcher = _PageErrors(page)
        try:
            url_fam = f"{base_url}/static/familia/index.html?alumne={pupil}&classe={classe}"
            resp = page.goto(url_fam, wait_until="networkidle", timeout=timeout_ms)
            issues = []
            if not resp or resp.status != 200:
                issues.append(f"HTTP {resp.status if resp else 0}")
            page.wait_for_selector("#llista-contes li", timeout=timeout_ms)
            page.wait_for_selector("#llista-paraules li", timeout=timeout_ms)
            issues.extend(watcher.summary())
            record("Famílies", not issues, " | ".join(issues))
        except Exception as exc:
            record("Famílies", False, str(exc))
        finally:
            page.close()
    finally:
        ctx.close()

    return results


def run_outage_browser_checks(
    base_url: str,
    *,
    viewports: tuple[str, ...] = ("desktop", "mobile"),
    timeout: float = 15.0,
    chromium: str | None = None,
    intercept_routes: bool = False,
) -> list[CheckResult]:
    """Run all outage resilience browser checks across the requested viewports."""
    from playwright.sync_api import sync_playwright

    base = base_url.rstrip("/")
    timeout_ms = int(timeout * 1000)
    results: list[CheckResult] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium, args=FAKE_MIC_ARGS)
        try:
            for vp_name in viewports:
                viewport, mobile = VIEWPORTS[vp_name]
                results.extend(
                    _run_viewport_suite(
                        browser,
                        base,
                        vp_name=vp_name,
                        viewport=viewport,
                        mobile=mobile,
                        timeout_ms=timeout_ms,
                        intercept_routes=intercept_routes,
                    )
                )
        finally:
            browser.close()

    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        help="Base URL of an already running server (default: start a local outage server automatically)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=0,
        help="Port for the automatic local outage server (default: pick a free port)",
    )
    parser.add_argument(
        "--chromium",
        help="Path to a Chromium binary (default: Playwright's bundled Chromium)",
    )
    parser.add_argument(
        "--viewport",
        choices=("both", "desktop", "mobile"),
        default="both",
        help="Viewport(s) to check (default: both)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Per-request and page timeout in seconds (default: 15)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")

    args = parse_args(argv)
    t0 = time.monotonic()
    stop_server: Callable[[], None] | None = None
    outage_calls: dict[str, int] | None = None
    intercept_routes = bool(args.url)

    try:
        if args.url:
            base_url = args.url.rstrip("/")
            wait_up(base_url, timeout=args.timeout)
        else:
            base_url, stop_server, outage_calls = start_outage_server(port=args.port)

        for logger_name in ("httpx", "httpcore", "app.core.llm"):
            logging.getLogger(logger_name).setLevel(logging.WARNING)

        selected = ("desktop", "mobile") if args.viewport == "both" else (args.viewport,)
        results = run_outage_browser_checks(
            base_url,
            viewports=selected,
            timeout=args.timeout,
            chromium=args.chromium,
            intercept_routes=intercept_routes,
        )

        if outage_calls is not None:
            # Verify all 4 AINA model adapters were actually exercised and failed during the run.
            missing = [piece for piece, count in outage_calls.items() if count < 1]
            results.append(
                CheckResult(
                    "outage coverage (asr/llm/mt/tts all failed)",
                    not missing,
                    f"calls={outage_calls}" if not missing else f"unexercised={missing} calls={outage_calls}",
                )
            )
    except Exception as exc:
        print(f"FAIL startup: {exc}", file=sys.stderr)
        return 1
    finally:
        if stop_server is not None:
            stop_server()

    failed = [res for res in results if not res.ok]
    for res in results:
        tag = "ok  " if res.ok else "FAIL"
        suffix = f" -- {res.detail}" if res.detail else ""
        print(f"{tag} {res.name}{suffix}")

    elapsed = time.monotonic() - t0
    print(f"\nSummary: {len(results) - len(failed)}/{len(results)} passed in {elapsed:.2f}s")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
