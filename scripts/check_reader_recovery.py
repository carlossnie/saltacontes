"""Reader recovery check (375 px, touch, offline): one failed live preview must not hurt the take (#146).

  python scripts/check_reader_recovery.py [--url http://127.0.0.1:8022] [--port 8022] [--out DIR]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with Chromium's fake
microphone (no gateway, no audio stored) and holds «Mantén premut i llegeix» on the first sentence of
«La princesa i el pèsol» in ONE recording. `/api/llegir/segueix` is answered with the REAL alignment
(`app.domain.alineacio.segueix`) of scripted transcripts, except the second request, which fails (HTTP 502):
  1. preview 1 («Una vegada») confirms a prefix: greens + a target after them;
  2. preview 2 fails: greens and target stay, no amber, no invented progress (checked before preview 3 is answered
     and on every DOM change of the sentence);
  3. preview 3 («Una vegada era un príncep») returns a longer correct prefix: the cursor and greens advance;
  4. releasing the button, the final `/intent` answer (scripted: only the first words read) controls the feedback
     (amber marks + «paraules ambre»), whatever the previews showed.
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

sys.path.insert(0, str(ROOT / "backend"))
from app.domain.alineacio import segueix  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
TITLE = "La princesa i el pèsol"
SCRIPT = ["Una vegada", None, "Una vegada era un príncep"]  # None = the request fails
SNAP = """() => { const s = [...document.querySelectorAll('#frase span')];
  const has = (e, c) => e.classList.contains(c);
  return {ok: s.filter(e => has(e, 'ok') || has(e, 'aprox')).length,
          amber: s.filter(e => has(e, 'falta') || has(e, 'escolta')).length,
          actual: s.findIndex(e => has(e, 'actual'))}; }"""
OBSERVER = """() => { window.__log = []; const snap = %s; let last = '';
  const rec = () => { const v = snap(), k = JSON.stringify(v); if (k !== last) { last = k; window.__log.push(v); } };
  new MutationObserver(rec).observe(document.getElementById('frase'), {subtree: true, childList: true, attributes: true});
  rec(); }""" % SNAP


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8022)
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
            seen: list[dict] = []   # preview index -> state visible just before it was answered
            snaps: dict[str, dict] = {}

            def preview(route):
                k = len(seen)
                seen.append(page.evaluate(SNAP))
                sentit = SCRIPT[k] if k < len(SCRIPT) else SCRIPT[-1]
                if sentit is None:
                    route.fulfill(status=502, content_type="application/json", body=json.dumps({"detail": "gateway down"}))
                    return
                esperat = page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim()).join(' ')")
                route.fulfill(status=200, content_type="application/json",
                              json={**segueix(esperat, sentit), "sentit": sentit})

            def final(route):
                ws = page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim())")
                route.fulfill(status=200, content_type="application/json", body=json.dumps({
                    "paraules": [{"text": w, "estat": "ok" if k < 2 else "falta"} for k, w in enumerate(ws)],
                    "encerts": 2, "total": len(ws), "llegida": False, "assistida": False, "sentit": "Una vegada",
                    "ppm": None, "escena": None}))

            page.route("**/api/llegir/segueix", preview)
            page.route("**/api/llegir/intent", final)
            page.goto(url + "/static/llegir/biblioteca.html")
            page.wait_for_selector("#graella a.tapa")
            page.get_by_role("link", name=TITLE, exact=False).first.tap()
            page.wait_for_selector("#frase span")
            page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=8000)
            page.wait_for_timeout(600)
            page.evaluate(OBSERVER)
            box = page.locator("#llegeix").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

            def touch(kind: str) -> None:
                cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

            touch("touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            page.wait_for_timeout(100)
            ready = page.evaluate(SNAP)
            check(ready["actual"] == 0 and ready["ok"] == 0, f"ready target on the first word ({ready})")
            # wait for all three scripted previews (the third is the first one after the failure)
            for _ in range(100):
                if len(seen) >= 3:
                    break
                page.wait_for_timeout(200)
            check(len(seen) >= 3, f"{len(seen)} preview requests made within one recording (need 3)")
            if len(seen) < 3:
                br.close()
                return 1
            before_fail, after_fail = seen[1], seen[2]  # state when preview 2 / preview 3 were requested
            check(before_fail["ok"] > 0 and before_fail["actual"] >= before_fail["ok"] and before_fail["amber"] == 0,
                  f"preview 1 confirmed a prefix with a target after it ({before_fail})")
            check(after_fail == before_fail,
                  f"failed preview 2 changed nothing: greens and target survive ({before_fail} -> {after_fail})")
            page.wait_for_function("(n) => [...document.querySelectorAll('#frase span.ok, #frase span.aprox')].length > n",
                                   arg=before_fail["ok"], timeout=8000)
            shot(page, "recovery-1-advanced.png")
            nxt = page.evaluate(SNAP)
            check(nxt["ok"] > before_fail["ok"] and nxt["actual"] > before_fail["actual"] and nxt["amber"] == 0,
                  f"preview 3 advances with a longer correct prefix ({before_fail} -> {nxt})")
            log = page.evaluate("window.__log")
            check(all(e["amber"] == 0 for e in log), "no amber at any DOM state during the previews")
            ok_seq = [e["ok"] for e in log]
            check(all(b >= a for a, b in zip(ok_seq, ok_seq[1:])), f"greens never went back ({ok_seq})")
            check(max(e["ok"] for e in log) <= nxt["ok"] and max(e["actual"] for e in log) <= nxt["actual"],
                  "no invented progress beyond the longest transcript")
            # final scoring controls the feedback
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("touchEnd")
            page.wait_for_function("document.querySelector('#frase span.falta')", timeout=5000)
            fin = page.evaluate(SNAP)
            check(fin["amber"] > 0 and "paraules ambre" in page.locator("#missatge").inner_text(),
                  f"final scoring wins over the previews: amber marks and «paraules ambre» ({fin})")
            shot(page, "recovery-2-final.png")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader recovery: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
