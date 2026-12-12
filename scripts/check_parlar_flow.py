"""Check Parlar on desktop and a 375px phone with a mock backend and Chromium.

Run: python scripts/check_parlar_flow.py [--port 8034]
Requires the dev-only Playwright package and its Chromium browser.
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import uuid
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]
from mobil import wait_up  # noqa: E402


def run(page, context, url, progress, mobile):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    classe = "T" + uuid.uuid4().hex[:8].upper()
    context.add_init_script(f"localStorage.alumne='Aya'; localStorage.classe='{classe}';")
    before = repr(progress.busca(classe, "Aya"))

    def layout():
        width, client = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        assert width <= client, f"horizontal overflow: {width} > {client}"

    def typed(text, endpoint):
        page.locator("#text").fill(text)
        with page.expect_response(f"**/api/parlar/{endpoint}") as response:
            page.locator("#escrit button").click()
        assert response.value.ok
        data = response.value.json()
        assert data["via"] == "regles" and data["resposta"]
        expect(page.locator("#diu")).to_contain_text(data["resposta"])
        expect(page.locator("#missatge")).to_be_empty()
        layout()
        return data

    page.goto(url + "/static/parlar/index.html?conte=drac-petit")
    expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
    expect(page.locator("#diu")).to_contain_text("drac")
    layout()
    page.locator("details summary").click()
    story = "El drac vivia al bosc i estava trist."
    first = typed(story, "explica")
    assert 2 <= len(first["preguntes"]) <= 3
    expect(page.locator("#diu")).to_contain_text(first["preguntes"][0]["pregunta"])
    # Deliver the old answer only after the new tale has opened.
    options = page.locator("#conte option").evaluate_all("es => es.map(e => e.value)")
    other = next(x for x in options if x != "drac-petit")
    opened = []

    def delayed_answer(route):
        response = route.fetch()
        with page.expect_response(f"**/api/parlar/{other}") as opening:
            page.locator("#conte").select_option(other)
        assert opening.value.ok
        opened.append(opening.value.json()["salutacio"])
        expect(page.locator("#diu")).to_have_text(opened[0])
        route.fulfill(response=response)

    page.route("**/api/parlar/respon", delayed_answer, times=1)
    page.locator("#text").fill("Al bosc")
    with page.expect_response("**/api/parlar/respon"):
        page.locator("#escrit button").click()
    # Wait until the old fetch has been processed by the page, then check the new greeting.
    page.wait_for_timeout(100)
    expect(page.locator("#diu")).to_have_text(opened[0])
    expect(page.locator("#sentit")).to_be_empty()
    expect(page.locator("#classroom")).to_be_hidden()
    expect(page.locator("#torna")).to_be_hidden()
    assert page.locator("#text").input_value() == ""
    layout()

    # Use a real browser recording with Chromium's fake microphone and mock ASR.
    with page.expect_response("**/api/parlar/explica", timeout=15000) as voice:
        page.locator("#parla").click()
        expect(page.locator("#parla")).to_have_attribute("aria-pressed", "true")
        page.wait_for_timeout(2200)  # allow MediaRecorder to produce a nonempty audio chunk
        page.locator("#parla").click()
    assert voice.value.ok
    data = voice.value.json()
    assert data["via"] == "regles" and data["sentit"] and data["resposta"]
    expect(page.locator("#diu")).to_contain_text(data["preguntes"][0]["pregunta"])
    expect(page.locator("#sentit")).to_contain_text(data["sentit"])
    layout()
    for _ in data["preguntes"]:
        typed("Una resposta de prova", "respon")
    expect(page.locator("#torna")).to_be_visible()
    expect(page.locator("#parla")).to_be_disabled()
    link = page.locator("#classroom a")
    expect(link).to_be_visible()
    assert "Lliura a Classroom" in link.inner_text()
    href = link.get_attribute("href")
    share = urlparse(href)
    assert share.netloc == "classroom.google.com" and share.path == "/share"
    target = urlparse(parse_qs(share.query)["url"][0])
    assert target.path == "/static/parlar/index.html"
    assert parse_qs(target.query) == {"conte": [other], "classe": [classe]}
    assert story not in href and data["sentit"] not in href
    assert repr(progress.busca(classe, "Aya")) == before, "Parlar persisted progress"
    layout()
    assert not errors, "Browser errors: " + "; ".join(errors)
    print(f"ok: {'375px mobile' if mobile else 'desktop'} Parlar, mock voice, fallback and Classroom")


def run_without_microphone(page, context, url, mobile):
    """Denied microphone, unsupported browser and a failing Whisper: kind Catalan messages, typed mode keeps working."""
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    context.add_init_script("localStorage.alumne='Aya'; localStorage.classe='DEMO';"
                            "navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('no', 'NotAllowedError'));")
    page.goto(url + "/static/parlar/index.html?conte=drac-petit")
    expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
    page.locator("#parla").click()
    expect(page.locator("#missatge")).to_contain_text("permís")
    expect(page.locator("#sense-micro")).to_have_attribute("open", "")
    expect(page.locator("#text")).to_be_focused()
    expect(page.locator("#parla")).to_have_attribute("aria-pressed", "false")
    # Whisper down: the character asks again on the same step instead of moving on.
    body = {"sentit": "", "resposta": "Ui, ara no t'he pogut sentir bé.", "via": "regles", "repeteix": True,
            "emocio": "sorpres", "escena": None}
    page.route("**/api/parlar/explica", lambda r: r.fulfill(json=body), times=1)
    page.locator("#text").fill("hola")
    page.locator("#escrit button").click()
    expect(page.locator("#diu")).to_have_text(body["resposta"])
    page.locator("#text").fill("El drac vivia al bosc.")
    with page.expect_response("**/api/parlar/explica") as response:
        page.locator("#escrit button").click()
    expect(page.locator("#diu")).to_contain_text(response.value.json()["preguntes"][0]["pregunta"])
    # A browser without getUserMedia/MediaRecorder: no mic button, typed mode open from the start.
    page.add_init_script("delete window.MediaRecorder;")
    page.reload()
    expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
    expect(page.locator("#parla")).to_be_hidden()
    expect(page.locator("#sense-micro")).to_have_attribute("open", "")
    expect(page.locator("#missatge")).to_contain_text("escriure")
    width, client = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    assert width <= client, f"horizontal overflow: {width} > {client}"
    assert not errors, "Browser errors: " + "; ".join(errors)
    print(f"ok: {'375px mobile' if mobile else 'desktop'} Parlar without microphone and with Whisper down")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8034)
    args = parser.parse_args()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", args.port))  # refuse an already occupied port
    os.environ.update({"DOTENV": "0", "PUBLIC": "0",
                       **{f"{name}_PROVIDER": "mock" for name in ("ASR", "LLM", "MT", "TTS")}})
    import uvicorn
    from app.main import app
    from app.domain.progres import PROGRES

    url = f"http://127.0.0.1:{args.port}"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        wait_up(url)
        assert server.started
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            try:
                for mobile in (False, True):
                    context = browser.new_context(viewport={"width": 375 if mobile else 1440, "height": 812},
                                                  is_mobile=mobile, has_touch=mobile)
                    try:
                        run(context.new_page(), context, url, PROGRES, mobile)
                    finally:
                        context.close()
                    context = browser.new_context(viewport={"width": 375 if mobile else 1440, "height": 812},
                                                  is_mobile=mobile, has_touch=mobile)
                    try:
                        run_without_microphone(context.new_page(), context, url, mobile)
                    finally:
                        context.close()
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=10)


if __name__ == "__main__":
    main()
