"""375 px touch audit of Parlar, Mestres, Famílies, Biblioteca (#289) and Configuració (#288): overflow, clipped controls, JS errors and text contrast.

Variants: default, dark, RTL Arabic, and accessibility settings (contrast alt, spaced letters, simple mode).
Run: python scripts/check_mobil_paper.py [--port 8045] [--out docs/captures/mobil-paper]
Needs the dev-only Playwright package and its Chromium browser. Exits 1 on any failure.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]
from mobil import wait_up  # noqa: E402

PAGES = {
    "parlar": "/static/parlar/index.html?conte=drac-petit",
    "mestre": "/static/mestre/index.html",
    "familia": "/static/familia/index.html",
    "biblioteca": "/static/llegir/biblioteca.html",
    "configuracio": "/static/configuracio/index.html",
}
VARIANTS = {
    "clar": {},
    "fosc": {"tema": "fosc"},
    "arab": {"llengua": "ar", "direccio": "rtl"},
    "accessible": {"contrast": True, "lletra": "dislexia", "espaiLletres": 0.12, "espaiParaules": 0.16,
                   "modeSimple": True},
    "fosc-arab-contrast": {"tema": "fosc", "llengua": "ar", "direccio": "rtl", "contrast": True},
}

JS = r"""() => {
  const root = document.documentElement, out = {overflow: root.scrollWidth - root.clientWidth, clipped: [], contrast: []};
  const vw = root.clientWidth;
  const parse = c => { const m = c.match(/-?[\d.]+(?:e-?\d+)?/g); if (!m) return [0,0,0,0]; const v = m.map(Number);
    return c.startsWith('color(') ? [v[0]*255, v[1]*255, v[2]*255, v[3] ?? 1] : v; };
  const lum = ([r,g,b]) => { const f = v => (v /= 255) <= .03928 ? v/12.92 : ((v+.055)/1.055) ** 2.4; return .2126*f(r)+.7152*f(g)+.0722*f(b); };
  const over = (f, b) => { const a = f[3] ?? 1; return [0,1,2].map(i => f[i]*a + b[i]*(1-a)); };
  const bgOf = el => { let layers = []; for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e); if (cs.backgroundImage !== "none") return null;
      const c = parse(cs.backgroundColor); if (c.length < 4) c.push(1);
      layers.push(c); if (c[3] >= 1) break; }
    let base = [255,255,255]; for (const c of layers.reverse()) base = over(c, base); return base; };
  for (const el of document.body.querySelectorAll("*")) {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (cs.display === "none" || cs.visibility === "hidden" || r.width === 0 || r.height === 0) continue;
    if (el.closest("[hidden], dialog:not([open]), script, style")) continue;
    if (r.left < -1 || r.right > vw + 1) {
      let scroller = false; for (let p = el.parentElement; p; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === "auto" || o === "scroll" || o === "hidden") { scroller = true; break; } }
      if (!scroller) out.clipped.push(el.tagName + (el.id ? "#" + el.id : "") + "." + String(el.className).slice(0, 30) + " " + Math.round(r.left) + ".." + Math.round(r.right));
    }
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const bg = bgOf(el); if (!bg) continue;
    const fg = parse(cs.color); if (fg.length < 4) fg.push(1);
    const L1 = lum(over(fg, bg)), L2 = lum(bg), ratio = (Math.max(L1,L2)+.05)/(Math.min(L1,L2)+.05);
    const big = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5) && getComputedStyle(el).opacity !== "0")
      out.contrast.push(el.tagName + (el.id ? "#" + el.id : "") + "." + String(el.className).slice(0, 24) + " " + ratio.toFixed(2) + " «" + el.textContent.trim().slice(0, 24) + "»");
  }
  return out;
}"""


def _seed_pupil(url: str) -> None:
    """Register Aya/DEMO so GET /api/familia/informe (Settings wardrobe & Family) returns 200."""
    body = json.dumps({"alumne": "Aya", "classe": "DEMO", "llengua": "es", "accent": "central"}).encode("utf-8")
    req = urllib.request.Request(
        f"{url}/api/llegir/perfil",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        resp.read()


def _check_view_ui(pname: str, page) -> list[str]:
    """Assert key #289 Library carousel and #288 Settings wardrobe controls are rendered."""
    issues: list[str] = []
    if pname == "biblioteca":
        page.wait_for_selector("#pista > li", timeout=5000)
        if page.locator("#pista > li").count() < 1:
            issues.append("carousel #pista has no tales")
        for sel in ("#sala", "#coleccions", "#obre-filtres", "#terra"):
            if not page.locator(sel).is_visible():
                issues.append(f"{sel} not visible")
    elif pname == "configuracio":
        page.wait_for_selector("#peces > *", timeout=5000)
        for sel in ("#armari", "#escenari", "#saldo"):
            if not page.locator(sel).is_visible():
                issues.append(f"{sel} not visible")
        if page.locator("#parts [role='tab']").count() < 2:
            issues.append("wardrobe #parts tabs missing")
        if page.locator("#peces > *").count() < 1:
            issues.append("wardrobe #peces items missing")
    return issues


def main() -> int:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8045)
    ap.add_argument("--out", default=str(ROOT / "docs" / "captures" / "mobil-paper"))
    ap.add_argument("--contrast", action="store_true", help="also fail on text contrast (always printed)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    url = f"http://127.0.0.1:{a.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0", **{f"{k}_PROVIDER": "mock" for k in ("ASR", "LLM", "MT", "TTS")}}
    srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
                           cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails = 0
    try:
        wait_up(url)
        _seed_pupil(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for vname, ajustos in VARIANTS.items():
                for pname, path in PAGES.items():
                    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                                         has_touch=True, color_scheme="dark" if ajustos.get("tema") == "fosc" else "light")
                    soltes = {k: ajustos[k] for k in ("llengua",) if k in ajustos}
                    ajs = {k: v for k, v in ajustos.items() if k != "llengua"}
                    ctx.add_init_script("localStorage.sessio='1';localStorage.alumne='Aya';localStorage.classe='DEMO';"
                                        f"localStorage.setItem('saltacontes.ajustos',{json.dumps(json.dumps(ajs))});"
                                        + "".join(f"localStorage.setItem('{k}','{v}');" for k, v in soltes.items()))
                    page = ctx.new_page()
                    js_errs: list[str] = []
                    page.on("pageerror", lambda exc: js_errs.append(f"pageerror: {exc}"))
                    page.on("console", lambda msg: js_errs.append(f"console.error: {msg.text}") if msg.type == "error" else None)
                    page.goto(url + path)
                    page.wait_for_load_state("networkidle")
                    page.wait_for_timeout(500)
                    ui_issues = _check_view_ui(pname, page)
                    r = page.evaluate(JS)
                    page.screenshot(path=str(out / f"{pname}-{vname}.png"), full_page=True)
                    bad = r["overflow"] > 1 or r["clipped"] or js_errs or ui_issues or (a.contrast and r["contrast"])
                    fails += bool(bad)
                    print(("FAIL " if bad else "ok   ") + f"{pname:12} {vname:20} overflow={r['overflow']} clipped={len(r['clipped'])} jserr={len(js_errs)} ui={len(ui_issues)} lowcontrast={len(r['contrast'])}")
                    for x in js_errs[:4] + ui_issues[:4] + r["clipped"][:6] + r["contrast"][:8]:
                        print("       ", x)
                    ctx.close()
            br.close()
    finally:
        srv.terminate()
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
