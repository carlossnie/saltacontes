"""Pre-demo smoke check covering all Saturday walkthrough screens and core APIs.

Run:
    python scripts/check_demo_smoke.py                  # local mock server + HTTP + Chromium
    python scripts/check_demo_smoke.py --http-only      # fast HTTP-only check (< 5 s, no Playwright)
    python scripts/check_demo_smoke.py --url http://127.0.0.1:8000 [--http-only]

Exits 0 when every check passes, 1 otherwise.
Browser mode requires the dev-only Playwright package and Chromium.
"""
from __future__ import annotations

import argparse
import logging
import os
import socket
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]

# (label, path, requires_session)
WALKTHROUGH_ROUTES: tuple[tuple[str, str, bool], ...] = (
    ("benvinguda", "/static/benvinguda/index.html", False),
    ("entrar", "/static/entrar/index.html", False),
    ("inici", "/", True),
    ("configuracio", "/static/configuracio/index.html", True),
    ("llegir/biblioteca", "/static/llegir/biblioteca.html", True),
    ("llegir", "/static/llegir/index.html?conte=drac-petit", True),
    ("escriure", "/static/escriure/index.html", True),
    ("jocs", "/static/jocs/index.html", True),
    ("parlar", "/static/parlar/index.html", True),
    ("mestre", "/static/mestre/index.html", True),
    ("familia", "/static/familia/index.html", False),
)

_ASSET_LINK_RELS = {"stylesheet", "preload", "icon", "shortcut icon", "apple-touch-icon", "manifest"}


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str = ""


class _AssetParser(HTMLParser):
    """Collect static asset URLs referenced by an HTML document."""

    def __init__(self) -> None:
        super().__init__()
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "").strip() for k, v in attrs}
        if tag == "link":
            rel = attr_map.get("rel", "").lower()
            href = attr_map.get("href", "")
            if href and any(part in _ASSET_LINK_RELS for part in rel.split()):
                self.urls.append(href)
        elif tag in ("script", "img", "source"):
            src = attr_map.get("src", "")
            if src:
                self.urls.append(src)


def extract_static_assets(html: str, page_url: str) -> list[str]:
    """Return unique same-origin asset URLs referenced by an HTML page."""
    parser = _AssetParser()
    parser.feed(html)
    origin = urlparse(page_url)
    seen: set[str] = set()
    assets: list[str] = []
    for raw in parser.urls:
        if raw.startswith(("data:", "javascript:", "mailto:", "#")):
            continue
        resolved = urljoin(page_url, raw)
        parsed = urlparse(resolved)
        if parsed.scheme != origin.scheme or parsed.netloc != origin.netloc:
            continue
        clean = parsed._replace(fragment="").geturl()
        if clean not in seen:
            seen.add(clean)
            assets.append(clean)
    return assets


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_up(base_url: str, timeout: float = 15.0, headers: dict[str, str] | None = None) -> None:
    """Wait until GET /api/salut returns 200."""
    deadline = time.monotonic() + timeout
    last_err: str = ""
    while time.monotonic() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/salut", headers=headers, timeout=1.5)
            if r.status_code == 200:
                return
            last_err = f"HTTP {r.status_code}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(0.1)
    raise RuntimeError(f"Server not answering at {base_url}/api/salut ({last_err})")


