"""Escriure browser check (Saturday demo flow + 375 px phone), mock providers, no network.

  python scripts/check_escriure_browser.py [--url http://127.0.0.1:8024] [--port 8024] [--out DIR]

Starts the backend on mock models (unless --url is given) and drives the real Escriure page with Chromium:
  1. «El drac vola per sobre del castell.» puts the dragon and the castle on the stage;
  2. «Hi havia un unicorn.» adds the unicorn sticker;
  3. «Pàgina nova», Enrere/Següent replay, editing an earlier sentence, a rude word (no crash, nothing red);
  4. the Classroom share link format (`?pagina=…`) replays the shared pages;
  5. «🔊 Veu i sons» toggles and «🎬 He acabat: fes-ne un vídeo» is wired;
  6. 375 px touch phone: no horizontal overflow, touch targets >= 40 px.
Every step must give zero console errors, page errors and 4xx/5xx responses. Exits 1 with a FAIL line per regression.
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, no_hscroll, wait_up  # noqa: E402

DRAC = "El drac vola per sobre del castell."
UNICORN = "Hi havia un unicorn."
ACTORS = "#escenari [data-id], #escenari .actor, #escenari svg g[data-part]"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8024)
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
    fails: list[str] = []
    problems: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    def clean(what: str) -> None:
        check(not problems, f"{what}: no console errors, page errors or 4xx/5xx" + (f" {problems}" if problems else ""))
        problems.clear()

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch()

            def new_page(mobile: bool):
                ctx = br.new_context(viewport={"width": 375 if mobile else 1100, "height": 812 if mobile else 800},
                                     is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1, bypass_csp=True)
                ctx.add_init_script("if(!sessionStorage.getItem('init')){sessionStorage.setItem('init','1');"
                                    "localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');}")
                p = ctx.new_page()
                p.on("console", lambda m: m.type == "error" and problems.append(f"console: {m.text}"))
                p.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
                p.on("response", lambda r: r.status >= 400 and problems.append(f"{r.status} {r.url}"))
                return p

            def shot(p, name: str) -> None:
                if a.out:
                    Path(a.out).mkdir(parents=True, exist_ok=True)
                    p.screenshot(path=str(Path(a.out) / name))

            def write(p, text: str) -> None:
                """Types like a child and waits for the scenes call that answers it."""
                with p.expect_response("**/api/escriure/escenes", timeout=10000):
                    p.locator("#text").press_sequentially(text, delay=5)
                p.wait_for_function("document.getElementById('pensant').textContent === ''", timeout=10000)
                p.wait_for_timeout(1500)

            def on_stage(p, needle: str, wait: int = 8000) -> bool:
                """The engine queues sentences, so a new sticker may appear a few seconds after the answer."""
                try:
                    p.wait_for_function("(n) => document.getElementById('escenari').innerHTML.includes(n)", arg=needle, timeout=wait)
                    return True
                except Exception:
                    return False

            # 1-3) the demo flow on a desktop page
            p = new_page(False)
            p.goto(url + "/static/escriure/index.html")
            p.wait_for_selector("#text")
            check(p.is_disabled("#video"), "video button starts disabled (nothing to record yet)")
            write(p, DRAC)
            check(on_stage(p, "🐉") or on_stage(p, "drac") or p.locator("#escenari svg").count() > 0,
                  "1: the dragon sentence draws a stage")
            html = p.evaluate("document.getElementById('escenari').innerHTML")
            check("castell" in html.lower() or "🏰" in html or html.count("data-part") >= 2,
                  "1: dragon and castle are both on the stage")
            check(p.locator("#missatge").inner_text() == "", "1: nothing «no sé animar» for the demo sentence")
            shot(p, "escriure-1-drac.png")
            clean("1")
            write(p, " " + UNICORN)
            check(on_stage(p, "🦄"), "2: the unicorn sticker is on the stage")
            check(p.locator("#classroom").is_visible(), "2: «Lliura a Classroom» appears")
            check(p.is_enabled("#video"), "2: video button enabled once a scene exists")
            shot(p, "escriure-2-unicorn.png")
            clean("2")

            # 3) pages
            p.click("#nova")
            check("Pàgina 2 de 2" in p.inner_text("#numero"), "3: Pàgina nova opens page 2")
            check(p.input_value("#text") == "" and p.locator("#escenari").inner_html() == "", "3: page 2 is blank")
            p.click("#nova")  # empty page: refused kindly
            check("almenys una frase" in p.inner_text("#missatge") and "de 2" in p.inner_text("#numero"),
                  "3: an empty page cannot be passed")
            write(p, "El gat dorm.")
            p.click("#enrere")
            check(p.input_value("#text").startswith(DRAC) and on_stage(p, "🦄"),
                  "3: Enrere shows page 1 and replays its scene")
            check(p.inner_text("#nova") == "Següent ▶", "3: button reads «Següent»")
            p.click("#nova")
            check("Pàgina 2 de 2" in p.inner_text("#numero") and p.input_value("#text").startswith("El gat"),
                  "3: Següent returns to page 2")
            p.click("#enrere")
            p.wait_for_timeout(300)
            # edit the earlier sentence: the scene is rebuilt from it
            p.evaluate("document.getElementById('text').value = ''")
            p.locator("#text").click()
            with p.expect_response("**/api/escriure/escenes", timeout=10000):
                p.locator("#text").press_sequentially("El gos corre. ", delay=5)
            p.wait_for_timeout(1500)
            check(on_stage(p, "gos") and not p.evaluate("document.getElementById('escenari').innerHTML.includes('🦄')"),
                  "3: editing page 1 rebuilds its scene (no unicorn left)")
            clean("3 pages")
            # rude word: no crash, no red/score, the page keeps working
            p.click("#nova")
            p.locator("#text").click()
            p.locator("#text").press_sequentially("Collons. ", delay=5)
            p.wait_for_timeout(1500)
            check(p.is_enabled("#text") and p.inner_text("#pensant") == "", "3: rude word leaves the page usable")
            check("✗" not in p.inner_text("main") and "❌" not in p.inner_text("main"), "3: no red cross shown to the child")
            clean("3 rude word")
            p.close()

            # 4) Classroom share link
            q = urlencode([("pagina", DRAC + " " + UNICORN), ("pagina", "El gat dorm.")])
            p = new_page(False)
            p.goto(f"{url}/static/escriure/index.html?{q}")
            p.wait_for_function("document.getElementById('escenari').innerHTML.includes('🦄')", timeout=10000)
            p.wait_for_timeout(1000)
            check(p.input_value("#text").startswith(DRAC), "4: the shared page 1 is written again")
            check("Pàgina 1 de 2" in p.inner_text("#numero"), "4: the shared story has 2 pages")
            p.click("#nova")
            p.wait_for_function("document.getElementById('escenari').innerHTML.length > 0", timeout=10000)
            check(p.input_value("#text").startswith("El gat"), "4: shared page 2 replays too")
            clean("4")

            # 5) sound toggle and video control
            check(p.get_attribute("#so", "aria-pressed") == "true" and "Veu i sons" in p.inner_text("#so"),
                  "5: «🔊 Veu i sons» is on by default")
            p.click("#so")
            check(p.get_attribute("#so", "aria-pressed") == "false", "5: the toggle mutes")
            p.reload()
            p.wait_for_selector("#so")
            check(p.get_attribute("#so", "aria-pressed") == "false", "5: the choice survives a reload")
            p.click("#so")
            check(p.get_attribute("#so", "aria-pressed") == "true", "5: the toggle unmutes")
            check("fes-ne un vídeo" in p.inner_text("#video"), "5: «He acabat: fes-ne un vídeo» is present")
            p.wait_for_timeout(1000)
            if p.is_enabled("#video"):
                p.click("#video")
                p.wait_for_function("document.getElementById('gravant').textContent !== ''", timeout=5000)
                p.wait_for_function("!document.body.classList.contains('gravant')", timeout=60000)
                txt = p.inner_text("#gravant")
                check("Ja està" in txt or "no pot" in txt or "No he pogut" in txt, f"5: the video control answers ({txt!r})")
            else:
                check(False, "5: video button enabled after a shared story")
            clean("5")
            p.close()

            # 6) 375 px touch phone
            p = new_page(True)
            p.goto(url + "/static/escriure/index.html")
            p.wait_for_selector("#text")
            check(no_hscroll(p), "6: no horizontal overflow on load")
            p.locator("#text").tap()
            write(p, DRAC)
            check(no_hscroll(p), "6: no horizontal overflow with a scene and the Classroom button")
            shot(p, "escriure-6-mobil.png")
            for sel in ("#text", "#enrere", "#nova", "#so", "#video"):
                b = p.locator(sel).bounding_box()
                check(b is not None and b["height"] >= 40 and b["width"] >= 40 and b["x"] >= 0 and b["x"] + b["width"] <= 375,
                      f"6: {sel} is a usable touch target inside the screen ({b and (round(b['width']), round(b['height']))})")
            p.locator("#nova").tap()
            check("Pàgina 2 de 2" in p.inner_text("#numero"), "6: tap «Pàgina nova»")
            check(no_hscroll(p), "6: no horizontal overflow on page 2")
            clean("6")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("escriure browser: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
