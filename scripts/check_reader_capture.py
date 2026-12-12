"""Reader capture check (375 px, touch, offline): the real Llegir page with a synthetic microphone.

  python scripts/check_reader_capture.py [--url http://127.0.0.1:8019] [--port 8019] [--out DIR]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with Chromium's
fake microphone (no real device, no audio saved, no gateway) and answers `/api/llegir/segueix` and `/intent` with
deterministic replies built from the words on screen. Checks, holding «Mantén premut i llegeix» with a finger:
  1. a held press moves the highlighted word (`.actual`) BEFORE release;
  2. a final misread shows the amber mark (wavy underline) and the «paraules ambre» prompt;
  3. a preview answer arriving late cannot overwrite that final feedback.
Exits 1 with a FAIL line per regression. Does not replace the team trials (#16).
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]


def words(page) -> list[str]:
    return page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim())")


def reply(route, body: dict) -> None:
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8019)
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
            ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            state = {"mode": "live", "previews": 0, "finals": 0}
            late = threading.Event()  # released by the test to let a held preview answer through
            held: list = []

            def preview(route):
                ws = words(page)
                state["previews"] += 1
                if state["mode"] == "late":  # hold the answer; it will say «all read, no misread»
                    held.append((route, ws))
                    return
                n = len(ws)
                reply(route, {"paraules": [{"text": w, "estat": "ok" if k < 1 else "pendent"} for k, w in enumerate(ws)],
                              "actual": 1 if n > 1 else 0, "acabada": False, "encerts": 1, "total": n,
                              "llegida": False, "sentit": ""})

            def final(route):
                ws = words(page)
                state["finals"] += 1
                n = len(ws)
                reply(route, {"paraules": [{"text": w, "estat": "ok" if k == 0 else "falta"} for k, w in enumerate(ws)],
                              "encerts": 1, "total": n, "llegida": False, "assistida": False, "sentit": "xx",
                              "ppm": None, "escena": None})

            page.route("**/api/llegir/segueix", preview)
            page.route("**/api/llegir/intent", final)
            page.goto(url + "/static/llegir/biblioteca.html")
            page.wait_for_selector("#graella a.tapa")
            page.get_by_role("link", name="El drac petit", exact=False).tap()
            page.wait_for_selector("#frase span")
            page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=8000)
            page.wait_for_timeout(600)
            ws = words(page)
            check(len(ws) >= 3, f"reader: sentence has enough words to follow ({len(ws)})")
            box = page.locator("#llegeix").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

            def touch(kind: str) -> None:
                cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

            def actual_index() -> int:
                return page.evaluate("[...document.querySelectorAll('#frase span')].findIndex(s => s.classList.contains('actual'))")

            # 1) live follow: the highlight moves while the finger is still down
            touch("touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            try:
                page.wait_for_function("document.querySelector('#frase span.actual') && "
                                       "[...document.querySelectorAll('#frase span')].findIndex(s => s.classList.contains('actual')) === 1",
                                       timeout=6000)
            except Exception:
                pass
            held_down = page.get_attribute("#llegeix", "aria-pressed") == "true"
            check(held_down and actual_index() == 1 and state["finals"] == 0,
                  "held press: highlighted word advanced to word 2 before release")
            shot(page, "capture-1-live.png")

            # 2) release -> final misread: amber mark + «paraules ambre»
            state["mode"] = "late"
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("touchEnd")
            page.wait_for_function("document.querySelector('#frase span.falta')", timeout=5000)
            amber = page.evaluate("""() => { const s = document.querySelector('#frase span.falta');
                return s ? getComputedStyle(s).textDecorationLine + ' ' + getComputedStyle(s).textDecorationStyle : ''; }""")
            check("underline" in amber and "wavy" in amber, f"final misread: amber wavy mark on missed words ({amber.strip()})")
            check("paraules ambre" in page.locator("#missatge").inner_text(), "final misread: «paraules ambre» prompt shown")
            shot(page, "capture-2-final.png")

            # 3) a delayed preview must not overwrite the final feedback
            if not held:  # hold was too short for a preview to be in flight: start a new press and release at once
                touch("touchStart")
                page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
                page.wait_for_timeout(2200)
                with page.expect_response("**/api/llegir/intent", timeout=10000):
                    touch("touchEnd")
                page.wait_for_function("document.querySelector('#frase span.falta')", timeout=5000)
            check(bool(held), "setup: a preview request was still in flight at release")
            for route, w in held:
                try:
                    reply(route, {"paraules": [{"text": t, "estat": "ok"} for t in w], "actual": 0, "acabada": True,
                                  "encerts": len(w), "total": len(w), "llegida": True, "sentit": ""})
                except Exception:
                    pass  # the browser already dropped the request: also fine
            page.wait_for_timeout(700)
            still = page.evaluate("document.querySelectorAll('#frase span.falta').length")
            check(still > 0 and "paraules ambre" in page.locator("#missatge").inner_text(),
                  "late preview: final amber mark and «paraules ambre» survive")
            shot(page, "capture-3-after-late-preview.png")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader capture: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
