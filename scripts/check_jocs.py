"""Play each vocabulary game on desktop and a 375 px touch screen with mock models.

Run: python scripts/check_jocs.py (requires the dev-only Playwright Chromium install).
"""
import os
import subprocess
import sys

from playwright.sync_api import sync_playwright
from mobil import ROOT, wait_up


def main():
    port = 8220
    url = f"http://127.0.0.1:{port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
    for model in ("ASR", "LLM", "MT", "TTS"):
        env[f"{model}_PROVIDER"] = "mock"
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                               "--port", str(port)], cwd=ROOT / "backend", env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_up(url)
        if server.poll() is not None:
            raise RuntimeError("The test port is already in use")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for mobile in (False, True):
                context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812},
                                              is_mobile=mobile, has_touch=mobile)
                context.add_init_script("localStorage.setItem('alumne','Test220'); localStorage.setItem('classe','X220'); localStorage.setItem('llengua','uk'); localStorage.setItem('sessio','1');")
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                requests = []
                page.on("request", lambda r: requests.append(r))

                def press(locator):
                    locator.tap() if mobile else locator.click()

                def layout():
                    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"), "horizontal overflow"
                    if mobile:
                        bad = page.locator("#contingut button:visible").evaluate_all("els => els.filter(e => { const r=e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).map(e => e.textContent)")
                        assert not bad, f"small touch targets: {bad}"

                def start(game, selector):
                    with page.expect_response("**/api/jocs/vocabulari?*"):
                        page.goto(url + "/static/jocs/index.html")
                    press(page.locator(f"[data-joc={game}]"))
                    page.locator(selector).first.wait_for()
                    layout()

                def finished(game):
                    page.locator("#classroom button").first.wait_for(timeout=15000)
                    assert "Has acabat" in page.locator("#avis-joc").inner_text()
                    layout()
                    print(f"{'mobile' if mobile else 'desktop'} {game}: completed")

                start("troba", ".joc-escena .actor")
                page.locator(".consigna span:not(:empty)").wait_for()
                for _ in range(4):
                    word = page.locator(".consigna span").inner_text().strip("«»")
                    if _ == 0:
                        press(page.get_by_role("button", name="En la meva llengua"))
                        hint = page.locator("#avis-joc").inner_text().lower()
                        assert "ucra" in hint, hint
                    actor = page.locator(f'.joc-escena .actor[data-id="{word}"], .joc-escena .actor[data-id="extra:{word}"]')
                    actor.first.scroll_into_view_if_needed()
                    # SVG group centres can be empty space; find a painted point on the moving actor.
                    point = actor.first.evaluate("""el => {
                      const r = el.getBoundingClientRect();
                      for (let y = r.top + 2; y < r.bottom - 2; y += 3)
                        for (let x = r.left + 2; x < r.right - 2; x += 3)
                          if ([[0,0],[-2,0],[2,0],[0,-2],[0,2]].every(([dx,dy]) => document.elementFromPoint(x+dx, y+dy)?.closest('.actor') === el)) return {x, y};
                      return null;
                    }""")
                    assert point, f"no clickable painted area for {word}"
                    page.touchscreen.tap(**point) if mobile else page.mouse.click(**point)
                    if _ < 3:
                        page.locator(".consigna span").filter(has_not_text=word).wait_for()
                finished("troba")

                start("pont", ".pont button")
                assert page.locator('.pont button[lang="uk"]').count() == 5
                for button in page.locator('.pont button[lang="ca"]').all():
                    word = button.get_attribute("data-w")
                    press(button)
                    press(page.locator(f'.pont button[lang="uk"][data-w="{word}"]'))
                finished("pont")

                start("memory", ".cartes button")
                cards = page.locator(".cartes button")
                known = {}
                unseen = list(range(12))
                while unseen:
                    i = unseen.pop(0)
                    press(cards.nth(i))
                    word = cards.nth(i).get_attribute("aria-label").removeprefix("Dibuix: ")
                    if word in known:
                        press(cards.nth(known.pop(word)))
                        continue
                    j = unseen.pop(0)
                    press(cards.nth(j))
                    other = cards.nth(j).get_attribute("aria-label").removeprefix("Dibuix: ")
                    if word != other:
                        known[word] = i
                        if other in known:
                            partner = known.pop(other)
                            page.wait_for_timeout(1400)
                            press(cards.nth(j))
                            press(cards.nth(partner))
                        else:
                            known[other] = j
                            page.wait_for_timeout(1400)
                finished("memory")

                start("completa", ".frase-joc input")
                for _ in range(4):
                    press(page.locator(".pistes button").first)
                    previous = page.locator(".frase-joc input").element_handle()
                    page.locator(".frase-joc input").press("Enter")
                    if _ < 3:
                        previous.wait_for_element_state("hidden")
                finished("completa")
                assert not errors, errors
                external = [r.url for r in requests if not r.url.startswith((url + "/", "blob:" + url + "/"))]
                assert not external, f"unexpected external request: {external}"
                assert not any("/api/transcriu" in r.url or "audio/" in (r.header_value("content-type") or "") for r in requests if r.method == "POST")
                assert set(page.evaluate("Object.keys(localStorage)")) <= {"alumne", "classe", "llengua", "sessio"}
                partidas = [r.post_data_json for r in requests if "/api/jocs/partida" in r.url and r.method == "POST"]
                assert {p["joc"] for p in partidas} == {"troba", "pont", "memory", "completa"}
                assert all(set(p) == {"joc", "encerts", "intents", "paraules", "alumne", "classe"} for p in partidas)
                context.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)


if __name__ == "__main__":
    main()
