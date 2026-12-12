"""Playwright theme, RTL, accessibility, and contrast audit for Parlar, Jocs, and Galeria (issue #436).

Run: python scripts/check_parlar_jocs_galeria_temes.py [--port 8436]

Starts the backend on mock models, then checks:
- /static/parlar/index.html?conte=drac-petit
- /static/jocs/index.html
- /static/galeria/index.html
- /static/galeria/cataleg.html
- /static/galeria/personatge.html
- /static/galeria/micro.html

at desktop (1280x800) and mobile (375x812 with touch) across:
- light
- dark
- high-contrast (light)
- dark-high-contrast
- lletra-espaiada (dislexia)
- mode-senzill (modeSimple)
- rtl-ar (Arabic home language)

Verifies for every page, profile, and viewport:
- <html> data-* theme/a11y attributes match settings
- Zero JS/console errors
- Zero horizontal overflow (root and body)
- No controls clipped outside viewport or overflowing their own box
- WCAG AA contrast (>= 4.5 normal text, >= 3.0 large text) on visible text and controls
- RTL :dir(rtl) rendering on Arabic controls/text where applicable
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

PROFILES = {
    "light": ({"tema": "clar"}, {"tema": "clar"}, "es"),
    "dark": ({"tema": "fosc"}, {"tema": "fosc"}, "es"),
    "high-contrast": ({"tema": "clar", "contrast": True}, {"tema": "clar", "contrast": "alt"}, "es"),
    "dark-high-contrast": ({"tema": "fosc", "contrast": True}, {"tema": "fosc", "contrast": "alt"}, "es"),
    "lletra-espaiada": ({"tema": "clar", "lletra": "dislexia"}, {"lletra": "dislexia"}, "es"),
    "mode-senzill": ({"tema": "clar", "modeSimple": True}, {"simple": "si"}, "es"),
    "rtl-ar": ({"tema": "clar"}, {"tema": "clar"}, "ar"),
}

AUDIT_JS = """({expectedWidth}) => {
  const root = document.documentElement;
  const issues = { overflow: [], clipped: [], contrast: [] };

  if (root.clientWidth !== expectedWidth)
    issues.overflow.push(`clientWidth ${root.clientWidth} != ${expectedWidth}`);
  if (root.scrollWidth > root.clientWidth + 1)
    issues.overflow.push(`root horizontal overflow: ${root.scrollWidth} > ${root.clientWidth}`);
  if (document.body.scrollWidth > root.clientWidth + 1)
    issues.overflow.push(`body horizontal overflow: ${document.body.scrollWidth} > ${root.clientWidth}`);

  const visible = (el) => {
    if (!el || !(el instanceof HTMLElement)) return false;
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || parseFloat(s.opacity) === 0) return false;
    if (el.closest("details:not([open]) > :not(summary), .salta:not(:focus)")) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const label = (el) => {
    const id = el.id ? "#" + el.id : "";
    const cls = typeof el.className === "string" && el.className.trim()
      ? "." + el.className.trim().split(/\\s+/).slice(0, 2).join(".") : "";
    const txt = (el.getAttribute("aria-label") || el.textContent || "").trim().slice(0, 28);
    return `${el.tagName.toLowerCase()}${id}${cls}${txt ? `("${txt}")` : ""}`;
  };

  // 1. Controls within viewport and not text-clipped
  const bounds = root.getBoundingClientRect();
  for (const el of document.querySelectorAll("button, a, input, select, summary, [role^='menuitem']")) {
    if (!visible(el)) continue;
    if (el.closest(".salta:not(:focus), [aria-hidden='true']")) continue;
    if (el.disabled) continue;
    const r = el.getBoundingClientRect();
    if (r.left < bounds.left - 2 || r.right > bounds.right + 2) {
      issues.clipped.push(`outside bounds: ${label(el)} [${Math.round(r.left)}, ${Math.round(r.right)}] vs [${Math.round(bounds.left)}, ${Math.round(bounds.right)}]`);
    }
    if (!el.matches("input, select, .avatar, .logo") && el.scrollWidth > el.clientWidth + 2) {
      issues.clipped.push(`text clipped in control: ${label(el)} (${el.scrollWidth} > ${el.clientWidth})`);
    }
  }

  // 2. WCAG AA contrast via canvas color resolution
  const ctx = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgba = (color) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = "rgba(0,0,0,0)";
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const over = (fg, bg) => {
    const a = fg[3];
    return [0, 1, 2].map((i) => fg[i] * a + bg[i] * (1 - a)).concat([1]);
  };
  const lum = ([r, g, b]) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const effectiveBg = (el) => {
    const layers = [];
    for (let n = el; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) {
        layers.push(c);
        if (c[3] >= 0.99) break;
      }
    }
    let base = [255, 255, 255, 1];
    for (const l of layers.reverse()) base = over(l, base);
    return base;
  };
  const checkContrast = (el, style, text) => {
    const bg = effectiveBg(el);
    const fg = over(rgba(style.color), bg);
    const l1 = lum(fg), l2 = lum(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const size = parseFloat(style.fontSize);
    const weight = Number(style.fontWeight) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const minRatio = large ? 3.0 : 4.5;
    if (ratio < minRatio) {
      issues.contrast.push(`${label(el)} ratio=${ratio.toFixed(2)} (<${minRatio}) "${text.slice(0, 30)}"`);
    }
  };

  for (const el of document.querySelectorAll("*")) {
    if (!visible(el)) continue;
    if (el.closest(".salta:not(:focus), .visualment-amagat, .logo, .regla, svg, option, [aria-hidden='true']")) continue;
    if (el.matches(":disabled")) continue;
    const s = getComputedStyle(el);
    if (s.clipPath === "inset(50%)") continue;
    if (el.matches("input") && !el.value && el.placeholder) {
      checkContrast(el, getComputedStyle(el, "::placeholder"), el.placeholder);
    }
    if (el.matches("input, select") && el.value) {
      checkContrast(el, s, label(el));
    }
    const raw = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
    if (!raw || !/[\\p{L}\\p{N}]/u.test(raw)) continue;
    checkContrast(el, s, raw);
  }

  return issues;
}"""


def open_context(browser, mobile: bool, settings: dict, lang: str):
    viewport = {"width": 375, "height": 812} if mobile else {"width": 1280, "height": 800}
    context = browser.new_context(
        viewport=viewport,
        is_mobile=mobile,
        has_touch=mobile,
        reduced_motion="reduce",
    )
    ls = {
        "alumne": "Aya",
        "classe": "DEMO",
        "llengua": lang,
        "sessio": "1",
        "saltacontes.ajustos": json.dumps(settings),
    }
    context.add_init_script(
        f"for (const [k, v] of Object.entries({json.dumps(ls)})) localStorage.setItem(k, v);"
    )
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
    return context, page, errors


def run_audit(page, width: int, label: str, failures: list[str]) -> None:
    page.evaluate("document.fonts.ready.then(() => null)")
    page.wait_for_timeout(120)
    res = page.evaluate(AUDIT_JS, {"expectedWidth": width})
    for kind in ("overflow", "clipped", "contrast"):
        for item in res[kind][:8]:
            failures.append(f"{label} [{kind}]: {item}")


def check_attrs(page, attrs: dict, label: str, failures: list[str]) -> None:
    for k, v in attrs.items():
        actual = page.locator("html").get_attribute(f"data-{k}")
        if actual != v:
            failures.append(f"{label} [attr]: html[data-{k}]={actual!r} != {v!r}")


def check_parlar(page, url: str, width: int, mobile: bool, name: str, settings: dict, attrs: dict, lang: str, failures: list[str]) -> None:
    tag = f"{width} {name} parlar"
    page.goto(url + "/static/parlar/index.html?conte=drac-petit")
    expect(page.locator("#diu")).to_contain_text("M'expliques el conte")
    check_attrs(page, attrs, tag, failures)
    if settings.get("modeSimple"):
        expect(page.locator(".peu")).to_be_hidden()
    if settings.get("lletra") == "dislexia":
        ls = page.locator("#diu").evaluate("el => parseFloat(getComputedStyle(el).letterSpacing)")
        if not (ls > 0):
            failures.append(f"{tag} [a11y]: letterSpacing not > 0 ({ls})")
    run_audit(page, width, tag, failures)

    # Open typed mode and check RTL Arabic when lang == "ar"
    summary = page.locator("#sense-micro summary")
    summary.tap() if mobile else summary.click()
    expect(page.locator("#sense-micro")).to_have_attribute("open", "")
    if lang == "ar":
        field = page.locator("#text")
        field.fill("كان التنين يعيش في الغابة.")
        if not field.evaluate("el => el.matches(':dir(rtl)')"):
            failures.append(f"{tag} [rtl]: #text does not match :dir(rtl)")
        with page.expect_response("**/api/parlar/explica") as resp:
            page.keyboard.press("Enter")
        assert resp.value.ok
        bdi = page.locator("#sentit bdi")
        expect(bdi).to_be_visible()
        if not bdi.evaluate("el => el.matches(':dir(rtl)')"):
            failures.append(f"{tag} [rtl]: #sentit bdi does not match :dir(rtl)")
        # Also verify Arabic language menu item
        globus = page.locator(".capcalera .globus")
        globus.tap() if mobile else globus.click()
        ar_item = page.locator('.capcalera .llista [data-codi="ar"]')
        expect(ar_item).to_be_visible()
        if not ar_item.evaluate("el => el.matches(':dir(rtl)')"):
            failures.append(f"{tag} [rtl]: language menu ar item does not match :dir(rtl)")
        run_audit(page, width, f"{tag}-rtl-menu", failures)
        page.keyboard.press("Escape")
    else:
        run_audit(page, width, f"{tag}-typed", failures)


def check_jocs(page, url: str, width: int, mobile: bool, name: str, settings: dict, attrs: dict, lang: str, failures: list[str]) -> None:
    tag = f"{width} {name} jocs"
    with page.expect_response("**/api/jocs/vocabulari?*"):
        page.goto(url + "/static/jocs/index.html")
    expect(page.locator("#repas")).not_to_be_empty()
    check_attrs(page, attrs, tag, failures)
    if settings.get("modeSimple"):
        expect(page.locator(".joc-carta span").first).to_be_hidden()
        expect(page.locator("#estat")).to_be_hidden()
    if settings.get("lletra") == "dislexia":
        ls = page.locator(".joc-carta b").first.evaluate("el => parseFloat(getComputedStyle(el).letterSpacing)")
        if not (ls > 0):
            failures.append(f"{tag} [a11y]: letterSpacing not > 0 ({ls})")
    run_audit(page, width, f"{tag}-menu", failures)

    # Open Pont de llengues (exercises Catalan + home language, including RTL Arabic)
    pont_btn = page.locator('[data-joc="pont"]')
    pont_btn.tap() if mobile else pont_btn.click()
    page.locator(".pont button").first.wait_for()
    if lang == "ar":
        ar_btn = page.locator('.pont button[lang="ar"]').first
        if not ar_btn.evaluate("el => el.matches(':dir(rtl)')"):
            failures.append(f"{tag} [rtl]: pont ar button does not match :dir(rtl)")
    run_audit(page, width, f"{tag}-pont", failures)

    # Open Completa la frase
    torna = page.locator("#torna")
    torna.tap() if mobile else torna.click()
    comp_btn = page.locator('[data-joc="completa"]')
    comp_btn.tap() if mobile else comp_btn.click()
    page.locator(".frase-joc input").wait_for()
    run_audit(page, width, f"{tag}-completa", failures)


def check_galeria(page, url: str, width: int, mobile: bool, name: str, settings: dict, attrs: dict, lang: str, failures: list[str]) -> None:
    pages = [
        ("galeria-index", "/static/galeria/index.html", "#estils button"),
        ("galeria-cataleg", "/static/galeria/cataleg.html", "#llocs figure"),
        ("galeria-personatge", "/static/galeria/personatge.html", "#accions button"),
        ("galeria-micro", "/static/galeria/micro.html", "#conte option"),
    ]
    for slug, path, ready_sel in pages:
        tag = f"{width} {name} {slug}"
        page.goto(url + path)
        page.locator(ready_sel).first.wait_for(state="attached")
        check_attrs(page, attrs, tag, failures)
        if settings.get("lletra") == "dislexia":
            ls = page.locator("body").evaluate("el => parseFloat(getComputedStyle(el).letterSpacing)")
            if not (ls > 0):
                failures.append(f"{tag} [a11y]: body letterSpacing not > 0 ({ls})")
        if lang == "ar" and slug == "galeria-personatge":
            globus = page.locator(".capcalera .globus")
            globus.tap() if mobile else globus.click()
            ar_item = page.locator('.capcalera .llista [data-codi="ar"]')
            expect(ar_item).to_be_visible()
            if not ar_item.evaluate("el => el.matches(':dir(rtl)')"):
                failures.append(f"{tag} [rtl]: language menu ar item does not match :dir(rtl)")
            run_audit(page, width, f"{tag}-rtl-menu", failures)
            page.keyboard.press("Escape")
        run_audit(page, width, tag, failures)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8436)
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    env = {
        **os.environ,
        "DOTENV": "0",
        "PUBLIC": "0",
        **{f"{name}_PROVIDER": "mock" for name in ("ASR", "LLM", "MT", "TTS")},
    }
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
        cwd=ROOT / "backend",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    failures: list[str] = []
    try:
        wait_up(url)
        if server.poll() is not None:
            raise RuntimeError("The test port is already in use")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                for mobile in (False, True):
                    width = 375 if mobile else 1280
                    for name, (settings, attrs, lang) in PROFILES.items():
                        ctx, page, errors = open_context(browser, mobile, settings, lang)
                        profile_fails: list[str] = []
                        try:
                            check_parlar(page, url, width, mobile, name, settings, attrs, lang, profile_fails)
                            check_jocs(page, url, width, mobile, name, settings, attrs, lang, profile_fails)
                            check_galeria(page, url, width, mobile, name, settings, attrs, lang, profile_fails)
                            for e in errors:
                                profile_fails.append(f"{width} {name} [error]: {e}")
                        finally:
                            ctx.close()
                        status = "FAIL" if profile_fails else "ok  "
                        print(f"{status} {width} {name}")
                        failures.extend(profile_fails)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)

    sys.stdout.reconfigure(errors="replace")
    if failures:
        print(f"\n{len(failures)} FAILURE(S):")
        for f in failures:
            print(" ", f)
        sys.exit(1)
    print("ALL PARLAR, JOCS, AND GALERIA THEME, RTL, A11Y AND CONTRAST CHECKS PASSED")


if __name__ == "__main__":
    main()
