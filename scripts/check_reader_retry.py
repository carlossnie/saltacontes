"""Reader retry check (375 px, touch, offline): a late preview of attempt A must not touch attempt B.

  python scripts/check_reader_retry.py [--url http://127.0.0.1:8021] [--port 8021] [--out DIR]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with Chromium's
fake microphone (no real device, no audio saved, no gateway). `/api/llegir/segueix` and `/intent` are answered with
deterministic replies built from the words on screen. Holding «Mantén premut i llegeix»:
  1. attempt A: its first preview is HELD (never answered); A is released and its final answer arrives;
  2. attempt B on the same sentence starts at the first target (no greens, no amber, cursor on word 1);
  3. the stale A preview (claiming «everything read») is released AFTER B began: cursor and greens do not change
     (the browser may also have cancelled it: accepted);
  4. a fresh B preview advances normally (word 1 green, cursor on word 2);
  5. B's final answer wins (amber mark on missed words, «paraules ambre»).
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
SNAP = """() => { const s = [...document.querySelectorAll('#frase span')];
  const has = (e, c) => e.classList.contains(c);
  return {ok: s.filter(e => has(e, 'ok') || has(e, 'aprox')).length,
          amber: s.filter(e => has(e, 'falta') || has(e, 'escolta')).length,
          actual: s.findIndex(e => has(e, 'actual'))}; }"""


def words(page) -> list[str]:
    return page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim())")


def reply(route, body: dict) -> None:
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8021)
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
            state = {"mode": "hold"}  # hold: park every preview; live: answer «word 1 read»
            held: dict[str, list] = {"A": [], "B": []}
            who = {"now": "A"}

            def preview(route):
                ws = words(page)
                if state["mode"] == "hold":
                    held[who["now"]].append((route, ws))
                    return
                n = len(ws)
                reply(route, {"paraules": [{"text": w, "estat": "ok" if k < 1 else "pendent"} for k, w in enumerate(ws)],
                              "actual": 1 if n > 1 else 0, "acabada": False, "encerts": 1, "total": n,
                              "llegida": False, "sentit": ""})

            def final(route):
                ws = words(page)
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
            check(len(words(page)) >= 3, f"reader: sentence has enough words to follow ({len(words(page))})")
            box = page.locator("#llegeix").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

            def touch(kind: str) -> None:
                cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

            def pressed() -> bool:
                return page.get_attribute("#llegeix", "aria-pressed") == "true"

            # 1) attempt A: hold its preview, then finish A
            touch("touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            try:
                deadline = 8000
                while not held["A"] and deadline > 0:
                    page.wait_for_timeout(200)
                    deadline -= 200
            except Exception:
                pass
            check(bool(held["A"]), "setup: attempt A has a preview in flight (held)")
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("touchEnd")
            page.wait_for_function("document.querySelector('#frase span.falta')", timeout=5000)
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'false'", timeout=5000)
            shot(page, "retry-1-A-final.png")

            # 2) attempt B on the same sentence: must start at the first target
            who["now"] = "B"
            touch("touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            b0 = page.evaluate(SNAP)
            check(pressed() and b0["actual"] == 0 and b0["ok"] == 0 and b0["amber"] == 0,
                  f"attempt B starts at the first target, clean ({b0})")
            shot(page, "retry-2-B-start.png")

            # 3) release the stale A preview AFTER B began
            for route, w in held["A"]:
                try:
                    reply(route, {"paraules": [{"text": t, "estat": "ok"} for t in w], "actual": 0, "acabada": True,
                                  "encerts": len(w), "total": len(w), "llegida": True, "sentit": ""})
                except Exception:
                    pass  # the browser already cancelled A's request: accepted
            page.wait_for_timeout(700)
            b1 = page.evaluate(SNAP)
            check(pressed() and b1 == b0, f"stale A preview changed nothing in B (before {b0}, after {b1})")
            shot(page, "retry-3-after-stale.png")

            # 4) a fresh B preview advances normally
            state["mode"] = "live"
            for route, w in held["B"]:
                reply(route, {"paraules": [{"text": t, "estat": "ok" if k < 1 else "pendent"} for k, t in enumerate(w)],
                              "actual": 1, "acabada": False, "encerts": 1, "total": len(w), "llegida": False, "sentit": ""})
            try:
                page.wait_for_function("[...document.querySelectorAll('#frase span')].findIndex(s => s.classList.contains('actual')) === 1",
                                       timeout=8000)
            except Exception:
                pass
            b2 = page.evaluate(SNAP)
            check(b2["actual"] == 1 and b2["ok"] == 1 and b2["amber"] == 0, f"fresh B preview advances to word 2 ({b2})")
            shot(page, "retry-4-B-advanced.png")

            # 5) B final scoring wins
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("touchEnd")
            page.wait_for_function("document.querySelector('#frase span.falta')", timeout=5000)
            check("paraules ambre" in page.locator("#missatge").inner_text() and page.evaluate(SNAP)["amber"] > 0,
                  "B final: amber mark and «paraules ambre» win over the previews")
            shot(page, "retry-5-B-final.png")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader retry: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
