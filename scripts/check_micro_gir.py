"""One tap on the reader's mic right after a page turn always starts recording (#350), desktop and touch.

  python scripts/check_micro_gir.py [--port 8035] [--chromium /path/to/chrome]

Starts the backend on mock models, opens Llegir («El drac petit») in Chromium with its fake microphone (no device,
nothing saved, no network), reads page 1 by voice (each attempt replayed with the expected text), turns the page and taps ONCE where the mic was
before the turn, at several delays (while the boy walks, while the leaf curls, after it lands). Checks:
  1. the mic never moves: the status line under it («Molt bé!» → «Toca o prem Espai» → «T'escolto…») used to
     resize its column and slide the button ~30 px away from the finger as the leaf landed;
  2. that single tap starts recording (aria-pressed=true).
Exits 1 with a FAIL line per regression. Needs the dev-only Playwright package and its Chromium.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
DELAYS_MS = (0, 500, 1000, 1500, 2500)
# layout box without the :hover/:active lift (a transform, not a move)
RECT = """(() => { const b = document.getElementById('llegeix'), t = b.style.cssText;
  b.style.transition = 'none'; b.style.transform = 'none'; const r = b.getBoundingClientRect(); b.style.cssText = t;
  return [r.x, r.y, r.width, r.height]; })()"""


def spoken_as(tale, request, url):
    """Replay each recorded attempt with the expected sentence in the HTTP `text` field (the mock ASR always hears
    sentence 1), so the fake microphone reads page 1 through the real endpoint (the reader is voice-only since #274)."""
    def handler(route):
        body = route.request.post_data_buffer or b""
        field = lambda name: re.search(rb'name="%s"\r\n\r\n([^\r]*)' % name.encode(), body)
        frase = int(field("frase").group(1))
        form = {"conte": "drac-petit", "frase": str(frase), "text": tale["frases"][frase]["text"]}
        if field("durada_ms"):
            form["durada_ms"] = field("durada_ms").group(1).decode()
        real = request.post(url + "/api/llegir/intent", multipart=form)
        route.fulfill(status=real.status, content_type="application/json", body=real.body())
    return handler


def read_first_page(page) -> None:
    nav = page.locator(".llibre-nav .passa.endavant")
    for _ in range(12):
        if nav.is_enabled():
            return
        page.locator("#llegeix[aria-pressed=false]:enabled").wait_for()
        with page.expect_response(lambda r: "/api/llegir/intent" in r.url and r.request.method == "POST"):
            page.locator("#llegeix").click()
            page.locator("#llegeix[aria-pressed=true]").wait_for()
            page.wait_for_timeout(600)
            page.locator("#llegeix").click()
        page.locator("#llegeix[aria-pressed=false]").wait_for()
        page.wait_for_timeout(200)
    raise AssertionError("page 1 never unlocked the next-page arrow")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8035)
    ap.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
    a = ap.parse_args()
    url = f"http://127.0.0.1:{a.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0", **{f"{k}_PROVIDER": "mock" for k in ("ASR", "LLM", "MT", "TTS")}}
    srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
                           cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        tale = json.load(urllib.request.urlopen(url + "/api/llegir/contes/drac-petit"))
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=a.chromium, args=FAKE_MIC)
            for mobile in (False, True):
                kind = "touch 375px" if mobile else "desktop"
                for delay in DELAYS_MS:
                    size = {"width": 375, "height": 812} if mobile else {"width": 1280, "height": 800}
                    ctx = br.new_context(viewport=size, is_mobile=mobile, has_touch=mobile, permissions=["microphone"])
                    ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
                    page = ctx.new_page()
                    page.route("**/api/llegir/intent", spoken_as(tale, ctx.request, url))
                    errors: list[str] = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    try:
                        page.goto(url + "/static/llegir/index.html?conte=drac-petit")
                        page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                        read_first_page(page)
                        before = page.evaluate(RECT)
                        x, y = before[0] + before[2] / 2, before[1] + before[3] / 2
                        page.locator(".llibre-nav .passa.endavant").click()
                        if delay:
                            page.wait_for_timeout(delay)
                        (page.touchscreen.tap if mobile else page.mouse.click)(x, y)
                        recording = False
                        for _ in range(40):  # poll from Python: getUserMedia may wait for a rendering frame
                            page.wait_for_timeout(100)
                            if page.get_attribute("#llegeix", "aria-pressed") == "true":
                                recording = True
                                break
                        page.wait_for_timeout(2500 if delay < 1500 else 300)  # let the turn finish before comparing
                        after = page.evaluate(RECT)
                        moved = max(abs(p - q) for p, q in zip(before, after))
                        check(moved < 1, f"{kind}, tap {delay} ms after the turn: mic stays put (moved {moved:.1f}px)")
                        check(recording, f"{kind}, tap {delay} ms after the turn: one tap starts recording")
                        check(not errors, f"{kind}, tap {delay} ms after the turn: no page errors {errors[:2]}")
                    finally:
                        ctx.close()
            br.close()
    finally:
        srv.terminate()
    print("ALL OK" if not fails else f"{len(fails)} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
