"""Playwright audit of the redesigned entry flow: benvinguda, entrar (student + teacher), and inici.

Checks desktop (1440x900) and 375x812 mobile across light, dark, RTL (ar/ur), and a11y
(high contrast, dyslexia/spaced font) variants:
  - zero horizontal overflow (scrollWidth <= innerWidth)
  - touch targets >= 44 px on mobile
  - no clipped text/doors or overlapping doors
  - WCAG AA text contrast
  - keyboard navigation on / (ArrowLeft, ArrowRight, Enter)
  - student <-> teacher (#docent) toggle on /static/entrar/index.html
  - zero console/page errors

Run:
  python scripts/check_entry_flow.py [--port 8046] [--chromium /path/to/chrome]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]
from mobil import wait_up  # noqa: E402

VARIANTS = {
    "clar": {"ajustos": {}, "llengua": "es"},
    "fosc": {"ajustos": {"tema": "fosc"}, "llengua": "es"},
    "rtl-ar": {"ajustos": {"direccio": "rtl"}, "llengua": "ar"},
    "rtl-ur": {"ajustos": {"direccio": "rtl"}, "llengua": "ur"},
    "a11y": {
        "ajustos": {
            "contrast": True,
            "lletra": "dislexia",
            "espaiLletres": 0.12,
            "espaiParaules": 0.16,
        },
        "llengua": "es",
    },
    "fosc-rtl-contrast": {
        "ajustos": {"tema": "fosc", "direccio": "rtl", "contrast": True},
        "llengua": "ar",
    },
}

AUDIT_JS = r"""(opts) => {
  const root = document.documentElement;
  const vw = window.innerWidth;
  const out = {
    overflow: root.scrollWidth - vw,
    scrollWidth: root.scrollWidth,
    innerWidth: vw,
    clipped: [],
    smallTargets: [],
    contrast: [],
    overlaps: [],
    tema: root.dataset.tema || "",
    direccio: root.dataset.direccio || "",
    dir: root.getAttribute("dir") || "",
  };

  const parse = (c) => {
    const m = c && c.match(/-?[\d.]+(?:e-?\d+)?/g);
    if (!m) return [0, 0, 0, 0];
    const v = m.map(Number);
    return c.startsWith("color(") ? [v[0] * 255, v[1] * 255, v[2] * 255, v[3] ?? 1] : v;
  };
  const lum = ([r, g, b]) => {
    const f = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const over = (f, b) => {
    const a = f[3] ?? 1;
    return [0, 1, 2].map((i) => f[i] * a + b[i] * (1 - a));
  };
  const bgOf = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage !== "none" && !e.classList.contains("nit") && e.tagName !== "BODY") return null;
      const c = parse(cs.backgroundColor);
      if (c.length < 4) c.push(1);
      layers.push(c);
      if (c[3] >= 1) break;
    }
    let base = [255, 255, 255];
    for (const c of layers.reverse()) base = over(c, base);
    return base;
  };

  const labelOf = (el) =>
    el.tagName.toLowerCase() +
    (el.id ? "#" + el.id : "") +
    (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "");

  // 1. Clipped text/controls/doors outside viewport
  for (const el of document.body.querySelectorAll("h1, h2, h3, p, a, button, input, select, label, .porta, .etiqueta, .formulari")) {
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) continue;
    if (el.closest("[hidden], .visualment-amagat, .salta, [aria-hidden='true']")) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.left < -1.5 || r.right > vw + 1.5) {
      out.clipped.push(`${labelOf(el)} [${Math.round(r.left)}..${Math.round(r.right)} vs ${vw}]`);
    }
  }

  // 2. Touch targets >= 44px on mobile
  if (opts.mobile) {
    for (const el of document.body.querySelectorAll("a[href], button, input, select")) {
      const cs = getComputedStyle(el);
      if (cs.display === "none" || cs.visibility === "hidden") continue;
      if (el.closest("[hidden], .visualment-amagat, .salta, [aria-hidden='true']")) continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;
      if (r.width < 43.5 || r.height < 43.5) {
        out.smallTargets.push(`${labelOf(el)} (${Math.round(r.width)}x${Math.round(r.height)}) "${el.textContent.trim().slice(0, 24)}"`);
      }
    }
  }

  // 3. Door & label overlap check (inici)
  const portes = [...document.querySelectorAll(".porta")];
  if (portes.length === 2) {
    const [r0, r1] = portes.map((e) => e.getBoundingClientRect());
    if (Math.min(r0.right, r1.right) - Math.max(r0.left, r1.left) > 1) {
      out.overlaps.push(`doors overlap: ${Math.round(r0.left)}..${Math.round(r0.right)} vs ${Math.round(r1.left)}..${Math.round(r1.right)}`);
    }
    const [e0, e1] = portes.map((e) => e.querySelector(".etiqueta").getBoundingClientRect());
    if (Math.min(e0.right, e1.right) - Math.max(e0.left, e1.left) > 1) {
      out.overlaps.push(`door labels overlap: ${Math.round(e0.left)}..${Math.round(e0.right)} vs ${Math.round(e1.left)}..${Math.round(e1.right)}`);
    }
  }

  // 4. Text contrast check
  for (const el of document.body.querySelectorAll("*")) {
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) continue;
    if (el.closest("[hidden], .visualment-amagat, .salta, [aria-hidden='true'], script, style, svg")) continue;
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const bg = bgOf(el);
    if (!bg) continue;
    const fg = parse(cs.color);
    if (fg.length < 4) fg.push(1);
    const L1 = lum(over(fg, bg));
    const L2 = lum(bg);
    const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const fs = parseFloat(cs.fontSize);
    const big = fs >= 24 || (fs >= 18.66 && Number(cs.fontWeight) >= 700);
    const min = big ? 3.0 : 4.5;
    if (ratio < min) {
      out.contrast.push(`${labelOf(el)} ${ratio.toFixed(2)}<${min} "${el.textContent.trim().slice(0, 24)}"`);
    }
  }

  return out;
}"""


def audit_page(page, name: str, mobile: bool, fails: list[str], errors: list[str]) -> None:
    res = page.evaluate(AUDIT_JS, {"mobile": mobile})
    issues: list[str] = []
    if res["overflow"] > 1:
        issues.append(f"overflow={res['overflow']} ({res['scrollWidth']}>{res['innerWidth']})")
    if res["clipped"]:
        issues.append(f"clipped={res['clipped'][:6]}")
    if res["smallTargets"]:
        issues.append(f"smallTargets={res['smallTargets'][:8]}")
    if res["overlaps"]:
        issues.append(f"overlaps={res['overlaps']}")
    if res["contrast"]:
        issues.append(f"contrast={res['contrast'][:6]}")
    if errors:
        issues.append(f"errors={errors[:4]}")
    status = "FAIL" if issues else "ok  "
    print(f"{status} {name:46} tema={res['tema']:4} dir={res['dir'] or res['direccio']:4} ovf={res['overflow']}")
    for item in issues:
        print(f"       {item}")
    if issues:
        fails.append(f"{name}: " + "; ".join(issues))


def check_inici_keyboard(page, url: str, fails: list[str]) -> None:
    page.goto(url + "/")
    page.wait_for_load_state("networkidle")
    page.wait_for_selector("#porta-llegir")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(150)
    active_right = page.evaluate("document.activeElement && document.activeElement.id")
    if active_right != "porta-escriure":
        fails.append(f"inici keyboard ArrowRight: expected porta-escriure, got {active_right}")
        print(f"FAIL inici keyboard ArrowRight -> {active_right}")
    else:
        print("ok   inici keyboard ArrowRight -> porta-escriure")

    page.keyboard.press("ArrowLeft")
    page.wait_for_timeout(150)
    active_left = page.evaluate("document.activeElement && document.activeElement.id")
    if active_left != "porta-llegir":
        fails.append(f"inici keyboard ArrowLeft: expected porta-llegir, got {active_left}")
        print(f"FAIL inici keyboard ArrowLeft -> {active_left}")
    else:
        print("ok   inici keyboard ArrowLeft -> porta-llegir")

    page.keyboard.press("Enter")
    page.wait_for_url("**/llegir/biblioteca.html", timeout=8000)
    print("ok   inici keyboard Enter -> /static/llegir/biblioteca.html")


def main() -> int:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8046)
    ap.add_argument("--chromium", help="path to Chromium/Chrome binary")
    a = ap.parse_args()

    url = f"http://127.0.0.1:{a.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0", **{f"{k}_PROVIDER": "mock" for k in ("ASR", "LLM", "MT", "TTS")}}
    srv = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
        cwd=ROOT / "backend",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    fails: list[str] = []
    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=a.chromium)
            try:
                for mobile in (False, True):
                    vp = {"width": 375, "height": 812} if mobile else {"width": 1440, "height": 900}
                    tag = "375px" if mobile else "1440px"
                    for vname, cfg in VARIANTS.items():
                        ajs = cfg["ajustos"]
                        llengua = cfg["llengua"]
                        ctx = br.new_context(
                            viewport=vp,
                            device_scale_factor=2 if mobile else 1,
                            is_mobile=mobile,
                            has_touch=mobile,
                            color_scheme="dark" if ajs.get("tema") == "fosc" else "light",
                        )
                        ctx.add_init_script(
                            "localStorage.setItem('alumne','Aya');"
                            "localStorage.setItem('classe','DEMO');"
                            "localStorage.setItem('sessio','1');"
                            f"localStorage.setItem('llengua',{json.dumps(llengua)});"
                            f"localStorage.setItem('saltacontes.ajustos',{json.dumps(json.dumps(ajs))});"
                        )
                        page = ctx.new_page()
                        errors: list[str] = []
                        page.on("pageerror", lambda e, err=errors: err.append(f"pageerror: {e}"))
                        page.on("console", lambda m, err=errors: err.append(f"console: {m.text}") if m.type == "error" else None)

                        # 1. Benvinguda
                        errors.clear()
                        page.goto(url + "/static/benvinguda/index.html")
                        page.wait_for_load_state("networkidle")
                        if vname == "rtl-ar":
                            page.evaluate("document.documentElement.dir = 'rtl'")
                        page.wait_for_timeout(300)
                        audit_page(page, f"benvinguda [{tag} {vname}]", mobile, fails, errors)
                        if ajs.get("tema") == "fosc":
                            tema = page.evaluate("document.documentElement.dataset.tema")
                            if tema != "fosc":
                                fails.append(f"benvinguda [{tag} {vname}]: expected data-tema=fosc, got {tema!r}")

                        # 2. Entrar (student form)
                        errors.clear()
                        page.goto(url + "/static/entrar/index.html")
                        page.wait_for_load_state("networkidle")
                        if vname == "rtl-ar":
                            page.evaluate("document.documentElement.dir = 'rtl'")
                        page.wait_for_timeout(300)
                        audit_page(page, f"entrar-alumne [{tag} {vname}]", mobile, fails, errors)
                        if ajs.get("tema") == "fosc":
                            tema = page.evaluate("document.documentElement.dataset.tema")
                            if tema != "fosc":
                                fails.append(f"entrar [{tag} {vname}]: expected data-tema=fosc, got {tema!r}")
                        if llengua in ("ar", "ur"):
                            tdir = page.evaluate("document.getElementById('traduccio').dir")
                            if tdir != "rtl":
                                fails.append(f"entrar [{tag} {vname}]: expected #traduccio dir=rtl, got {tdir!r}")

                        # 3. Entrar (teacher form via «Entra com a docent»)
                        errors.clear()
                        page.locator("#a-docent").click()
                        page.wait_for_selector("#panell-docent:not([hidden])")
                        page.wait_for_timeout(350)
                        audit_page(page, f"entrar-docent [{tag} {vname}]", mobile, fails, errors)
                        page.locator("#a-alumne").click()
                        page.wait_for_selector("#panell-alumne:not([hidden])")

                        # 4. Inici
                        errors.clear()
                        page.goto(url + "/")
                        page.wait_for_load_state("networkidle")
                        if vname == "rtl-ar":
                            page.evaluate("document.documentElement.dir = 'rtl'")
                        page.wait_for_timeout(400)
                        audit_page(page, f"inici [{tag} {vname}]", mobile, fails, errors)

                        ctx.close()

                # Keyboard navigation check on / (desktop, light + dark + RTL)
                for vname in ("clar", "fosc", "rtl-ar"):
                    cfg = VARIANTS[vname]
                    ctx = br.new_context(
                        viewport={"width": 1440, "height": 900},
                        color_scheme="dark" if cfg["ajustos"].get("tema") == "fosc" else "light",
                    )
                    ctx.add_init_script(
                        "localStorage.setItem('alumne','Aya');"
                        "localStorage.setItem('classe','DEMO');"
                        "localStorage.setItem('sessio','1');"
                        f"localStorage.setItem('llengua',{json.dumps(cfg['llengua'])});"
                        f"localStorage.setItem('saltacontes.ajustos',{json.dumps(json.dumps(cfg['ajustos']))});"
                    )
                    page = ctx.new_page()
                    check_inici_keyboard(page, url, fails)
                    ctx.close()
            finally:
                br.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)

    print(f"\nSummary: {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
