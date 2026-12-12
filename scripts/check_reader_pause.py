"""Reader pause & M1 negative-control check (375 px, touch, offline):
1. Silence and resumed speech (#174, #177 speech-onset gating):
   a. a silent start sends no preview before speech;
   b. speech confirms a prefix (green words, blue cursor on the next one);
   c. several capture intervals of silence send no redundant previews and lose no green, no amber appears;
   d. resumed speech advances the next word without restarting the sentence or marking it amber early;
   e. releasing sends one final answer and the final scoring (all green, no «Escolta» retry prompt) is shown.
2. M1 live-trial negative controls + positive control through real backend alignment (#511):
   a. off-script sentence: cannot accept the sentence, confirms zero words, keeps forward paging locked;
   b. partial reading (>30% words skipped): cannot accept the sentence, confirms only words supported by the
      scripted transcript (never skipped words), keeps forward paging locked;
   c. correct reading through the exact same fixture: accepts both sentences on page 1 and unlocks forward paging.

  python scripts/check_reader_pause.py [--url http://127.0.0.1:8019] [--port 8019] [--out DIR]

Starts the backend on mock models (unless --url is given) and opens the real Llegir page in Chromium as a 375x812
touch phone. `getUserMedia` is replaced by a synthetic microphone (a Web Audio tone behind a gain node the test
controls: no device, no recording saved). The silence/resume check mocks `/api/llegir/segueix` and `/intent` directly;
the M1 control cases forward both endpoints to the real backend with deterministic scripted ASR `text` responses so
real alignment runs.
Exits 1 with a FAIL line (and the steps to reproduce it) per defect. Does not replace the team trials (#16).
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import re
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
    return page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim())")


def reply(route, body: dict) -> None:
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body))


def parse_field(body: bytes, name: str) -> str:
    m = re.search(rb'name="%s"\r\n\r\n([^\r]*)' % name.encode(), body)
    return m.group(1).decode("utf-8", errors="replace") if m else ""


def new_touch_page(br):
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                         has_touch=True, bypass_csp=True)
    ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
    ctx.add_init_script(FAKE_MIC_JS)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
    return ctx, page, ctx.new_cdp_session(page), errors


def sentence_snap(page, frase: int) -> dict:
    return page.evaluate(
        """(frase) => {
            const s = [...document.querySelectorAll(`#frase span[data-frase="${frase}"]`)];
            const ok = [], falta = [], pendent = [];
            s.forEach((e, k) => {
                if (e.classList.contains('ok') || e.classList.contains('aprox')) ok.push(k);
                if (e.classList.contains('falta') || e.classList.contains('escolta')) falta.push(k);
                if (e.classList.contains('pendent')) pendent.push(k);
            });
            const activeSpan = document.querySelector('#frase span[data-fase="actual"]');
            const nextBtn = document.querySelector('button.passa.endavant');
            return {
                total: s.length,
                ok,
                falta,
                pendent,
                activeFrase: activeSpan ? Number(activeSpan.dataset.frase) : -1,
                forwardLocked: !nextBtn || Boolean(nextBtn.disabled) || nextBtn.getAttribute('aria-disabled') === 'true',
                msg: (document.getElementById('missatge')?.textContent || '').trim(),
            };
        }""",
        frase,
    )


def confirmed_indices(payload: dict) -> list[int]:
    return [k for k, w in enumerate(payload.get("paraules") or []) if w.get("estat") in ("ok", "aprox")]


def run_silence_and_resume(br, url: str, check, shot) -> None:
    ctx, page, cdp, _errors = new_touch_page(br)
    try:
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
        page.goto(url + "/static/llegir/index.html?conte=drac-petit")
        page.wait_for_selector("#frase span")
        page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=8000)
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

        # 1) start in silence: no empty preview should be sent before speech onset
        page.evaluate("window.__mic.nivell(0)")
        touch("touchStart")
        page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
        page.wait_for_timeout(SILENCE_MS)
        check(state["previews"] == 0, f"quiet start: no preview before speech ({state['previews']} sent)",
              "hold the button in a silent room; a /segueix request leaves before speech")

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
    finally:
        ctx.close()


def run_scripted_turn(br, url: str, turns: list[dict], shot_name: str | None = None, shot=None) -> dict:
    """Shared 375 px touch fixture: synthetic mic + real backend alignment on scripted ASR transcripts."""
    ctx, page, cdp, errors = new_touch_page(br)
    try:
        state = {"turn": 0, "previews": [], "finals": []}

        def forward(endpoint: str):
            def handler(route):
                body = route.request.post_data_buffer or b""
                spec = turns[min(state["turn"], len(turns) - 1)]
                text = spec["preview"] if endpoint == "segueix" else spec["final"]
                form = {
                    "conte": parse_field(body, "conte") or "drac-petit",
                    "frase": parse_field(body, "frase") or "0",
                    "text": text,
                }
                fetes = parse_field(body, "fetes")
                if fetes:
                    form["fetes"] = fetes
                dur = parse_field(body, "durada_ms")
                if dur:
                    form["durada_ms"] = dur
                real = ctx.request.post(f"{url}/api/llegir/{endpoint}", multipart=form)
                raw = real.body()
                parsed = json.loads(raw.decode("utf-8"))
                (state["previews"] if endpoint == "segueix" else state["finals"]).append(
                    {"turn": state["turn"], "frase": int(form["frase"]), "data": parsed}
                )
                route.fulfill(status=real.status, content_type="application/json", body=raw)
            return handler

        page.route("**/api/llegir/segueix", forward("segueix"))
        page.route("**/api/llegir/intent", forward("intent"))
        page.goto(url + "/static/llegir/index.html?conte=drac-petit")
        page.wait_for_selector("#frase span[data-frase='0']", timeout=10000)
        page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
        page.locator("#llegeix:enabled").wait_for(timeout=8000)
        page.wait_for_timeout(400)

        box = page.locator("#llegeix").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

        def touch(kind: str) -> None:
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

        snaps: list[dict] = []
        for idx, spec in enumerate(turns):
            state["turn"] = idx
            previews_before = len(state["previews"])
            finals_before = len(state["finals"])
            page.evaluate(f"window.__mic.nivell({SPEECH})")
            touch("touchStart")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
            deadline = 8000
            while len(state["previews"]) <= previews_before and deadline > 0:
                page.wait_for_timeout(150)
                deadline -= 150
            page.evaluate("window.__mic.nivell(0)")
            if len(state["finals"]) <= finals_before:
                with page.expect_response("**/api/llegir/intent", timeout=10000):
                    touch("touchEnd")
            else:
                touch("touchEnd")
            page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'false'", timeout=8000)
            if spec.get("wait_js"):
                try:
                    page.wait_for_function(spec["wait_js"], timeout=5000)
                except Exception:
                    pass
            else:
                page.wait_for_timeout(900)
            snaps.append(sentence_snap(page, spec["frase"]))

        if shot_name and shot:
            shot(page, shot_name)
        return {"previews": state["previews"], "finals": state["finals"], "snaps": snaps, "errors": errors}
    finally:
        ctx.close()


def run_negative_and_positive_controls(br, url: str, check, shot) -> None:
    """M1 negative controls (off-script, >30% skipped) + positive control through the same 375 px touch fixture."""
    # Sentence 0 of drac-petit (11 words):
    # 0:Hi 1:havia 2:una 3:vegada 4:un 5:drac 6:petit 7:que 8:vivia 9:al 10:bosc.
    # Sentence 1 of drac-petit (8 words):
    # 0:El 1:drac 2:estava 3:trist 4:perquè 5:no 6:tenia 7:amics.

    # A) Off-script sentence (zero overlap with sentence 0)
    off_text = "Demà plourà molt fort sobre les muntanyes blaves."
    off = run_scripted_turn(br, url, [{"frase": 0, "preview": off_text, "final": off_text}],
                            shot_name="control-1-off-script.png", shot=shot)
    off_previews = off["previews"]
    off_final = off["finals"][0]["data"] if off["finals"] else {}
    off_snap = off["snaps"][0]
    check(bool(off_previews) and all(not p["data"].get("llegida") and confirmed_indices(p["data"]) == [] for p in off_previews),
          f"off-script: live preview confirms zero words and never sets llegida ({len(off_previews)} previews)",
          "read an unrelated Catalan sentence on sentence 0; preview confirms a word or sets llegida=true")
    check(len(off["finals"]) == 1 and not off_final.get("llegida") and not off_final.get("assistida")
          and off_final.get("encerts") == 0 and off_final.get("escena") is None,
          f"off-script: final alignment rejects sentence (llegida={off_final.get('llegida')}, encerts={off_final.get('encerts')})",
          "release after an off-script sentence; /intent must return llegida=false, assistida=false, encerts=0, escena=null")
    check(off_snap["activeFrase"] == 0 and off_snap["ok"] == [] and off_snap["forwardLocked"],
          f"off-script: stays on sentence 0, 0 words confirmed, forward paging locked ({off_snap})",
          "off-script reading advanced sentence, confirmed words, or unlocked forward paging")
    check(not off["errors"], f"off-script: zero console/JS errors ({off['errors'][:3]})")

    # B) Partial reading skipping >30% of sentence 0 (6/11 read = 54.5%, 5/11 skipped = 45.5% > 30%:
    # skips middle word 5:'drac' and tail 7..10:'que vivia al bosc')
    partial_text = "Hi havia una vegada un petit"
    supported = {0, 1, 2, 3, 4, 6}
    skipped = {5, 7, 8, 9, 10}
    part = run_scripted_turn(br, url, [{"frase": 0, "preview": partial_text, "final": partial_text}],
                             shot_name="control-2-partial.png", shot=shot)
    part_previews = part["previews"]
    part_final = part["finals"][0]["data"] if part["finals"] else {}
    part_snap = part["snaps"][0]
    part_final_ok = set(confirmed_indices(part_final))
    check(bool(part_previews) and all(
        not p["data"].get("llegida") and set(confirmed_indices(p["data"])).issubset(supported) for p in part_previews
    ),
          f"partial (>30% skipped): live preview confirms only supported words and never sets llegida ({len(part_previews)} previews)",
          "read 6/11 words skipping >30%; preview confirmed an unspoken word or set llegida=true")
    check(len(part["finals"]) == 1 and not part_final.get("llegida") and not part_final.get("assistida")
          and part_final.get("encerts") == len(supported) and part_final_ok == supported and part_final.get("escena") is None,
          f"partial (>30% skipped): final alignment rejects sentence and confirms only {sorted(supported)} (got {sorted(part_final_ok)}, llegida={part_final.get('llegida')})",
          "release after skipping >30% of sentence 0; /intent must return llegida=false and only confirm spoken words")
    check(part_snap["activeFrase"] == 0 and set(part_snap["ok"]) == supported
          and not (set(part_snap["ok"]) & skipped) and part_snap["forwardLocked"],
          f"partial (>30% skipped): stays on sentence 0, only supported words green, forward paging locked ({part_snap})",
          "partial reading (>30% skipped) advanced sentence, confirmed skipped words, or unlocked forward paging")
    check(not part["errors"], f"partial (>30% skipped): zero console/JS errors ({part['errors'][:3]})")

    # C) Positive control through the exact same fixture: correct reading of both sentences on page 1
    s0_preview = "Hi havia una vegada un drac"
    s0_full = "Hi havia una vegada un drac petit que vivia al bosc."
    s1_preview = "El drac estava trist"
    s1_full = "El drac estava trist perquè no tenia amics."
    pos = run_scripted_turn(
        br, url,
        [{"frase": 0, "preview": s0_preview, "final": s0_full,
          "wait_js": "document.querySelector('#frase span[data-frase=\"1\"][data-fase=\"actual\"]')"},
         {"frase": 1, "preview": s1_preview, "final": s1_full,
          "wait_js": "(b => b && !b.disabled && b.getAttribute('aria-disabled') !== 'true')(document.querySelector('button.passa.endavant'))"}],
        shot_name="control-3-positive.png", shot=shot,
    )
    pos_f0 = pos["finals"][0]["data"] if len(pos["finals"]) >= 1 else {}
    pos_f1 = pos["finals"][1]["data"] if len(pos["finals"]) >= 2 else {}
    pos_s0, pos_s1 = pos["snaps"][0], pos["snaps"][1]
    pos_p0 = [p for p in pos["previews"] if p["turn"] == 0]
    check(bool(pos_p0) and all(set(confirmed_indices(p["data"])).issubset({0, 1, 2, 3, 4, 5}) for p in pos_p0),
          f"positive control: sentence 0 live preview confirms only preview-supported words ({len(pos_p0)} previews)")
    check(bool(pos_f0.get("llegida")) and pos_f0.get("encerts") == 11 and pos_s0["ok"] == list(range(11))
          and pos_s0["activeFrase"] == 1 and pos_s0["forwardLocked"],
          f"positive control: correct sentence 0 accepted, advances to sentence 1, page still locked ({pos_s0})",
          "correct reading of sentence 0 failed to accept or advance through the same fixture")
    check(bool(pos_f1.get("llegida")) and pos_f1.get("encerts") == 8 and pos_s1["ok"] == list(range(8))
          and not pos_s1["forwardLocked"],
          f"positive control: correct sentence 1 accepted and forward paging unlocked ({pos_s1})",
          "correct reading of page 1 failed to unlock forward paging through the same fixture")
    check(not pos["errors"], f"positive control: zero console/JS errors ({pos['errors'][:3]})")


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
            run_silence_and_resume(br, url, check, shot)
            run_negative_and_positive_controls(br, url, check, shot)
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader pause: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
