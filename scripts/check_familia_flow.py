"""Check the family report on desktop, 375 px mobile, dark mode, a11y settings, and print using mock models.

Run: python scripts/check_familia_flow.py [--port 8244]
Requires the development-only Playwright package and Chromium.
"""
import argparse
import json
import os
import subprocess
import sys
import uuid

from playwright.sync_api import expect, sync_playwright
from mobil import ROOT, wait_up

CONTRAST_CHECK_JS = """
() => {
  function parseColor(str) {
    if (!str || str === "transparent") return [0, 0, 0, 0];
    const m = str.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const parts = m[1].split(/[\\s,/]+/).filter(Boolean).map(Number);
    return [parts[0], parts[1], parts[2], parts.length > 3 ? parts[3] : 1];
  }
  function blend(fg, bg) {
    const a = fg[3];
    return [fg[0] * a + bg[0] * (1 - a), fg[1] * a + bg[1] * (1 - a), fg[2] * a + bg[2] * (1 - a), 1];
  }
  function effectiveBg(el) {
    const chain = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const c = parseColor(getComputedStyle(cur).backgroundColor);
      if (c && c[3] > 0) chain.push(c);
      if (c && c[3] === 1) break;
      cur = cur.parentElement;
    }
    let bg = [255, 255, 255, 1];
    for (let i = chain.length - 1; i >= 0; i--) bg = blend(chain[i], bg);
    return bg;
  }
  function lum([r, g, b]) {
    const [rs, gs, bs] = [r, g, b].map((v) => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs;
  }
  function ratio(c1, c2) {
    const l1 = lum(c1), l2 = lum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  const failures = [];
  const selectors = [
    "h1", "h2", "#contes h3", "#paraules h3", "#estat", "main > p", ".nota",
    "#form label", "#alumne", "#classe", "#form button", "#imprimeix",
    "#resum > div b", "#resum > div span", "#llista-contes li", "#llista-paraules li",
  ];
  for (const sel of selectors) {
    const el = document.querySelector(sel);
    if (!el || el.hidden || !el.offsetParent) continue;
    const cs = getComputedStyle(el);
    const fg = parseColor(cs.color);
    const bg = effectiveBg(el);
    const r = ratio(fg, bg);
    const fs = parseFloat(cs.fontSize);
    const fw = parseInt(cs.fontWeight, 10) || 400;
    const min = (fs >= 24 || (fs >= 18.66 && fw >= 700)) ? 3.0 : 4.5;
    if (r < min) failures.push({ sel, ratio: Math.round(r * 100) / 100, min, fg: cs.color, bg });
  }
  const inp = document.querySelector("#alumne");
  if (inp && inp.offsetParent) {
    const cs = getComputedStyle(inp);
    const border = parseColor(cs.borderTopColor);
    const cardBg = effectiveBg(inp.closest(".targeta"));
    const r = ratio(border, cardBg);
    if (r < 3.0) failures.push({ sel: "#alumne border", ratio: Math.round(r * 100) / 100, min: 3.0 });
  }
  return failures;
}
"""


