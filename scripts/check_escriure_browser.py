"""Escriure demo check in a real browser (#200): the Saturday demo's writing step on mock models.

  python scripts/check_escriure_browser.py [--url http://127.0.0.1:8200] [--port 8200] [--out DIR]

Starts the backend on mock models (unless --url is given) and drives the real Escriure page:
  1. «El drac vola per sobre del castell.» → the castle is the set and the dragon flies across it above its top;
  2. «Hi havia un unicorn.» → the 🦄 sticker is on the stage;
  3. The book arrows (new page, back, next) replay each page's own scene, editing an earlier sentence rebuilds the scene,
     a rude word is refused kindly (the only 4xx allowed);
  4. a Classroom hand-in link (`?pagina=…&pagina=…`) writes the pages back and plays them;
  5. «🔊 Veu i sons» toggles, «🎬 He acabat: fes-ne un vídeo» records and offers the download;
  6. on a 375 px touch phone: no horizontal scroll, touch targets ≥ 44 px, a sentence still animates.
Fails on any console/page error or any 4xx/5xx response; the one 422 allowed is the deliberate rude-word request. Exits 1 with a FAIL line each.
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

ESC = "/static/escriure/index.html"
RUDE = "Ets un idiota."
# position of an actor on the engine's stage (stage units; ground line is TERRA = 500)
ACTOR_Y = """async (id) => { const m = await import('/static/comu/escena.js');
  const e = m.escenaDe(document.getElementById('escenari')); const a = e && e.actors.find((x) => x.id === id);
  return a ? a.y + a.alt : null; }"""
# set id and an actor's position (x, feet y) on the stage
POS = """async (id) => { const m = await import('/static/comu/escena.js');
  const e = m.escenaDe(document.getElementById('escenari')); const a = e && e.actors.find((x) => x.id === id);
  return { lloc: e ? e.llocId : null, x: a ? a.x : null, y: a ? a.y + a.alt : null }; }"""
# the castle prop on the stage (comu/escena.js PROPS.castell): centre x, top y, width
CASTELL = {"x": 800, "cim": 225, "amplada": 180}
IDS = "[...document.querySelectorAll('#escenari .actor')].map((a) => a.dataset.id)"



# the book's turn arrows (comu/llibre.js) and the «finished tale» panel holding video and sound
NOVA, ENRERE = "button.passa.endavant", "button.passa.enrere"


def gira(page, boto):
    """Turn the page with a book arrow and wait for the animated turn to land (the page number changes)."""
    abans = page.text_content("#numero")
    for _ in range(8):  # a click during the previous turn's push is ignored on purpose: try again, as a child would
        page.locator(boto).click()
        try:
            page.wait_for_function("(n) => document.getElementById('numero').textContent !== n", arg=abans, timeout=1500)
            break
        except Exception:
            continue
    else:
        raise AssertionError(f"the page did not turn with {boto}")
    page.wait_for_timeout(300)


def eines(page):
    """Open the finished-tale panel if it is closed."""
    if page.locator("#panell-eines").is_hidden():
        page.locator("#obre-eines").click()
        page.wait_for_selector("#panell-eines:not([hidden])", timeout=5000)


def main() -> int:
    for f in (sys.stdout, sys.stderr):  # a cp1252 Windows console cannot print «≥» or emoji: never crash on output
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8200)
    ap.add_argument("--out", help="optional folder for screenshots")
    a = ap.parse_args()
    srv, url = None, a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
        for k in ("ASR", "LLM", "MT", "TTS"):
            env[f"{k}_PROVIDER"] = "mock"
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                "--port", str(a.port)], cwd=ROOT / "backend", env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = Path(a.out) if a.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        with sync_playwright() as p:
            br = p.chromium.launch()
            errors: list[str] = []
            refusals: list[str] = []
            expect = {"refusal": False}  # True only while the deliberate rude-word sentence is being answered

            def watch(page):
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console: {m.text}")
                        if m.type == "error" and not (expect["refusal"] and "422" in m.text) else None)

                def resp(r):
                    if r.status >= 400:
                        mine = expect["refusal"] and r.status == 422 and r.url.endswith("/api/escriure/escenes")
                        (refusals if mine else errors).append(f"{r.status} {r.url}")
                page.on("response", resp)

            def shot(page, name):
                if out:
                    page.screenshot(path=str(out / name), full_page=True)

            def escriu(page, text):
                page.locator("#text").click()
                page.keyboard.type(text + " ", delay=8)

            def espera_actor(page, actor_id, ms=12000):
                page.wait_for_function(f"(id) => {IDS}.includes(id)", arg=actor_id, timeout=ms)

            # ---------- desktop: the demo flow ----------
            ctx = br.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True)
            page = ctx.new_page()
            watch(page)
            page.goto(url + "/")
            page.evaluate("localStorage.alumne = 'Prova200'; localStorage.classe = 'T200'")
            page.goto(url + ESC + "?moviment=ple")
            page.wait_for_selector("#text")

            escriu(page, "El drac vola per sobre del castell.")
            espera_actor(page, "drac")
            mostres = []
            for _ in range(120):  # sample the flight (~6 s)
                page.wait_for_timeout(30)
                mostres.append(page.evaluate(POS, "drac"))
            punts = [(m["x"], m["y"]) for m in mostres if m["y"] is not None]
            terra = max((y for _, y in punts), default=None)
            cim = min((y for _, y in punts), default=None)
            check(any(m["lloc"] == "castell" for m in mostres), "1. the castle is the scene's set")
            check(terra is not None and cim < terra - 80, f"1. the dragon flies (rose {round((terra or 0) - (cim or 0))} units)")
            mig = CASTELL["amplada"] / 2
            sobre = [(round(x), round(y)) for x, y in punts
                     if abs(x - CASTELL["x"]) <= mig and y < CASTELL["cim"]]
            xs = [x for x, _ in punts] or [0]
            check(bool(sobre), f"1. the dragon passes over the castle, above its top ({len(sobre)} samples over it, "
                               f"x {round(min(xs))}..{round(max(xs))}, top y {round(cim or 0)})")
            shot(page, "1-drac.png")

            escriu(page, "Hi havia un unicorn.")
            espera_actor(page, "extra:unicorn")
            sticker = page.locator('#escenari .actor[data-id="extra:unicorn"]').inner_html()
            check("🦄" in sticker, "2. the unicorn sticker is on the stage")
            shot(page, "2-unicorn.png")

            # 3. pages, replay, edit, refusal
            gira(page, NOVA)
            check(page.input_value("#text") == "", "3a. a new page starts empty")
            escriu(page, "El gat salta.")
            espera_actor(page, "gat")
            check("drac" not in page.evaluate(IDS), "3b. the new page has its own scene")
            gira(page, ENRERE)
            espera_actor(page, "drac")
            espera_actor(page, "extra:unicorn")  # the page's scenes replay one after another
            check("castell" in page.input_value("#text") and "extra:unicorn" in page.evaluate(IDS),
                  "3c. «Enrere» replays page 1 with its text and scene")
            gira(page, NOVA)  # the forward arrow on an earlier page
            espera_actor(page, "gat")
            check("gat" in page.input_value("#text"), "3d. «Següent» replays page 2")
            gira(page, ENRERE)
            espera_actor(page, "drac")
            page.locator("#text").fill("El gat vola per sobre del castell. Hi havia un unicorn. ")
            page.locator("#text").dispatch_event("input")
            espera_actor(page, "gat")
            page.wait_for_function(f"() => !{IDS}.includes('drac')", timeout=12000)
            check(True, "3e. editing an earlier sentence rebuilds the scene (the cat replaces the dragon)")
            gira(page, NOVA)
            gira(page, NOVA)  # to a fresh third page
            expect["refusal"] = True
            escriu(page, RUDE)
            page.wait_for_function("() => /no fem servir/.test(document.getElementById('missatge').textContent)",
                                   timeout=8000)
            page.wait_for_timeout(500)
            expect["refusal"] = False
            check(len(refusals) == 1, f"3f. a rude word is refused kindly (one 422) {refusals}")
            shot(page, "3-refusal.png")

            # 5. sound toggle and video export
            eines(page)
            antes = page.get_attribute("#so", "aria-pressed")
            page.locator("#so").click()
            check(page.get_attribute("#so", "aria-pressed") != antes, "5a. «Veu i sons» toggles")
            page.locator("#so").click()
            gira(page, ENRERE)
            eines(page)
            page.wait_for_selector("#video:not([disabled])", timeout=10000)
            page.locator("#video").click()
            # the panel closes while recording; the link waits in «He acabat»
            page.wait_for_selector("#baixa:not([hidden])", state="attached", timeout=180000)
            eines(page)
            with page.expect_download() as d:
                page.locator("#baixa").click()
            check(d.value.suggested_filename.startswith("el-meu-conte."), "5b. the video is recorded and offered")
            ctx.close()

            # 4. a Classroom hand-in link replays the pages
            ctx = br.new_context(viewport={"width": 1280, "height": 860})
            page = ctx.new_page()
            watch(page)
            q = urllib.parse.urlencode([("pagina", "El drac vola per sobre del castell."), ("pagina", "El gat salta.")])
            page.goto(url + ESC + "?moviment=ple&" + q)
            espera_actor(page, "drac")
            # two pages: the book's forward arrow leads to the next one, not a new one
            check("drac" in page.input_value("#text")
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina següent",
                  "4. a Classroom link writes the pages back and plays them")
            ctx.close()

            # 6. phone
            ctx = br.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            watch(page)
            page.goto(url + ESC + "?moviment=ple")
            page.wait_for_selector("#text")
            page.locator("#text").tap()
            page.keyboard.type("El drac vola per sobre del castell. ", delay=8)
            espera_actor(page, "drac")
            hscroll = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            check(not hscroll, "6a. 375 px: no horizontal scroll")
            petits = page.evaluate("""() => ['button.passa.enrere', 'button.passa.endavant', '#obre-eines'].map((s) => [s, document.querySelector(s)])
              .filter(([, e]) => e && e.offsetParent).map(([s, e]) => [s, e.getBoundingClientRect()])
              .filter(([, r]) => r.height < 44 || r.width < 44).map(([s, r]) => `${s} ${Math.round(r.width)}x${Math.round(r.height)}`)""")
            check(not petits, f"6b. 375 px: touch targets >= 44 px {petits}")
            shot(page, "6-mobil.png")
            ctx.close()
            br.close()
            check(not errors, f"no console/page errors and no 4xx/5xx {errors[:5]}")
    finally:
        if srv:
            srv.terminate()
    print("PASS" if not fails else f"{len(fails)} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
