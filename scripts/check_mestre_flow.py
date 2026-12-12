"""Exercise writing, teacher metrics, Classroom mock and family privacy in Chromium.

Run: python scripts/check_mestre_flow.py [--port 8029]
Requires the dev-only Playwright package and its Chromium browser. Starts an isolated,
mock-only backend in this process, so the actual in-memory writing records can be inspected.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import uuid
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from mobil import wait_up  # noqa: E402


def run(page, context, url, classe, progress, mobile):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    context.add_init_script(f"localStorage.alumne='Aya'; localStorage.classe='{classe}';")

    def layout(label):
        if mobile:
            dims = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            if dims[0] > dims[1]:
                offenders = page.evaluate("""() => [...document.querySelectorAll('body *')]
                    .filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1)
                    .map(e => `${e.tagName}#${e.id}.${e.className}`).slice(0, 15)""")
                raise AssertionError(f"{label}: horizontal overflow {dims}: {offenders}")

    story = "El gat salta. El drac vola."
    page.goto(url + "/static/escriure/index.html")
    with page.expect_response(lambda r: "/api/escriure/escenes" in r.url and r.request.method == "POST") as response:
        page.locator("#text").fill(story)
    assert response.value.ok
    expect(page.locator("#classroom")).to_be_visible()
    layout("writing")
    pupil = progress.busca(classe, "Aya")
    assert pupil and len(pupil.escrits) == 1
    counts = next(iter(pupil.escrits.values()))
    assert counts["paraules"] == 6 and counts["frases"] == 2, counts
    assert all(not isinstance(value, str) for value in counts.values()), counts
    assert story not in repr(pupil), "Writing text retained in progress"

    # A timed reading gives the real teacher report an XTEC band.
    tale = context.request.get(url + "/api/llegir/contes/drac-petit").json()
    reading = context.request.post(url + "/api/llegir/intent", form={
        "classe": classe, "alumne": "Aya", "conte": "drac-petit", "frase": "0",
        "durada_ms": "6000", "text": tale["frases"][0]["text"],
    })
    assert reading.ok and reading.json()["llegida"]
    page.goto(url + f"/static/mestre/index.html?classe={classe}")
    expect(page.locator("#curs option[value='2n']")).to_have_count(1)
    with page.expect_response(lambda r: "/api/mestre/curs" in r.url and r.request.method == "POST"):
        page.locator("#curs").select_option("2n")
    expect(page.locator("#barem")).to_contain_text("XTEC")
    expect(page.locator("#bandes")).not_to_contain_text("Encara")
    expect(page.locator("#escriptura-classe")).to_contain_text("6")
    page.locator(".metode summary").click()
    expect(page.locator(".metode")).to_contain_text("connectors")
    layout("teacher summary")
    page.emulate_media(media="print")
    expect(page.locator("#p-resum")).to_be_visible()
    expect(page.locator(".eines")).to_be_hidden()
    expect(page.locator("#escriptura-classe")).to_be_visible()
    page.emulate_media(media="screen")

    report = context.request.get(url + f"/api/mestre/informe?classe={classe}").json()
    student = next(a for a in report["alumnes"] if a["alumne"] == "Aya")
    assert student["fluidesa_banda"] and student["escriptura"]["paraules"] == 6
    assert story not in json.dumps(report, ensure_ascii=False)
    page.locator("#tab-alumnes").click()
    page.get_by_role("button", name="Aya", exact=True).click()
    expect(page.locator("#fitxa-escriptura-caixa")).to_be_visible()
    expect(page.locator("#fitxa-escriptura")).to_contain_text("6")
    layout("student report")
    page.locator("#tab-contes").click()
    page.locator("#cerca-contes").fill("El drac petit")
    with page.expect_response(lambda r: "/api/mestre/assignats" in r.url and r.request.method == "POST"):
        page.locator("#llista-contes input[value='drac-petit']").check()
    page.locator("#tab-classroom").click()
    page.locator("#cr-connexio a").click()
    expect(page.locator("#cr-vincle")).to_be_visible()
    expect(page.locator("#cr-cursos option").first).to_be_attached()
    page.locator("#cr-vincula").click()
    expect(page.locator("#cr-estat")).to_contain_text("Vinculada")
    page.get_by_role("button", name="Publica ara").click()
    expect(page.locator("#cr-historial")).to_contain_text("publicada")
    page.locator("#cr-informe").click()
    expect(page.locator("#cr-historial")).to_contain_text("esborrany")
    state = context.request.get(url + f"/api/classroom/estat?classe={classe}").json()
    assert {h["estat"] for h in state["historial"]} == {"PUBLISHED", "DRAFT"}
    layout("Classroom")

    with page.expect_response("**/api/familia/informe?*") as family_response:
        page.goto(url + f"/static/familia/index.html?classe={classe}&alumne=Aya")
    family = family_response.value.json()
    assert family_response.value.ok and family["alumne"] == "Aya"
    assert not {"fluidesa_banda", "alertes", "a_la_llista"} & family.keys()
    assert story not in json.dumps(family, ensure_ascii=False)
    expect(page.locator("#titol")).to_be_visible()
    layout("family")
    assert not errors, "Browser errors: " + "; ".join(errors)
    print(f"ok: {'375px mobile' if mobile else 'desktop'} writing, teacher, Classroom and family")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8029)
    args = parser.parse_args()
    os.environ.update({"DOTENV": "0", "PUBLIC": "0", "CLASSROOM_PROVIDER": "mock",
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
        assert server.started, "Test server did not start (is the port in use?)"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                for mobile in (False, True):
                    context = browser.new_context(viewport={"width": 375 if mobile else 1440, "height": 812},
                                                  is_mobile=mobile, has_touch=mobile, bypass_csp=True)
                    try:
                        run(context.new_page(), context, url, "T" + uuid.uuid4().hex[:8].upper(), PROGRES, mobile)
                    finally:
                        context.close()
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=10)


if __name__ == "__main__":
    main()
