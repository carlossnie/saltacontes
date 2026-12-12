"""Sweep the Paper-theme Mestres and Famílies pages across themes and viewports (mock models, issue #296).

Run: python scripts/check_paper_mestre_familia.py [--port 8296] [--out docs/captures/paper-mestre]
For desktop (1280 px) and a 375 px touch phone, in light, dark, high contrast (light and dark), large text and
simple mode, it opens the one-screen Mestres page (class, a child's side panel, settings, accessibility and new-task dialogs with the tale list open) and
the Famílies report, then the print view of each. Checks: no horizontal overflow (page or any visible element),
no JS console/page errors, and readable text (WCAG contrast >= 4.5 for small, 3 for large text on a flat
background). Exits 1 on any failure. Needs the dev-only Playwright package and Chromium.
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
    "text-gran": {"tema": "clar", "midaText": 5, "midaInterficie": "gran"},
    "simple": {"tema": "clar", "modeSimple": True},
}

# Offending elements: wider than the viewport, or visible text below the WCAG ratio on a flat background.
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


def seed(req, url, classe):
    pupil = {"alumne": "Aya", "classe": classe}
    tale = req.get(url + "/api/llegir/contes/drac-petit").json()
    for index in tale["pagines"][0]["frases"]:
        assert req.post(url + "/api/llegir/intent", form={**pupil, "conte": "drac-petit", "frase": str(index),
                        "text": tale["frases"][index]["text"], "durada_ms": "6000"}).ok
    assert req.post(url + "/api/escriure/escenes", data={**pupil, "text": "El gat salta. El drac vola.",
                    "pagina": "a"}).ok
    assert req.post(url + "/api/jocs/partida", data={**pupil, "joc": "memory", "encerts": 6, "intents": 9,
                    "paraules": ["gat"]}).ok
    assert req.post(url + "/api/escriure/escenes", data={"alumne": "Biel", "classe": classe,
                    "text": "El gat dorm.", "pagina": "b"}).ok


def sweep(browser, url, mobile, mode, ajustos, out):
    classe = "P" + uuid.uuid4().hex[:8].upper()
    context = browser.new_context(viewport={"width": 375 if mobile else 1280, "height": 812},
                                  is_mobile=mobile, has_touch=mobile)
    context.add_init_script(f"localStorage.setItem('saltacontes.ajustos', {json.dumps(json.dumps(ajustos))});")
    failures, label = [], f"{'375' if mobile else '1280'} {mode}"
    try:
        seed(context.request, url, classe)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        # favicon.ico 404 on pages without an icon link (Famílies) is not a page error
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and not m.location.get("url", "").endswith("/favicon.ico") else None)

        def audit(view):
            page.wait_for_timeout(250)
            found = page.evaluate(AUDIT)
            if found["scroll"][0] > found["scroll"][1] + 1:
                failures.append(f"{label} {view}: page scrolls sideways {found['scroll']}")
            failures.extend(f"{label} {view}: overflow {o}" for o in found["overflow"][:8])
            failures.extend(f"{label} {view}: contrast {c}" for c in found["contrast"][:8])
            if out:
                page.screenshot(path=str(out / f"{label.replace(' ', '-')}-{view}.png"), full_page=True)

        def printed(view):
            page.emulate_media(media="print")
            audit(view + "-print")
            page.emulate_media(media="screen")

        page.goto(url + f"/static/mestre/index.html?classe={classe}")
        page.locator("#resum").wait_for()
        page.wait_for_function("document.querySelector('#informe tbody tr')")
        page.wait_for_load_state("networkidle")
        audit("classe")
        printed("classe")
        page.get_by_role("button", name="Aya", exact=True).first.click()
        page.locator("#p-fitxa").wait_for(state="visible")
        page.wait_for_load_state("networkidle")
        audit("fitxa")
        printed("fitxa")
        page.keyboard.press("Escape")
        page.locator("#obre-ajustos").click()
        page.locator("#d-ajustos").wait_for(state="visible")
        audit("ajustos")
        page.locator("#obre-acc").click()
        page.locator("#d-acc").wait_for(state="visible")
        audit("accessibilitat")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        page.locator("#nova-tasca").click()
        page.locator("#d-tasca").wait_for(state="visible")
        audit("nova-tasca")
        page.locator("#tasca-conte-cerca").fill("dra")  # open tale list
        page.locator("#tasca-conte-llista [role=option]").first.wait_for()
        audit("nova-tasca-llista")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")

        page.goto(url + f"/static/familia/index.html?alumne=Aya&classe={classe}")
        page.locator("#contes").wait_for()
        audit("familia")
        printed("familia")
        failures.extend(f"{label}: JS error {e}" for e in errors)
    finally:
        context.close()
    print(("FAIL " if failures else "ok   ") + label)
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8296)
    parser.add_argument("--out", type=Path, help="save full-page screenshots here")
    parser.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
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
            browser = pw.chromium.launch(executable_path=args.chromium)
            try:
                for mobile in (False, True):
                    for mode, ajustos in MODES.items():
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
