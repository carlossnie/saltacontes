"""Check Parlar's Paper settings, keyboard navigation and mock conversation in Chromium.

Run: python scripts/check_parlar_flow.py [--port 8034]
Requires the dev-only Playwright package and its Chromium browser.
"""
from __future__ import annotations

import argparse
import json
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

PARLAR = "/static/parlar/index.html"
RTL_TEXT = {"ar": "كان التنين يعيش في الغابة.", "ur": "اژدہا جنگل میں رہتا تھا۔"}
PROFILES = {
    "light": ({"tema": "clar"}, "es"),
    "dark": ({"tema": "fosc"}, "es"),
    "high contrast": ({"contrast": True}, "es"),
    "Arabic": ({}, "ar"),
    "dark, Urdu and accessible": ({"tema": "fosc", "contrast": True, "lletra": "dislexia",
                                  "midaText": 5, "modeSimple": True}, "ur"),
}

# Inspect the rendered Paper controls and text, including an open details or header menu.
# Native input values can scroll inside their fields. Closed popups and disabled text
# are outside the contrast check, as is the wordmark.
LAYOUT_ISSUES = """width => {
    const root = document.documentElement;
    const issues = [];
    if (innerWidth !== width || root.scrollWidth > innerWidth)
      issues.push(`horizontal overflow: ${root.scrollWidth}px at ${innerWidth}px (expected ${width}px)`);
    const shown = el => el.checkVisibility() &&
      !el.closest("details:not([open]) > :not(summary), .salta:not(:focus)");
    const label = el => el.id || el.getAttribute("aria-label") || el.textContent.trim() || el.tagName;
    const controls = "a, button, input, select, summary, [role^=menuitem]";
    for (const el of document.querySelectorAll(controls)) {
      if (!shown(el)) continue;
      const {left, right, width: w, height: h} = el.getBoundingClientRect();
      if (w < 44 || h < 44) issues.push(`small target: ${label(el)} (${w.toFixed(1)}×${h.toFixed(1)})`);
      if (left < 0 || right > root.clientWidth ||
          (!el.matches("input, .avatar") && el.scrollWidth > el.clientWidth + 1))
        issues.push(`clipped control: ${label(el)}`);
    }

    const pixel = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
    const rgba = color => {
      pixel.clearRect(0, 0, 1, 1);
      pixel.fillStyle = color;
      pixel.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = pixel.getImageData(0, 0, 1, 1).data;
      return [r / 255, g / 255, b / 255, a / 255];
    };
    const over = ([r, g, b, alpha], bg) => [r, g, b].map((c, i) => c * alpha + bg[i] * (1 - alpha));
    const luminance = rgb => rgb
      .map(c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4)
      .reduce((sum, c, i) => sum + c * [.2126, .7152, .0722][i], 0);
    const contrast = (el, style, text) => {
      const layers = [];
      for (let p = el; p; p = p.parentElement) {
        const bg = rgba(getComputedStyle(p).backgroundColor);
        layers.push(bg);
        if (bg[3] === 1) break;
      }
      const bg = layers.reduceRight((base, layer) => over(layer, base), [1, 1, 1]);
      const levels = [luminance(over(rgba(style.color), bg)), luminance(bg)];
      const ratio = (Math.max(...levels) + .05) / (Math.min(...levels) + .05);
      const size = parseFloat(style.fontSize);
      const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
      if (ratio < (large ? 3 : 4.5)) issues.push(`contrast ${ratio.toFixed(2)}: ${text}`);
    };
    const range = document.createRange();
    for (const el of document.querySelectorAll(".capcalera *, main *, .salta")) {
      if (!(el instanceof HTMLElement) || !shown(el) || el.closest(".logo, :disabled, option")) continue;
      const style = getComputedStyle(el);
      if (el.matches("input") && !el.value && el.placeholder)
        contrast(el, getComputedStyle(el, "::placeholder"), el.placeholder);
      if (el.matches("input, select") && el.value) contrast(el, style, label(el));
      for (const node of el.childNodes) {
        if (node.nodeType !== Node.TEXT_NODE || !node.textContent.trim()) continue;
        const control = el.closest(controls);
        const bounds = (control || el.closest("main, .llista") || root).getBoundingClientRect();
        range.selectNodeContents(node);
        if ([...range.getClientRects()].some(r => r.left < bounds.left - 1 || r.right > bounds.right + 1 ||
            (control && (r.top < bounds.top - 1 || r.bottom > bounds.bottom + 1))))
          issues.push(`clipped text: ${node.textContent.trim()}`);
        contrast(el, style, node.textContent.trim());
      }
    }
    return issues;
}"""


