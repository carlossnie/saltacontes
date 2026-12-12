"""Sound check in a real browser (#283): measures what is actually heard, not that a callback ran.

  python scripts/check_so_browser.py [--port 8283] [--url URL]

Starts the backend on mock models (unless --url) and serves a fixed, non-silent speech WAV for /api/tts (the mock
voice is silence). Every level is read from an AnalyserNode after the master limiter (comu/so.js sondaSortida()),
i.e. the signal that reaches the speakers and the video export:
  1. Llegir «Escolta el conte», before/after: the same quiet and loud Matxa-like samples raw vs normalised (#283);
  2. first play, replay, changing books, mute (silence), voice slider at 50 % (≈ -6 dB);
  3. effects on previously silent books (no action, quiet actions, pages with no scene), effects slider at 0;
  4. Escriure: a new story sounds (voice + effect) and the video export records an audio track;
  5. the same at 375 px (touch phone).
Needs `pip install playwright && python -m playwright install chromium` (dev only). Exit 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "tests"))
from app.core.audio_conv import normalitza_veu  # noqa: E402
from test_veu_nivell import parla  # noqa: E402  (the speech-like sample of the unit test)

# sample the output for `ms`: active RMS (blocks above -50 dBFS), peak, and how many blocks sounded
MESURA = """(ms) => { window.__mesura = (async () => {
  const so = await import('/static/comu/so.js'); const an = so.sondaSortida(); if (!an) return null;
  const b = new Float32Array(an.fftSize); let ea = 0, act = 0, pic = 0; const t0 = performance.now();
  while (performance.now() - t0 < ms) {
    an.getFloatTimeDomainData(b); let s = 0;
    for (const x of b) { s += x * x; if (Math.abs(x) > pic) pic = Math.abs(x); }
    const r = Math.sqrt(s / b.length); if (r > 0.003) { ea += r * r; act++; }
    await new Promise((ok) => setTimeout(ok, 25));
  }
  return { rms: act ? Math.sqrt(ea / act) : 0, pic, act, sons: so.sonsFets() };
})(); }"""
DESA = "async ([k, v]) => { const m = await import('/static/comu/ajustos.js'); m.desa(k, v); }"


def db(x: float) -> float:
    return 20 * math.log10(max(x, 1e-6))


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8283)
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

    veus = {"fluixa": parla(0.05, segons=4), "forta": parla(0.4, segons=4)}
    servir = {"wav": veus["fluixa"]}
    try:
        wait_up(url)
        with sync_playwright() as p:
            br = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])

            def obre(ctx, path, prep=None):
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.route("**/api/tts", lambda r: r.fulfill(status=200, body=servir["wav"], content_type="audio/wav"))
                page.goto(url + "/")
                page.evaluate("localStorage.alumne = 'Prova283'; localStorage.classe = 'T283'; "
                              "localStorage.setItem('saltacontes.so', '1'); localStorage.removeItem('saltacontes.ajustos')")
                if prep:
                    page.evaluate(prep)
                page.goto(url + path)
                page.mouse.click(5, 5)  # a gesture: the audio unlocks as it would for a child
                page.wait_for_timeout(2500)  # the book opens by itself
                return page, errors

            def escolta(page, ms=3500):
                page.evaluate(MESURA, ms)
                page.locator("#escolta").click()
                r = page.evaluate("window.__mesura")
                if page.get_attribute("#escolta", "aria-pressed") == "true":
                    page.locator("#escolta").click()  # stop it
                page.wait_for_timeout(200)
                return r

            def llegir(vp, nom):
                ctx = br.new_context(viewport=vp, has_touch=vp["width"] < 500, is_mobile=vp["width"] < 500)
                page, errors = obre(ctx, "/static/llegir/index.html?conte=drac-petit&lliure=1")
                mides = {}
                for k, wav in veus.items():
                    for fase, cos in (("abans", wav), ("després", normalitza_veu(wav))):
                        servir["wav"] = cos
                        mides[(k, fase)] = escolta(page)
                for k in veus:
                    r0, r1 = mides[(k, "abans")], mides[(k, "després")]
                    print(f"     [{nom}] veu {k}: abans {db(r0['rms']):6.1f} dBFS RMS / pic {db(r0['pic']):5.1f}  →  "
                          f"després {db(r1['rms']):6.1f} / {db(r1['pic']):5.1f}")
                    check(r1["pic"] <= 1.0, f"[{nom}] {k}: no clipping at the output")
                r0, r1 = mides[("fluixa", "abans")], mides[("fluixa", "després")]
                check(r0["act"] > 0 and db(r1["rms"]) - db(r0["rms"]) > 6,
                      f"[{nom}] 1. the quiet voice is clearly louder (+{db(r1['rms']) - db(r0['rms']):.1f} dB)")
                ra, rb = mides[("fluixa", "després")], mides[("forta", "després")]
                check(abs(db(ra["rms"]) - db(rb["rms"])) < 3, f"[{nom}] 1. quiet and loud sentences now match "
                      f"({db(ra['rms']):.1f} vs {db(rb['rms']):.1f} dBFS)")
                servir["wav"] = normalitza_veu(veus["fluixa"])
                rep = escolta(page)
                check(abs(db(rep["rms"]) - db(ra["rms"])) < 1.5, f"[{nom}] 2. replay sounds the same ({db(rep['rms']):.1f} dBFS)")
                page.evaluate(DESA, ["volumVeu", 0.5])
                mig = escolta(page)
                check(-8 < db(mig["rms"]) - db(ra["rms"]) < -4,
                      f"[{nom}] 2. voice slider 50 % → {db(mig['rms']) - db(ra['rms']):.1f} dB")
                page.evaluate(DESA, ["volumVeu", 1])
                page.evaluate(DESA, ["so", False])
                page.wait_for_timeout(600)  # the mute fades in 50 ms (no click); let the previous tail die out
                mut = escolta(page)
                check(mut["act"] == 0, f"[{nom}] 2. mute: nothing reaches the output ({mut['act']} sounding blocks)")
                page.evaluate(DESA, ["so", True])
                page.close()

                # 2-3. changing books, previously silent ones: turn every page in free mode and listen
                for conte in ("la-llavor", "la-princesa-i-el-pesol", "adeu-orenetes"):
                    page, errors = obre(ctx, f"/static/llegir/index.html?conte={conte}&lliure=1")
                    page.evaluate(MESURA, 9000)
                    girs = 0
                    for _ in range(4):
                        bt = page.locator("button.passa.endavant")
                        if bt.count() and bt.first.is_enabled():
                            bt.first.click()
                            girs += 1
                        page.wait_for_timeout(1800)
                    r = page.evaluate("window.__mesura")
                    check(r["sons"] >= girs and r["act"] > 0,
                          f"[{nom}] 3. «{conte}»: {r['sons']} effects over {girs} turns, heard "
                          f"(peak {db(r['pic']):.1f} dBFS)")
                    check(not errors, f"[{nom}] 3. «{conte}»: no page errors {errors[:2]}")
                    page.close()
                page, _ = obre(ctx, "/static/llegir/index.html?conte=la-llavor&lliure=1")
                page.evaluate(DESA, ["volumEfectes", 0])
                page.evaluate(MESURA, 5000)
                for _ in range(2):
                    page.locator("button.passa.endavant").first.click()
                    page.wait_for_timeout(1800)
                r = page.evaluate("window.__mesura")
                check(r["act"] == 0, f"[{nom}] 3. effects slider at 0: silent ({r['act']} sounding blocks)")
                page.evaluate(DESA, ["volumEfectes", 1])
                page.close()
                ctx.close()

            def escriure(vp, nom):
                ctx = br.new_context(viewport=vp, has_touch=vp["width"] < 500, is_mobile=vp["width"] < 500,
                                     accept_downloads=True)
                servir["wav"] = normalitza_veu(veus["fluixa"])
                page, errors = obre(ctx, "/static/escriure/index.html?moviment=ple")
                page.evaluate(MESURA, 5000)
                page.locator("#text").click()
                page.keyboard.type("El drac vola per sobre del castell. ", delay=8)
                r = page.evaluate("window.__mesura")
                check(r["sons"] >= 1 and db(r["rms"]) > -30,
                      f"[{nom}] 4. a new story sounds: {r['sons']} effects, voice+effects {db(r['rms']):.1f} dBFS RMS")
                pistes = page.evaluate("""async () => { const so = await import('/static/comu/so.js');
                    const s = so.flux(); return s ? s.getAudioTracks().length : 0; }""")
                check(pistes >= 1, f"[{nom}] 4. the video export gets the mixed audio track ({pistes})")
                check(not errors, f"[{nom}] 4. no page errors {errors[:2]}")
                ctx.close()

            for vp, nom in (({"width": 1280, "height": 860}, "escriptori"), ({"width": 375, "height": 740}, "375px")):
                llegir(vp, nom)
                escriure(vp, nom)
            br.close()
    finally:
        if srv:
            srv.terminate()
    print(f"\n{len(fails)} FAIL" if fails else "\nall ok")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
