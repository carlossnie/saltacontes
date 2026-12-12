"""Playwright theme, RTL, accessibility, and contrast audit for Biblioteca (issue #403).

Run: python scripts/check_biblioteca_temes.py [--port 8403] [--out docs/captures/biblioteca-temes]

Starts the backend on mock models, then checks `/static/llegir/biblioteca.html` at desktop
(1280x800) and mobile (375x812 with touch) across:
- light
- dark
- high contrast (light)
- dark + high contrast
- Lletra espaiada (dislexia)
- Mode senzill (modeSimple)
- RTL home-language (ar and ur)
- Animacions: reduides (moviment=redueix + prefers-reduced-motion: reduce)

For each variant and viewport, verifies:
- Per a tu empty state (no assigned tales) and assigned state (with due dates & mastery)
- Header mode toggle (En veu alta / Al meu aire)
- Tots els contes dialog view
- Search (unfold, query, empty state, RTL input dir)
- Filtres dialog (chips, draft counter, apply/clear)
- WCAG AA contrast (>= 4.5 normal text, >= 3.0 large text)
- Zero horizontal overflow, no clipped controls, zero JS/console errors
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

URL_PATH = "/static/llegir/biblioteca.html"

PROFILES = {
    "light": ({"tema": "clar"}, {"tema": "clar"}, "es", "no-preference"),
    "dark": ({"tema": "fosc"}, {"tema": "fosc"}, "es", "no-preference"),
    "high-contrast": ({"tema": "clar", "contrast": True}, {"tema": "clar", "contrast": "alt"}, "es", "no-preference"),
    "dark-high-contrast": ({"tema": "fosc", "contrast": True}, {"tema": "fosc", "contrast": "alt"}, "es", "no-preference"),
    "lletra-espaiada": ({"tema": "clar", "lletra": "dislexia"}, {"lletra": "dislexia"}, "es", "no-preference"),
    "mode-senzill": ({"tema": "clar", "modeSimple": True}, {"simple": "si"}, "es", "no-preference"),
    "rtl-ar": ({"tema": "clar"}, {"tema": "clar"}, "ar", "no-preference"),
    "rtl-ur": ({"tema": "fosc"}, {"tema": "fosc"}, "ur", "no-preference"),
    "reduced-motion": ({"tema": "clar", "moviment": "redueix"}, {"moviment": "redueix"}, "es", "reduce"),
}

# Audits overflow, clipped controls, and WCAG AA contrast on visible elements (including open dialogs).
AUDIT_JS = """({expectedWidth, checkDialog}) => {
  const root = document.documentElement;
  const issues = { overflow: [], clipped: [], contrast: [] };

  if (root.clientWidth !== expectedWidth)
    issues.overflow.push(`clientWidth ${root.clientWidth} != ${expectedWidth}`);
  if (root.scrollWidth > root.clientWidth + 1)
    issues.overflow.push(`root horizontal overflow: ${root.scrollWidth} > ${root.clientWidth}`);
  if (document.body.scrollWidth > root.clientWidth + 1)
    issues.overflow.push(`body horizontal overflow: ${document.body.scrollWidth} > ${root.clientWidth}`);
  if (root.scrollHeight > root.clientHeight + 1)
    issues.overflow.push(`vertical overflow: ${root.scrollHeight} > ${root.clientHeight}`);

  const openDialog = document.querySelector("dialog[open]");
  if (openDialog && openDialog.scrollWidth > openDialog.clientWidth + 1)
    issues.overflow.push(`dialog#${openDialog.id} horizontal overflow: ${openDialog.scrollWidth} > ${openDialog.clientWidth}`);

  const visible = (el) => {
    if (!el || !(el instanceof HTMLElement)) return false;
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || parseFloat(s.opacity) === 0) return false;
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

  // Scope: if a modal dialog is open, audit inside it; otherwise audit header + main.
  const scope = openDialog || document.body;

  // 1. Check interactive controls are not clipped outside viewport / dialog and text does not clip inside them.
  const boundsEl = openDialog || root;
  const bounds = boundsEl.getBoundingClientRect();
  for (const el of scope.querySelectorAll("button, a, input")) {
    if (!visible(el)) continue;
    if (el.closest(".salta, .quadre:not(.actiu), .lluny, [aria-hidden='true']")) continue;
    if (el.disabled) continue;
    const r = el.getBoundingClientRect();
    // Skip controls scrolled out of view inside a scrollable dialog body
    if (openDialog && (r.bottom < bounds.top || r.top > bounds.bottom)) continue;
    if (r.left < bounds.left - 2 || r.right > bounds.right + 2) {
      issues.clipped.push(`outside bounds: ${label(el)} [${Math.round(r.left)}, ${Math.round(r.right)}] vs [${Math.round(bounds.left)}, ${Math.round(bounds.right)}]`);
    }
    if (!el.matches("input, .avatar, a.tapa, .logo") && el.scrollWidth > el.clientWidth + 2) {
      issues.clipped.push(`text clipped in control: ${label(el)} (${el.scrollWidth} > ${el.clientWidth})`);
    }
  }

  // 2. Contrast calculation using canvas color resolution (handles hsl, color-mix, etc.)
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
    // Special case: active mode radio sits on top of .polze (z-index: -1 sibling inside .modes)
    const radio = el.closest(".modes [role='radio'][aria-checked='true']");
    if (radio) {
      const polze = radio.closest(".modes")?.querySelector(".polze");
      if (polze) {
        const c = rgba(getComputedStyle(polze).backgroundColor);
        if (c[3] > 0.9) return c;
      }
    }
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

  for (const el of scope.querySelectorAll("*")) {
    if (!visible(el)) continue;
    if (el.closest(".salta, .visualment-amagat, .logo, .regla, svg, .quadre:not(.actiu), .lluny")) continue;
    if (el.closest("[aria-hidden='true']") && !el.matches(".compte")) continue;
    if (el.matches(":disabled")) continue;
    // Skip elements hidden by clip-path (visually-hidden mobile chip names)
    const s = getComputedStyle(el);
    if (s.clipPath === "inset(50%)") continue;
    // Skip elements outside visible scroll area of an open dialog
    if (openDialog) {
      const r = el.getBoundingClientRect();
      if (r.bottom < bounds.top || r.top > bounds.bottom) continue;
    }
    if (el.matches("input") && !el.value && el.placeholder) {
      checkContrast(el, getComputedStyle(el, "::placeholder"), el.placeholder);
    }
    if (el.matches("input") && el.value) {
      checkContrast(el, s, el.value);
    }
    const hasText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!hasText) continue;
    const raw = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
    // Skip pure emoji / icon-only text nodes
    if (!/[\\p{L}\\p{N}]/u.test(raw)) continue;
    checkContrast(el, s, raw);
  }

  return issues;
}"""


def press(locator, mobile: bool) -> None:
    if mobile:
        locator.tap()
    else:
        locator.click()


def seed_assigned(req, url: str, classe: str, alumne: str) -> dict:
    catalog = req.get(url + "/api/llegir/contes").json()["contes"]
    by_id = {c["id"]: c for c in catalog}
    started_id = "drac-petit" if "drac-petit" in by_id else catalog[0]["id"]
    others = [c for c in catalog if c["id"] != started_id and c.get("autor") != "Equip MondongoTV"]
    others.sort(key=lambda c: c.get("pagines", 99))
    finished_id = others[0]["id"]

    # Assign two tales (one with a due date so .data-tapa is rendered too)
    resp = req.post(url + "/api/mestre/assignats", data={
        "classe": classe,
        "contes": [
            {"id": started_id, "mode": "veu", "data_lliurament": "2026-12-20"},
            {"id": finished_id, "mode": "lliure"},
        ],
    })
    assert resp.ok, resp.text()

    # Mark page 0 of started_id as read -> mastery m1
    started_tale = req.get(url + f"/api/llegir/contes/{started_id}").json()
    for idx in started_tale["pagines"][0]["frases"]:
        r = req.post(url + "/api/llegir/intent", form={
            "alumne": alumne, "classe": classe, "conte": started_id,
            "frase": str(idx), "text": started_tale["frases"][idx]["text"], "durada_ms": "4000",
        })
        assert r.ok, r.text()

    return {"started_id": started_id, "finished_id": finished_id, "started_title": by_id[started_id]["titol"]}


def run_audit(page, width: int, label: str, failures: list[str], out: Path | None = None, shot_name: str = "") -> None:
    page.evaluate("document.fonts.ready.then(() => null)")
    page.wait_for_timeout(150)
    res = page.evaluate(AUDIT_JS, {"expectedWidth": width, "checkDialog": True})
    for kind in ("overflow", "clipped", "contrast"):
        for item in res[kind][:10]:
            failures.append(f"{label} [{kind}]: {item}")
    if out and shot_name:
        page.screenshot(path=str(out / f"{shot_name}.png"))


def open_context(browser, mobile: bool, classe: str, alumne: str, settings: dict, lang: str, reduced_motion: str):
    viewport = {"width": 375, "height": 812} if mobile else {"width": 1280, "height": 800}
    context = browser.new_context(
        viewport=viewport,
        is_mobile=mobile,
        has_touch=mobile,
        reduced_motion=reduced_motion,
    )
    ls = {
        "alumne": alumne,
        "classe": classe,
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


def check_profile(browser, url: str, mobile: bool, name: str, settings: dict, attrs: dict,
                  lang: str, reduced_motion: str, assigned_classe: str, seeded: dict, out: Path | None) -> list[str]:
    device = "375" if mobile else "1280"
    width = 375 if mobile else 1280
    tag = f"{device} {name}"
    failures: list[str] = []

    # 1. Empty «Per a tu» state (fresh class with zero assigned tales)
    empty_classe = "E" + uuid.uuid4().hex[:7].upper()
    ctx, page, errors = open_context(browser, mobile, empty_classe, "Aya", settings, lang, reduced_motion)
    try:
        with page.expect_response("**/api/llegir/biblioteca?*") as resp:
            page.goto(url + URL_PATH)
        assert resp.value.ok, resp.value.status
        for k, v in attrs.items():
            expect(page.locator("html")).to_have_attribute(f"data-{k}", v)
        expect(page.locator("#sense-assignats")).to_be_visible()
        expect(page.locator("#error")).to_be_hidden()
        run_audit(page, width, f"{tag} per-a-tu-empty", failures, out, f"{device}-{name}-empty")

        # Open «Tots els contes» from the empty state CTA
        press(page.locator("#sense-assignats [data-obre-tots]"), mobile)
        expect(page.locator("#tots")).to_be_visible()
        expect(page.locator("#graella .quadre").first).to_be_visible()
        run_audit(page, width, f"{tag} tots-els-contes", failures, out, f"{device}-{name}-tots")
        press(page.locator("#tanca-tots"), mobile)
        expect(page.locator("#tots")).to_be_hidden()

        for e in errors:
            failures.append(f"{tag} empty: {e}")
    finally:
        ctx.close()

    # 2. Assigned «Per a tu» state + mode toggle + language menu (RTL) + search + Filtres dialog
    ctx, page, errors = open_context(browser, mobile, assigned_classe, "Nora", settings, lang, reduced_motion)
    try:
        with page.expect_response("**/api/llegir/biblioteca?*") as resp:
            page.goto(url + URL_PATH)
        assert resp.value.ok, resp.value.status
        expect(page.locator("#pista .quadre.actiu")).to_have_count(1)
        expect(page.locator("#sense-assignats")).to_be_hidden()
        expect(page.locator("#error")).to_be_hidden()
        run_audit(page, width, f"{tag} per-a-tu-assigned", failures, out, f"{device}-{name}-assigned")

        # Header mode toggle: switch to Al meu aire and back
        btn_lliure = page.locator('.modes button[data-mode="lliure"]')
        btn_veu = page.locator('.modes button[data-mode="veu"]')
        press(btn_lliure, mobile)
        expect(btn_lliure).to_have_attribute("aria-checked", "true")
        run_audit(page, width, f"{tag} mode-lliure", failures)
        press(btn_veu, mobile)
        expect(btn_veu).to_have_attribute("aria-checked", "true")

        # RTL home-language check: open language menu and verify Arabic/Urdu items have :dir(rtl)
        if lang in ("ar", "ur"):
            lang_btn = page.locator(".capcalera .globus")
            expect(lang_btn).to_contain_text(lang.upper())
            press(lang_btn, mobile)
            lang_item = page.locator(f'.capcalera .llista [data-codi="{lang}"]')
            expect(lang_item).to_be_visible()
            is_rtl = lang_item.evaluate("el => el.matches(':dir(rtl)')")
            if not is_rtl:
                failures.append(f"{tag} rtl: language item {lang} does not match :dir(rtl)")
            run_audit(page, width, f"{tag} lang-menu", failures)
            page.keyboard.press("Escape")
            expect(lang_item).to_be_hidden()

        # Reduced-motion check: verify sparkles hidden and rainbow animation disabled
        if reduced_motion == "reduce":
            has_sparkles = page.evaluate("""() => {
              const p = document.querySelector(".particules");
              return p ? getComputedStyle(p).display !== "none" : false;
            }""")
            if has_sparkles:
                failures.append(f"{tag} reduced-motion: .particules still visible")
            obre_anim = page.evaluate("getComputedStyle(document.querySelector('.obre-tots svg')).animationName")
            if obre_anim not in ("none", ""):
                failures.append(f"{tag} reduced-motion: .obre-tots svg still animated ({obre_anim})")

        # Search: unfold, type query (including RTL text when lang is ar/ur), verify no overflow/contrast
        press(page.locator("#obre-cerca"), mobile)
        expect(page.locator("#cerca")).to_have_class("cerca oberta")
        q_input = page.locator("#q")
        if lang in ("ar", "ur"):
            rtl_sample = "التنين" if lang == "ar" else "اژدہا"
            q_input.fill(rtl_sample)
            if not q_input.evaluate("el => el.matches(':dir(rtl)')"):
                failures.append(f"{tag} rtl: search input #q did not match :dir(rtl) for {lang} text")
            expect(page.locator("#buit")).to_be_visible()
            run_audit(page, width, f"{tag} search-rtl-empty", failures)
            press(page.locator("#buit .treu-filtres"), mobile)
            expect(page.locator("#buit")).to_be_hidden()
        else:
            q_input.fill(seeded["started_title"])
            expect(page.locator("#pista .quadre.actiu")).to_have_count(1)
            run_audit(page, width, f"{tag} search-active", failures)
            q_input.fill("zzzznoexisteix999")
            expect(page.locator("#buit")).to_be_visible()
            run_audit(page, width, f"{tag} search-empty", failures)
            press(page.locator("#buit .treu-filtres"), mobile)
            expect(page.locator("#buit")).to_be_hidden()

        # Filtres dialog: open, press chips, audit contrast & layout, apply (verifying #n-filtres badge), then clear
        press(page.locator("#obre-filtres"), mobile)
        dialog = page.locator("#filtres")
        expect(dialog).to_be_visible()
        press(dialog.locator("#nivells-botons .xip").first, mobile)
        press(dialog.locator("#generes-botons .xip").first, mobile)
        run_audit(page, width, f"{tag} filtres-dialog", failures, out, f"{device}-{name}-filtres")
        press(dialog.locator("#mostra"), mobile)
        expect(dialog).to_be_hidden()
        expect(page.locator("#n-filtres")).to_be_visible()
        run_audit(page, width, f"{tag} filtres-badge", failures)
        press(page.locator("#obre-filtres"), mobile)
        press(dialog.locator("#treu-filtres"), mobile)
        press(dialog.locator("#mostra"), mobile)
        expect(dialog).to_be_hidden()

        for e in errors:
            failures.append(f"{tag} assigned: {e}")
    finally:
        ctx.close()

    status = "FAIL" if failures else "ok  "
    print(f"{status} {tag}")
    return failures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8403)
    parser.add_argument("--out", type=Path, help="optional directory to save screenshots")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)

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
                assigned_classe = "T" + uuid.uuid4().hex[:7].upper()
                seed_ctx = browser.new_context()
                try:
                    seeded = seed_assigned(seed_ctx.request, url, assigned_classe, "Nora")
                finally:
                    seed_ctx.close()

                for mobile in (False, True):
                    for name, (settings, attrs, lang, rm) in PROFILES.items():
                        failures += check_profile(
                            browser, url, mobile, name, settings, attrs, lang, rm,
                            assigned_classe, seeded, args.out,
                        )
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
    print("ALL BIBLIOTECA THEME, RTL, A11Y AND CONTRAST CHECKS PASSED")


if __name__ == "__main__":
    main()
