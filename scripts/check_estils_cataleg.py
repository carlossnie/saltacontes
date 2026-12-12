"""Native drawings check for the «Paper retallat», «Ombres xineses», and «Plastilina» styles (#360, #379).

  python scripts/check_estils_cataleg.py [--port 8360] [--url URL] [--out DIR]

Opens /static/galeria/cataleg.html?estil=paper|ombres|plastilina (every catalogue character and place, still) and
/static/galeria/index.html?estil=... on mock models, then checks per style:
  - 0 console / JS errors;
  - every character and place is the style's own drawing (no borrowed `.generic` / `.prop` «Conte dibuixat» art);
  - every figure renders a non-empty drawing whose box stays inside its viewBox (no clipping).
Optional --out saves a full-page still per style. Needs `pip install playwright && python -m playwright install
chromium` (dev only). Exit 1 on any FAIL.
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

ESTILS = ("paper", "ombres", "plastilina")
FIGURES = """() => [...document.querySelectorAll('figure')].map((f) => {
  const s = f.querySelector('svg'), vb = s.viewBox.baseVal, g = s.querySelector(':scope > g');
  const a = f.querySelector('.actor'); const b = (a || g).getBBox(); const lloc = !a;
  return { nom: f.querySelector('figcaption').textContent, lloc, generic: !!f.querySelector('.generic, .prop'),
    w: b.width, h: b.height, x: b.x, y: b.y, vb: [vb.x, vb.y, vb.width, vb.height], n: s.querySelectorAll('path,polygon,circle,ellipse,rect').length };
})"""


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8360)
    ap.add_argument("--out")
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
    out = Path(a.out) if a.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        with sync_playwright() as p:
            br = p.chromium.launch()
            for estil in ESTILS:
                page = br.new_page(viewport={"width": 1280, "height": 900})
                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
                page.goto(f"{url}/static/galeria/cataleg.html?estil={estil}")
                page.wait_for_selector("#llocs figure")
                page.wait_for_timeout(500)
                figs = page.evaluate(FIGURES)
                check(len(figs) >= 23, f"{estil}: {len(figs)} figures (12 characters + 11 places)")
                borrowed = [f["nom"] for f in figs if f["generic"]]
                check(not borrowed, f"{estil}: all native drawings (borrowed: {borrowed})")
                buits = [f["nom"] for f in figs if f["n"] < 3 or f["w"] < 20 or f["h"] < 20]
                check(not buits, f"{estil}: no empty drawings ({buits})")
                # a character's full-size box must sit inside its frame (places are full-bleed backgrounds by design)
                fora = [f["nom"] for f in figs
                        if not f["lloc"] and (f["x"] < f["vb"][0] - 1 or f["y"] < f["vb"][1] - 1
                        or f["x"] + f["w"] > f["vb"][0] + f["vb"][2] + 1 or f["y"] + f["h"] > f["vb"][1] + f["vb"][3] + 1)]
                check(not fora, f"{estil}: nothing clipped by its frame ({fora})")
                if out:
                    page.screenshot(path=str(out / f"cataleg-{estil}.png"), full_page=True)
                page.goto(f"{url}/static/galeria/index.html?estil={estil}")
                page.wait_for_timeout(1500)
                check(not errors, f"{estil}: 0 console/JS errors ({errors[:3]})")
                page.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    print("FAILED" if fails else "ALL OK")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
