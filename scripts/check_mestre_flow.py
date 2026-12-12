"""Exercise the full teacher -> Library «De la mestra» -> child activities -> teacher/CSV/family loop in Chromium.

Run: python scripts/check_mestre_flow.py [--port 8029] [--chromium /path/to/chrome]
Requires the dev-only Playwright package and its Chromium browser. Starts an isolated,
mock-only backend in this process, so the actual in-memory writing records can be inspected.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import threading
import uuid
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from mobil import wait_up  # noqa: E402
from check_reader_pause import CHROME_ARGS, FAKE_MIC_JS  # noqa: E402


def press(locator, mobile: bool) -> None:
    if mobile:
        locator.tap()
    else:
        locator.click()


def run(page, context, url, classe, progress, classroom_create, mobile):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    def layout(label):
        dims = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        if dims[0] > dims[1]:
            offenders = page.evaluate("""() => [...document.querySelectorAll('body *')]
                .filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1)
                .map(e => `${e.tagName}#${e.id}.${e.className}`).slice(0, 15)""")
            raise AssertionError(f"{label}: horizontal overflow {dims}: {offenders}")

    tale = context.request.get(url + "/api/llegir/contes/drac-petit").json()
    story = "El gat salta. El drac vola."

    # 1. Teacher creates a new class, sets the XTEC course, adds pupils/group, assigns a tale, links Classroom and creates a task.
    page.goto(url + "/static/mestre/index.html")
    page.locator("#nova-classe").click()
    page.locator("#nova-nom").fill("3r B")
    page.locator("#nova-codi").fill(classe)
    with page.expect_response(lambda r: f"/api/mestre/informe?classe={classe}" in r.url):
        page.locator("#form-nova button[type=submit], #form-nova button.boto").first.click()
    expect(page.locator("#nom-classe")).to_have_text("3r B")
    expect(page.locator("#codi")).to_have_text(classe)
    expect(page.locator("#curs option[value='2n']")).to_have_count(1)
    with page.expect_response(lambda r: "/api/mestre/curs" in r.url and r.request.method == "POST"):
        page.locator("#curs").select_option("2n")
    expect(page.locator("#barem")).to_contain_text("XTEC")

    page.locator("#tab-alumnes").click()
    page.locator("#nous").fill("Aya, Biel")
    page.locator("#form-afegeix button").click()
    expect(page.get_by_role("button", name="Aya", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Biel", exact=True)).to_be_visible()
    page.locator("#nou-grup").fill("Dracs")
    page.locator("#form-grup button").click()
    expect(page.locator("#grups")).to_contain_text("Dracs")
    for count, pupil_name in enumerate(("Aya", "Biel"), 1):
        page.get_by_label(f"Grup de {pupil_name}").select_option("Dracs")
        expect(page.locator("#grups")).to_contain_text(f"{count} infant")
    layout("groups")

    page.locator("#tab-contes").click()
    page.locator("#cerca-contes").fill("El drac petit")
    with page.expect_response(lambda r: "/api/mestre/assignats" in r.url and r.request.method == "POST"):
        page.locator("#llista-contes input[value='drac-petit']").check()
    expect(page.locator("#n-contes")).to_have_text("1")
    expect(page.locator("input[name='mode-drac-petit'][value='veu']")).to_be_checked()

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

    page.locator("#tab-tasques").click()
    expect(page.locator("#tasca-conte option[value='drac-petit']")).to_have_count(1)
    page.locator("#tasca-conte").select_option("drac-petit")
    page.locator("#tasca-grup").select_option("Dracs")
    due = (date.today() + timedelta(days=30)).isoformat()
    page.locator("#tasca-data").fill(due)
    page.locator("#tasca-nota").fill("Fixa't en el drac")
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

    # 2. Child signs in, opens Library «De la mestra», sees the assigned tale, and opens it into the reader.
    page.evaluate(
        "([c]) => { localStorage.alumne = 'Aya'; localStorage.classe = c; localStorage.llengua = 'es'; localStorage.sessio = '1'; }",
        [classe],
    )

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

    with page.expect_response("**/api/llegir/biblioteca?*") as bib_resp:
        page.goto(url + "/static/llegir/biblioteca.html")
    assert bib_resp.value.ok
    expect(page.locator("#pista .quadre.actiu")).to_have_count(1)
    mestra_chip = page.locator('[data-coleccio="mestra"]')
    expect(mestra_chip).to_be_visible()
    press(mestra_chip, mobile)
    expect(mestra_chip).to_have_attribute("aria-checked", "true")
    expect(page.locator("#comptador")).to_have_text("1 de 1")
    active_link = page.locator("#pista .quadre.actiu a.tapa")
    expect(active_link).to_have_attribute("data-id", "drac-petit")
    expect(page.locator("#pista .quadre.actiu .segell")).to_be_visible()
    href = active_link.get_attribute("href") or ""
    assert "conte=drac-petit" in href and "lliure=1" not in href, href
    layout("library de la mestra")

    with page.expect_navigation(url="**/static/llegir/index.html?*", timeout=10000):
        press(active_link, mobile)
    parsed = urlparse(page.url)
    assert parsed.path == "/static/llegir/index.html" and parse_qs(parsed.query).get("conte") == ["drac-petit"], page.url

    # 3. Child reads every sentence of the assigned tale by voice.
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

    # 4. Child submits writing activity in Escriure.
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

    # 5. Child submits vocabulary game in Jocs and a comprehension answer for the tale.
    page.goto(url + "/static/jocs/index.html")
    press(page.locator("[data-joc=pont]"), mobile)
    page.locator(".pont button").first.wait_for()
    with page.expect_response(lambda r: "/api/jocs/partida" in r.url and r.request.method == "POST") as game_resp:
        for ca_btn in page.locator('.pont button[lang="ca"]').all():
            word = ca_btn.get_attribute("data-w")
            press(ca_btn, mobile)
            press(page.locator(f'.pont button:not([lang="ca"])[data-w="{word}"]'), mobile)
    assert game_resp.value.ok
    expect(page.locator("#classroom")).to_be_visible()
    layout("jocs")
    comp = context.request.post(url + "/api/jocs/resposta", data={
        "classe": classe, "alumne": "Aya", "conte": "drac-petit", "pregunta": 0, "opcio": 0,
    })
    assert comp.ok

    # 6. Teacher verifies Resum, Tasques, Alumnes, Fitxa, print, and CSV export all match.
    page.goto(url + f"/static/mestre/index.html?classe={classe}")
    report = context.request.get(url + f"/api/mestre/informe?classe={classe}").json()
    resum = report["classe_resum"]
    aya = next(a for a in report["alumnes"] if a["alumne"] == "Aya")
    biel = next(a for a in report["alumnes"] if a["alumne"] == "Biel")
    assert aya["fluidesa_banda"] and aya["escriptura"]["paraules"] == 6
    assert aya["jocs"]["pont"]["partides"] == 1
    assert aya["pagines_llegides"] == len(tale["pagines"])
    assert aya["comprensio"] is not None
    assert story not in json.dumps(report, ensure_ascii=False)

    expected_prec = f"{round(aya['precisio'] * 100)} %"
    expected_comp = f"{round(aya['comprensio'] * 100)} %"
    expect(page.locator("#kpis")).to_contain_text("1/2")
    expect(page.locator("#kpis")).to_contain_text(str(resum["pagines_llegides"]))
    expect(page.locator("#kpis")).to_contain_text(expected_prec)
    expect(page.locator("#kpis")).to_contain_text(expected_comp)
    expect(page.locator("#bandes")).not_to_contain_text("Encara")
    expect(page.locator("#escriptura-classe")).to_contain_text("6")
    expect(page.locator("#escriptura-classe")).to_contain_text("2")
    expect(page.locator("#resum-tasques")).to_be_visible()
    expect(page.locator("#resum-tasques-llista")).to_contain_text("El drac petit")
    expect(page.locator("#resum-tasques-llista")).to_contain_text("1/2")
    page.locator(".metode summary").click()
    expect(page.locator(".metode")).to_contain_text("connectors")
    layout("teacher summary")
    page.emulate_media(media="print")
    expect(page.locator("#p-resum")).to_be_visible()
    expect(page.locator(".eines")).to_be_hidden()
    expect(page.locator("#escriptura-classe")).to_be_visible()
    page.emulate_media(media="screen")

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

    page.locator("#tab-alumnes").click()
    expect(page.locator("#informe tbody tr")).to_have_count(2)
    aya_row = page.locator("#informe tbody tr").filter(has_text="Aya")
    expect(aya_row.locator('td[data-etiqueta="Pàgines"]')).to_have_text(str(aya["pagines_llegides"]))
    expect(aya_row.locator('td[data-etiqueta="Coincidència"]')).to_contain_text(expected_prec)
    expect(aya_row.locator('td[data-etiqueta="Comprensió"]')).to_have_text(expected_comp)
    biel_row = page.locator("#informe tbody tr").filter(has_text="Biel")
    expect(biel_row.locator('td[data-etiqueta="Pàgines"]')).to_have_text("0")

    page.get_by_role("button", name="Aya", exact=True).click()
    expect(page.locator("#fitxa-escriptura-caixa")).to_be_visible()
    expect(page.locator("#fitxa-escriptura")).to_contain_text("6")
    expect(page.locator("#fitxa-tasques-caixa")).to_be_visible()
    expect(page.locator("#fitxa-tasques")).to_contain_text("El drac petit")
    expect(page.locator("#fitxa-tasques")).to_contain_text("Fet")
    expect(page.locator("#fitxa-contes")).to_contain_text(f"{len(tale['pagines'])} de {len(tale['pagines'])}")
    layout("student report")
    page.locator("#torna").click()

    with page.expect_download() as download_info:
        page.locator("#csv").click()
    csv_text = Path(download_info.value.path()).read_text(encoding="utf-8-sig")
    assert story not in csv_text
    csv_rows = {row["Alumne"]: row for row in csv.DictReader(io.StringIO(csv_text), delimiter=";")}
    assert set(csv_rows) == {"Aya", "Biel"}, csv_rows
    assert csv_rows["Aya"]["Grup"] == "Dracs"
    assert csv_rows["Aya"]["Tasques pendents"] == "0"
    assert csv_rows["Aya"]["Pàgines llegides"] == str(aya["pagines_llegides"])
    assert csv_rows["Aya"]["Frases llegides"] == str(aya["frases_llegides"])
    assert csv_rows["Aya"]["Intents"] == str(aya["intents"])
    assert csv_rows["Aya"]["Coincidència %"] == str(round(aya["precisio"] * 100))
    assert csv_rows["Aya"]["Comprensió %"] == str(round(aya["comprensio"] * 100))
    assert csv_rows["Biel"]["Grup"] == "Dracs"
    assert csv_rows["Biel"]["Tasques pendents"] == "1"
    assert csv_rows["Biel"]["Pàgines llegides"] == "0"
    assert biel["pagines_llegides"] == 0

    # 7. Families view shows numbers consistent with Mestres and preserves privacy.
    with page.expect_response("**/api/familia/informe?*") as family_response:
        page.goto(url + f"/static/familia/index.html?classe={classe}&alumne=Aya")
    family = family_response.value.json()
    assert family_response.value.ok and family["alumne"] == "Aya"
    assert not {"fluidesa_banda", "alertes", "a_la_llista"} & family.keys()
    assert story not in json.dumps(family, ensure_ascii=False)
    assert "Biel" not in json.dumps(family, ensure_ascii=False)
    assert family["pagines_llegides"] == aya["pagines_llegides"]
    assert family["frases_llegides"] == aya["frases_llegides"]
    assert family["precisio"] == aya["precisio"]
    assert family["comprensio"] == aya["comprensio"]
    expect(page.locator("#titol")).to_be_visible()
    expect(page.locator("#resum div")).to_have_count(6)
    expect(page.locator("#resum div").nth(0).locator("b")).to_have_text(str(aya["pagines_llegides"]))
    expect(page.locator("#resum div").nth(1).locator("b")).to_have_text(str(aya["frases_llegides"]))
    expect(page.locator("#resum div").nth(4).locator("b")).to_have_text(expected_prec)
    expect(page.locator("#resum div").nth(5).locator("b")).to_have_text(expected_comp)
    expect(page.locator("#llista-contes")).to_contain_text(
        f"El drac petit: {len(tale['pagines'])} de {len(tale['pagines'])} pàgines"
    )
    layout("family")
    assert not errors, "Browser errors: " + "; ".join(errors)
    print(f"ok: {'375px mobile' if mobile else 'desktop'} teacher -> Library «De la mestra» -> activities -> report, CSV and family")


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
