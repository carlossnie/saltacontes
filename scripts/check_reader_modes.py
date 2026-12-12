"""Reader modes check (375 px, touch, offline): ordinary guided reading after pronunciation practice, same session.

  python scripts/check_reader_modes.py [--url http://127.0.0.1:8023] [--port 8023] [--out DIR]

Starts the backend on mock models (unless --url is given), opens the real Llegir page as a 375x812 touch phone with
Chromium's fake microphone (no device, no audio saved, no gateway) and mocks `/segueix`, `/intent`, `/practica`
with deterministic replies built from the words on screen. One page load, no reload, so state must reset by itself:
  1. «Pràctica de pronunciació» on: a held read ends in a misread; tapping the amber word opens the practice panel and a
     held word recording is answered;
  2. practice off (checkbox): the panel is gone;
  3. ordinary guided reading again: no stale panel or marks, exactly one initial target, greens that stay put through
     a shorter preview, no premature amber while reading, and on release the missed words get the amber wavy
     underline and the «paraules ambre» prompt.
Exits 1 with a FAIL line per regression. Does not replace the team trials (#16).
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
MARKS = "span.ok, span.aprox, span.incorrecta, span.falta, span.escolta"


def reply(route, body: dict) -> None:
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8023)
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

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    def shot(page, name: str) -> None:
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(a.out) / name))

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=FAKE_MIC)
            ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                                 has_touch=True, permissions=["microphone"], bypass_csp=True)
            ctx.add_init_script("if(!sessionStorage.getItem('init')){sessionStorage.setItem('init','1');"
                                "localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');"
                                "localStorage.removeItem('practica_pronunciacio');}")
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            st = {"mode": "practice", "previews": 0}

            def words() -> list[str]:
                return page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.dataset.text)")

            def classes() -> list[str]:
                return page.evaluate("[...document.querySelectorAll('#frase span')].map(s => s.className)")

            def preview(route):
                ws = words()
                st["previews"] += 1
                n = len(ws)
                # 1st preview: two confirmed words. Later ones are SHORTER (only the first word) and call the rest
                # «falta» to prove a live preview never shows amber and never un-greens a confirmed word.
                ok_n = 2 if st["previews"] == 1 else 1
                reply(route, {"paraules": [{"text": w, "estat": "ok" if k < ok_n else ("pendent" if k == ok_n else "falta")}
                                           for k, w in enumerate(ws)],
                              "actual": min(ok_n, n - 1), "acabada": False, "encerts": ok_n, "total": n,
                              "llegida": False, "sentit": ""})

            def final(route):
                ws = words()
                n = len(ws)
                body = {"paraules": [{"text": w, "estat": "ok" if k == 0 else "falta"} for k, w in enumerate(ws)],
                        "encerts": 1, "total": n, "llegida": False, "assistida": False, "sentit": "xx",
                        "ppm": None, "escena": None}
                if st["mode"] == "practice":
                    cls = [{"text": ws[0], "categoria": "correcta", "estat_visual": "ok", "incert": False},
                           {"text": ws[1], "categoria": "substituida", "estat_visual": "incorrecta", "incert": False}]
                    cls += [{"text": w, "categoria": "pendent", "estat_visual": "pendent", "incert": False} for w in ws[2:]]
                    body["classificacio"] = cls
                reply(route, body)

            def practica(route):
                reply(route, {"missatge": "Gairebé! Prova-ho un altre cop.", "corregida": False})

            page.route("**/api/llegir/segueix", preview)
            page.route("**/api/llegir/intent", final)
            page.route("**/api/llegir/practica", practica)
            page.goto(url + "/static/llegir/index.html?conte=drac-petit")
            page.wait_for_selector("#frase span")
            page.wait_for_timeout(500)
            check(len(words()) >= 4, f"reader: sentence has enough words ({len(words())})")

            def touch(sel: str, kind: str) -> None:
                page.locator(sel).scroll_into_view_if_needed()
                b = page.locator(sel).bounding_box()
                pt = [{"x": b["x"] + b["width"] / 2, "y": b["y"] + b["height"] / 2}] if kind == "touchStart" else []
                cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": pt})

            def pressed(sel: str) -> bool:
                return page.get_attribute(sel, "aria-pressed") == "true"

            # 1) practice mode: misread, then the word practice panel
            page.locator("#obre-opcions").tap()
            page.locator("#pronunciacio").check()
            page.keyboard.press("Escape")
            st["mode"] = "practice"
            touch("#llegeix", "touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            page.wait_for_timeout(2200)
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("#llegeix", "touchEnd")
            page.wait_for_function("document.querySelector('#frase span.incorrecta')", timeout=5000)
            check(page.evaluate("document.querySelectorAll('#frase span.incorrecta').length") == 1,
                  "practice: the misread word is marked (amber)")
            page.locator("#frase span.incorrecta").tap()
            page.wait_for_function("!document.getElementById('practica-paraula').hidden", timeout=3000)
            check(True, "practice: tapping the amber word opens the practice panel")
            page.wait_for_function("!document.getElementById('practica-grava').disabled", timeout=3000)
            touch("#practica-grava", "touchStart")
            page.wait_for_function("document.getElementById('practica-grava').getAttribute('aria-pressed') === 'true'", timeout=8000)
            page.wait_for_timeout(2200)
            with page.expect_response("**/api/llegir/practica", timeout=10000):
                touch("#practica-grava", "touchEnd")
            page.wait_for_function("document.getElementById('practica-msg').textContent.includes('Gairebé')", timeout=5000)
            check(True, "practice: held word recording answered")
            shot(page, "modes-1-practice.png")

            # 2) leave practice
            page.locator("#obre-opcions").tap()
            page.locator("#pronunciacio").uncheck()
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            check(page.evaluate("document.getElementById('practica-paraula').hidden"), "leave practice: panel closed")

            # 3) ordinary guided reading, same session
            st["mode"] = "ordinary"
            st["previews"] = 0
            touch("#llegeix", "touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            cls = classes()
            check(page.evaluate("document.getElementById('practica-paraula').hidden"), "restart: no stale practice panel")
            check(page.evaluate(f"document.querySelectorAll('{MARKS}').length") == 0,
                  f"restart: no stale marks from the practice attempt ({cls})")
            check(page.evaluate("document.querySelectorAll('#frase span.actual').length") == 1
                  and page.evaluate("document.querySelector('#frase span.actual').dataset.idx") == "0",
                  "restart: exactly one target, on the first word")
            check(not page.evaluate("document.getElementById('frase').classList.contains('mode-pronunciacio')"),
                  "restart: practice styling is off")
            shot(page, "modes-2-restart.png")

            # live previews: greens confirmed by the 1st preview survive the shorter 2nd one
            page.wait_for_function("document.querySelectorAll('#frase span.ok').length >= 2", timeout=10000)
            first = classes()
            waited = 0
            while st["previews"] < 2 and waited < 9000 and pressed("#llegeix"):
                page.wait_for_timeout(250)
                waited += 250
            check(st["previews"] >= 2, f"setup: a shorter second preview arrived ({st['previews']})")
            page.wait_for_timeout(500)
            live = classes()
            check(all(("ok" in c.split()) for c in live[:2]), f"live: confirmed greens stay through a shorter preview ({live[:3]})")
            check(page.evaluate("document.querySelectorAll('#frase span.actual').length") == 1,
                  "live: still exactly one target")
            check(page.evaluate("document.querySelectorAll('#frase span.falta, #frase span.escolta, "
                                "#frase span.incorrecta, #frase span.aprox').length") == 0,
                  f"live: no premature amber or practice marks ({live})")
            check(first[:2] == live[:2], "live: first two words unchanged since the first preview")
            shot(page, "modes-3-live.png")

            # release -> final misread
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("#llegeix", "touchEnd")
            page.wait_for_function("document.querySelector('#frase span.falta')", timeout=5000)
            amber = page.evaluate("""() => { const s = document.querySelector('#frase span.falta');
                return getComputedStyle(s).textDecorationLine + ' ' + getComputedStyle(s).textDecorationStyle; }""")
            check("underline" in amber and "wavy" in amber, f"final: missed words underlined amber wavy ({amber.strip()})")
            check("paraules ambre" in page.locator("#missatge").inner_text(), "final: «paraules ambre» prompt shown")
            check(page.evaluate("document.querySelectorAll('#frase span.incorrecta, #frase span.aprox').length") == 0
                  and page.evaluate("document.getElementById('practica-paraula').hidden"),
                  "final: no practice marks or panel")
            shot(page, "modes-4-final.png")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader modes: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
