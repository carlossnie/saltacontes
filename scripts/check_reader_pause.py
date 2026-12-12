"""Reader pause check (375 px, touch, offline): live guided reading across silence and resumed speech (#174).

  python scripts/check_reader_pause.py [--url http://127.0.0.1:8019] [--port 8019] [--out DIR]

Starts the backend on mock models (unless --url is given) and opens the real Llegir page in Chromium as a 375x812
touch phone. `getUserMedia` is replaced by a synthetic microphone (a Web Audio tone behind a gain node the test
controls: no device, no recording saved) and `/api/llegir/segueix` / `/intent` (Whisper) are mocked from the words on
screen, so the test decides what "was heard". Holding «Mantén premut i llegeix» it checks (#145 silence gating):
  1. a first preview is sent even when the child starts in silence / a quiet room;
  2. speech confirms a prefix (green words, blue cursor on the next one);
  3. several capture intervals of silence send no redundant previews and lose no green, no amber appears;
  4. resumed speech advances the next word without restarting the sentence or marking it amber early;
  5. releasing sends one final answer and the final scoring (all green, no «Escolta» retry prompt) is shown.
Exits 1 with a FAIL line (and the steps to reproduce it) per defect. Does not replace the team trials (#16).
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

CHROME_ARGS = ["--autoplay-policy=no-user-gesture-required"]
SILENCE_MS = 5200   # > 3 request intervals (the page spaces previews >= 1.5 s)
SPEECH = 0.25       # tone amplitude: well above the voice threshold (rms 0.012)

# Synthetic microphone: a tone whose level the test sets (window.__mic.nivell(x)); 0 is digital silence.
FAKE_MIC_JS = """
(() => {
  const AC = window.AudioContext || window.webkitAudioContext;
  const ctx = new AC(), osc = ctx.createOscillator(), gain = ctx.createGain(), dest = ctx.createMediaStreamDestination();
  osc.frequency.value = 220; gain.gain.value = 0;
  osc.connect(gain); gain.connect(dest); osc.start();
  window.__mic = { nivell(x) { gain.gain.value = x; ctx.resume(); } };
  navigator.mediaDevices.getUserMedia = async () => { await ctx.resume(); return dest.stream.clone(); };
})();
"""


def words(page) -> list[str]:
    return page.evaluate("[...document.querySelectorAll('#frase span')].map(s => s.textContent.trim())")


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

    def check(ok: bool, what: str, repro: str = "") -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what + (f" [repro: {repro}]" if repro else ""))

    def shot(page, name: str) -> None:
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(a.out) / name))

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=CHROME_ARGS)
            ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                                 has_touch=True, bypass_csp=True)
            ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
            ctx.add_init_script(FAKE_MIC_JS)
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            state = {"heard": 0, "previews": 0, "finals": 0}  # heard = words the mocked Whisper confirms

            def preview(route):
                ws = words(page)
                state["previews"] += 1
                h = min(state["heard"], len(ws))
                reply(route, {"paraules": [{"text": w, "estat": "ok" if k < h else "pendent"} for k, w in enumerate(ws)],
                              "actual": min(h, len(ws) - 1), "acabada": h >= len(ws), "encerts": h, "total": len(ws),
                              "llegida": h >= len(ws), "sentit": ""})

            def final(route):
                ws = words(page)
                state["finals"] += 1
                reply(route, {"paraules": [{"text": w, "estat": "ok"} for w in ws], "encerts": len(ws), "total": len(ws),
                              "llegida": True, "assistida": False, "sentit": "xx", "ppm": 60, "escena": None})

            page.route("**/api/llegir/segueix", preview)
            page.route("**/api/llegir/intent", final)
            page.goto(url + "/static/llegir/biblioteca.html")
            page.wait_for_selector(".llibre")
            page.get_by_role("link", name="El drac petit", exact=False).tap()
            page.wait_for_selector("#frase span")
            page.wait_for_timeout(600)
            ws = words(page)
            check(len(ws) >= 4, f"setup: sentence has enough words to follow ({len(ws)})")
            box = page.locator("#llegeix").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

            def touch(kind: str) -> None:
                cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

            def snap() -> dict:
                return page.evaluate("""() => { const s = [...document.querySelectorAll('#frase span')];
                    return { ok: s.map((e, k) => e.classList.contains('ok') ? k : -1).filter(k => k >= 0),
                             actual: s.findIndex(e => e.classList.contains('actual')),
                             amber: s.filter(e => e.classList.contains('falta') || e.classList.contains('aprox')).length,
                             pressed: document.getElementById('llegeix').getAttribute('aria-pressed') }; }""")

            def wait_actual(k: int, ms: int = 6000) -> bool:
                try:
                    page.wait_for_function(
                        "k => [...document.querySelectorAll('#frase span')].findIndex(s => s.classList.contains('actual')) === k",
                        arg=k, timeout=ms)
                    return True
                except Exception:
                    return False

            # 1) start in silence: the first preview must still go out (a quiet child, a quiet room)
            page.evaluate("window.__mic.nivell(0)")
            touch("touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            for _ in range(60):  # up to ~6 s
                if state["previews"] >= 1:
                    break
                page.wait_for_timeout(100)
            check(state["previews"] >= 1, "quiet start: first preview is sent without any speech",
                  "hold the button in a silent room; no /segueix request leaves within 6 s")

            # 2) speech confirms a prefix of two words
            state["heard"] = 2
            page.evaluate(f"window.__mic.nivell({SPEECH})")
            check(wait_actual(2), "speech: first two words confirmed, cursor on word 3",
                  "read the first two words after a silent start; the cursor never reaches word 3")
            s = snap()
            check(s["ok"] == [0, 1] and s["amber"] == 0, f"speech: greens {s['ok']} and no amber ({s['amber']})")
            shot(page, "pause-1-prefix.png")

            # 3) silence for several capture intervals: no redundant previews, no lost greens
            page.wait_for_timeout(1200)  # let the tail of the speech flush
            page.evaluate("window.__mic.nivell(0)")
            page.wait_for_timeout(1300)  # voice-hold + the last in-flight preview settle
            before = state["previews"]
            page.wait_for_timeout(SILENCE_MS)
            extra = state["previews"] - before
            s = snap()
            check(extra == 0, f"silence: no redundant previews over {SILENCE_MS} ms ({extra} sent)",
                  "confirm two words, stop talking for 5 s while holding; count /segueix requests")
            check(s["ok"] == [0, 1] and s["actual"] == 2, f"silence: greens {s['ok']} and cursor {s['actual']} kept")
            check(s["amber"] == 0 and s["pressed"] == "true" and state["finals"] == 0,
                  "silence: no amber, still recording, no final sent")
            shot(page, "pause-2-silence.png")

            # 4) speech resumes: next word advances, no restart, no premature amber
            state["heard"] = 3
            before = state["previews"]
            page.evaluate(f"window.__mic.nivell({SPEECH})")
            check(wait_actual(3), "resume: cursor advances to word 4 after the pause",
                  "pause 5 s after two words, then read word 3; the cursor stays on word 3 (preview gated)")
            s = snap()
            check(state["previews"] > before, "resume: speech triggers a new preview")
            check(s["ok"] == [0, 1, 2] and s["amber"] == 0 and s["pressed"] == "true" and state["finals"] == 0,
                  f"resume: greens {s['ok']} kept, no restart, no premature amber ({s['amber']})")
            shot(page, "pause-3-resumed.png")

            # 5) release: one final answer, final scoring shown
            state["heard"] = len(ws)
            page.evaluate("window.__mic.nivell(0)")
            with page.expect_response("**/api/llegir/intent", timeout=10000):
                touch("touchEnd")
            page.wait_for_timeout(800)
            s = snap()
            check(state["finals"] == 1, f"final: exactly one final request ({state['finals']})")
            msg = page.locator("#missatge").inner_text()
            # a fully read sentence is praised and the page moves on to the next sentence (all-green view is brief)
            check(msg.startswith("Molt bé") and s["amber"] == 0,
                  f"final: fully read sentence praised, no amber (message «{msg}»)",
                  "read the whole sentence with a pause in the middle; the final answer is not «llegida»")
            check("Escolta" not in msg, "final: no «Escolta» retry prompt")
            shot(page, "pause-4-final.png")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader pause: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
