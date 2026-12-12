"""Phone app (movil/) screenshots + "nothing is cut" check.

  python scripts/movil_captures.py [--out DIR] [--url http://127.0.0.1:8031] [--chromium PATH] [--nomes inici,biblioteca]

Starts the backend on mock models (unless --url), opens every screen of the phone app as a touch phone at 360, 375,
390 and 430 px wide (light and dark), with the biggest text size and in landscape, saves screenshots and checks on
each one that nothing is clipped: no sideways scroll, no element past the screen edge (outside the rows meant to
scroll sideways), no text cut by its box (overflow, ellipsis), no image cropped by object-fit. Exits 1 on a problem.
Needs `pip install playwright` and a Chromium (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

# (name, hash route, settings, steps run after the screen shows: a JS snippet that may return a Promise)
PERFIL = {"benvingut": True, "alumne": "Aya", "classe": "DEMO", "llengua": "ar"}
PANTALLES = [
    ("0-hola", "#/hola", {"benvingut": False}, None),
    ("1-inici", "#/", PERFIL, None),
    ("2-biblioteca", "#/biblioteca", PERFIL, None),
    ("3-lectura", "#/llegir/drac-petit", PERFIL, None),
    ("3a-lectura-llegida", "#/llegir/drac-petit", PERFIL, "async () => { const w = (ms) => new Promise(r => setTimeout(r, ms));"
     " document.querySelector('.micro').click(); await w(1500); document.querySelector('.micro').click(); await w(5000); }"),
    ("3b-lectura-paraula", "#/llegir/drac-petit", PERFIL, "async () => { document.querySelectorAll('.lectura .p')[5].click();"
     " await new Promise(r => setTimeout(r, 1500)); }"),
    ("4-lectura-lliure", "#/llegir/drac-petit/lliure", PERFIL, None),
    ("5-escriure", "#/escriure", PERFIL, None),
    ("5a-escriure-mou", "#/escriure", PERFIL, "async () => { const t = document.querySelector('.full-ratllat textarea');"
     " t.value = 'El drac vola sobre el castel. la nena riu al bosc.'; t.dispatchEvent(new Event('input'));"
     " document.querySelector('.accions .boto.principal').click(); await new Promise(r => setTimeout(r, 6000)); }"),
    # a photo of a lined page written in pencil (drawn here: the fixture never leaves the test browser)
    ("5b-escriure-foto", "#/escriure", PERFIL, "async () => { const c = document.createElement('canvas'); c.width = 1200; c.height = 900;"
     " const g = c.getContext('2d'); g.fillStyle = '#e9e3d2'; g.fillRect(0, 0, 1200, 900);"
     " g.strokeStyle = '#9ab8d8'; g.lineWidth = 3; for (let y = 160; y < 900; y += 110) { g.beginPath(); g.moveTo(0, y); g.lineTo(1200, y); g.stroke(); }"
     " const gr = g.createLinearGradient(0, 0, 1200, 900); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,.25)'); g.fillStyle = gr; g.fillRect(0, 0, 1200, 900);"
     " g.fillStyle = '#4a4a55'; g.font = '86px Andika'; g.rotate(-0.03); g.fillText('EL DRAC VOLA', 90, 250); g.fillText('SOBRE EL CASTELL.', 90, 360);"
     " const b = await new Promise(r => c.toBlob(r, 'image/jpeg', .9)); const dt = new DataTransfer();"
     " dt.items.add(new File([b], 'foto.jpg', { type: 'image/jpeg' })); const i = document.querySelector('input[type=file]');"
     " i.files = dt.files; i.dispatchEvent(new Event('change')); await new Promise(r => setTimeout(r, 2500)); }"),
    ("6-jocs", "#/jocs", PERFIL, None),
    ("6a-jocs-troba", "#/jocs/troba", PERFIL, None),
    ("6b-jocs-parelles", "#/jocs/parelles", PERFIL, "async () => { await new Promise(r => setTimeout(r, 800)); document.querySelectorAll('.carta')[0].click(); await new Promise(r => setTimeout(r, 300)); }"),
    ("7-parlar", "#/parlar", PERFIL, None),
    ("7a-parlar-conte", "#/parlar/drac-petit", PERFIL, None),
    ("7b-parlar-resposta", "#/parlar/drac-petit", PERFIL, "async () => { const w = (ms) => new Promise(r => setTimeout(r, ms));"
     " await w(1200); document.querySelector('.accions .rodo:not(.micro)').click(); const i = document.querySelector('.accions form input');"
     " i.value = 'Hi havia un drac petit que vivia al bosc i estava trist.'; i.form.requestSubmit(); await w(5000); }"),
    ("8-ajustos", "#/ajustos", PERFIL, None),
]

# what "cut" means, measured in the page
CHECK_JS = r"""() => {
  const vw = document.documentElement.clientWidth, out = [];
  if (document.documentElement.scrollWidth > vw + 1) out.push(`page scrolls sideways (${document.documentElement.scrollWidth} > ${vw})`);
  const desc = (el) => (el.id ? '#' + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '')) + (el.textContent ? ` «${el.textContent.trim().slice(0, 30)}»` : '');
  const scroller = (el) => el.closest('dialog:not([open])');
  for (const el of document.querySelectorAll('#app *, dialog[open] *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || el.closest('[hidden], svg, .personatge, .amagat-visual, .visualment-amagat')) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if (!scroller(el) && (r.left < -1 || r.right > vw + 1)) out.push(`past the edge: ${desc(el)} [${Math.round(r.left)}..${Math.round(r.right)}]`);
    if (cs.textOverflow === 'ellipsis' || (cs.webkitLineClamp && cs.webkitLineClamp !== 'none')) out.push(`ellipsis/clamp: ${desc(el)}`);
    const tallaX = ['hidden', 'clip'].includes(cs.overflowX), tallaY = ['hidden', 'clip'].includes(cs.overflowY);
    const text = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (text && ((tallaX && el.scrollWidth > el.clientWidth + 1) || (tallaY && el.scrollHeight > el.clientHeight + 1))) out.push(`text cut: ${desc(el)}`);
    if (el.tagName === 'IMG' && el.complete && el.naturalWidth && cs.objectFit === 'cover') {
      const a = el.naturalWidth / el.naturalHeight, b = r.width / r.height;
      if (Math.abs(a - b) / a > 0.04) out.push(`image cropped: ${el.src.split('/').pop()} (${a.toFixed(2)} in ${b.toFixed(2)})`);
    }
    if ((el.tagName === 'BUTTON' || el.tagName === 'A') && !el.closest('.lectura')) {
      if (r.width < 43 || r.height < 43) out.push(`small target ${Math.round(r.width)}x${Math.round(r.height)}: ${desc(el)}`);
    }
  }
  return [...new Set(out)];
}"""


def wait_up(url: str, secs: float = 25) -> None:
    end = time.time() + secs
    while time.time() < end:
        try:
            urllib.request.urlopen(url + "/api/estat", timeout=1)
            return
        except Exception:
            time.sleep(0.3)
    raise SystemExit(f"server not answering at {url}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "captures" / "movil"))
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8031)
    ap.add_argument("--chromium")
    ap.add_argument("--nomes", help="comma-separated screen names (prefix match)")
    ap.add_argument("--rapid", action="store_true", help="only 390 px light/dark (no check matrix)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    url, srv = a.url, None
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "PYTHONPATH": str(ROOT / "backend")}
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(a.port), "--log-level", "warning"],
                               cwd=ROOT / "backend", env=env)
    problemes: list[str] = []
    try:
        wait_up(url)
        pantalles = [p for p in PANTALLES if not a.nomes or any(p[0].split("-", 1)[1].startswith(n) or p[0].startswith(n) for n in a.nomes.split(","))]
        # (width, height, theme, text size, suffix, saved?)
        vistes = [(390, 844, "clar", 2, "", True), (390, 844, "fosc", 2, "", True)]
        if not a.rapid:
            vistes += [(375, 812, "clar", 2, "", True), (360, 740, "clar", 2, "", False), (430, 932, "fosc", 2, "", False),
                       (360, 740, "clar", 3, "-lletra-gran", True), (844, 390, "clar", 2, "-horitzontal", True)]
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=a.chromium, args=["--no-sandbox", "--use-fake-ui-for-media-stream",
                                                                    "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
            for w, hgt, tema, mida, suf, desa in vistes:
                ctx = b.new_context(viewport={"width": w, "height": hgt}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                    locale="ca-ES", color_scheme="dark" if tema == "fosc" else "light")
                ctx.grant_permissions(["microphone"])
                for nom, ruta, ajustos, passos in pantalles:
                    pg = ctx.new_page()
                    errors: list[str] = []
                    pg.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                    pg.goto(f"{url}/movil/?sensesw")
                    pg.evaluate("([a]) => localStorage.setItem('saltacontes.movil', JSON.stringify(a))",
                                [{**ajustos, "tema": tema, "midaText": mida, "guia": False, "so": False}])
                    pg.goto(f"{url}/movil/?sensesw{ruta}")
                    pg.reload()
                    pg.wait_for_selector("main.pantalla h1, main.pantalla .bombolla", timeout=15000)
                    pg.wait_for_load_state("networkidle")
                    if passos:
                        pg.evaluate(passos)
                    pg.wait_for_timeout(1400)
                    pg.evaluate("() => Promise.all([...document.images].filter(i => !i.complete && i.loading !== 'lazy').map(i => new Promise(r => { i.onload = i.onerror = r; })))")
                    for err in errors:
                        problemes.append(f"{nom} {w}x{hgt} {tema}{suf}: JS error {err}")
                    for pr in pg.evaluate(CHECK_JS):
                        problemes.append(f"{nom} {w}x{hgt} {tema}{suf}: {pr}")
                    if desa:
                        pg.screenshot(path=str(out / f"{nom}-{w}x{hgt}-{tema}{suf}.png"))
                    pg.close()
                ctx.close()
            b.close()
    finally:
        if srv:
            srv.terminate()
    for pr in problemes:
        print("CUT:", pr)
    print(json.dumps({"captures": str(out), "problemes": len(problemes)}))
    return 1 if problemes else 0


if __name__ == "__main__":
    raise SystemExit(main())
