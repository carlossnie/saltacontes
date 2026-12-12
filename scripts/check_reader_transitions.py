"""Offline mobile regression: listen -> free -> guided, without reloading (#183).

Run: python scripts/check_reader_transitions.py [--port 8024]
Requires Playwright and its Chromium (development only). The fake microphone is
never saved; scripted transcripts use the real live alignment. This does not
replace the human reading trials (#16).
"""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

sys.path.insert(0, str(ROOT / "backend"))
from app.domain.alineacio import segueix  # noqa: E402

SNAP = """() => {
  const s = [...document.querySelectorAll('#frase span')];
  return {words: s.map(e => e.dataset.text),
          green: s.map((e, i) => e.classList.contains('ok') ? i : -1).filter(i => i >= 0),
          amber: s.map((e, i) => e.classList.contains('falta') || e.classList.contains('escolta') ? i : -1).filter(i => i >= 0),
          actual: s.map((e, i) => e.classList.contains('actual') ? i : -1).filter(i => i >= 0)};
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8024)
    args = ap.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    # Refuse an occupied port instead of silently testing somebody else's server.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", args.port))
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
    for provider in ("ASR", "LLM", "MT", "TTS"):
        env[f"{provider}_PROVIDER"] = "mock"
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                               "--port", str(args.port)], cwd=ROOT / "backend", env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        print(("ok   " if condition else "FAIL ") + message, flush=True)
        if not condition:
            failures.append(message)

    try:
        wait_up(url)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            ctx = browser.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, permissions=["microphone"], bypass_csp=True)
            ctx.add_init_script("localStorage.setItem('alumne','Aya'); localStorage.setItem('classe','4A');"
                                "localStorage.removeItem('practica_pronunciacio');")
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            transcripts = ["Una i", "Una vegada era un", "Una"]
            before = []

            def preview(route):
                before.append(page.evaluate(SNAP))
                transcript = transcripts[min(len(before) - 1, len(transcripts) - 1)]
                expected = page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.dataset.text).join(' ')")
                route.fulfill(status=200, json={**segueix(expected, transcript), "sentit": transcript})

            def final(route):
                words = page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.dataset.text)")
                route.fulfill(status=200, json={
                    "paraules": [{"text": w, "estat": "ok" if i < 2 else "falta"} for i, w in enumerate(words)],
                    "encerts": 2, "total": len(words), "llegida": False, "assistida": False,
                    "sentit": "Una vegada", "ppm": None, "escena": None})

            page.route("**/api/llegir/segueix", preview)
            page.route("**/api/llegir/intent", final)
            page.goto(url + "/static/llegir/biblioteca.html")
            page.get_by_role("link", name="La princesa i el pèsol", exact=False).first.tap()
            page.wait_for_selector("#frase span")
            page.locator("#escolta").tap()
            page.wait_for_function("document.querySelector('#escolta').getAttribute('aria-pressed') === 'true'")
            page.wait_for_function("document.querySelector('#missatge').textContent.includes('Ara llegeix-ho tu')", timeout=60000)
            check(True, "listen mode completed the page")
            page.locator("#obre-opcions").tap()
            page.locator("#lliure").check()
            page.keyboard.press("Escape")
            free = page.evaluate(SNAP)
            check(len(free["words"]) > 0 and not free["amber"], f"free mode has no amber marks: {free['amber']}")
            page.locator("#obre-opcions").tap()
            page.locator("#lliure").uncheck()
            page.keyboard.press("Escape")
            page.locator("#llegeix").scroll_into_view_if_needed()
            box = page.locator("#llegeix").bounding_box()
            point = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}

            def touch(kind):
                cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [point] if kind == "touchStart" else []})

            touch("touchStart")
            page.wait_for_function("document.querySelector('#llegeix').getAttribute('aria-pressed') === 'true'")
            ready = page.evaluate(SNAP)
            check(ready["actual"] == [0] and not ready["green"] and not ready["amber"], f"guided ready: {ready}")
            for _ in range(100):
                if len(before) >= 3:
                    break
                page.wait_for_timeout(200)
            check(len(before) >= 3, f"three live previews received: {len(before)}")
            if len(before) >= 3:
                first, longer = before[1], before[2]
                check(first["green"] == [0] and first["actual"] == [1] and not first["amber"],
                      f"'Una i' stays at the first gap, without skipped amber: {first}")
                check(longer["green"] == [0, 1, 2, 3] and longer["actual"] == [4] and not longer["amber"],
                      f"longer preview confirms the prefix: {longer}")
                page.wait_for_timeout(500)
                shorter = page.evaluate(SNAP)
                check(shorter["green"] == longer["green"] and shorter["actual"] == longer["actual"] and not shorter["amber"],
                      f"shorter preview preserves greens and cursor: {shorter}")
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("touchEnd")
            page.wait_for_selector("#frase span.falta", timeout=5000)
            end = page.evaluate(SNAP)
            style = page.locator("#frase span.falta").first.evaluate(
                "e => getComputedStyle(e).textDecorationLine + ' ' + getComputedStyle(e).textDecorationStyle")
            check(end["green"] == [0, 1] and bool(end["amber"]) and "underline" in style and "wavy" in style
                  and "paraules ambre" in page.locator("#missatge").inner_text(),
                  f"final scoring applies missed-word underline and the amber-word prompt: {end}, {style}")
            browser.close()
    except Exception as exc:
        check(False, f"check could not complete: {type(exc).__name__}: {exc}")
    finally:
        server.terminate()
        server.wait(timeout=5)
    if failures:
        print("Reproduce: open La princesa i el pèsol, listen, enable then disable Lectura lliure, "
              "hold guided reading and supply previews 'Una i', 'Una vegada era un', 'Una', then release.")
    print("reader transitions: " + ("FAILED" if failures else "all checks passed"))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
