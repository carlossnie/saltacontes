"""Frame-time check of the 2D engine during camera moves across visual styles (#385, #416).

  python scripts/check_motor_perf.py [--port 8385] [--url URL] [--budget-p95 MS] [--estil ESTIL]

Plays a multi-beat scene (establishing shot, close-ups, a flight, a jump with screen shake) through `pinta()` on
/static/galeria/ and samples requestAnimationFrame deltas for each style at desktop (1280 px) and phone (375 px)
widths. Asserts 0 console / JS errors and p95 frame time under the budget; reports p50, p95, max and dropped
frames (> 25 ms). Headless software rendering is slower than a phone GPU: compare before/after, not absolutes.
Needs `pip install playwright && python -m playwright install chromium` (dev only). Exit 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

ESTILS = ("dibuixat", "drac_pintat", "paper", "ombres", "plastilina")
VIEWPORTS = {"desktop": (1280, 900), "mobil": (375, 740)}

RUN = """async (estil) => {
  const { pinta, triaEstil } = await import('/static/comu/escena.js');
  triaEstil(estil);
  const stage = document.createElement('div');
  stage.className = 'escenari';
  stage.style.cssText = 'width:100%;aspect-ratio:1200/600';
  document.body.replaceChildren(stage);
  const p = (id, emocio = null) => ({ id, emocio });
  const fa = (qui, verb, relacio = null, desti = null) => ({ qui, fa: verb, relacio, desti });
  const e = (text, lloc, personatges, accions = []) => ({ text, lloc, personatges, accions });
  const escenes = [
    e('Hi havia una vegada un drac petit que vivia al bosc.', 'bosc', [p('drac')]),
    e('Una nena va arribar al bosc.', 'bosc', [p('drac'), p('nena')], [fa('nena', 'arribar')]),
    e('El drac va saltar molt alt.', 'bosc', [p('drac', 'content')], [fa('drac', 'saltar')]),
    e('El drac va volar per sobre del castell.', 'castell', [p('drac')], [fa('drac', 'volar', 'sobre', 'castell')]),
    e('La nena va ballar a la muntanya.', 'muntanya', [p('nena', 'content')], [fa('nena', 'ballar')]),
    e('El drac es va posar trist.', 'muntanya', [p('drac', 'trist'), p('nena')], [fa('nena', 'caminar', 'cap_a', 'drac')]),
  ];
  const dt = [];
  let last = performance.now(), on = true;
  const tick = (t) => { if (!on) return; dt.push(t - last); last = t; requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
  for (const s of escenes) await pinta(stage, s);
  on = false;
  return dt.slice(5);
}"""


def stats(dt: list[float]) -> dict:
    s = sorted(dt)
    q = lambda f: s[min(len(s) - 1, int(f * len(s)))]  # noqa: E731
    return {"n": len(s), "p50": q(0.5), "p95": q(0.95), "max": s[-1], "drops": sum(1 for x in s if x > 25)}


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8385)
    ap.add_argument("--budget-p95", type=float, default=34.0, help="max p95 frame time in ms (default 34)")
    ap.add_argument("--viewport", choices=sorted(VIEWPORTS), help="only this viewport")
    ap.add_argument("--estil", choices=ESTILS, help="only this style")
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
    try:
        wait_up(url)
        with sync_playwright() as p:
            br = p.chromium.launch()
            for estil in ESTILS:
                if a.estil and estil != a.estil:
                    continue
                for nom, (w, h) in VIEWPORTS.items():
                    if a.viewport and nom != a.viewport:
                        continue
                    page = br.new_page(viewport={"width": w, "height": h}, has_touch=nom == "mobil")
                    errors: list[str] = []
                    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                    page.goto(f"{url}/static/galeria/index.html?estil={estil}&moviment=ple")
                    page.wait_for_timeout(300)
                    page.evaluate("() => { for (const t of window.__t ?? []) clearTimeout(t); document.querySelector('main')?.remove(); }")
                    st = stats(page.evaluate(RUN, estil))
                    ok = not errors and st["p95"] <= a.budget_p95 and st["n"] > 60
                    print(f"{'ok  ' if ok else 'FAIL'} {estil:12s} {nom:8s} frames={st['n']:4d} p50={st['p50']:.1f}ms "
                          f"p95={st['p95']:.1f}ms max={st['max']:.0f}ms dropped(>25ms)={st['drops']} errors={len(errors)}")
                    if errors:
                        print("     ", errors[:3])
                    if not ok:
                        fails.append(f"{estil}/{nom}")
                    page.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    print("FAILED " + ", ".join(fails) if fails else "ALL OK")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
