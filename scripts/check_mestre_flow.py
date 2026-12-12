"""Exercise writing, teacher metrics, Classroom mock and family privacy in Chromium.

Run: python scripts/check_mestre_flow.py [--port 8029] [--chromium /path/to/chrome]
Requires the dev-only Playwright package and its Chromium browser. Starts an isolated,
mock-only backend in this process, so the actual in-memory writing records can be inspected.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import uuid
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from mobil import wait_up  # noqa: E402
from check_reader_pause import CHROME_ARGS, FAKE_MIC_JS  # noqa: E402


def run(page, context, url, classe, progress, classroom_create, mobile):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    context.add_init_script(f"localStorage.alumne='Aya'; localStorage.classe='{classe}';")

    def layout(label):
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
    page.locator("#obre-eines").click()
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

    # Create a group with two pupils, then publish its dated homework to the mock Classroom.
    page.locator("#tab-alumnes").click()
    page.locator("#nous").fill("Biel")
    page.locator("#form-afegeix button").click()
    expect(page.get_by_role("button", name="Biel", exact=True)).to_be_visible()
    page.locator("#nou-grup").fill("Dracs")
    page.locator("#form-grup button").click()
    expect(page.locator("#grups")).to_contain_text("Dracs")
    for count, pupil_name in enumerate(("Aya", "Biel"), 1):
        page.get_by_label(f"Grup de {pupil_name}").select_option("Dracs")
        expect(page.locator("#grups")).to_contain_text(f"{count} infant")
    layout("groups")

    page.locator("#tab-tasques").click()
    expect(page.locator("#tasca-conte option[value='drac-petit']")).to_have_count(1)
    page.locator("#tasca-conte").select_option("drac-petit")
    page.locator("#tasca-grup").select_option("Dracs")
    due = (date.today() + timedelta(days=30)).isoformat()
    page.locator("#tasca-data").fill(due)
    expect(page.locator("#tasca-cr")).to_be_checked()
    with page.expect_response(lambda r: r.url.endswith("/api/classroom/tasca") and r.request.method == "POST") as published:
        page.locator("#form-tasca button").click()
    assert published.value.ok
    card = page.locator("#llista-tasques article").filter(has_text="El drac petit")
    expect(card).to_contain_text("Grup Dracs")
    expect(card).to_contain_text("A Classroom")
    expect(card).to_contain_text("0/2")
    expect(card.locator(".alumne-estat")).to_have_count(2)
    homework = context.request.get(url + f"/api/mestre/tasques?classe={classe}").json()["tasques"][0]
    assert homework["data"] == due and homework["grup"] == "Dracs"
    assert homework["classroom"]["estat"] == "PUBLISHED"
    assert published.value.json()["tasca"]["titol"].startswith("Grup Dracs")
    sent = classroom_create.call_args.kwargs
    assert sent["data"] == due and sent["titol"].startswith("Grup Dracs")
    assert story not in sent["descripcio"] and "Aya" not in sent["descripcio"]
    layout("homework pending")

    # Read every sentence as Aya by voice (the reader has no typed answer since #274): a synthetic microphone records,
    # and the final attempt is replayed with the expected text through the HTTP `text` field so the mock ASR (which
    # always hears sentence 1) does not decide progress. Progress is still recorded by the real endpoint.
    def spoken_as_text(route):
        body = route.request.post_data_buffer or b""
        field = lambda name: re.search(rb'name="%s"\r\n\r\n([^\r]*)' % name.encode(), body)
        frase = int(field("frase").group(1))
        form = {"conte": "drac-petit", "frase": str(frase), "text": tale["frases"][frase]["text"]}
        for extra in ("alumne", "classe", "durada_ms"):
            if field(extra):
                form[extra] = field(extra).group(1).decode()
        real = context.request.post(url + "/api/llegir/intent", multipart=form)
        route.fulfill(status=real.status, content_type="application/json", body=real.body())

    page.add_init_script(FAKE_MIC_JS)
    page.route("**/api/llegir/intent", spoken_as_text)
    page.goto(url + "/static/llegir/index.html?conte=drac-petit")
    page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
    expect(page.locator("#text, #escrit")).to_have_count(0)  # no typing UI any more
    for page_index, tale_page in enumerate(tale["pagines"]):
        for sentence_index in tale_page["frases"]:
            text = tale["frases"][sentence_index]["text"]
            expect(page.locator(f"#frase span[data-frase='{sentence_index}'][data-fase='actual']")).to_have_count(len(text.split()))
            expect(page.locator("#llegeix")).to_be_enabled()
            with page.expect_response(lambda r: "/api/llegir/intent" in r.url and r.request.method == "POST") as attempt:
                for _ in range(5):  # a tap while the page is still settling is ignored: tap again
                    page.locator("#llegeix").click()
                    try:
                        page.locator("#llegeix[aria-pressed=true]").wait_for(timeout=2000)
                        break
                    except Exception:
                        pass
                page.locator("#llegeix[aria-pressed=true]").wait_for()
                page.evaluate("window.__mic.nivell(0.25)")
                page.wait_for_timeout(400)
                page.locator("#llegeix").click()
            assert attempt.value.ok and attempt.value.json()["llegida"]
            page.locator("#llegeix[aria-pressed=false]").wait_for()
        if page_index < len(tale["pagines"]) - 1:
            expect(page.locator(".llibre-nav .passa.endavant")).to_be_enabled(timeout=30000)
            page.locator(".llibre-nav .passa.endavant").click()
            page.wait_for_timeout(1500)  # let the page turn finish before the mic is tapped
    expect(page.locator("#missatge")).to_contain_text("Has acabat el conte")
    layout("pupil reading")

    page.goto(url + f"/static/mestre/index.html?classe={classe}")
    page.locator("#tab-tasques").click()
    page.locator("#filtre-tasques").select_option("totes")
    card = page.locator("#llista-tasques article").filter(has_text="El drac petit")
    expect(card).to_contain_text("1/2")
    expect(card.locator(".e-fet")).to_contain_text("Aya")
    expect(card.locator(".e-pendent")).to_contain_text("Biel")
    homework = context.request.get(url + f"/api/mestre/tasques?classe={classe}").json()["tasques"][0]
    assert {a["alumne"]: a["estat"] for a in homework["alumnes"]} == {"Aya": "fet", "Biel": "pendent"}
    assert homework["data"] == due
    layout("homework completed")

    with page.expect_response("**/api/familia/informe?*") as family_response:
        page.goto(url + f"/static/familia/index.html?classe={classe}&alumne=Aya")
    family = family_response.value.json()
    assert family_response.value.ok and family["alumne"] == "Aya"
    assert not {"fluidesa_banda", "alertes", "a_la_llista"} & family.keys()
    assert story not in json.dumps(family, ensure_ascii=False)
    expect(page.locator("#titol")).to_be_visible()
    layout("family")
    assert not errors, "Browser errors: " + "; ".join(errors)
    print(f"ok: {'375px mobile' if mobile else 'desktop'} writing, groups, homework, reading, Classroom and family")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8029)
    parser.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
    args = parser.parse_args()
    os.environ.update({"DOTENV": "0", "PUBLIC": "0", "CLASSROOM_PROVIDER": "mock",
                       **{f"{name}_PROVIDER": "mock" for name in ("ASR", "LLM", "MT", "TTS")}})
    import uvicorn
    from app.main import app
    from app.core.classroom import MockClassroom
    from app.domain.progres import PROGRES

    url = f"http://127.0.0.1:{args.port}"
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        wait_up(url)
        assert server.started, "Test server did not start (is the port in use?)"
        with patch.object(MockClassroom, "crea_tasca", autospec=True, side_effect=MockClassroom.crea_tasca) as classroom_create, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium, args=CHROME_ARGS)
            try:
                for mobile in (False, True):
                    context = browser.new_context(viewport={"width": 375 if mobile else 1440, "height": 812},
                                                  is_mobile=mobile, has_touch=mobile, bypass_csp=True)
                    try:
                        run(context.new_page(), context, url, "T" + uuid.uuid4().hex[:8].upper(), PROGRES, classroom_create, mobile)
                    finally:
                        context.close()
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=10)


if __name__ == "__main__":
    main()