def start_local_mock_server(port: int = 0) -> tuple[str, Callable[[], None]]:
    """Start the FastAPI app in-process on mock models and return (base_url, stop_fn)."""
    os.environ["DOTENV"] = "0"
    os.environ["PUBLIC"] = "0"
    os.environ["CLASSROOM_PROVIDER"] = "mock"
    for name in ("ASR", "LLM", "MT", "TTS"):
        os.environ[f"{name}_PROVIDER"] = "mock"

    backend_dir = str(ROOT / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    import uvicorn
    from app.main import app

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
        raise

    def stop() -> None:
        server.should_exit = True
        thread.join(timeout=5.0)

    return base_url, stop


def run_http_checks(
    base_url: str,
    *,
    timeout: float = 15.0,
    headers: dict[str, str] | None = None,
) -> list[CheckResult]:
    """Verify all walkthrough HTML pages, their referenced static assets, and core API endpoints."""
    base = base_url.rstrip("/")
    results: list[CheckResult] = []
    discovered_assets: list[str] = []
    seen_assets: set[str] = set()

    pupil = "SmokeAya"
    classe = f"SMOKE{uuid.uuid4().hex[:6].upper()}"
    who = {"alumne": pupil, "classe": classe}

    with httpx.Client(base_url=base, timeout=timeout, headers=headers or {}, follow_redirects=True) as client:
        # 1. Walkthrough HTML pages
        for label, path, _requires_session in WALKTHROUGH_ROUTES:
            try:
                r = client.get(path)
                body = r.text
                is_html = "text/html" in r.headers.get("content-type", "") and "<html" in body.lower()
                if r.status_code == 200 and is_html:
                    results.append(CheckResult(f"page {label} ({path})", True))
                    page_url = f"{base}{path}"
                    for asset_url in extract_static_assets(body, page_url):
                        if asset_url not in seen_assets:
                            seen_assets.add(asset_url)
                            discovered_assets.append(asset_url)
                else:
                    results.append(
                        CheckResult(
                            f"page {label} ({path})",
                            False,
                            f"status={r.status_code}, content-type={r.headers.get('content-type', '')}",
                        )
                    )
            except Exception as exc:
                results.append(CheckResult(f"page {label} ({path})", False, str(exc)))

        # 2. Static assets referenced by walkthrough pages
        failed_assets: list[str] = []
        for asset_url in discovered_assets:
            rel_path = urlparse(asset_url).path
            try:
                r = client.get(rel_path)
                if r.status_code != 200 or not r.content:
                    failed_assets.append(f"{rel_path} (HTTP {r.status_code})")
            except Exception as exc:
                failed_assets.append(f"{rel_path} ({exc})")
        results.append(
            CheckResult(
                f"static assets ({len(discovered_assets)} referenced)",
                not failed_assets,
                "; ".join(failed_assets[:5]),
            )
        )

        # 3. Core API endpoints across all walkthrough flows
        def api_check(name: str, fn: Callable[[], str | None]) -> None:
            try:
                err = fn()
                results.append(CheckResult(name, err is None, err or ""))
            except Exception as exc:
                results.append(CheckResult(name, False, str(exc)))

        def _check_salut() -> str | None:
            r = client.get("/api/salut")
            if r.status_code != 200 or r.json().get("ok") is not True:
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        def _check_estat() -> str | None:
            r = client.get("/api/estat")
            if r.status_code != 200:
                return f"status={r.status_code}"
            data = r.json()
            for key in ("models", "accents", "features"):
                if key not in data:
                    return f"missing key {key}"
            return None

        def _check_contes() -> str | None:
            r = client.get("/api/llegir/contes")
            if r.status_code != 200:
                return f"status={r.status_code}"
            data = r.json()
            if not data.get("contes") or not data.get("llengues"):
                return "empty contes or llengues"
            return None

        def _check_perfil() -> str | None:
            r = client.post("/api/llegir/perfil", json={**who, "llengua": "es", "accent": "central"})
            if r.status_code != 200 or r.json().get("llengua") != "es":
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        def _check_biblioteca() -> str | None:
            r = client.get("/api/llegir/biblioteca", params=who)
            if r.status_code != 200 or not r.json().get("contes"):
                return f"status={r.status_code}"
            return None

        first_sentence: list[str] = ["Hi havia una vegada un drac petit que vivia al bosc."]

        def _check_conte_detail() -> str | None:
            r = client.get("/api/llegir/contes/drac-petit")
            if r.status_code != 200:
                return f"status={r.status_code}"
            data = r.json()
            if not data.get("frases") or not data.get("pagines"):
                return "missing frases or pagines"
            first_sentence[0] = data["frases"][0]["text"]
            return None

        def _check_pista() -> str | None:
            r = client.post(
                "/api/llegir/pista",
                json={**who, "conte": "drac-petit", "frase": 0, "text": "drac", "llengua": "es", "lliure": True},
            )
            if r.status_code != 200 or "via" not in r.json():
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        def _check_intent() -> str | None:
            r = client.post(
                "/api/llegir/intent",
                data={**who, "conte": "drac-petit", "frase": "0", "text": first_sentence[0], "durada_ms": "4000"},
            )
            if r.status_code != 200 or not r.json().get("llegida"):
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        def _check_tts() -> str | None:
            r = client.post("/api/tts", json={"text": "Hola", "accent": "central"})
            if r.status_code != 200 or not r.content.startswith(b"RIFF"):
                return f"status={r.status_code} bytes={len(r.content)}"
            return None

        def _check_escriure() -> str | None:
            r = client.post("/api/escriure/escenes", json={"text": "El drac vola al bosc."})
            if r.status_code != 200 or not r.json().get("escenes"):
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        def _check_jocs_vocabulari() -> str | None:
            r = client.get("/api/jocs/vocabulari", params={"llengua": "es", **who})
            if r.status_code != 200 or not r.json().get("paraules"):
                return f"status={r.status_code}"
            return None

        def _check_jocs_preguntes() -> str | None:
            r = client.get("/api/jocs/preguntes/drac-petit")
            if r.status_code != 200 or not r.json().get("preguntes"):
                return f"status={r.status_code}"
            return None

        def _check_jocs_repas() -> str | None:
            r = client.get("/api/jocs/repas", params=who)
            if r.status_code != 200:
                return f"status={r.status_code}"
            data = r.json()
            if "consultades" not in data or "encallades" not in data:
                return f"unexpected payload {data}"
            return None

        def _check_parlar_get() -> str | None:
            r = client.get("/api/parlar/drac-petit")
            if r.status_code != 200 or not r.json().get("personatge"):
                return f"status={r.status_code}"
            return None

        def _check_parlar_explica() -> str | None:
            r = client.post("/api/parlar/explica", data={"conte": "drac-petit", "text": first_sentence[0]})
            if r.status_code != 200 or not r.json().get("resposta"):
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        def _check_mestre_informe() -> str | None:
            r = client.get("/api/mestre/informe", params={"classe": classe})
            if r.status_code != 200:
                return f"status={r.status_code}"
            data = r.json()
            if "alumnes" not in data or "classe_resum" not in data:
                return "missing alumnes or classe_resum"
            if not any(row.get("alumne") == pupil for row in data["alumnes"]):
                return f"smoke pupil {pupil} not found in informe"
            return None

        def _check_mestre_assignats() -> str | None:
            r = client.get("/api/mestre/assignats", params={"classe": classe})
            if r.status_code != 200 or "contes" not in r.json():
                return f"status={r.status_code}"
            return None

        def _check_mestre_tasques() -> str | None:
            r = client.get("/api/mestre/tasques", params={"classe": classe})
            if r.status_code != 200 or "tasques" not in r.json():
                return f"status={r.status_code}"
            return None

        def _check_familia_informe() -> str | None:
            r = client.get("/api/familia/informe", params=who)
            if r.status_code != 200 or r.json().get("alumne") != pupil:
                return f"status={r.status_code} body={r.text[:120]}"
            return None

        for name, fn in (
            ("GET /api/salut", _check_salut),
            ("GET /api/estat", _check_estat),
            ("GET /api/llegir/contes", _check_contes),
            ("POST /api/llegir/perfil", _check_perfil),
            ("GET /api/llegir/biblioteca", _check_biblioteca),
            ("GET /api/llegir/contes/drac-petit", _check_conte_detail),
            ("POST /api/llegir/pista", _check_pista),
            ("POST /api/llegir/intent", _check_intent),
            ("POST /api/tts", _check_tts),
            ("POST /api/escriure/escenes", _check_escriure),
            ("GET /api/jocs/vocabulari", _check_jocs_vocabulari),
            ("GET /api/jocs/preguntes/drac-petit", _check_jocs_preguntes),
            ("GET /api/jocs/repas", _check_jocs_repas),
            ("GET /api/parlar/drac-petit", _check_parlar_get),
            ("POST /api/parlar/explica", _check_parlar_explica),
            ("GET /api/mestre/informe", _check_mestre_informe),
            ("GET /api/mestre/assignats", _check_mestre_assignats),
            ("GET /api/mestre/tasques", _check_mestre_tasques),
            ("GET /api/familia/informe", _check_familia_informe),
        ):
            api_check(name, fn)

    return results


def _check_benvinguda_ui(page) -> list[str]:
    """Verify Welcome landing: language select, class code form, Entrar CTA, Saltacontes branding."""
    issues: list[str] = []
    if "Saltacontes" not in (page.title() or ""):
        issues.append(f"unexpected title: {page.title()!r}")
    for sel in ("#llengua", "#classe", "#codi button[type='submit']", "a[href='/static/entrar/index.html']"):
        if not page.locator(sel).first.is_visible():
            issues.append(f"{sel} not visible")
    return issues


def _check_entrar_ui(page) -> list[str]:
    """Verify Sign-in form and footer links."""
    issues: list[str] = []
    for sel in (
        "#alumne",
        "#classe",
        "#boto-entra",
        "footer a[href='/static/llegir/biblioteca.html']",
        "footer a[href='/static/mestre/index.html']",
        "footer a[href='/static/familia/index.html']",
    ):
        if not page.locator(sel).first.is_visible():
            issues.append(f"{sel} not visible")
    return issues


def _check_inici_ui(page) -> list[str]:
    """Verify Home two animated doors and Paper header."""
    issues: list[str] = []
    for sel in (".capcalera", "#porta-llegir", "#porta-escriure"):
        if not page.locator(sel).first.is_visible():
            issues.append(f"{sel} not visible")
    return issues


def _check_configuracio_ui(page) -> list[str]:
    """Verify #288 Settings grouped sections, wardrobe + coin shop, and visible voice test."""
    issues: list[str] = []
    page.wait_for_selector("#peces > *", timeout=5000)
    families = page.locator(".familia").count()
    if families < 4:
        issues.append(f"expected >=4 grouped sections (.familia), got {families}")
    if not page.locator("#armari").is_visible():
        issues.append("#armari not visible")
    if not page.locator("#escenari").is_visible():
        issues.append("#escenari not visible")
    saldo_txt = (page.locator("#saldo").text_content() or "").strip()
    try:
        saldo_val = int(saldo_txt)
        if saldo_val < 10:
            issues.append(f"expected #saldo >= 10 welcome coins, got {saldo_val}")
    except ValueError:
        issues.append(f"non-numeric #saldo: {saldo_txt!r}")
    parts_count = page.locator("#parts [role='tab']").count()
    if parts_count < 2:
        issues.append(f"expected >=2 wardrobe tabs (#parts), got {parts_count}")
    else:
        page.locator("#parts [role='tab']").nth(1).click()
        if page.locator("#peces > *").count() < 1:
            issues.append("wardrobe #peces empty after switching tab")
    if page.locator("#so button.prova").count() < 1 or not page.locator("#so button.prova").first.is_visible():
        issues.append("visible voice test button (#so button.prova) missing")
    return issues


def _check_biblioteca_ui(page) -> list[str]:
    """Verify #289/#347 Library «Per a tu» chip, carousel, filter sheet, all-tales drawer, and mascot floor."""
    issues: list[str] = []
    per_a_tu = page.locator("#coleccions button[data-coleccio='mestra']")
    per_a_tu.wait_for(state="visible", timeout=5000)
    per_a_tu_text = (per_a_tu.text_content() or "").strip()
    if "Per a tu" not in per_a_tu_text:
        issues.append(f"expected 'Per a tu' chip label, got {per_a_tu_text!r}")
    if per_a_tu.get_attribute("aria-checked") != "true":
        issues.append("'Per a tu' chip is not selected by default")

    for sel in (
        "#sala",
        "#coleccions",
        "#obre-filtres",
        "#terra",
        "[role='radiogroup'][aria-label='Com vols llegir?']",
    ):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")

    # When no tales are assigned to the smoke class, «Per a tu» shows #sense-assignats; switch to «Nous» to verify the carousel.
    if page.locator("#pista > li").count() == 0:
        if not page.locator("#sense-assignats").is_visible():
            issues.append("neither carousel tales nor #sense-assignats visible under 'Per a tu'")
        page.locator("#coleccions button[data-coleccio='nous']").click()
        page.wait_for_selector("#pista > li", timeout=5000)

    tales_count = page.locator("#pista > li").count()
    if tales_count < 1:
        issues.append("carousel #pista has no tales")
    for sel in ("#sala", "#coleccions", "#obre-filtres", "#terra"):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")
    if page.locator("#graella .quadre").count() < 1:
        issues.append("the whole library under the carousel (#graella) is empty")
    if tales_count > 1 and page.locator("#seguent").is_visible():
        page.locator("#seguent").click()
        page.wait_for_timeout(150)

    page.locator("#obre-filtres").click()
    if not page.locator("#filtres[open]").is_visible():
        issues.append("filter dialog #filtres did not open")
    else:
        page.locator("#tanca-filtres").click()

    # «Mira tots els contes» scrolls down to the whole library under the carousel (a section, not a dialog)
    page.locator("#obre-tots").click()
    page.wait_for_timeout(900)
    if not page.locator("#t-tots").is_visible() or page.evaluate("document.querySelector('#t-tots').getBoundingClientRect().top > innerHeight"):
        issues.append("«Mira tots els contes» did not scroll down to #tots")
    elif page.locator("#graella > li").count() < 1:
        issues.append("all-tales grid #graella is empty")
    return issues


def _check_llegir_ui(page) -> list[str]:
    """Verify #274 voice-only Llegir: book opens, scene + mic + Escolta visible, tap-to-translate, options popover."""
    issues: list[str] = []
    page.wait_for_selector(".llibre-cos[data-estat='obert']", timeout=8000)
    page.wait_for_selector("#frase span[data-text]", timeout=5000)
    for sel in ("#escenari", "#llegeix", "#escolta"):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")
    if page.locator("#pagina-dreta input[type='text'], #pagina-dreta #escrit").count() > 0:
        issues.append("unexpected typed answer input in voice-only Llegir")

    page.locator("#frase span[data-text]").first.click()
    trad = page.locator(".bombolla-paper.pista .pista-trad:not(.carregant)")
    trad.wait_for(state="visible", timeout=5000)
    if not (trad.text_content() or "").strip():
        issues.append("tap-to-translate hint is empty")

    page.locator("#obre-opcions").click()
    if not page.locator("#panell-opcions").is_visible():
        issues.append("#panell-opcions did not open")
    else:
        for sel in ("#lliure", "#pronunciacio"):
            if not page.locator(sel).is_visible():
                issues.append(f"{sel} not visible in options popover")
        page.locator("#obre-opcions").click()
    return issues


def _check_escriure_ui(page) -> list[str]:
    """Verify Escriure notebook, scene animation, and 'He acabat' tools popover."""
    issues: list[str] = []
    for sel in ("#text", "#mou", "#escenari", "#obre-eines"):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")
    page.locator("#text").fill("El drac vola per sobre del castell.")
    page.locator("#mou").click()
    page.wait_for_selector("#escenari svg", timeout=5000)
    page.locator("#obre-eines").click()
    if not page.locator("#panell-eines").is_visible():
        issues.append("#panell-eines did not open")
    else:
        for sel in ("#video", "#so"):
            if not page.locator(sel).is_visible():
                issues.append(f"{sel} not visible in 'He acabat' popover")
        page.locator("#obre-eines").click()
    return issues


def _check_jocs_ui(page) -> list[str]:
    """Verify Jocs 4 vocabulary games and review section."""
    issues: list[str] = []
    for game in ("troba", "pont", "memory", "completa"):
        if not page.locator(f".joc-carta[data-joc='{game}']").is_visible():
            issues.append(f"game card {game!r} not visible")
    if not page.locator("#repas").is_visible():
        issues.append("#repas not visible")
    return issues


def _check_parlar_ui(page) -> list[str]:
    """Verify Parlar tale selector, character stage, voice/fallback controls."""
    issues: list[str] = []
    page.wait_for_function("() => document.querySelectorAll('#conte option').length > 0", timeout=5000)
    for sel in ("#conte", "#escenari", "#parla", "#escolta", "#sense-micro"):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")
    return issues


def _check_mestre_ui(page) -> list[str]:
    """Verify the one-screen Mestres page: class code, table, tasks column, settings, CSV export and print actions."""
    issues: list[str] = []
    if not (page.locator("#codi").text_content() or "").strip():
        issues.append("#codi is empty")
    for sel in ("#tria-classe", "#informe", "#cerca", "#nova-tasca", "#obre-ajustos", "#csv", "#imprimeix"):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")
    return issues


def _check_familia_ui(page) -> list[str]:
    """Verify Famílies read-only lookup for the smoke pupil."""
    issues: list[str] = []
    for sel in ("#alumne", "#classe", "#form button[type='submit']"):
        if not page.locator(sel).is_visible():
            issues.append(f"{sel} not visible")
    page.locator("#alumne").fill("SmokeAya")
    page.locator("#classe").fill("DEMO")
    page.locator("#form button[type='submit']").click()
    page.locator("#titol").wait_for(state="visible", timeout=5000)
    if "SmokeAya" not in (page.locator("#titol").text_content() or ""):
        issues.append(f"unexpected family report title: {page.locator('#titol').text_content()!r}")
    return issues


_BROWSER_UI_CHECKS: dict[str, Callable] = {
    "benvinguda": _check_benvinguda_ui,
    "entrar": _check_entrar_ui,
    "inici": _check_inici_ui,
    "configuracio": _check_configuracio_ui,
    "llegir/biblioteca": _check_biblioteca_ui,
    "llegir": _check_llegir_ui,
    "escriure": _check_escriure_ui,
    "jocs": _check_jocs_ui,
    "parlar": _check_parlar_ui,
    "mestre": _check_mestre_ui,
    "familia": _check_familia_ui,
}


def run_browser_checks(
    base_url: str,
    *,
    timeout: float = 15.0,
    chromium: str | None = None,
    headers: dict[str, str] | None = None,
) -> list[CheckResult]:
    """Visit every walkthrough screen in headless Chromium and assert 0 console/page/asset errors."""
    from playwright.sync_api import sync_playwright

    base = base_url.rstrip("/")
    results: list[CheckResult] = []
    timeout_ms = int(timeout * 1000)

    # Register the browser smoke pupil so GET /api/familia/informe (used by Settings wardrobe & Family) returns 200.
    httpx.post(
        f"{base}/api/llegir/perfil",
        json={"alumne": "SmokeAya", "classe": "DEMO", "llengua": "es", "accent": "central"},
        headers=headers or {},
        timeout=timeout,
    )

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium)
        try:
            public_ctx = browser.new_context(
                viewport={"width": 1280, "height": 800},
                extra_http_headers=headers or {},
            )
            session_ctx = browser.new_context(
                viewport={"width": 1280, "height": 800},
                extra_http_headers=headers or {},
            )
            session_ctx.add_init_script(
                "localStorage.setItem('sessio', '1');"
                "localStorage.setItem('alumne', 'SmokeAya');"
                "localStorage.setItem('classe', 'DEMO');"
                "localStorage.setItem('llengua', 'es');"
            )
            try:
                for label, path, requires_session in WALKTHROUGH_ROUTES:
                    ctx = session_ctx if requires_session else public_ctx
                    page = ctx.new_page()
                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    failed_requests: list[str] = []

                    page.on("pageerror", lambda exc: page_errors.append(str(exc)))
                    page.on(
                        "console",
                        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
                    )
                    page.on(
                        "requestfailed",
                        lambda req: failed_requests.append(
                            f"{req.method} {urlparse(req.url).path} ({req.failure})"
                        ),
                    )
                    page.on(
                        "response",
                        lambda resp: failed_requests.append(
                            f"{resp.status} {urlparse(resp.url).path}"
                        )
                        if resp.status >= 400
                        else None,
                    )

                    try:
                        resp = page.goto(f"{base}{path}", wait_until="networkidle", timeout=timeout_ms)
                        status = resp.status if resp is not None else 0
                        issues: list[str] = []
                        if status != 200:
                            issues.append(f"HTTP {status}")
                        elif label in _BROWSER_UI_CHECKS:
                            issues.extend(_BROWSER_UI_CHECKS[label](page))
                        if page_errors:
                            issues.append(f"pageerror: {'; '.join(page_errors[:3])}")
                        if console_errors:
                            issues.append(f"console.error: {'; '.join(console_errors[:3])}")
                        if failed_requests:
                            issues.append(f"failed requests: {'; '.join(failed_requests[:5])}")
                        results.append(CheckResult(f"browser {label} ({path})", not issues, " | ".join(issues)))
                    except Exception as exc:
                        results.append(CheckResult(f"browser {label} ({path})", False, str(exc)))
                    finally:
                        page.close()
            finally:
                public_ctx.close()
                session_ctx.close()
        finally:
            browser.close()

    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        help="Base URL of an already running server (default: start a local mock server automatically)",
    )
    parser.add_argument(
        "--http-only",
        action="store_true",
        help="Fast HTTP-only mode without Playwright",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=0,
        help="Port for the automatic local mock server (default: pick a free port)",
    )
    parser.add_argument(
        "--chromium",
        help="Path to a Chromium binary (default: Playwright's bundled Chromium)",
    )
    parser.add_argument(
        "--access-code",
        default=os.getenv("ACCESS_CODE", ""),
        help="Optional X-Access-Code header when checking a public deployment",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Per-request and page navigation timeout in seconds (default: 15)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    t0 = time.monotonic()
    headers = {"X-Access-Code": args.access_code} if args.access_code else None
    stop_server: Callable[[], None] | None = None

    try:
        if args.url:
            base_url = args.url.rstrip("/")
            wait_up(base_url, timeout=args.timeout, headers=headers)
        else:
            base_url, stop_server = start_local_mock_server(port=args.port)

        for logger_name in ("httpx", "httpcore", "app.core.llm"):
            logging.getLogger(logger_name).setLevel(logging.WARNING)

        results = run_http_checks(base_url, timeout=args.timeout, headers=headers)
        if not args.http_only:
            results.extend(
                run_browser_checks(
                    base_url,
                    timeout=args.timeout,
                    chromium=args.chromium,
                    headers=headers,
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
    mode = "http-only" if args.http_only else "http+browser"
    print(f"\nSummary ({mode}): {len(results) - len(failed)}/{len(results)} passed in {elapsed:.2f}s")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
