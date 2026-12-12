"""Reader slow-preview check (375 px, touch, offline): a delayed preview cannot overwrite final scoring.

  python scripts/check_reader_slow_preview.py [--url http://127.0.0.1:8022] [--port 8022] [--hold-ms 4200] [--out DIR]

Starts the backend on mock models (unless --url is given), opens the reader directly on «El drac petit» in Chromium as
a 375x812 touch phone with Chromium's fake microphone (no real device, no audio saved, no gateway). `/api/llegir/segueix`
and `/api/llegir/intent` are answered locally with deterministic replies built from the words on screen. Using the
current tap-to-toggle `#llegeix` mic control while the fake speech goes on:
  1. preview 1 is PARKED (a deterministic gate, not a sleep in the handler) for --hold-ms, longer than a capture
     interval (4.2 s = ~2.8 intervals, still under the page's 5 s request timeout so the answer is a SUCCESS; the page
     sends at most one request per 1.5 s and never two at once). Requests during the hold stay bounded (1);
  2. when preview 1 finally answers (provisional «aprox» for word 1) nothing counts as a confirmed green (`.ok`);
  3. the next preview is sent right away, carries MORE audio than preview 1 (catches up to recent speech) and its
     «ok» answer confirms greens and moves the cursor;
  4. preview 3 is parked while recording: tapping `#llegeix` to stop delivers the final scoring (confirmed words,
     current target and pending-word retry feedback) within --final-ms before preview 3 can answer, and any eventual
     late answer to preview 3 cannot change confirmed words, current target or pending-word feedback.
Prints timings and request counts (SYNTHETIC: simulated delay, mock server, fake mic; not the live Whisper latency).
Every wait has a safety timeout. Exits 1 with a FAIL line per regression. Does not replace the team trials (#16).
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
INTERVAL_MS = 1500  # frontend/comu/micro.js: minimum gap between preview requests
SNAP = """() => {
  const s = [...document.querySelectorAll('#frase span[data-fase=actual]')];
  const has = (e, c) => e.classList.contains(c);
  const idx = (c) => s.map((e, k) => has(e, c) ? k : -1).filter(k => k >= 0);
  const okIdx = idx('ok'), faltaIdx = idx('falta'), pendentIdx = idx('pendent');
  const live = [...document.querySelectorAll('div.visualment-amagat[aria-live]')].pop();
  return {
    ok: okIdx.length, okIdx,
    aprox: s.filter(e => has(e, 'aprox')).length,
    falta: faltaIdx.length, faltaIdx,
    pendent: pendentIdx.length, pendentIdx,
    actual: s.findIndex(e => has(e, 'actual')),
    ariaCurrent: s.map((e, k) => e.getAttribute('aria-current') === 'step' ? k : -1).filter(k => k >= 0),
    msg: (document.getElementById('missatge')?.textContent || '').trim(),
    live: (live?.textContent || '').trim(),
    pressed: document.getElementById('llegeix')?.getAttribute('aria-pressed'),
  };
}"""


def words(page) -> list[str]:
    return page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim())")


def clean_word(text: str) -> str:
    return re.sub(r'[.,;:!?«»"()…]', "", text).strip()


def reply(route, body: dict) -> None:
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def partial(ws: list[str], estat: str, n: int, acabada: bool = False) -> dict:
    return {"paraules": [{"text": w, "estat": estat if k < n else "pendent"} for k, w in enumerate(ws)],
            "actual": min(n, len(ws) - 1), "acabada": acabada, "encerts": n if estat == "ok" else 0,
            "total": len(ws), "llegida": False, "sentit": ""}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8022)
    ap.add_argument("--hold-ms", type=int, default=4200, help="how long preview 1 stays parked: several intervals, under the page's 5 s request timeout")
    ap.add_argument("--final-ms", type=int, default=5000, help="max time from stop to the final scoring")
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
            reqs: list[dict] = []  # every preview request: parked route, audio size, arrival time
            finals: list[float] = []
            off_localhost: list[str] = []
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: off_localhost.append(r.url) if not r.url.startswith(
                (url, "data:", "blob:")) else None)

            def preview(route):
                body = route.request.post_data_buffer or b""
                reqs.append({"route": route, "size": len(body), "t": time.monotonic(), "ws": words(page)})

            def final(route):
                finals.append(time.monotonic())
                ws_now = words(page)
                ok_n = max(2, len(ws_now) - 2)
                reply(route, {"paraules": [{"text": w, "estat": "ok" if k < ok_n else "falta"} for k, w in enumerate(ws_now)],
                              "encerts": ok_n, "total": len(ws_now), "llegida": False, "assistida": False, "sentit": "xx",
                              "ppm": None, "escena": None})

            def wait_for(cond, what: str, ms: int = 10000) -> bool:
                end = time.monotonic() + ms / 1000
                while time.monotonic() < end:
                    if cond():
                        return True
                    page.wait_for_timeout(50)
                check(False, f"safety timeout ({ms} ms) waiting for {what}")
                return False

            page.route("**/api/llegir/segueix", preview)
            page.route("**/api/llegir/intent", final)
            page.goto(url + "/static/llegir/index.html?conte=drac-petit")
            page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
            page.wait_for_selector("#frase span[data-fase=actual]", timeout=8000)
            page.locator("#llegeix[aria-pressed=false]:enabled").wait_for(timeout=8000)
            ws = words(page)
            check(len(ws) >= 3, f"reader: sentence has enough words to follow ({len(ws)})")
            mic = page.locator("#llegeix")

            mic.tap()
            page.locator("#llegeix[aria-pressed=true]").wait_for(timeout=8000)
            t_start = time.monotonic()

            # 1) preview 1 is parked while speech continues across several capture intervals
            if not wait_for(lambda: len(reqs) >= 1, "preview 1 to be sent"):
                return 1
            t_p1 = reqs[0]["t"]
            while (time.monotonic() - t_p1) * 1000 < a.hold_ms and time.monotonic() - t_p1 < 30:
                page.wait_for_timeout(100)
            held = round((time.monotonic() - t_p1) * 1000)
            n_held = len(reqs)
            intervals = held / INTERVAL_MS
            check(2 * INTERVAL_MS <= held < 5000, f"hold spans several capture intervals ({held} ms = {intervals:.1f} intervals)")
            check(n_held == 1, f"requests stay bounded while preview 1 is slow ({n_held} request in {held} ms; "
                  f"an unbounded sender would have sent ~{int(intervals)})")
            v0 = page.evaluate(SNAP)
            check(v0["ok"] == 0 and v0["aprox"] == 0 and v0["falta"] == 0 and v0["pendent"] == 0 and v0["actual"] == 0,
                  f"nothing is confirmed or marked pending while the preview is held ({v0})")
            check(v0["pressed"] == "true", "capture keeps going during the slow preview")
            shot(page, "slow-1-held.png")

            # 2) preview 1 answers late with a PROVISIONAL word: never a confirmed green
            t_rel = time.monotonic()
            reply(reqs[0]["route"], partial(reqs[0]["ws"], "aprox", 1))
            wait_for(lambda: page.evaluate(SNAP)["aprox"] == 1, "provisional preview 1 feedback", 3000)
            v1 = page.evaluate(SNAP)
            check(v1["ok"] == 0 and v1["aprox"] == 1 and v1["falta"] == 0 and v1["pendent"] == 0,
                  f"provisional («aprox») feedback is not a confirmed green ({v1})")

            # 3) the next preview catches up: sent at once (gap already elapsed), carries more audio, then confirms
            got = wait_for(lambda: len(reqs) >= 2, "preview 2 to be sent after the slow one", 6000)
            if got:
                lag = round((reqs[1]["t"] - t_rel) * 1000)
                check(reqs[1]["size"] > reqs[0]["size"],
                      f"preview 2 catches up to recent speech (audio {reqs[0]['size']} -> {reqs[1]['size']} bytes)")
                check(lag <= INTERVAL_MS + 1000, f"preview 2 follows the slow one without waiting a full extra hold ({lag} ms)")
                check(len(reqs) == 2, f"still one request at a time ({len(reqs)} total)")
                reply(reqs[1]["route"], partial(reqs[1]["ws"], "ok", 2))
                wait_for(lambda: page.evaluate(SNAP)["ok"] == 2, "confirmed preview 2 feedback", 3000)
                v2 = page.evaluate(SNAP)
                check(v2["ok"] == 2 and v2["actual"] == 2 and v2["falta"] == 0 and v2["pendent"] == 0,
                      f"usable preview 2 confirms greens and moves the cursor ({v2})")
                shot(page, "slow-2-caught-up.png")

            # 4) preview 3 stays parked: stopping must deliver final scoring before preview 3 can answer
            got3 = wait_for(lambda: len(reqs) >= 3, "preview 3 to be parked", 6000)
            if got3:
                check(len(reqs) == 3, f"preview 3 is the only one in flight ({len(reqs)} total)")
            ok_n = max(2, len(ws) - 2)
            pending_n = len(ws) - ok_n
            pending_idx = list(range(ok_n, len(ws)))
            first_pending = clean_word(ws[ok_n])
            t_stop = time.monotonic()
            mic.tap()
            done = wait_for(
                lambda: bool(finals) and page.evaluate(
                    "() => {"
                    "  const live = [...document.querySelectorAll('div.visualment-amagat[aria-live]')].pop();"
                    "  return document.querySelectorAll('#frase span[data-fase=actual].pendent').length > 0"
                    "    && document.querySelector('#frase span[data-fase=actual].pendent.actual[aria-current=\"step\"]') !== null"
                    "    && (live?.textContent || '').trim().length > 0"
                    "    && document.getElementById('llegeix')?.getAttribute('aria-pressed') === 'false';"
                    "}"
                ),
                "final scoring", a.final_ms,
            )
            final_ms = round((time.monotonic() - t_stop) * 1000)
            check(done, f"stop delivers final scoring before preview 3 answers ({final_ms} ms, limit {a.final_ms})")
            after = page.evaluate(SNAP)
            if done:
                check(after["ok"] == ok_n and after["okIdx"] == list(range(ok_n)),
                      f"final scoring keeps confirmed words ({after['ok']}/{len(ws)})")
                check(after["actual"] == ok_n and after["ariaCurrent"] == [ok_n],
                      f"final scoring sets single active target to first pending word "
                      f"(actual={after['actual']}, ariaCurrent={after['ariaCurrent']}, expected {ok_n})")
                check(after["falta"] == pending_n and after["faltaIdx"] == pending_idx
                      and after["pendent"] == pending_n and after["pendentIdx"] == pending_idx,
                      f"final scoring marks pending/missed words (falta={after['faltaIdx']}, "
                      f"pendent={after['pendentIdx']}, expected {pending_idx})")
                check(after["msg"] == "" and after["live"] == first_pending,
                      f"final #479 retry feedback clears #missatge and announces active target "
                      f"(msg={after['msg']!r}, live={after['live']!r}, expected {first_pending!r})")
                check(after["pressed"] == "false", "capture ended")
            shot(page, "slow-3-final.png")

            # 5) any eventual late answer of the abandoned preview must not overwrite the final state
            if got3:
                try:
                    reply(reqs[2]["route"], partial(reqs[2]["ws"], "ok", len(reqs[2]["ws"]), acabada=True))
                except Exception:
                    pass  # the page already cancelled it: accepted
                page.wait_for_timeout(500)
                late = page.evaluate(SNAP)
                check(late == after, f"late answer of the abandoned preview changes nothing (before={after}, after={late})")
            check(not errors, f"no page errors ({errors[:2] or 'none'})")
            check(not off_localhost, f"no network outside localhost ({off_localhost[:3] or 'none'})")
            print(f"     SYNTHETIC timings: first preview sent {round((t_p1 - t_start) * 1000)} ms after capture start; "
                  f"slow preview held {held} ms; preview 2 sent "
                  f"{round((reqs[1]['t'] - t_rel) * 1000) if len(reqs) > 1 else 'n/a'} ms after release; "
                  f"stop -> final {final_ms} ms; preview requests {len(reqs)} (1 answered late, 1 answered, "
                  f"{max(len(reqs) - 2, 0)} abandoned at stop); final requests {len(finals)}")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader slow preview: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