def browser_errors(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    return errors


def layout_issues(page, width):
    page.evaluate("document.fonts.ready.then(() => null)")
    return page.evaluate(LAYOUT_ISSUES, width)


def check_layout(page, mobile):
    issues = layout_issues(page, 375 if mobile else 1280)
    assert not issues, "\n".join(issues)


def tab_to(page, selector):
    page.keyboard.press("Tab")
    control = page.locator(selector)
    expect(control).to_be_focused()
    expect(control).to_have_css("outline-style", "solid")


def type_reply(page, text, endpoint):
    field = page.locator("#text")
    expect(field).to_be_focused()
    field.fill(text)
    assert field.evaluate("el => el.matches(':dir(rtl)')")
    with page.expect_response(f"**/api/parlar/{endpoint}") as response:
        page.keyboard.press("Enter")
    assert response.value.ok
    data = response.value.json()
    expect(page.locator("#diu")).to_contain_text(data["resposta"])
    return data


def check_paper(browser, url, mobile):
    width = 375 if mobile else 1280
    failures = []
    for name, (settings, language) in PROFILES.items():
        with browser.new_context(viewport={"width": width, "height": 812}, is_mobile=mobile, has_touch=mobile,
                                 reduced_motion="reduce") as context:
            context.add_init_script(
                "localStorage.alumne='Aya'; localStorage.classe='DEMO';"
                f"localStorage.llengua={json.dumps(language)};"
                f"localStorage.setItem('saltacontes.ajustos', {json.dumps(json.dumps(settings))});"
            )
            page = context.new_page()
            errors = browser_errors(page)
            page.goto(url + PARLAR + "?conte=drac-petit")
            expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
            expect(page.locator("#estat")).to_have_text("Models de proves")
            for key, value in (("tema", settings.get("tema", "clar")),
                               ("contrast", "alt" if settings.get("contrast") else "normal")):
                expect(page.locator("html")).to_have_attribute(f"data-{key}", value)
            if settings.get("midaText") == 5:
                expect(page.locator("html")).to_have_css("--escala-text", "1.25")
                expect(page.locator("html")).to_have_attribute("data-lletra", "dislexia")
                expect(page.locator(".peu")).to_be_hidden()
                assert page.locator("#diu").evaluate("el => parseFloat(getComputedStyle(el).letterSpacing)") > 0
            page.keyboard.press("Tab")
            expect(page.locator(".salta")).to_be_focused()
            initial = layout_issues(page, width)
            page.keyboard.press("Enter")
            expect(page.locator("main")).to_be_focused()
            for selector in ("#cerca-conte", "#conte", "#parla", "#escolta"):
                tab_to(page, selector)
            greeting = page.locator("#diu").inner_text()
            with page.expect_response("**/api/tts") as spoken:
                page.keyboard.press("Enter")
            assert spoken.value.ok and spoken.value.request.post_data_json["text"] == greeting
            tab_to(page, "#sense-micro summary")
            page.keyboard.press("Enter")
            expect(page.locator("#sense-micro")).to_have_attribute("open", "")
            tab_to(page, "#text")
            typed = layout_issues(page, width)
            reply = []
            if language in RTL_TEXT:
                text = RTL_TEXT[language] + " " + RTL_TEXT[language].split()[0] * 40
                first = type_reply(page, text, "explica")
                transcript = page.locator("#sentit bdi")
                expect(transcript).to_have_text(text)
                assert transcript.evaluate("el => el.matches(':dir(rtl)')")
                assert page.locator("#diu").evaluate("el => el.matches(':dir(ltr)')")
                reply.extend(layout_issues(page, width))
                for _ in first["preguntes"]:
                    type_reply(page, RTL_TEXT[language], "respon")
                expect(page.locator("#torna")).to_be_focused()
                expect(page.locator("#envia")).to_be_disabled()
                tab_to(page, "#classroom a")
                page.keyboard.press("Shift+Tab")
                expect(page.locator("#torna")).to_be_focused()
                reply.extend(layout_issues(page, width))
                page.keyboard.press("Enter")
                expect(page.locator("#diu")).to_have_text(greeting)
                expect(page.locator("#escolta")).to_be_focused()
                expect(page.locator("#text")).to_be_enabled()
            globe = page.locator(".globus")
            globe.focus()
            page.keyboard.press("Enter")
            menu = page.get_by_role("menu", name="La meva llengua de casa")
            selected = menu.get_by_role("menuitemradio", checked=True)
            expect(selected).to_have_attribute("lang", language)
            expect(selected).to_have_attribute("dir", "ltr" if language == "es" else "rtl")
            expect(selected).to_be_focused()
            picker = layout_issues(page, width)
            page.keyboard.press("Escape")
            expect(globe).to_be_focused()
            expect(menu).to_be_hidden()
            for state, issues in (("opening", initial), ("typed mode", typed), ("reply", reply), ("language menu", picker),
                                  ("browser errors", errors)):
                failures.extend(f"{name}, {state}: {issue}" for issue in issues)
    assert not failures, f"{width}px Paper audit:\n" + "\n".join(failures)
    print(f"ok: {width}px Parlar Paper settings, contrast and controls")


def run(page, context, url, progress, mobile):
    errors = browser_errors(page)
    classe = "T" + uuid.uuid4().hex[:8].upper()
    context.add_init_script(f"localStorage.alumne='Aya'; localStorage.classe='{classe}';")
    before = repr(progress.busca(classe, "Aya"))

    def typed(text, endpoint):
        page.locator("#text").fill(text)
        with page.expect_response(f"**/api/parlar/{endpoint}") as response:
            page.locator("#escrit button").click()
        assert response.value.ok
        data = response.value.json()
        assert data["via"] == "regles" and data["resposta"]
        expect(page.locator("#diu")).to_contain_text(data["resposta"])
        expect(page.locator("#missatge")).to_be_empty()
        check_layout(page, mobile)
        return data

    page.goto(url + PARLAR + "?conte=drac-petit")
    expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
    expect(page.locator("#diu")).to_contain_text("drac")
    check_layout(page, mobile)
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
    check_layout(page, mobile)

    # Use a real browser recording with Chromium's fake microphone and mock ASR.
    mic = page.locator("#parla")
    toggle = mic.tap if mobile else mic.click
    with page.expect_response("**/api/parlar/explica", timeout=15000) as voice:
        toggle()
        expect(mic).to_have_attribute("aria-pressed", "true")
        check_layout(page, mobile)
        page.wait_for_timeout(2200)  # allow MediaRecorder to produce a nonempty audio chunk
        toggle()
    assert voice.value.ok
    data = voice.value.json()
    assert data["via"] == "regles" and data["sentit"] and data["resposta"]
    expect(page.locator("#diu")).to_contain_text(data["preguntes"][0]["pregunta"])
    expect(page.locator("#sentit")).to_contain_text(data["sentit"])
    check_layout(page, mobile)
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
    check_layout(page, mobile)
    assert not errors, "Browser errors: " + "; ".join(errors)
    print(f"ok: {'375px mobile' if mobile else 'desktop'} Parlar, mock voice, fallback and Classroom")


def run_without_microphone(page, context, url, mobile):
    """Denied microphone, unsupported browser and a failing Whisper: kind Catalan messages, typed mode keeps working."""
    errors = browser_errors(page)
    context.add_init_script("localStorage.alumne='Aya'; localStorage.classe='DEMO';"
                            "navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('no', 'NotAllowedError'));")
    page.goto(url + PARLAR + "?conte=drac-petit")
    expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
    page.locator("#parla").click()
    expect(page.locator("#missatge")).to_contain_text("permís")
    expect(page.locator("#sense-micro")).to_have_attribute("open", "")
    expect(page.locator("#text")).to_be_focused()
    expect(page.locator("#parla")).to_have_attribute("aria-pressed", "false")
    check_layout(page, mobile)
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
    check_layout(page, mobile)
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
                for mobile in (True, False):
                    check_paper(browser, url, mobile)
                for mobile in (False, True):
                    context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812},
                                                  is_mobile=mobile, has_touch=mobile)
                    try:
                        run(context.new_page(), context, url, PROGRES, mobile)
                    finally:
                        context.close()
                    context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812},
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
