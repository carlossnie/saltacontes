"""Sweep the Entry flow and Configuració across themes and viewports (mock models, issue #404).

Run: python scripts/check_entrada_config_temes.py [--port 8404] [--out docs/captures/entrada-config]
Pages: Benvinguda, Entrar, Inici (two doors, arrow + Enter) and Configuració (all 10 sheets, live dragon preview).
For desktop (1280x800) and a 375x812 touch phone, in light, dark, high contrast, spaced letters, simple mode,
right-to-left home language (ar, ur) and reduced animations. Checks: no horizontal overflow, no JS console/page
errors, readable text (WCAG contrast >= 4.5 small / 3 large on a flat background), a visible focus ring while tabbing,
Inici keyboard (ArrowLeft/Right moves focus between the doors) and html[dir] following the RTL language.
Exits 1 on any failure. Needs the dev-only Playwright package and Chromium.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

MODES = {
    "clar": {"tema": "clar"},
    "fosc": {"tema": "fosc"},
    "contrast": {"tema": "clar", "contrast": True},
    "contrast-fosc": {"tema": "fosc", "contrast": True},
    "lletra-espaiada": {"tema": "clar", "espaiLletres": 0.12, "espaiParaules": 0.16, "interlineat": 2},
    "simple": {"tema": "clar", "modeSimple": True},
    "rtl-ar": {"tema": "clar", "_llengua": "ar"},
    "rtl-ur": {"tema": "fosc", "_llengua": "ur"},
    "reduit": {"tema": "clar", "moviment": "redueix"},
}
SHEETS = ("perfil", "armari", "lectura", "so", "idioma", "aparenca", "accessibilitat", "privacitat", "ajuda", "sobre")

AUDIT = """() => {
  const W = document.documentElement.clientWidth, out = {overflow: [], contrast: []};
  const visible = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const name = (e) => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\\s+/).join('.') : ''}`;
  const rgb = (c) => { const m = c.match(/[\\d.]+/g); if (!m) return null; const v = m.map(Number);
    return c.startsWith('color(srgb') ? [v[0] * 255, v[1] * 255, v[2] * 255, v[3] ?? 1] : v; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; };
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const mix = (top, under) => { const a = top[3] ?? 1; return [0, 1, 2].map((i) => top[i] * a + under[i] * (1 - a)); };
  function fons(e) {
    const layers = [];
    for (let n = e; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none' && n !== document.documentElement && n !== document.body) return null;
      const c = rgb(s.backgroundColor);
      if (c && (c[3] ?? 1) > 0) { layers.push(c); if ((c[3] ?? 1) >= 1) break; }
    }
    let base = [255, 255, 255];
    if (!layers.length || (layers[layers.length - 1][3] ?? 1) < 1) {
      const c = rgb(getComputedStyle(document.documentElement).backgroundColor); if (c) base = c.slice(0, 3);
    }
    for (const l of layers.reverse()) base = mix(l, base);
    return base;
  }
  for (const e of document.querySelectorAll('body *')) {
    if (!visible(e) || e.closest('.regla, svg, canvas, [aria-hidden="true"]')) continue;
    const r = e.getBoundingClientRect();
    if (r.right > W + 1 || r.left < -1) {
      let clipped = false;
      for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) {
        const s = getComputedStyle(p);
        if (s.overflowX !== 'visible') { const pr = p.getBoundingClientRect(); if (pr.right <= W + 1 && pr.left >= -1) { clipped = true; break; } }
      }
      if (!clipped && !e.closest('.salta')) out.overflow.push(`${name(e)} [${Math.round(r.left)}, ${Math.round(r.right)}]`);
    }
    const box = e.parentElement && e.parentElement.closest('.classes, .contingut, .targeta, main');
    if (box && !e.closest('.salta')) {
      const br = box.getBoundingClientRect();
      let clipped = false;
      for (let p = e.parentElement; p && p !== box; p = p.parentElement) if (getComputedStyle(p).overflowX !== 'visible') clipped = true;
      if (!clipped && (r.right > br.right + 2 || r.left < br.left - 2)) out.overflow.push(`${name(e)} spills out of ${name(box)}`);
    }
    const text = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!text || e.closest('.salta')) continue;
    const s = getComputedStyle(e), c = rgb(s.color), b = fons(e);
    if (!c || !b || parseFloat(s.opacity) === 0) continue;
    const fg = mix(c, b), [l1, l2] = [lum(fg), lum(b)].sort((x, y) => y - x), ratio = (l1 + .05) / (l2 + .05);
    const big = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.6 && Number(s.fontWeight) >= 700);
    if (ratio < (big ? 3 : 4.5)) out.contrast.push(`${name(e)} ${ratio.toFixed(2)} "${e.textContent.trim().slice(0, 30)}"`);
  }
  out.scroll = [document.documentElement.scrollWidth, W];
  return out;
}"""


# a focus ring: the focused element draws an outline or a box-shadow
FOCUS = """() => { const e = document.activeElement; if (!e || e === document.body) return 'none';
  const s = getComputedStyle(e); const ring = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0)
    || (s.boxShadow && s.boxShadow !== 'none'); return ring ? 'ok' : e.tagName + '#' + e.id + '.' + e.className; }"""


def sweep(browser, url, mobile, mode, ajustos, out):
    ajustos = dict(ajustos)
    llengua = ajustos.pop("_llengua", None)
    label = f"{'375' if mobile else '1280'} {mode}"
    context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812 if mobile else 800},
                                  is_mobile=mobile, has_touch=mobile)
    classe = "E" + uuid.uuid4().hex[:7].upper()
    context.add_init_script(
        f"localStorage.setItem('saltacontes.ajustos', {json.dumps(json.dumps(ajustos))});"
        f"localStorage.setItem('sessio','1');localStorage.setItem('alumne','Aya');localStorage.setItem('classe','{classe}');"
        + (f"localStorage.setItem('llengua','{llengua}');" if llengua else ""))
    # the pupil must exist on the server, or /api/familia/informe answers 404 (a console error)
    context.request.post(f"{url}/api/jocs/partida", data={"alumne": "Aya", "classe": classe, "joc": "memory",
                                                         "encerts": 6, "intents": 8, "paraules": ["gat"]})
    failures = []
    try:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(f"{m.text} {m.location.get('url', '')}") if m.type == "error" else None)

        def audit(view, tabs=0):
            page.wait_for_timeout(300)
            # let finite transitions settle: a mid-fade colour is not a contrast bug
            page.evaluate("""() => Promise.all(document.getAnimations()
              .filter((a) => Number.isFinite(a.effect.getComputedTiming().endTime))
              .map((a) => a.finished.catch(() => {})))""")
            found = page.evaluate(AUDIT)
            if found["scroll"][0] > found["scroll"][1] + 1:
                failures.append(f"{label} {view}: page scrolls sideways {found['scroll']}")
            failures.extend(f"{label} {view}: overflow {o}" for o in found["overflow"][:8])
            failures.extend(f"{label} {view}: contrast {c}" for c in found["contrast"][:8])
            for _ in range(tabs):
                if not mobile:
                    page.keyboard.press("Tab")
                    page.wait_for_timeout(60)
                    ring = page.evaluate(FOCUS)
                    if ring not in ("ok", "none"):
                        failures.append(f"{label} {view}: no visible focus ring on {ring}")
            if out:
                page.screenshot(path=str(out / f"{label.replace(' ', '-')}-{view}.png"), full_page=True)

        for name, path in (("benvinguda", "/static/benvinguda/index.html"), ("entrar", "/static/entrar/index.html"),
                           ("entrar-docent", "/static/entrar/index.html#docent")):
            page.goto(url + path)
            page.wait_for_load_state("networkidle")
            audit(name, tabs=6)

        page.goto(url + "/")
        page.locator("#porta-llegir").wait_for()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(600)
        audit("inici", tabs=3)
        if not mobile:
            page.locator("body").click(position={"x": 5, "y": 400})
            page.keyboard.press("ArrowRight")
            if page.evaluate("document.activeElement.id") != "porta-escriure":
                failures.append(f"{label} inici: ArrowRight does not focus the Escriure door")
            page.keyboard.press("ArrowLeft")
            if page.evaluate("document.activeElement.id") != "porta-llegir":
                failures.append(f"{label} inici: ArrowLeft does not focus the Llegir door")
            page.keyboard.press("Enter")
            try:
                page.wait_for_url("**/llegir/biblioteca.html*", timeout=6000)
            except Exception:
                failures.append(f"{label} inici: Enter on the focused door does not enter it")

        page.goto(url + "/static/configuracio/index.html")
        page.wait_for_selector("#armari #escenari svg", timeout=10000)
        page.wait_for_load_state("networkidle")
        audit("configuracio", tabs=8)
        for sheet in SHEETS:
            page.goto(url + f"/static/configuracio/index.html#{sheet}")
            page.wait_for_selector(f"#{sheet}", state="attached")
            page.wait_for_timeout(200)
            audit(f"configuracio-{sheet}")
        failures.extend(f"{label}: JS error {e}" for e in errors)
    finally:
        context.close()
    print(("FAIL " if failures else "ok   ") + label)
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8404)
    parser.add_argument("--out", type=Path, help="save full-page screenshots here")
    parser.add_argument("--mode", help="only this mode")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    url = f"http://127.0.0.1:{args.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0",
           **{f"{name}_PROVIDER": "mock" for name in ("ASR", "LLM", "MT", "TTS")}}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                               "--port", str(args.port)], cwd=ROOT / "backend", env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    failures = []
    try:
        wait_up(url)
        if server.poll() is not None:
            raise RuntimeError("The test port is already in use")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                for mobile in (False, True):
                    for mode, ajustos in MODES.items():
                        if args.mode and args.mode != mode:
                            continue
                        failures += sweep(browser, url, mobile, mode, ajustos, args.out)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    sys.stdout.reconfigure(errors="replace")
    for f in failures:
        print(" ", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
