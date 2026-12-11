"""Phone check (375 px, touch): screenshots of home, library and reader, and real touch events.

  python scripts/mobil.py [--out docs/captures/mobil] [--url http://127.0.0.1:8018]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with a fake
microphone, saves screenshots and checks: no horizontal scroll, tapping a word asks for a hint, holding
«Mantén premut i llegeix» with a finger records and sends the attempt on release. Exits 1 if a check fails.
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def wait_up(url: str, secs: float = 20) -> None:
    end = time.time() + secs
    while time.time() < end:
        try:
            urllib.request.urlopen(url + "/api/estat", timeout=1)
            return
        except Exception:
            time.sleep(0.3)
    raise SystemExit(f"server not answering at {url}")


def no_hscroll(page) -> bool:
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "captures" / "mobil"))
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8018)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    srv = None
    url = a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "PORT": str(a.port)}
        for k in ("ASR", "LLM", "MT", "TTS"):
            env[f"{k}_PROVIDER"] = "mock"
        srv = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "serve.py")], cwd=ROOT, env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                                 has_touch=True, permissions=["microphone"])
            ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
            page = ctx.new_page()

            page.goto(url + "/")
            page.wait_for_load_state("networkidle")
            page.screenshot(path=str(out / "1-inici.png"), full_page=True)
            check(no_hscroll(page), "home: no horizontal scroll")

            page.goto(url + "/static/llegir/biblioteca.html")
            page.wait_for_selector(".llibre")
            page.screenshot(path=str(out / "2-biblioteca.png"), full_page=True)
            check(no_hscroll(page), "library: no horizontal scroll")
            page.locator(".llibre").first.tap()

            page.wait_for_url("**/llegir/index.html?conte=*")
            page.wait_for_selector("#frase span")
            page.wait_for_timeout(600)
            page.screenshot(path=str(out / "3-lector.png"), full_page=True)
            check(no_hscroll(page), "reader: no horizontal scroll")
            box = page.locator("#llegeix").bounding_box()
            check(box is not None and box["height"] >= 44, "reader: hold button is a big touch target (>= 44 px)")

            page.locator("#frase span").nth(1).tap()
            page.wait_for_selector("#missatge .bombolla", timeout=5000)
            check(page.locator("#missatge .bombolla").count() == 1, "tap a word: hint bubble shown")
            page.screenshot(path=str(out / "4-lector-pista.png"), full_page=True)

            # Hold with a finger (raw CDP touch events: touchstart, 2.5 s down, touchend)
            cdp = ctx.new_cdp_session(page)
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            with page.expect_request("**/api/llegir/intent", timeout=10000) as req:
                cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
                page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'")
                page.wait_for_timeout(2500)
                page.screenshot(path=str(out / "5-lector-gravant.png"))
                cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            check(req.value.method == "POST", "hold to read: attempt sent on release")
            check(page.get_attribute("#llegeix", "aria-pressed") == "false", "hold to read: button released")
            page.wait_for_timeout(800)
            page.screenshot(path=str(out / "6-lector-resultat.png"), full_page=True)
            br.close()
    finally:
        if srv:
            srv.terminate()
    print(f"screenshots in {out}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
