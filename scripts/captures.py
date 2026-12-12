"""Screenshot review of a page at every size of the redesign brief (docs/disseny-app.md), light and dark, and with
reduced motion. Dev only (needs Playwright + a Chromium, not in requirements.txt).

  python scripts/captures.py /static/inici/index.html --out /tmp/captures/inici [--url http://127.0.0.1:8000]
         [--sizes 1440x900,390x844] [--temes clar,fosc] [--moviment] [--espera 1200] [--chromium /path/to/chrome]

The page opens as a logged-in child (localStorage: sessio, alumne «Aya», classe DEMO). Prints, per shot, the console
errors and whether the page scrolls sideways. `--chromium` (or $CHROMIUM) points at a Chromium when Playwright's own
download is not installed.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

MIDES = ["1440x900", "1024x768", "768x1024", "390x844", "320x568", "844x390"]
TACTIL = {"390x844", "320x568", "844x390", "768x1024"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ruta")
    ap.add_argument("--out", default="/tmp/captures")
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--sizes", default=",".join(MIDES))
    ap.add_argument("--temes", default="clar,fosc")
    ap.add_argument("--moviment", action="store_true", help="also shoot with prefers-reduced-motion")
    ap.add_argument("--espera", type=int, default=1200, help="ms after load before the shot")
    ap.add_argument("--chromium", default=os.environ.get("CHROMIUM"))
    ap.add_argument("--local", default="{}", help="extra localStorage JSON")
    ap.add_argument("--accio", default="", help="JS to run after load (before the wait)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    local = {"sessio": "1", "alumne": "Aya", "classe": "DEMO", **json.loads(a.local)}
    with sync_playwright() as pw:
        kw = {"executable_path": a.chromium, "args": ["--no-sandbox", "--no-zygote"]} if a.chromium else {}
        b = pw.chromium.launch(**kw)
        motions = ["no-preference", "reduce"] if a.moviment else ["no-preference"]
        for mida in a.sizes.split(","):
            w, h = (int(x) for x in mida.split("x"))
            for tema in a.temes.split(","):
                for mov in motions:
                    ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=mida in TACTIL,
                                        is_mobile=mida in TACTIL and w < 900, device_scale_factor=1,
                                        color_scheme="dark" if tema == "fosc" else "light", reduced_motion=mov)
                    ctx.add_init_script(f"for (const [k, v] of Object.entries({json.dumps(local)})) localStorage.setItem(k, v);")
                    pg = ctx.new_page()
                    errors: list[str] = []
                    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
                    pg.on("pageerror", lambda e: errors.append(str(e)))
                    pg.goto(a.url + a.ruta, wait_until="networkidle")
                    if a.accio:
                        pg.evaluate(a.accio)
                    pg.wait_for_timeout(a.espera)
                    nom = f"{mida}-{tema}{'-rm' if mov == 'reduce' else ''}.png"
                    pg.screenshot(path=str(out / nom))
                    hs = pg.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
                    print(nom, "HSCROLL" if hs else "ok", "|".join(errors)[:400])
                    ctx.close()
        b.close()


if __name__ == "__main__":
    main()
