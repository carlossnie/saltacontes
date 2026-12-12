"""Provisional visual guide check (#202, 375 px, touch, offline): the blue fill and next-word hint on the real page.

  python scripts/check_reader_guia.py [--url http://127.0.0.1:8021] [--port 8021] [--delay 400] [--chromium /path/to/chrome]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with Chromium's fake
microphone (its tone is "speech" for the local VAD; no gateway, no audio stored) and records «La princesa i el pèsol».
`/api/llegir/segueix` answers the REAL alignment of scripted transcripts after a simulated delay; the second answer
repeats the first (no advance = struggling). Samples the page every 40 ms and asserts the guide is only a guide:
the fill sits on the blue target, stays < 0.9 (never completes a word), the hint is at most the next word and never on a
coloured word, greens appear only after an ASR answer and match its alignment, the hint disappears after a
no-advance answer, and nothing of the guide survives the final result. Reports capture start -> first visible fill.
Timings are SYNTHETIC (fake mic, mock ASR, local server). Needs playwright + chromium (dev only).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

sys.path.insert(0, str(ROOT / "backend"))
from app.domain.alineacio import segueix  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
TITLE = "La princesa i el pèsol"
TRANSCRIPTS = ["Una vegada era", "Una vegada era", "Una vegada era un príncep. Volia"]
SAMPLER = """() => { window.__s = []; window.__t0 = null;
  const b = document.getElementById('llegeix'), f = document.getElementById('frase');
  setInterval(() => {
    if (b.getAttribute('aria-pressed') === 'true' && window.__t0 === null) window.__t0 = performance.now();
    const s = [...f.children].filter((e) => e.dataset.fase === 'actual'), cls = (e) => e.className.split(' ').filter(Boolean);
    window.__s.push({ t: performance.now(), veu: f.classList.contains('veu-activa'),
      actual: s.findIndex((e) => e.classList.contains('actual')),
      fills: s.map((e, k) => [k, e.style.getPropertyValue('--guia')]).filter(([, v]) => v !== '').map(([k, v]) => [k, Number(v)]),
      hints: s.map((e, k) => [k, e.dataset.guia || '', cls(e)]).filter(([, g]) => g),
      ok: s.filter((e) => e.classList.contains('ok') || e.classList.contains('aprox')).length });
  }, 40); }"""


def run(url: str, delay_ms: int, check, chromium: str | None = None) -> None:
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chromium, args=FAKE_MIC)
        ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                             has_touch=True, permissions=["microphone"], bypass_csp=True)
        ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');"
                            "localStorage.setItem('sessio','alumne');")
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        answers: list[dict] = []

        def preview(route):
            k = len(answers)
            sentit = TRANSCRIPTS[min(k, len(TRANSCRIPTS) - 1)]
            esperat = page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim()).join(' ')")
            if delay_ms:
                time.sleep(delay_ms / 1000)
            r = segueix(esperat, sentit)
            answers.append({"t": page.evaluate("performance.now()"),
                            "ok": sum(1 for w in r["paraules"] if w["estat"] in ("ok", "aprox")), "actual": r["actual"]})
            route.fulfill(status=200, content_type="application/json", json={**r, "sentit": sentit})

        page.route("**/api/llegir/segueix", preview)
        page.goto(url + "/static/llegir/biblioteca.html")
        page.wait_for_selector("#graella a.tapa")
        page.get_by_role("link", name=TITLE, exact=False).first.tap()
        page.wait_for_selector("#frase span")
        page.wait_for_timeout(2000)  # the book opens and the boy walks in before the mic settles
        page.evaluate(SAMPLER)
        box = page.locator("#llegeix").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

        def touch(kind: str) -> None:
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y}] if kind == "touchStart" else []})

        touch("touchStart")
        page.wait_for_function("document.getElementById('llegeix').getAttribute('aria-pressed') === 'true'", timeout=8000)
        deadline = time.time() + 20
        while len(answers) < len(TRANSCRIPTS) and time.time() < deadline:
            page.wait_for_timeout(200)
        page.wait_for_timeout(delay_ms + 1200)
        touch("touchEnd")
        page.wait_for_timeout(2500)
        samples, t0 = page.evaluate("window.__s"), page.evaluate("window.__t0")
        br.close()

    tag = f"{delay_ms} ms delay"
    check(t0 is not None and len(answers) >= len(TRANSCRIPTS), f"[{tag}] recording started and {len(answers)} previews answered")
    if t0 is None or not answers:
        return
    rec = [s for s in samples if s["t"] >= t0 and s["t"] <= answers[-1]["t"] + delay_ms + 1000]
    filled = [s for s in rec if any(v > 0 for _, v in s["fills"])]
    check(bool(filled), f"[{tag}] the blue fill appeared while the fake mic was heard")
    check(all(v < 0.9 + 1e-6 for s in rec for _, v in s["fills"]), f"[{tag}] the fill never completes a word (< 0.9)")
    check(all(k == s["actual"] for s in rec for k, v in s["fills"] if v > 0), f"[{tag}] the fill sits only on the blue target")
    bad_hint = [h for s in rec for h in s["hints"]
                if s["actual"] < 0 or h[0] != s["actual"] + 1 or any(c in h[2] for c in ("ok", "aprox", "incorrecta", "actual"))]
    check(not bad_hint, f"[{tag}] the hint is only the next word and never on a coloured word ({bad_hint[:2] or 'none'})")
    check(all(s["ok"] == 0 for s in rec if s["t"] < answers[0]["t"]), f"[{tag}] no green before the first ASR answer")
    max_ok = max(a["ok"] for a in answers)
    check(all(s["ok"] <= max_ok for s in rec), f"[{tag}] greens never exceed what the alignment confirmed ({max_ok})")
    after_stuck = [s for s in rec if answers[1]["t"] + 100 <= s["t"] < (answers[2]["t"] if len(answers) > 2 else 1e18)]
    check(not any(s["hints"] for s in after_stuck), f"[{tag}] a no-advance answer drops the hint")
    end = samples[-1]
    check(not end["fills"] and not end["hints"] and not end["veu"], f"[{tag}] nothing of the guide survives the final result")
    first_fill = round(filled[0]["t"] - t0) if filled else None
    hinted = sum(1 for s in rec if s["hints"])
    print(f"     [{tag}] SYNTHETIC capture start -> first visible fill={first_fill} ms; samples with hint={hinted}/{len(rec)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8021)
    ap.add_argument("--delay", type=int, default=400, help="simulated network delay in ms")
    ap.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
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

    try:
        wait_up(url)
        run(url, a.delay, check, a.chromium)
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader guide: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
