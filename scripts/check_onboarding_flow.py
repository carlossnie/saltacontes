"""Verify onboarding, profile persistence and Classroom entry in mock Chromium.

Run: python scripts/check_onboarding_flow.py [--port 8030] [--chromium /path/to/chrome]
Requires the development-only Playwright package and Chromium browser.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from mobil import wait_up  # noqa: E402


def run(browser, url, mobile):
    context = browser.new_context(viewport={"width": 375 if mobile else 1440, "height": 812},
                                  is_mobile=mobile, has_touch=mobile)
    page = context.new_page()
    errors, responses, external = [], [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    def capture_api(route):
        response = route.fetch()
        body = response.body()
        responses.append((response.url, response.status, body))
        route.fulfill(response=response, body=body)

    page.route("**/api/**", capture_api)
    page.on("request", lambda request: external.append(request.url) if not request.url.startswith(url + "/") else None)

    def layout(label):
        dims = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        assert dims[0] <= dims[1], f"{label}: horizontal overflow {dims}"

    def storage(expected):
        actual = page.evaluate("Object.fromEntries(Object.entries(localStorage))")
        # `saltacontes.*` keys are UI state of the redesigned pages (last visit, settings, page transition):
        # allowed, as long as they never carry the nickname or the class code
        ui = {k: actual.pop(k) for k in list(actual) if k.startswith("saltacontes.")}
        assert actual == expected, actual
        privat = [v for v in (expected.get("alumne"), expected.get("classe")) if v]
        assert not any(p in v for p in privat for v in ui.values()), ui
        sessio = page.evaluate("Object.keys(sessionStorage)")
        assert all(k.startswith("saltacontes.") for k in sessio), sessio
        assert context.cookies() == []

    try:
        page.goto(url + "/static/benvinguda/index.html")
        page.wait_for_load_state("networkidle")
        expect(page.locator("#llengua option[value='ar']")).to_have_count(1)
        page.locator("#llengua").select_option("ar")
        layout("landing")
        page.locator("#classe").fill("demo")
        page.locator("#codi button").click()
        expect(page.locator("#classe")).to_have_value("DEMO")
        expect(page.locator("#traduccio")).to_have_text("تنين")
        page.wait_for_load_state("networkidle")
        layout("login")
        page.locator("#entra button").click()
        expect(page.locator("#avis")).to_contain_text("nom")
        page.locator("#alumne").fill("Aya")
        with page.expect_response(lambda r: r.url.endswith("/api/llegir/perfil") and r.request.method == "POST") as response:
            page.locator("#boto-entra").click()
        assert response.value.ok
        # login lands on the doors home (`/`); the profile form lives on the classic page
        page.wait_for_url(url + "/")
        expect(page.locator(".porta").first).to_be_visible()
        page.goto(url + "/static/index.html")
        expect(page.locator("#estil option[value='ombres']")).to_have_count(1)
        expect(page.locator("#alumne")).to_have_value("Aya")
        expect(page.locator("#classe")).to_have_value("DEMO")
        expect(page.locator("#llengua")).to_have_value("ar")
        page.wait_for_load_state("networkidle")
        layout("home")
        expect(page.locator("#estil option[value='plastilina']")).to_have_count(0)
        page.locator("#alumne").fill("Nura")
        page.locator("#alumne").press("Tab")
        page.locator("#classe").fill("CLASSE2")
        page.locator("#classe").press("Tab")
        for language in ("ar", "uk", "zh"):
            with page.expect_response(lambda r: r.url.endswith("/api/llegir/perfil") and r.request.method == "POST") as result:
                page.locator("#llengua").select_option(language)
            assert result.value.ok and result.value.json()["llengua"] == language
            page.reload()
            expect(page.locator("#llengua")).to_have_value(language)
            layout("language " + language)
        for accent in ("central", "balear", "nord-occidental", "valencia"):
            with page.expect_response(lambda r: r.url.endswith("/api/llegir/perfil") and r.request.method == "POST") as result:
                page.locator("#accent").select_option(accent)
            assert result.value.ok and result.value.json()["accent"] == accent
            page.reload()
            expect(page.locator("#accent")).to_have_value(accent)
        for style in ("dibuixat", "paper", "ombres"):
            page.locator("#estil").select_option(style)
            page.reload()
            expect(page.locator("#estil")).to_have_value(style)
            expect(page.locator("#mostra-estil svg").first).to_be_attached()
            layout("style " + style)
        expect(page.locator("#alumne")).to_have_value("Nura")
        expect(page.locator("#classe")).to_have_value("CLASSE2")
        storage({"alumne": "Nura", "classe": "CLASSE2", "llengua": "zh", "accent": "valencia",
                 "estil": "ombres", "sessio": "1"})

        # A fresh child follows a Classroom link and supplies only a nickname.
        page.evaluate("localStorage.clear()")
        page.goto(url + "/static/llegir/biblioteca.html?classe=DEMO")
        expect(page.locator(".nom-classroom input")).to_be_visible()
        page.wait_for_load_state("networkidle")
        layout("Classroom entry")
        page.locator(".nom-classroom input").fill("Aya")
        page.locator(".nom-classroom button").click()
        expect(page.locator(".nom-classroom")).to_have_count(0)
        page.wait_for_load_state("networkidle")
        storage({"alumne": "Aya", "classe": "DEMO"})
        layout("Classroom after nickname")

        for response_url, status, body in responses:
            assert 200 <= status < 300, f"API failed: {response_url}: {status}"
            if response_url.endswith("/api/llegir/perfil"):
                assert set(json.loads(body)) == {"llengua", "accent"}
            assert b"api_key" not in body.lower()
            assert b'"email"' not in body.lower() and b'"password"' not in body.lower()
        assert not external, f"External requests: {external}"
        assert not errors, "Browser errors: " + "; ".join(errors)
        print(f"ok: {'375px mobile' if mobile else 'desktop'} onboarding, profile, Classroom and privacy")
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8030)
    parser.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
    args = parser.parse_args()
    os.environ.update({"DOTENV": "0", "PUBLIC": "0", "CLASSROOM_PROVIDER": "mock",
                       **{f"{name}_PROVIDER": "mock" for name in ("ASR", "LLM", "MT", "TTS")}})
    import uvicorn
    from app.main import app

    url = f"http://127.0.0.1:{args.port}"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        wait_up(url)
        assert server.started, "Test server did not start (is the port in use?)"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium)
            try:
                for mobile in (False, True):
                    run(browser, url, mobile)
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=10)


if __name__ == "__main__":
    main()
