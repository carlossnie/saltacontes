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
    page.locator("#tria-classe").click()
    page.locator("#nova-classe").click()
    page.locator("#nova-nom").fill("3r B")
    page.locator("#nova-codi").fill(classe)
    with page.expect_response(lambda r: f"/api/mestre/informe?classe={classe}" in r.url):
        page.locator("#form-nova button.boto-contorn").click()
    expect(page.locator("#nom-classe")).to_have_text("3r B")
    expect(page.locator("#codi")).to_have_text(classe)
    expect(page.locator(".tab, [role=tab]")).to_have_count(0)  # one screen, no tabs

    # settings dialog: course + Classroom link (the only settings that really work)
    page.locator("#obre-ajustos").click()
    expect(page.locator("#d-ajustos")).to_be_visible()
    expect(page.locator("#curs option[value='2n']")).to_have_count(1)
    with page.expect_response(lambda r: "/api/mestre/curs" in r.url and r.request.method == "POST"):
        page.locator("#curs").select_option("2n")
    expect(page.locator("#barem")).to_contain_text("XTEC")
    page.locator("#cr-connexio a").click()
    expect(page.locator("#cr-vincle")).to_be_visible()
    expect(page.locator("#cr-cursos option").first).to_be_attached()
    page.locator("#cr-vincula").click()
    expect(page.locator("#cr-estat")).to_contain_text("Vinculada")
    # accessibility menu (the children's settings): text size and contrast apply to this page at once
    page.locator("#obre-acc").click()
    expect(page.locator("#d-acc")).to_be_visible()
    base = page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
    page.locator("#acc-controls select").first.select_option("5")
    assert page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)") > base * 1.2
    page.get_by_label("Contrast alt").check()
    expect(page.locator("html")).to_have_attribute("data-contrast", "alt")
    layout("accessibility menu")
    page.locator("#acc-restableix").click()
    expect(page.locator("html")).to_have_attribute("data-contrast", "normal")
    assert page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)") == base
    page.keyboard.press("Escape")
    expect(page.locator("#d-acc")).to_be_hidden()
    expect(page.locator("#d-ajustos")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#d-ajustos")).to_be_hidden()
    layout("settings")

    # light/dark toggle in the top bar, next to the settings button; the choice survives a reload
    toggle = page.locator(".barra-fi .boto-tema")
    expect(toggle).to_be_visible()
    before = page.locator("html").get_attribute("data-tema")
    toggle.click()
    after = "fosc" if before == "clar" else "clar"
    expect(page.locator("html")).to_have_attribute("data-tema", after)
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") != "rgb(245, 246, 244)" or after == "clar"
    layout("dark page")
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-tema", after)
    page.locator(".barra-fi .boto-tema").click()
    expect(page.locator("html")).to_have_attribute("data-tema", before)
    page.evaluate("localStorage.removeItem('saltacontes.ajustos')")

    # copy-code icon: tick after a copy, stays while the code is the same
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    expect(page.locator("#copia-codi .ico-copia")).to_be_visible()
    page.locator("#copia-codi").click()
    expect(page.locator("#copia-codi .ico-fet")).to_be_visible()
    expect(page.locator("#copia-codi .ico-copia")).to_be_hidden()
    expect(page.locator("#avis")).to_have_text("")  # no visible confirmation text
    # nothing from the screen-reader live region shows on screen
    assert page.evaluate("""() => [...document.querySelectorAll('[aria-live]')].every(e =>
        e.id === 'avis' || e.id === 'estat' || e.id === 'cr-estat' || e.id === 'valoracio-estat' || e.getBoundingClientRect().width <= 1)""")

    expect(page.locator("#mostra-afegeix")).to_have_attribute("aria-expanded", "false")
    page.locator("#mostra-afegeix").click()
    expect(page.locator("#mostra-afegeix")).to_have_attribute("aria-expanded", "true")
    page.locator("#nous").fill("Aya, Biel")
    page.locator("#form-afegeix button").click()
    # transient status fades out by itself
    expect(page.locator("#avis")).to_have_text("2 alumnes afegits a la classe.")
    expect(page.locator("#avis")).to_have_text("", timeout=9000)
    expect(page.get_by_role("button", name="Treu Aya de la llista")).to_be_visible()
    expect(page.get_by_role("button", name="Aya", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Biel", exact=True)).to_be_visible()
    page.get_by_label("Grup de Aya").select_option("__nou")
    page.locator("#nou-grup").fill("Dracs")
    page.locator("#form-grup button.boto-contorn").click()
    expect(page.get_by_label("Grup de Aya")).to_have_value("Dracs")
    page.get_by_label("Grup de Biel").select_option("Dracs")
    expect(page.get_by_label("Grup de Biel")).to_have_value("Dracs")
    layout("groups")

    page.locator("#nova-tasca").click()
    # tale picker: a combobox that filters while typing (accents ignored), works with the keyboard and by tap
    combo = page.locator("#tasca-conte-cerca")
    llista = page.locator("#tasca-conte-llista")
    expect(combo).to_have_attribute("role", "combobox")
    expect(combo).to_be_focused()
    expect(combo).to_have_attribute("aria-expanded", "true")
    expect(llista.locator("[role=option]").first).to_be_visible()
    total = llista.locator("[role=option]").count()
    assert total > 3, total
    combo.fill("DRÀC pet")
    expect(llista.locator("[role=option]")).to_have_count(1)
    expect(llista.locator("[role=option]")).to_contain_text("El drac petit")
    combo.fill("zzzz")
    expect(llista.locator("[role=option]")).to_have_count(0)
    expect(llista).to_contain_text("Cap conte")
    page.keyboard.press("Escape")  # closes the list, not the dialog
    expect(llista).to_be_hidden()
    expect(page.locator("#d-tasca")).to_be_visible()
    combo.fill("drac")
    expect(combo).to_have_attribute("aria-expanded", "true")
    page.keyboard.press("ArrowDown")
    first = llista.locator("[role=option]").first
    expect(combo).to_have_attribute("aria-activedescendant", first.get_attribute("id"))
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowUp")
    page.keyboard.press("Enter")  # picks the highlighted tale, does not send the form
    expect(llista).to_be_hidden()
    expect(page.locator("#d-tasca")).to_be_visible()
    picked = page.locator("#tasca-conte").input_value()
    assert picked, "keyboard pick left no tale"
    page.locator("#tasca-conte-cerca").fill("")  # clear, then pick by pointer or finger
    page.locator("#tasca-conte").evaluate("e => e.value = ''")
    page.locator("#tasca-error").evaluate("e => e.textContent = ''")
    page.locator("#crea-tasca").click()  # nothing chosen: a clear message, no request
    expect(page.locator("#tasca-error")).to_contain_text("Tria un conte")
    combo.fill("petit")
    press(llista.locator("[role=option]").filter(has_text="El drac petit"), mobile)
    assert page.locator("#tasca-conte").input_value() == "drac-petit"
    expect(combo).to_have_value("El drac petit")
    expect(llista).to_be_hidden()
    layout("tale picker")
    page.locator("input[name='tasca-mode'][value='lliure']").check()
    page.locator("#tasca-grup").select_option("Dracs")
    due = (date.today() + timedelta(days=30)).isoformat()
    page.locator("#tasca-data").fill(due)
    page.locator("#tasca-nota").fill("Fixa't en el drac")
    expect(page.locator("#tasca-cr")).to_be_checked()
    with page.expect_response(lambda r: r.url.endswith("/api/classroom/tasca") and r.request.method == "POST") as published:
        page.locator("#crea-tasca").click()
    assert published.value.ok
    card = page.locator("#llista-tasques article").filter(has_text="El drac petit")
    expect(card).to_contain_text("Grup Dracs")
    expect(card).to_contain_text("al seu aire")
    expect(card).to_contain_text("a Classroom")
    expect(card).to_contain_text("0 de 2")
    assigned = context.request.get(url + f"/api/mestre/assignats?classe={classe}").json()
    assert assigned["modes"].get("drac-petit") == "lliure", assigned  # the task's mode is the tale's mode
    # the Library reads the tale in the mode the teacher chose; put it back to aloud for the child flow below
    context.request.post(url + "/api/mestre/assignats", data={"classe": classe, "contes": [{"id": "drac-petit", "mode": "veu"}]})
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
    expect(page.locator("#pista > li.quadre")).to_have_count(1)  # one assigned tale (no counter since the library redesign)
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
                page.locator("#llegeix").click()  # one tap, even right after a page turn (#350)
                page.locator("#llegeix[aria-pressed=true]").wait_for()
                page.evaluate("window.__mic.nivell(0.25)")
                page.wait_for_timeout(400)
                page.locator("#llegeix").click()
            assert attempt.value.ok and attempt.value.json()["llegida"]
            page.locator("#llegeix[aria-pressed=false]").wait_for()
        if page_index < len(tale["pagines"]) - 1:
            expect(page.locator(".llibre-nav .passa.endavant")).to_be_enabled(timeout=30000)
            page.locator(".llibre-nav .passa.endavant").click()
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
    page.reload()
    expect(page.locator("#resum")).to_contain_text("1 de 2 han llegit")
    expect(page.locator("#resum")).to_contain_text(expected_prec)
    card = page.locator("#llista-tasques article").filter(has_text="El drac petit")
    expect(card).to_contain_text("1 de 2")
    card.locator("summary").click()
    expect(card.locator(".nom-enllac.fet")).to_contain_text("Aya")
    expect(card.locator(".nom-enllac.pendent")).to_contain_text("Biel")
    layout("teacher screen")
    page.emulate_media(media="print")
    expect(page.locator("#informe")).to_be_visible()
    expect(page.locator(".eines")).to_be_hidden()
    page.emulate_media(media="screen")
    expect(page.locator("#informe tbody tr")).to_have_count(2)
    aya_row = page.locator("#informe tbody tr").filter(has_text="Aya")
    expect(aya_row.locator('td[data-etiqueta="Pàgines"]')).to_have_text(str(aya["pagines_llegides"]))
    expect(aya_row.locator('td[data-etiqueta="Coincidència"]')).to_contain_text(expected_prec)
    biel_row = page.locator("#informe tbody tr").filter(has_text="Biel")
    expect(biel_row.locator('td[data-etiqueta="Pàgines"]')).to_have_text("0")
    # sort: by name descending puts Biel first
    page.locator("#ordena").select_option("alumne")
    page.locator("#sentit").click()
    expect(page.locator("#informe tbody tr").first).to_contain_text("Biel")

    page.get_by_role("button", name="Aya", exact=True).first.click()
    expect(page.locator("#p-fitxa")).to_be_visible()
    expect(page.locator("#fitxa-contes")).to_contain_text(f"{len(tale['pagines'])} de {len(tale['pagines'])}")
    expect(page.locator("#criteris .segment")).to_have_count(16)
    layout("student report")
    page.keyboard.press("Escape")
    expect(page.locator("#p-fitxa")).to_be_hidden()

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
