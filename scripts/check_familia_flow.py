"""Check the family report on desktop, mobile and print using mock models.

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
        assert page.locator("#resum div").count() == 6
        assert page.locator("#resum div").nth(0).locator("b").inner_text() == str(report["pagines_llegides"])
        assert page.locator("#resum div").nth(1).locator("b").inner_text() == str(report["frases_llegides"])
        assert page.locator("main input").count() == 2  # the shared header has its own controls
        assert page.locator("main button").count() == 2
        assert all(method == "GET" and target.startswith(url + "/") for method, target in requests), requests
        assert page.evaluate("Object.keys(localStorage)") == []
        assert req.post(url + "/api/familia/informe", data=pupil).status == 405
        assert req.get(url + "/api/familia/informe", params={**pupil, "classe": classe + "X"}).status == 404
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        if mobile:
            for control in page.locator("input:visible, button:visible").all():
                box = control.bounding_box()
                assert box["width"] >= 44 and box["height"] >= 44, box

        page.evaluate("window.print = () => { window.__printed = true; }")
        page.locator("#imprimeix").click()
        assert page.evaluate("window.__printed === true")
        page.emulate_media(media="print")
        expect(page.locator("#form")).to_be_hidden()
        expect(page.locator("#imprimeix")).to_be_hidden()
        expect(page.locator("#titol")).to_be_visible()
        expect(page.locator("#contes")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        assert page.pdf(format="A4").startswith(b"%PDF-")
        assert not errors, errors
        print(f"ok: {'375px mobile' if mobile else 'desktop'} family report, privacy and PDF")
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
                for mobile in (False, True):
                    run(browser, url, mobile)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
