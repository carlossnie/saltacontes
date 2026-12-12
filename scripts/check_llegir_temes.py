"""Audit Llegir (/static/llegir/index.html) across themes, RTL hints, accessibility modes, and contrast (1280/375 px).

Run: python scripts/check_llegir_temes.py [--port 8393] [--out docs/captures/llegir-temes]

Starts the backend on mock models (no network, no GPU), opens «El drac petit» at desktop (1280x800) and mobile
(375x812) across:
  - clar (light)
  - fosc (dark)
  - contrast (high contrast light)
  - contrast-fosc (high contrast dark)
  - dislexia (Lletra espaiada)
  - regla (Regle de lectura)
  - simple (Mode senzill)
  - rtl-ar (Arabic home-language hints)
  - rtl-ur (Urdu home-language hints, dark theme)
  - moviment-reduit (Animacions: reduïdes)

Inspects: cover, open spread (including read/missed/pronunciation word states), word-hint popover, «Opcions de
lectura» popover, «Pràctica de pronunciació» box, and mic/speaker controls for WCAG AA contrast (>= 4.5 small,
>= 3.0 large), zero horizontal overflow, no clipped controls, RTL direction on hints, reading ruler movement,
preserved 7.5rem mic column / two-line status reserve, and zero JS/console errors.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]

VARIANTS = {
    "clar": {"tema": "clar"},
    "fosc": {"tema": "fosc"},
    "contrast": {"tema": "clar", "contrast": True},
    "contrast-fosc": {"tema": "fosc", "contrast": True},
    "dislexia": {"tema": "clar", "lletra": "dislexia"},
    "regla": {"tema": "clar", "regla": True},
    "simple": {"tema": "clar", "modeSimple": True},
    "rtl-ar": {"tema": "clar", "llengua": "ar"},
    "rtl-ur": {"tema": "fosc", "llengua": "ur"},
    "moviment-reduit": {"tema": "clar", "moviment": "redueix"},
}

RTL_TRANSLATIONS = {
    "ar": "تنين صغير جميل",
    "ur": "چھوٹا پیارا ڈریگن",
}

AUDIT = """(args) => {
  const { width, checkCover } = args;
  const W = document.documentElement.clientWidth;
  const H = document.documentElement.clientHeight;
  const out = { overflow: [], clipped: [], contrast: [], scroll: [document.documentElement.scrollWidth, W] };

  const visible = (e) => {
    const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    return r.width > 0.5 && r.height > 0.5 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0;
  };
  const name = (e) => {
    const cls = typeof e.className === 'string' && e.className.trim()
      ? '.' + e.className.trim().split(/\\s+/).join('.')
      : '';
    return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${cls}`;
  };

  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const rgba = (c) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = 'rgba(0,0,0,0)';
    ctx.fillStyle = c;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const blend = (top, under) => {
    const a = top[3], ua = under[3] * (1 - a), outA = a + ua;
    if (!outA) return [0, 0, 0, 0];
    return [
      (top[0] * a + under[0] * ua) / outA,
      (top[1] * a + under[1] * ua) / outA,
      (top[2] * a + under[2] * ua) / outA,
      outA,
    ];
  };
  const lum = ([r, g, b]) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const bgAndFg = (e, fgColor) => {
    let fg = rgba(fgColor);
    let bg = [0, 0, 0, 0];
    for (let n = e; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      const c = rgba(s.backgroundColor);
      fg = blend(fg, c);
      bg = blend(bg, c);
      const op = parseFloat(s.opacity);
      if (!Number.isNaN(op) && op < 1) {
        fg[3] *= op;
        bg[3] *= op;
      }
    }
    const base = rgba(getComputedStyle(document.documentElement).backgroundColor);
    const white = [255, 255, 255, 1];
    const rootBg = blend(base, white);
    const finalFg = blend(fg, rootBg);
    const finalBg = blend(bg, rootBg);
    return [lum(finalFg), lum(finalBg)];
  };

  // 1. Check horizontal overflow and clipped controls
  const interactive = [...document.querySelectorAll(
    '.capcalera :is(button, a), .llibre-nav :is(button, a), .pagina-dreta :is(button, a, input), .bombolla-paper :is(button, a), .panell-opcions :is(button, a, label)'
  )].filter((e) => visible(e) && !e.closest('.llista[hidden], [hidden]'));

  for (const e of interactive) {
    const r = e.getBoundingClientRect();
    if (r.left < -1 || r.right > W + 1 || r.top < -1 || r.bottom > H + 1) {
      out.clipped.push(`${name(e)} [${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}]`);
    }
    if (!e.matches('.avatar, .micro, .escolta, .pista-veu, .passa, .boto-icona') && e.scrollWidth > e.clientWidth + 2) {
      out.clipped.push(`${name(e)} text overflow (${e.scrollWidth} > ${e.clientWidth})`);
    }
  }

  // 2. Check popovers/panels stay inside viewport
  for (const e of document.querySelectorAll('.bombolla-paper.pista, .panell-opcions, .practica')) {
    if (!visible(e)) continue;
    const r = e.getBoundingClientRect();
    if (r.left < -1 || r.right > W + 1 || r.top < -1 || r.bottom > H + 1) {
      out.overflow.push(`${name(e)} [${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}]`);
    }
  }

  // 3. Check WCAG AA contrast on all visible text elements
  const selectors = checkCover
    ? '.capcalera *, .portada-llibre, .portada-llibre *'
    : '.capcalera *, .pagina-dreta *, .bombolla-paper.pista, .bombolla-paper.pista *, .panell-opcions, .panell-opcions *';
  for (const e of document.querySelectorAll(selectors)) {
    if (!visible(e) || e.closest('.regla, svg, canvas, .visualment-amagat, .salta, [aria-hidden="true"]:not(#estat-micro)')) continue;
    const hasText = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!hasText) continue;
    const s = getComputedStyle(e);
    if (parseFloat(s.fontSize) < 1) continue; // e.g. #llegeix visually hidden text (font-size: 0)
    if (e.closest('.logo')) continue; // brand display logo with text-shadow
    const [l1, l2] = bgAndFg(e, s.color);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const fs = parseFloat(s.fontSize);
    const fw = Number(s.fontWeight) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const req = large ? 3.0 : 4.5;
    if (ratio < req) {
      out.contrast.push(`${name(e)} ${ratio.toFixed(2)} (<${req}) "${e.textContent.trim().slice(0, 32)}"`);
    }
  }

  return out;
}"""


def sweep_variant(browser, url: str, mobile: bool, variant: str, ajustos: dict, out: Path | None) -> list[str]:
    width, height = (375, 812) if mobile else (1280, 800)
    label = f"{width} {variant}"
    failures: list[str] = []
    ctx = browser.new_context(
        viewport={"width": width, "height": height},
        is_mobile=mobile,
        has_touch=mobile,
        permissions=["microphone"],
    )
    llengua_init = f"localStorage.setItem('llengua', {json.dumps(ajustos['llengua'])});" if "llengua" in ajustos else ""
    ctx.add_init_script(
        "localStorage.setItem('alumne', 'Aya');"
        "localStorage.setItem('classe', '4A');"
        + llengua_init
        + f"localStorage.setItem('saltacontes.ajustos', {json.dumps(json.dumps(ajustos))});"
    )
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)

    llengua = ajustos.get("llengua", "")
    if llengua in RTL_TRANSLATIONS:
        def mock_rtl_pista(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"traduccio": RTL_TRANSLATIONS[llengua], "via": "model"}),
            )
        page.route("**/api/llegir/pista", mock_rtl_pista)

    def check_audit(view: str, check_cover: bool = False) -> None:
        page.wait_for_timeout(150)
        res = page.evaluate(AUDIT, {"width": width, "checkCover": check_cover})
        if res["scroll"][0] > res["scroll"][1] + 1:
            failures.append(f"{label} {view}: horizontal scroll {res['scroll']}")
        failures.extend(f"{label} {view}: overflow {x}" for x in res["overflow"][:6])
        failures.extend(f"{label} {view}: clipped {x}" for x in res["clipped"][:6])
        failures.extend(f"{label} {view}: contrast {x}" for x in res["contrast"][:8])
        if out:
            page.screenshot(path=str(out / f"{width}-{variant}-{view}.png"))

    try:
        # 1. Cover check (hold open slightly? No: inspect cover as soon as it mounts, before it opens)
        # For reduced motion, cover opens at 0ms timeout, so we also verify it opens cleanly without stuck cover.
        page.goto(url + "/static/llegir/index.html?conte=drac-petit")
        if variant != "moviment-reduit":
            try:
                page.locator(".portada-llibre").wait_for(state="visible", timeout=2000)
                check_audit("cover", check_cover=True)
            except Exception:
                pass  # cover may have already opened on a very fast run

        # Wait for the book to open and mic to be ready
        page.locator(".llibre-cos[data-estat='obert']").wait_for(timeout=10000)
        page.locator("#llegeix:enabled").wait_for(timeout=10000)
        page.locator("#frase span").first.wait_for(state="visible", timeout=5000)

        # Verify expected html data-* attributes
        attrs = page.evaluate("""() => ({
          tema: document.documentElement.dataset.tema,
          contrast: document.documentElement.dataset.contrast,
          lletra: document.documentElement.dataset.lletra,
          regla: document.documentElement.dataset.regla,
          simple: document.documentElement.dataset.simple,
          moviment: document.documentElement.dataset.moviment,
        })""")
        if variant == "fosc" and attrs["tema"] != "fosc":
            failures.append(f"{label}: expected data-tema=fosc, got {attrs['tema']}")
        if "contrast" in variant and attrs["contrast"] != "alt":
            failures.append(f"{label}: expected data-contrast=alt, got {attrs['contrast']}")
        if variant == "dislexia" and attrs["lletra"] != "dislexia":
            failures.append(f"{label}: expected data-lletra=dislexia, got {attrs['lletra']}")
        if variant == "regla":
            if attrs["regla"] != "si":
                failures.append(f"{label}: expected data-regla=si, got {attrs['regla']}")
            # Verify reading ruler is visible and responds to pointer movement
            page.mouse.move(width // 2, 260)
            page.wait_for_timeout(100)
            regla_info = page.evaluate("""() => {
              const r = document.querySelector('.regla');
              if (!r) return null;
              const s = getComputedStyle(r);
              return { display: s.display, y: r.style.getPropertyValue('--regla-y') };
            }""")
            if not regla_info or regla_info["display"] == "none":
                failures.append(f"{label}: reading ruler .regla is not visible")
            elif not regla_info["y"]:
                failures.append(f"{label}: reading ruler .regla did not move on pointermove (--regla-y empty)")
        if variant == "simple":
            if attrs["simple"] != "si":
                failures.append(f"{label}: expected data-simple=si, got {attrs['simple']}")
            if page.locator("#opcions").is_visible():
                failures.append(f"{label}: #opcions (.no-essencial) should be hidden in Mode senzill")
        if variant == "moviment-reduit":
            if attrs["moviment"] != "redueix":
                failures.append(f"{label}: expected data-moviment=redueix, got {attrs['moviment']}")
            if page.locator(".portada-llibre").count() > 0:
                failures.append(f"{label}: cover .portada-llibre remained in DOM after opening in reduced motion")

        # Verify PR #367 invariant: 7.5rem mic column and two reserved status lines
        mic_geom = page.evaluate("""() => {
          const z = document.getElementById('micro-zona');
          const st = document.getElementById('estat-micro');
          const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
          return {
            zoneWidth: z.getBoundingClientRect().width,
            expectedWidth: 7.5 * rem,
            statusHeight: st.getBoundingClientRect().height,
            statusLineHeight: parseFloat(getComputedStyle(st).lineHeight) || 16,
          };
        }""")
        if abs(mic_geom["zoneWidth"] - mic_geom["expectedWidth"]) > 3:
            failures.append(
                f"{label}: #micro-zona width {mic_geom['zoneWidth']:.1f}px != 7.5rem ({mic_geom['expectedWidth']:.1f}px)"
            )
        if mic_geom["statusHeight"] < mic_geom["statusLineHeight"] * 1.9:
            failures.append(
                f"{label}: #estat-micro height {mic_geom['statusHeight']:.1f}px < 2 lines ({mic_geom['statusLineHeight']*2:.1f}px)"
            )

        # 2. Open spread audit
        check_audit("spread")

        # 3. Word-hint popover (tap a word)
        first_word = page.locator("#frase span[data-text]").first
        with page.expect_response(lambda r: "/api/llegir/pista" in r.url):
            first_word.click()
        page.locator(".bombolla-paper.pista .pista-trad:not(.carregant)").wait_for(state="visible", timeout=5000)
        if llengua in RTL_TRANSLATIONS:
            rtl_info = page.evaluate("""() => {
              const el = document.querySelector('.bombolla-paper.pista .pista-trad');
              if (!el) return null;
              const s = getComputedStyle(el);
              return { dir: el.dir, lang: el.lang, direction: s.direction, textAlign: s.textAlign, text: el.textContent };
            }""")
            if not rtl_info or rtl_info["dir"] != "rtl" or rtl_info["direction"] != "rtl":
                failures.append(f"{label} hint: expected RTL on .pista-trad, got {rtl_info}")
        check_audit("word-hint")
        # Close hint with Escape
        page.keyboard.press("Escape")
        page.locator(".bombolla-paper.pista").wait_for(state="detached", timeout=3000)

        # 3b. Guided-reading retry cue audit (#479) in light, dark, both high-contrast variants, and reduced motion
        if variant in ("clar", "fosc", "contrast", "contrast-fosc", "moviment-reduit"):
            retry_words = page.evaluate(
                "() => [...document.querySelectorAll('#frase span[data-frase=\"0\"]')].map(s => s.dataset.text)"
            )
            # Miss >= 50% (keep first 3 words ok, rest falta) to exercise preserved greens + single active target
            retry_body = json.dumps({
                "llegida": False,
                "assistida": False,
                "paraules": [{"text": w, "estat": "ok" if k < 3 else "falta"} for k, w in enumerate(retry_words)],
                "encerts": 3,
                "total": len(retry_words),
            })

            def mock_retry_intent(route):
                route.fulfill(status=200, content_type="application/json", body=retry_body)

            page.route("**/api/llegir/intent", mock_retry_intent)
            with page.expect_response(lambda r: "/api/llegir/intent" in r.url):
                if mobile:
                    page.locator("#llegeix").tap()
                    page.locator("#llegeix[aria-pressed='true']").wait_for(timeout=5000)
                    page.wait_for_timeout(750)
                    page.locator("#llegeix").tap()
                else:
                    page.keyboard.press("Space")
                    page.locator("#llegeix[aria-pressed='true']").wait_for(timeout=5000)
                    page.wait_for_timeout(750)
                    page.keyboard.press("Space")
            page.locator("#llegeix[aria-pressed='false']").wait_for(timeout=5000)
            page.locator("#frase span.pendent.actual").wait_for(state="visible", timeout=5000)
            page.wait_for_timeout(120)

            retry_info = page.evaluate("""() => {
              const s = [...document.querySelectorAll('#frase span[data-frase="0"]')];
              const pendent = s.filter(e => e.classList.contains('pendent'));
              const active = s.filter(e => e.classList.contains('pendent') && e.classList.contains('actual'));
              const cur = s.filter(e => e.getAttribute('aria-current') === 'step');
              const a = active[0];
              const acs = a ? getComputedStyle(a) : null;
              const after = a ? getComputedStyle(a, '::after') : null;
              const others = pendent.filter(e => e !== a).map(e => getComputedStyle(e).outlineStyle);
              const live = [...document.querySelectorAll('div.visualment-amagat[aria-live]')].pop();
              const msg = (document.getElementById('missatge')?.textContent || '').trim();
              let clear = true, overlapReason = '';
              if (a) {
                const r = a.getBoundingClientRect();
                const fs = parseFloat(acs.fontSize) || 20;
                const cue = { left: r.left, top: r.top - fs * 0.55, right: r.right + fs * 0.35, bottom: r.bottom };
                const hit = (x, y) => !(x.right <= y.left + 1 || x.left >= y.right - 1 || x.bottom <= y.top + 1 || x.top >= y.bottom - 1);
                const mic = document.getElementById('llegeix')?.getBoundingClientRect();
                if (mic && mic.width > 0 && hit(cue, mic)) { clear = false; overlapReason = 'mic'; }
                for (const b of document.querySelectorAll('.llibre-nav .passa')) {
                  const cs = getComputedStyle(b);
                  if (cs.visibility === 'hidden' || cs.display === 'none') continue;
                  const br = b.getBoundingClientRect();
                  if (br.width > 0 && hit(cue, br)) { clear = false; overlapReason = b.className; }
                }
              }
              return {
                pendentCount: pendent.length,
                activeCount: active.length,
                ariaCurrentCount: cur.length,
                activeText: a ? a.textContent.trim() : '',
                activeOutline: acs ? acs.outlineStyle : '',
                activeAnim: acs ? acs.animationName : '',
                afterContent: after ? after.content : '',
                otherOutlines: others,
                msg,
                live: (live?.textContent || '').trim(),
                clear,
                overlapReason,
              };
            }""")
            if retry_info["activeCount"] != 1 or retry_info["ariaCurrentCount"] != 1:
                failures.append(f"{label} retry: expected 1 active target + aria-current, got {retry_info}")
            if retry_info["activeOutline"] != "solid" or any(o != "none" for o in retry_info["otherOutlines"]):
                failures.append(f"{label} retry: expected outline only on active word, got {retry_info}")
            if retry_info["afterContent"] in ("", "none"):
                failures.append(f"{label} retry: expected mic ::after cue on active word, got {retry_info}")
            if retry_info["msg"] != "":
                failures.append(f"{label} retry: expected empty #missatge (no written instructions), got {retry_info['msg']!r}")
            expected_active = retry_words[3].strip(".,;:!?«»\"()…")
            if retry_info["live"] != expected_active:
                failures.append(f"{label} retry: expected live region {expected_active!r}, got {retry_info['live']!r}")
            if not retry_info["clear"]:
                failures.append(f"{label} retry: active cue overlaps {retry_info['overlapReason']}")
            if variant == "moviment-reduit" and retry_info["activeAnim"] != "none":
                failures.append(f"{label} retry: reduced motion must disable breathing animation ({retry_info['activeAnim']})")
            check_audit("retry")

            # Locked corner tap/click gives gentle feedback (and respects reduced motion)
            corner = page.locator(".llibre-nav .passa.endavant")
            if mobile:
                corner.tap(force=True)
            else:
                corner.click(force=True)
            page.locator("#missatge", has_text="Primer").wait_for(timeout=3000)
            if variant == "moviment-reduit":
                tremola = page.evaluate("() => document.querySelector('.llibre-nav .passa.endavant')?.classList.contains('tremola')")
                if tremola:
                    failures.append(f"{label} retry: locked corner should not add .tremola in reduced motion")
            page.unroute("**/api/llegir/intent", mock_retry_intent)

        # 4. «Opcions de lectura» popover (when not in Mode senzill)
        if variant != "simple":
            page.locator("#obre-opcions").click()
            page.locator("#panell-opcions").wait_for(state="visible", timeout=3000)
            check_audit("opcions")
            # Enable pronunciation practice checkbox while options are open
            page.locator("#pronunciacio").check()
            page.keyboard.press("Escape")
            page.locator("#panell-opcions").wait_for(state="hidden", timeout=3000)

            # 5. Simulate a reading attempt with mixed word states (ok, aprox, incorrecta, falta) so we can
            #    audit their contrast AND open the «Pràctica de pronunciació» box via a real word click!
            words = page.evaluate(
                "() => [...document.querySelectorAll('#frase span[data-frase=\"0\"]')].map(s => s.dataset.text)"
            )
            states = ["ok", "aprox", "incorrecta", "falta"]
            mock_body = json.dumps({
                "llegida": False,
                "assistida": False,
                "paraules": [{"text": w, "estat": states[idx % len(states)]} for idx, w in enumerate(words)],
                "classificacio": [
                    {"paraula": w, "estat_visual": states[idx % len(states)], "incert": False}
                    for idx, w in enumerate(words)
                ],
                "missatge": "Molt bé! Provem una altra vegada.",
            })
            page.route(
                "**/api/llegir/intent",
                lambda route: route.fulfill(status=200, content_type="application/json", body=mock_body),
            )
            with page.expect_response(lambda r: "/api/llegir/intent" in r.url):
                page.locator("#llegeix").click()
                page.locator("#llegeix[aria-pressed='true']").wait_for(timeout=5000)
                page.wait_for_timeout(700)
                page.locator("#llegeix").click()
            page.locator("#llegeix[aria-pressed='false']").wait_for(timeout=5000)
            page.locator("#frase span.incorrecta, #frase span.aprox").first.wait_for(state="visible", timeout=5000)
            check_audit("word-states")

            # Click the incorrecta/aprox word to open «Pràctica de pronunciació»
            with page.expect_response(lambda r: "/api/llegir/pista" in r.url):
                page.locator("#frase span.incorrecta, #frase span.aprox").first.click()
            page.locator("#practica-paraula").wait_for(state="visible", timeout=5000)
            page.wait_for_timeout(200)
            if llengua in RTL_TRANSLATIONS:
                p_rtl = page.evaluate("""() => {
                  const el = document.getElementById('practica-pista');
                  const s = getComputedStyle(el);
                  return { dir: el.dir, lang: el.lang, direction: s.direction };
                }""")
                if p_rtl["dir"] != "rtl" or p_rtl["direction"] != "rtl":
                    failures.append(f"{label} practica: expected RTL on #practica-pista, got {p_rtl}")
            check_audit("practica")
            page.locator("#practica-tanca").click()
            page.locator("#practica-paraula").wait_for(state="hidden", timeout=3000)

        # 6. In reduced motion, also check Al meu aire page turn works cleanly without flicker/errors
        if variant == "moviment-reduit":
            page.locator("#obre-opcions").click()
            page.locator("#lliure").check()
            page.keyboard.press("Escape")
            page.locator(".llibre-nav .passa.endavant:enabled:not([aria-disabled=true])").wait_for(timeout=5000)
            page.locator(".llibre-nav .passa.endavant").click()
            page.wait_for_timeout(400)
            esvaint = page.evaluate("() => document.querySelector('.llibre-cos')?.classList.contains('esvaint')")
            if esvaint:
                failures.append(f"{label}: .llibre-cos stuck in .esvaint after reduced-motion page turn")
            check_audit("reduced-turn")

        failures.extend(f"{label}: {e}" for e in errors)
    finally:
        ctx.close()

    print(("FAIL " if failures else "ok   ") + label)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8393)
    parser.add_argument("--out", type=Path, help="save screenshots here")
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
            browser = pw.chromium.launch(args=FAKE_MIC)
            try:
                for mobile in (False, True):
                    for variant, ajustos in VARIANTS.items():
                        failures.extend(sweep_variant(browser, url, mobile, variant, ajustos, args.out))
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    sys.stdout.reconfigure(errors="replace")
    for f in failures:
        print(" ", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
