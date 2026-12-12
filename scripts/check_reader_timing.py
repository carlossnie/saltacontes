"""Reader highlight timing check (375 px, touch, offline): replays the #131 princess sequence through the real page.

  python scripts/check_reader_timing.py [--url http://127.0.0.1:8020] [--port 8020] [--delays 0,400]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with Chromium's fake
microphone (no gateway, no audio stored) and holds «Mantén premut i llegeix» on the first sentence of
«La princesa i el pèsol». Every `/api/llegir/segueix` request is answered with the REAL alignment
(`app.domain.alineacio.segueix`) of a scripted synthetic transcript, after a simulated network delay (0 and 400 ms).
Functional assertions (no wall-clock thresholds): the ready target is word 0; «Una i» confirms only word 0 with cursor
on word 1 and no skipped-word cue; the shorter «Una vegada» preview preserves every confirmed word identity and does not
move the cursor back; confirmed words never drop across the sequence.
Reports, in ms: ready target, capture start -> first confirmed green (`.ok` only, not `.aprox`), and the gaps between
later confirmed advances (previews that change nothing are listed apart). The numbers are SYNTHETIC (scripted
transcripts, mock ASR, local server); they are not the live Whisper latency and do not replace the team trials (#16).
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.domain.alineacio import segueix  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
TITLE = "La princesa i el pèsol"
TRANSCRIPTS = ["Una i", "Una vegada era un", "Una vegada",
               "Una vegada era un príncep. Volia casar-se amb una princesa"]
SNAP = """() => { const s = [...document.querySelectorAll('#frase span[data-fase=actual]')];
  const has = (e, c) => e.classList.contains(c);
  const idx = (pred) => s.reduce((a, e, i) => (pred(e) ? (a.push(i), a) : a), []);
  return {ok: idx(e => has(e, 'ok')), aprox: idx(e => has(e, 'aprox')),
          amber: idx(e => has(e, 'falta') || has(e, 'escolta')),
          actual: s.findIndex(e => has(e, 'actual'))}; }"""
OBSERVER = """() => { window.__log = []; window.__t0 = null; const snap = %s; let last = '';
  const rec = () => { const v = snap(), k = JSON.stringify(v); if (k !== last) { last = k; window.__log.push({t: performance.now(), ...v}); } };
  const b = document.getElementById('llegeix');
  new MutationObserver(() => { if (b.getAttribute('aria-pressed') === 'true' && window.__t0 === null) window.__t0 = performance.now(); })
    .observe(b, {attributes: true, attributeFilter: ['aria-pressed']});
  new MutationObserver(rec).observe(document.getElementById('frase'), {subtree: true, childList: true, attributes: true});
  rec(); }""" % SNAP


def _state_key(s: dict) -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...], int]:
    return (tuple(s["ok"]), tuple(s["aprox"]), tuple(s["amber"]), s["actual"])


def evaluate_run(tag: str, ready: dict, previews: list[dict], log: list[dict], t0: float | None, check) -> dict:
    """Verify word-level confirmed states and compute synthetic timing metrics."""
    check(ready["actual"] == 0, f"[{tag}] ready target is word 0 (got {ready['actual']})")
    check(len(previews) >= len(TRANSCRIPTS), f"[{tag}] {len(previews)} previews answered")
    check(t0 is not None, f"[{tag}] capture start observed")
    if t0 is None:
        return {"first_ms": None, "advances_ms": [], "gaps_ms": [], "unchanged": [], "confirmed_steps": []}

    after = [e for e in log if e["t"] >= t0]
    # state visible after each preview: last snapshot taken before the next preview was answered
    states: list[dict | None] = []
    for k, p in enumerate(previews[:len(TRANSCRIPTS)]):
        nxt = previews[k + 1]["t"] if k + 1 < len(previews) else float("inf")
        seen = [e for e in after if p["t"] <= e["t"] < nxt]
        states.append(seen[-1] if seen else (states[-1] if states else None))

    if len(states) >= 3 and all(states[:3]):
        s1, s2, s3 = states[0], states[1], states[2]
        assert s1 is not None and s2 is not None and s3 is not None
        check(
            s1["ok"] == [0] and not s1["aprox"] and not s1["amber"] and s1["actual"] == 1,
            f"[{tag}] «Una i» confirms only word 0, cursor at 1, no amber "
            f"(ok={s1['ok']}, aprox={s1['aprox']}, amber={s1['amber']}, actual={s1['actual']})",
        )
        lost = sorted(set(s2["ok"]) - set(s3["ok"]))
        added = sorted(set(s3["ok"]) - set(s2["ok"]))
        check(
            bool(s2["ok"]) and not lost and not added and s3["actual"] >= s2["actual"],
            f"[{tag}] shorter «Una vegada» preserves confirmed word identities and cursor "
            f"(ok {s2['ok']}->{s3['ok']}, lost={lost}, added={added}, actual {s2['actual']}->{s3['actual']})",
        )
        seen_ok: set[int] = set(ready["ok"])
        dropped: list[tuple[list[int], list[int]]] = []
        for e in after:
            cur_ok = set(e["ok"])
            if not seen_ok.issubset(cur_ok):
                dropped.append((sorted(seen_ok - cur_ok), sorted(cur_ok)))
            seen_ok |= cur_ok
        check(not dropped, f"[{tag}] confirmed words never lost across sequence (dropped={dropped})")
        check(all(not e["amber"] for e in after), f"[{tag}] no amber at any point of the sequence")
    else:
        check(False, f"[{tag}] enough visible states to assert")

    greens = [e for e in after if e["ok"]]
    first = greens[0]["t"] - t0 if greens else None
    check(first is not None, f"[{tag}] a confirmed green appeared")

    # confirmed advances = snapshots where the set of confirmed `.ok` word indices strictly grows without losses
    adv: list[float] = []
    confirmed_steps: list[list[int]] = []
    confirmed: set[int] = set(ready["ok"])
    best_actual = ready["actual"]
    for e in after:
        cur_ok = set(e["ok"])
        if confirmed.issubset(cur_ok) and cur_ok > confirmed and e["actual"] >= best_actual:
            adv.append(e["t"] - t0)
            confirmed_steps.append(sorted(cur_ok))
            confirmed = cur_ok
            best_actual = max(best_actual, e["actual"])

    unchanged = [
        p["n"] + 1 for k, p in enumerate(previews[:len(TRANSCRIPTS)])
        if k > 0 and states[k] is not None and states[k - 1] is not None
        and _state_key(states[k]) == _state_key(states[k - 1])
    ]
    gaps = [round(b - a) for a, b in zip(adv, adv[1:])]
    print(f"     [{tag}] SYNTHETIC ready target=word {ready['actual']}; capture start -> first confirmed green="
          f"{round(first) if first is not None else 'n/a'} ms; confirmed advances at {[round(v) for v in adv]} ms "
          f"(words={confirmed_steps}); intervals between advances={gaps} ms; "
          f"previews with unchanged view: {unchanged or 'none'}")
    return {
        "first_ms": round(first) if first is not None else None,
        "advances_ms": [round(v) for v in adv],
        "gaps_ms": gaps,
        "unchanged": unchanged,
        "confirmed_steps": confirmed_steps,
    }


def run(url: str, delay_ms: int, check) -> dict:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=FAKE_MIC)
        ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                             has_touch=True, permissions=["microphone"], bypass_csp=True)
        ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');")
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        previews: list[dict] = []  # one per answered preview: index, transcript, answer time (page clock)

        def preview(route):
            k = len(previews)
            sentit = TRANSCRIPTS[k] if k < len(TRANSCRIPTS) else TRANSCRIPTS[-1]
            esperat = page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim()).join(' ')")
            if delay_ms:
                time.sleep(delay_ms / 1000)
            previews.append({"n": k, "sentit": sentit, "t": page.evaluate("performance.now()")})
            route.fulfill(status=200, content_type="application/json",
                          json={**segueix(esperat, sentit), "sentit": sentit})

        page.route("**/api/llegir/segueix", preview)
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
        ready = page.evaluate(SNAP)
        # wait until every scripted transcript has been answered and shown
        deadline = time.time() + 20
        while len(previews) < len(TRANSCRIPTS) and time.time() < deadline:
            page.wait_for_timeout(200)
        page.wait_for_timeout(delay_ms + 400)
        log, t0 = page.evaluate("window.__log"), page.evaluate("window.__t0")
        touch("touchEnd")
        page.wait_for_timeout(1500)
        br.close()

    return evaluate_run(f"{delay_ms} ms delay", ready, previews, log, t0, check)


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mobil import wait_up

    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8020)
    ap.add_argument("--delays", default="0,400", help="comma-separated simulated network delays in ms")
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
        for d in [int(v) for v in a.delays.split(",") if v.strip()]:
            run(url, d, check)
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print("reader timing: " + ("FAILED: " + "; ".join(fails) if fails else "all checks passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