def check_mode(browser, url, pupil, width, mobile, label, ajustos, check_print=False):
    context = browser.new_context(viewport={"width": width, "height": 812}, is_mobile=mobile, has_touch=mobile)
    context.add_init_script(f"localStorage.setItem('saltacontes.ajustos', {json.dumps(json.dumps(ajustos))});")
    try:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
        page.goto(f"{url}/static/familia/index.html?alumne={pupil['alumne']}&classe={pupil['classe']}")
        page.wait_for_selector("#llista-contes li")
        page.wait_for_selector("#llista-paraules li")

        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"{label}: horizontal overflow"
        contrast_failures = page.evaluate(CONTRAST_CHECK_JS)
        assert not contrast_failures, f"{label}: contrast failures {contrast_failures}"

        if mobile:
            for control in page.locator("a:visible, button:visible, input:visible").all():
                if control.evaluate("e => e.classList.contains('salta')"):
                    continue
                box = control.bounding_box()
                assert box is not None and box["width"] >= 44 and box["height"] >= 44, f"{label}: small target {box}"

        if check_print:
            page.emulate_media(media="print")
            expect(page.locator(".capcalera")).to_be_hidden()
            expect(page.locator(".regla")).to_be_hidden()
            expect(page.locator("#form")).to_be_hidden()
            expect(page.locator("#imprimeix")).to_be_hidden()
            expect(page.locator("#titol")).to_be_visible()
            expect(page.locator("#contes")).to_be_visible()
            expect(page.locator("#paraules")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"{label} print: overflow"
            assert page.evaluate("getComputedStyle(document.documentElement).backgroundColor === 'rgb(255, 255, 255)'")
            assert page.evaluate("getComputedStyle(document.body).backgroundColor === 'rgb(255, 255, 255)'")
            print_contrast = page.evaluate(CONTRAST_CHECK_JS)
            assert not print_contrast, f"{label} print: contrast failures {print_contrast}"
            assert page.pdf(format="A4").startswith(b"%PDF-")

        assert not errors, f"{label}: {errors}"
        print(f"ok: {label}")
    finally:
        context.close()


def run(browser, url, mobile):
    classe = "F" + uuid.uuid4().hex[:8].upper()
    pupil = {"alumne": "Aya", "classe": classe}
    context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812},
                                  is_mobile=mobile, has_touch=mobile)
    try:
        req = context.request
        tale = req.get(url + "/api/llegir/contes/drac-petit").json()
        for index in tale["pagines"][0]["frases"]:
            r = req.post(url + "/api/llegir/intent", form={**pupil, "conte": "drac-petit", "frase": str(index),
                         "text": tale["frases"][index]["text"], "durada_ms": "6000"})
            assert r.ok and r.json()["llegida"]
        # Add an incomplete reading so #paraules is populated as well.
        assert req.post(url + "/api/llegir/intent", form={**pupil, "conte": "drac-petit", "frase": "0",
                        "text": "Un", "durada_ms": "4000"}).ok
        story = "El gat salta. El drac vola."
        assert req.post(url + "/api/escriure/escenes", data={**pupil, "text": story, "pagina": "a"}).ok
        assert req.post(url + "/api/jocs/partida", data={**pupil, "joc": "memory", "encerts": 6,
                        "intents": 9, "paraules": ["gat"]}).ok
        assert req.post(url + "/api/jocs/resposta", data={**pupil, "conte": "drac-petit",
                        "pregunta": 0, "opcio": 0}).ok
        assert req.post(url + "/api/escriure/escenes", data={"alumne": "Biel", "classe": classe,
                        "text": "El gat dorm.", "pagina": "b"}).ok
        teacher = req.get(url + "/api/mestre/alumne", params=pupil).json()
        assert teacher["escriptura"]["paraules"] == 6 and teacher["jocs"]["memory"]["partides"] == 1

        page = context.new_page()
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
        page.on("request", lambda r: requests.append((r.method, r.url)))
        page.goto(url + "/static/familia/index.html")
        page.locator("#alumne").fill("Aya")
        page.locator("#classe").fill(classe)
        with page.expect_response("**/api/familia/informe?*") as response:
            page.locator("#form button").tap() if mobile else page.locator("#form button").click()
        assert response.value.ok
        report = response.value.json()
        assert report["alumne"] == "Aya" and report["classe"] == classe
        assert not {"alertes", "a_la_llista", "fluidesa_banda"} & report.keys()
        assert story not in json.dumps(report, ensure_ascii=False)
        assert "Biel" not in json.dumps(report, ensure_ascii=False)
        expect(page.locator("#titol")).to_have_text("Informe de lectura de Aya")
        expect(page.locator("#resum")).to_contain_text("pàgines llegides")
        expect(page.locator("#resum")).to_contain_text(str(report["frases_llegides"]))
        expect(page.locator("#contes")).to_contain_text("El drac petit")
        expect(page.locator("#paraules")).to_be_visible()
        assert page.locator("#resum div").count() == 6
        assert page.locator("#resum div").nth(0).locator("b").inner_text() == str(report["pagines_llegides"])
        assert page.locator("#resum div").nth(1).locator("b").inner_text() == str(report["frases_llegides"])
        assert report["pagines_llegides"] == teacher["pagines_llegides"]
        assert report["frases_llegides"] == teacher["frases_llegides"]
        assert report["precisio"] == teacher["precisio"]
        assert report["comprensio"] == teacher["comprensio"]
        assert report["ppm_global"] == teacher["ppm_global"]
        assert report["temps_s"] == teacher["temps_s"]
        assert page.locator("#resum div").nth(4).locator("b").inner_text() == f"{round(teacher['precisio'] * 100)} %"
        assert page.locator("#resum div").nth(5).locator("b").inner_text() == f"{round(teacher['comprensio'] * 100)} %"
        assert page.locator("main input").count() == 2  # the shared header has its own controls
        assert page.locator("main button").count() == 2
        assert all(method == "GET" and target.startswith(url + "/") for method, target in requests), requests
        assert page.evaluate("Object.keys(localStorage)") == []
        assert req.post(url + "/api/familia/informe", data=pupil).status == 405
        assert req.get(url + "/api/familia/informe", params={**pupil, "classe": classe + "X"}).status == 404
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        if mobile:
            for control in page.locator("a:visible, button:visible, input:visible").all():
                if control.evaluate("e => e.classList.contains('salta')"):
                    continue
                box = control.bounding_box()
                assert box["width"] >= 44 and box["height"] >= 44, box
        else:
            # Verify all main interactive controls are reachable by keyboard Tab.
            seen = set()
            page.locator("a.salta").focus()
            for _ in range(15):
                active_id = page.evaluate("document.activeElement && (document.activeElement.id || document.activeElement.tagName)")
                seen.add(active_id)
                page.keyboard.press("Tab")
            assert {"alumne", "classe", "imprimeix"} <= seen, seen

        page.evaluate("window.print = () => { window.__printed = true; }")
        page.locator("#imprimeix").click()
        assert page.evaluate("window.__printed === true")
        page.emulate_media(media="print")
        expect(page.locator(".capcalera")).to_be_hidden()
        expect(page.locator("#form")).to_be_hidden()
        expect(page.locator("#imprimeix")).to_be_hidden()
        expect(page.locator("#titol")).to_be_visible()
        expect(page.locator("#contes")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert page.pdf(format="A4").startswith(b"%PDF-")
        assert not errors, errors
        print(f"ok: {'375px mobile' if mobile else 'desktop'} family report, privacy and PDF")
        return pupil
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8244)
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0",
           **{f"{name}_PROVIDER": "mock" for name in ("ASR", "LLM", "MT", "TTS")}}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                               "--port", str(args.port)], cwd=ROOT / "backend", env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_up(url)
        if server.poll() is not None:
            raise RuntimeError("The test port is already in use")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                pupil = None
                for mobile in (False, True):
                    pupil = run(browser, url, mobile)
                check_mode(browser, url, pupil, 1280, False, "desktop dark + print", {"tema": "fosc"}, check_print=True)
                check_mode(browser, url, pupil, 375, True, "mobile dark + print", {"tema": "fosc"}, check_print=True)
                check_mode(browser, url, pupil, 375, True, "mobile high contrast light", {"tema": "clar", "contrast": True})
                check_mode(browser, url, pupil, 375, True, "mobile high contrast dark", {"tema": "fosc", "contrast": True})
                check_mode(browser, url, pupil, 375, True, "mobile large text + dyslexia + reduced motion + ruler", {
                    "tema": "clar", "midaText": 5, "midaInterficie": "gran", "lletra": "dislexia",
                    "espaiLletres": 0.1, "espaiParaules": 0.2, "moviment": "redueix", "regla": True,
                }, check_print=True)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
