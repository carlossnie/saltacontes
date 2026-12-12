"""Play the four vocabulary games and check Paper accessibility settings at 1280 and 375 px.

Run: python scripts/check_jocs.py (requires the dev-only Playwright Chromium install).
"""
import argparse
import json
import os
import subprocess
import sys

from playwright.sync_api import expect, sync_playwright
from mobil import ROOT, wait_up


SETTINGS_KEY = "saltacontes.ajustos"
URL_PATH = "/static/jocs/index.html"
RTL_LANGS = {"ar", "ur"}
LANG_HINTS = {"uk": "ucra", "ar": "àrab", "ur": "urdú"}
PROFILES = {
    "light": ({"tema": "clar"}, {}, "uk"),
    "dark": ({"tema": "fosc"}, {"tema": "fosc"}, "uk"),
    "high contrast": ({"contrast": True}, {"contrast": "alt"}, "uk"),
    "Arabic RTL": ({"tema": "clar"}, {}, "ar"),
    "spaced font": ({"lletra": "dislexia"}, {"lletra": "dislexia"}, "uk"),
    "largest text": ({"midaText": 5}, {}, "uk"),
    "simple": ({"modeSimple": True}, {"simple": "si"}, "uk"),
    "reduced motion": ({"moviment": "redueix"}, {"moviment": "redueix"}, "uk"),
    "combined": ({"tema": "fosc", "contrast": True, "lletra": "dislexia", "midaText": 5,
                  "modeSimple": True}, {"tema": "fosc", "contrast": "alt", "lletra": "dislexia",
                                       "simple": "si", "moviment": "redueix"}, "ar"),
}

# Measure in the browser after the fonts load. The Jocs surfaces have solid backgrounds behind
# their text; use the nearest one and composite opacity (including the disabled state).
LAYOUT_ISSUES = """width => {
    const root = document.documentElement;
    const issues = [];
    if (root.clientWidth !== width || root.scrollWidth > width)
      issues.push(`horizontal overflow: ${root.scrollWidth}px at ${root.clientWidth}px`);
    const visible = el => el.getClientRects().length && getComputedStyle(el).visibility === "visible";
    const controls = [...document.querySelectorAll(".jocs :is(button, input, a), .capcalera :is(button, a)")]
      .filter(el => visible(el) && !el.closest(".llista"));
    const label = el => el.getAttribute("aria-label") || el.textContent.trim() || el.tagName;
    const boxes = controls.map(el => el.getBoundingClientRect());
    controls.forEach((el, i) => {
      const box = boxes[i];
      if (box.width < 44 || box.height < 44) issues.push(`small target: ${label(el)}`);
      if (box.left < -1 || box.right > width + 1 ||
          (!el.matches(".avatar") && el.scrollWidth > el.clientWidth + 1))
        issues.push(`clipped control: ${label(el)}`);
      boxes.slice(0, i).forEach((other, j) => {
        if (Math.min(box.right, other.right) - Math.max(box.left, other.left) > 1 &&
            Math.min(box.bottom, other.bottom) - Math.max(box.top, other.top) > 1)
          issues.push(`overlap: ${label(el)} / ${label(controls[j])}`);
      });
    });

    const canvas = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
    const rgba = color => {
      canvas.clearRect(0, 0, 1, 1);
      canvas.fillStyle = color;
      canvas.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data;
      return [r, g, b, a / 255];
    };
    const blend = (front, back) => {
      const underneath = back[3] * (1 - front[3]);
      const alpha = front[3] + underneath;
      if (!alpha) return [0, 0, 0, 0];
      return [...front.slice(0, 3).map((c, i) => (c * front[3] + back[i] * underneath) / alpha), alpha];
    };
    const luminance = rgb => rgb.map(c => c / 255)
      .map(c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4)
      .reduce((l, c, i) => l + c * [.2126, .7152, .0722][i], 0);
    const colors = (el, ink) => {
      let paper = [0, 0, 0, 0];
      for (let p = el; p; p = p.parentElement) {
        const style = getComputedStyle(p);
        const bg = rgba(style.backgroundColor);
        ink = blend(ink, bg);
        paper = blend(paper, bg);
        ink[3] *= Number(style.opacity);
        paper[3] *= Number(style.opacity);
      }
      const white = [255, 255, 255, 1];
      return [ink, paper].map(color => luminance(blend(color, white).slice(0, 3)));
    };
    const contrast = (el, text) => {
      const style = getComputedStyle(el);
      const [textL, bgL] = colors(el, rgba(style.color));
      const ratio = (Math.max(textL, bgL) + .05) / (Math.min(textL, bgL) + .05);
      if (ratio < 4.5) issues.push(`contrast ${ratio.toFixed(2)}: ${text.trim()}`);
    };
    const range = document.createRange();
    for (const el of document.querySelectorAll(".jocs, .jocs *")) {
      if (!(el instanceof HTMLElement) || !visible(el)) continue;
      if (el instanceof HTMLInputElement && el.value) contrast(el, el.value);
      for (const node of el.childNodes) {
        if (node.nodeType !== Node.TEXT_NODE || !node.textContent.trim()) continue;
        const container = el.closest("button, a, .escenari");
        const bounds = (container || root).getBoundingClientRect();
        range.selectNodeContents(node);
        if ([...range.getClientRects()].some(r => r.left < bounds.left - 1 || r.right > bounds.right + 1 ||
            (container && (r.top < bounds.top - 1 || r.bottom > bounds.bottom + 1))))
          issues.push(`clipped text: ${node.textContent.trim()}`);
        contrast(el, node.textContent);
      }
    }
    const caption = document.querySelector(".escenari > .text");
    const drawing = document.querySelector(".escenari > svg");
    if (caption && drawing && caption.getBoundingClientRect().bottom > drawing.getBoundingClientRect().top + 1)
      issues.push("sentence caption overlaps the drawing");
    return issues;
}"""


def layout(page, mobile, state):
    page.evaluate("document.fonts.ready.then(() => null)")
    issues = page.evaluate(LAYOUT_ISSUES, 375 if mobile else 1280)
    assert not issues, f"{state}: {issues}"


def press(locator, mobile):
    locator.tap() if mobile else locator.click()


def open_menu(page, url):
    with page.expect_response("**/api/jocs/vocabulari?*"):
        page.goto(url + URL_PATH)
    expect(page.locator("#repas")).not_to_be_empty()


def new_page(browser, mobile, settings=None, reduced_motion="no-preference", language="uk"):
    context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812},
                                  is_mobile=mobile, has_touch=mobile, reduced_motion=reduced_motion)
    session = {"alumne": "Test220", "classe": "X220", "llengua": language, "sessio": "1"}
    if settings is not None:
        session[SETTINGS_KEY] = json.dumps(settings)
    context.add_init_script(f"for (const [k, v] of Object.entries({json.dumps(session)})) localStorage.setItem(k, v)")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    return context, page, errors


def check_settings(page, mobile, url, profile, settings, attributes, language):
    def check(state):
        layout(page, mobile, f"{profile} {state}")

    open_menu(page, url)
    if not mobile:
        page.keyboard.press("Tab")
        skip = page.get_by_role("link", name="Salta als jocs")
        expect(skip).to_be_focused()
        assert skip.bounding_box()["height"] >= 44
        page.keyboard.press("Enter")
        expect(page.locator("main")).to_be_focused()
    for name, value in attributes.items():
        expect(page.locator("html")).to_have_attribute(f"data-{name}", value)
    review = page.get_by_role("button", name="drac")
    expect(review).to_be_visible()
    if profile == "light":
        with page.expect_response("**/api/tts") as spoken:
            press(review, mobile)
        assert spoken.value.ok
        assert spoken.value.request.post_data_json["text"] == "drac"
    if settings.get("modeSimple"):
        expect(page.locator(".joc-carta span").first).to_be_hidden()
        expect(page.locator("#estat")).to_be_hidden()
    if settings.get("midaText") == 5:
        expect(page.locator("html")).to_have_css("--escala-text", "1.25")
    if settings.get("lletra") == "dislexia":
        assert page.locator(".joc-carta span").first.evaluate(
            "el => parseFloat(getComputedStyle(el).letterSpacing)") > 0
    check("menu and review")
    if language in RTL_LANGS:
        globe = page.locator(".globus")
        globe.focus()
        page.keyboard.press("Enter")
        menu = page.get_by_role("menu", name="La meva llengua de casa")
        selected = menu.get_by_role("menuitemradio", checked=True)
        expect(selected).to_have_attribute("lang", language)
        expect(selected).to_have_attribute("dir", "rtl")
        expect(selected).to_be_focused()
        check("language menu")
        page.keyboard.press("Escape")
        expect(globe).to_be_focused()
        expect(menu).to_be_hidden()

    for game, selector in (("troba", ".consigna span:not(:empty)"), ("pont", ".pont button"),
                           ("memory", ".cartes button"), ("completa", ".frase-joc input")):
        card = page.locator(f"[data-joc={game}]")
        press(card, mobile)
        page.locator(selector).first.wait_for()
        check(game)
        if game == "troba":
            expect(page.locator("#titol-joc")).to_be_focused()
            options = page.get_by_role("group", name="Dibuixos de l'escena")
            expect(options.get_by_role("button")).to_have_count(4)
            reduced = page.locator(".joc-escena").evaluate("""async stage => {
                const {escenaDe} = await import("/static/comu/escena.js");
                return escenaDe(stage).reduit;
            }""")
            assert reduced == (attributes.get("moviment") == "redueix"), profile
            press(page.get_by_role("button", name="En la meva llengua"), mobile)
            expect(page.locator("#avis-joc")).to_contain_text(LANG_HINTS[language])
            bdi = page.locator("#avis-joc bdi")
            expect(bdi).to_have_attribute("lang", language)
            assert bdi.evaluate("el => el.matches(':dir(rtl)')") == (language in RTL_LANGS), profile
            check("translation")
            if profile == "reduced motion":
                prompt = page.locator(".consigna span")
                word = prompt.inner_text().strip("«»")
                answer = options.get_by_role("button", name=word, exact=True)
                if mobile:
                    answer.tap()
                else:
                    answer.press("Enter")
                expect(prompt).not_to_have_text(f"«{word}»")
        if game == "pont":
            ca = page.locator('.pont button[lang="ca"]').first
            word = ca.get_attribute("data-w")
            assert ca.evaluate("el => el.matches(':dir(ltr)')"), profile
            press(ca, mobile)
            expect(ca).to_have_attribute("aria-pressed", "true")
            check("selected pair")
            wrong = page.locator(f'.pont button[lang="{language}"]:not([data-w="{word}"])').first
            assert wrong.evaluate("el => el.matches(':dir(rtl)')") == (language in RTL_LANGS), profile
            press(wrong, mobile)
            expect(page.locator("#avis-joc")).to_have_class("avis-joc quasi")
            if attributes.get("moviment") == "redueix":
                expect(wrong).to_have_css("animation-name", "none")
            check("wrong pair")
            press(page.locator(f'.pont button[lang="{language}"][data-w="{word}"]'), mobile)
            expect(ca).to_be_disabled()
            check("matched pair")
            if profile in ("dark", "combined"):
                for remaining in page.locator('.pont button[lang="ca"]').all()[1:]:
                    word = remaining.get_attribute("data-w")
                    press(remaining, mobile)
                    press(page.locator(f'.pont button[lang="{language}"][data-w="{word}"]'), mobile)
                expect(page.locator("#classroom")).to_be_visible()
                check("completion")
        if game == "memory":
            press(page.locator(".cartes button").first, mobile)
            check("flipped card")
        if game == "completa":
            press(page.locator(".pistes button").first, mobile)
            page.locator(".frase-joc input").press("Enter")
            expect(page.locator(".joc-escena .text")).to_be_visible()
            check("sentence caption")
        press(page.locator("#torna"), mobile)
        expect(page.locator("#menu")).to_be_visible()
        expect(card).to_be_focused()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8220)
    args = parser.parse_args()
    port = args.port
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
                device = "mobile" if mobile else "desktop"
                for profile, (settings, attributes, language) in PROFILES.items():
                    motion = "reduce" if profile == "combined" else "no-preference"
                    context, page, errors = new_page(browser, mobile, settings, motion, language)
                    response = context.request.post(url + "/api/llegir/pista", data={
                        "conte": "drac-petit", "frase": 0, "text": "drac", "alumne": "Test220",
                        "classe": "X220", "llengua": language,
                    })
                    assert response.ok, response.text()
                    check_settings(page, mobile, url, profile, settings, attributes, language)
                    assert not errors, (device, profile, errors)
                    context.close()
                    print(f"{device} {profile}: layout and accessibility passed")

                context, page, errors = new_page(browser, mobile)
                requests = []
                page.on("request", lambda r: requests.append(r))

                def activate(locator):
                    press(locator, mobile)

                def start(game, selector):
                    open_menu(page, url)
                    activate(page.locator(f"[data-joc={game}]"))
                    page.locator(selector).first.wait_for()
                    layout(page, mobile, game)

                def finished(game):
                    page.locator("#classroom button").first.wait_for(timeout=15000)
                    assert "Has acabat" in page.locator("#avis-joc").inner_text()
                    layout(page, mobile, f"{game} completion")
                    print(f"{device} {game}: completed")

                start("troba", ".joc-escena .actor")
                page.locator(".consigna span:not(:empty)").wait_for()
                for _ in range(4):
                    word = page.locator(".consigna span").inner_text().strip("«»")
                    if _ == 0:
                        activate(page.get_by_role("button", name="En la meva llengua"))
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
                    activate(button)
                    activate(page.locator(f'.pont button[lang="uk"][data-w="{word}"]'))
                finished("pont")

                start("memory", ".cartes button")
                cards = page.locator(".cartes button")
                known = {}
                unseen = list(range(12))
                while unseen:
                    i = unseen.pop(0)
                    activate(cards.nth(i))
                    word = cards.nth(i).get_attribute("aria-label").removeprefix("Dibuix: ")
                    if word in known:
                        activate(cards.nth(known.pop(word)))
                        continue
                    j = unseen.pop(0)
                    activate(cards.nth(j))
                    other = cards.nth(j).get_attribute("aria-label").removeprefix("Dibuix: ")
                    if word != other:
                        known[word] = i
                        if other in known:
                            partner = known.pop(other)
                            page.wait_for_timeout(1400)
                            activate(cards.nth(j))
                            activate(cards.nth(partner))
                        else:
                            known[other] = j
                            page.wait_for_timeout(1400)
                finished("memory")

                start("completa", ".frase-joc input")
                for _ in range(4):
                    activate(page.locator(".pistes button").first)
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
