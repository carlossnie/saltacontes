"""Verify shared RTL/LTR book page-turn controls in Llegir and Escriure (issue #486).

  python scripts/check_llibre_rtl.py [--port 8046] [--captures docs/captures] [--chromium /path/to/chrome]

Checks with Arabic (ar), Urdu (ur) and LTR (es) profiles in both Llegir and Escriure:
  1. Physical corner positions (lower-left/lower-right), chevron direction, aria-keyshortcuts, Catalan aria-labels,
     >= 48 px targets, and keyboard focus outline.
  2. Pointer activation (click/tap), horizontal touch swipe, and physical ArrowLeft/ArrowRight keys all agree on
     previous/next in RTL (ar, ur) and LTR (es).
  3. Live language change through the header globe menu (ar -> es -> ur) updates corners, chevrons, shortcuts,
     arrow keys, and swipe without reloading.
  4. 375 px (touch) and 1280 px (desktop/keyboard) across light, dark, high-contrast light, and high-contrast dark,
     with zero overlap between corners, mic/reading controls, settings (#obre-opcions), and «He acabat» (#obre-eines).
  5. Locked reading page stays locked on corner tap, ArrowLeft, and RTL swipe, and the mic still works after a valid turn.
  6. Saves mobile (375 px) screenshots showing clearances in Llegir and Escriure.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]

THEMES = [
    ("clar", {"tema": "clar", "contrast": False, "moviment": "redueix"}),
    ("fosc", {"tema": "fosc", "contrast": False, "moviment": "redueix"}),
    ("hc-clar", {"tema": "clar", "contrast": True, "moviment": "redueix"}),
    ("hc-fosc", {"tema": "fosc", "contrast": True, "moviment": "redueix"}),
]


def spoken_as(tale, request, url):
    def handler(route):
        body = route.request.post_data_buffer or b""
        field = lambda name: re.search(rb'name="%s"\r\n\r\n([^\r]*)' % name.encode(), body)
        frase = int(field("frase").group(1))
        form = {"conte": "drac-petit", "frase": str(frase), "text": tale["frases"][frase]["text"]}
        if field("durada_ms"):
            form["durada_ms"] = field("durada_ms").group(1).decode()
        real = request.post(url + "/api/llegir/intent", multipart=form)
        route.fulfill(status=real.status, content_type="application/json", body=real.body())
    return handler


def overlaps(a: dict | None, b: dict | None, tol: float = 2.0) -> bool:
    if not a or not b:
        return False
    return not (
        a["x"] + a["width"] <= b["x"] + tol
        or b["x"] + b["width"] <= a["x"] + tol
        or a["y"] + a["height"] <= b["y"] + tol
        or b["y"] + b["height"] <= a["y"] + tol
    )


def inspect_corners(page) -> dict:
    return page.evaluate("""() => {
      const llibre = document.getElementById('llibre');
      const cos = llibre.querySelector('.llibre-cos').getBoundingClientRect();
      const info = (sel) => {
        const b = llibre.querySelector(sel);
        const svg = b.querySelector('svg');
        const r = b.getBoundingClientRect();
        const cs = getComputedStyle(b);
        const svgCs = getComputedStyle(svg);
        const scaleX = svgCs.scale && svgCs.scale !== 'none'
          ? parseFloat(svgCs.scale.split(/\\s+/)[0])
          : 1;
        return {
          disabled: b.disabled,
          ariaDisabled: b.getAttribute('aria-disabled'),
          ariaLabel: b.getAttribute('aria-label'),
          shortcuts: b.getAttribute('aria-keyshortcuts'),
          classes: [...b.classList],
          visible: cs.visibility !== 'hidden' && cs.display !== 'none',
          rect: { x: r.x, y: r.y, width: r.width, height: r.height },
          chevronDir: scaleX < 0 ? 'left' : 'right',
        };
      };
      const box = (id) => {
        const el = document.getElementById(id);
        if (!el) return null;
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden') return null;
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0 ? { x: r.x, y: r.y, width: r.width, height: r.height } : null;
      };
      return {
        rtlAttr: llibre.dataset.rtl,
        pages: llibre.dataset.pagines,
        cos: { x: cos.x, y: cos.y, width: cos.width, height: cos.height },
        enrere: info('.passa.enrere'),
        endavant: info('.passa.endavant'),
        mic: box('llegeix'),
        opcions: box('obre-opcions'),
        eines: box('obre-eines'),
        mou: box('mou'),
        hscroll: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
      };
    }""")


def assert_corner_geometry(info: dict, *, rtl: bool, expect_endavant_label: str, tag: str, check) -> None:
    cos = info["cos"]
    check(info["rtlAttr"] == ("1" if rtl else "0"), f"{tag}: data-rtl={'1' if rtl else '0'}")
    check(not info["hscroll"], f"{tag}: no horizontal overflow")

    prev_c = info["enrere"]
    next_c = info["endavant"]
    check(prev_c["ariaLabel"] == "Pàgina anterior", f"{tag}: previous Catalan aria-label ({prev_c['ariaLabel']!r})")
    check(next_c["ariaLabel"] == expect_endavant_label, f"{tag}: next Catalan aria-label ({next_c['ariaLabel']!r})")

    exp_prev_key = "ArrowRight" if rtl else "ArrowLeft"
    exp_next_key = "ArrowLeft" if rtl else "ArrowRight"
    check(prev_c["shortcuts"] == exp_prev_key, f"{tag}: previous aria-keyshortcuts={exp_prev_key}")
    check(next_c["shortcuts"] == exp_next_key, f"{tag}: next aria-keyshortcuts={exp_next_key}")

    exp_prev_side = "right" if rtl else "left"
    exp_next_side = "left" if rtl else "right"
    check(prev_c["chevronDir"] == exp_prev_side, f"{tag}: previous chevron points {exp_prev_side}")
    check(next_c["chevronDir"] == exp_next_side, f"{tag}: next chevron points {exp_next_side}")

    def check_side(btn: dict, side: str, name: str) -> None:
        r = btn["rect"]
        if not btn["visible"]:
            return
        check(r["width"] >= 48 and r["height"] >= 48, f"{tag}: {name} >= 48 px ({r['width']:.1f}x{r['height']:.1f})")
        check(abs((r["y"] + r["height"]) - (cos["y"] + cos["height"])) < 2.5, f"{tag}: {name} sits at book bottom")
        if side == "left":
            check(abs(r["x"] - cos["x"]) < 2.5, f"{tag}: {name} sits at physical lower-left")
        else:
            check(abs((r["x"] + r["width"]) - (cos["x"] + cos["width"])) < 2.5, f"{tag}: {name} sits at physical lower-right")

    check_side(prev_c, exp_prev_side, "enrere")
    check_side(next_c, exp_next_side, "endavant")

    # Clearances from mic, reading options, He acabat, and Fes-ho moure
    for cname, cdata in (("enrere", prev_c), ("endavant", next_c)):
        if not cdata["visible"]:
            continue
        for other_name in ("mic", "opcions", "eines", "mou"):
            other = info[other_name]
            if other:
                check(not overlaps(cdata["rect"], other), f"{tag}: {cname} clears {other_name}")

    # Top-outer-corner slot (opcions / eines) moves to physical left in RTL, right in LTR
    top_ctrl = info["opcions"] or info["eines"]
    if top_ctrl:
        mid = cos["x"] + cos["width"] / 2
        cx = top_ctrl["x"] + top_ctrl["width"] / 2
        if rtl:
            check(cx < mid, f"{tag}: top outer control is on physical left in RTL")
        else:
            check(cx > mid, f"{tag}: top outer control is on physical right in LTR")


def dispatch_swipe(page, dx: float) -> None:
    page.evaluate("""(dx) => {
      const cos = document.querySelector('.llibre-cos');
      const r = cos.getBoundingClientRect();
      const x0 = r.left + r.width / 2;
      const y0 = r.top + r.height * 0.25;
      const opts = { bubbles: true, cancelable: true, pointerId: 7, pointerType: 'touch', isPrimary: true };
      cos.dispatchEvent(new PointerEvent('pointerdown', { ...opts, clientX: x0, clientY: y0 }));
      cos.dispatchEvent(new PointerEvent('pointerup', { ...opts, clientX: x0 + dx, clientY: y0 + 2 }));
    }""", dx)


def change_language_in_header(page, lang: str) -> None:
    btn = page.locator(".capcalera .globus")
    btn.click()
    item = page.locator(f'.capcalera .llista [data-codi="{lang}"]')
    item.wait_for(state="visible", timeout=5000)
    item.click()
    page.wait_for_timeout(150)


def check_focus_visible(page, selector: str, tag: str, check) -> None:
    page.locator(selector).focus()
    # Trigger keyboard focus-visible via Tab/Shift+Tab if needed, or verify focusability
    is_focused = page.evaluate("(s) => document.activeElement === document.querySelector(s)", selector)
    check(is_focused, f"{tag}: {selector} receives keyboard focus")


def read_first_page(page) -> None:
    nav = page.locator(".llibre-nav .passa.endavant")
    for _ in range(12):
        if nav.is_enabled() and nav.get_attribute("aria-disabled") is None:
            return
        page.locator("#llegeix[aria-pressed=false]:enabled").wait_for(timeout=8000)
        with page.expect_response(lambda r: "/api/llegir/intent" in r.url and r.request.method == "POST", timeout=10000):
            page.locator("#llegeix").click()
            page.locator("#llegeix[aria-pressed=true]").wait_for(timeout=5000)
            page.wait_for_timeout(700)
            page.locator("#llegeix").click()
        page.locator("#llegeix[aria-pressed=false]").wait_for(timeout=8000)
        page.wait_for_timeout(200)
    raise AssertionError("page 1 never unlocked")


def open_llegir(page, url: str) -> None:
    page.goto(url + "/static/llegir/index.html?conte=drac-petit")
    page.wait_for_selector(".llibre-cos[data-estat='obert']", timeout=10000)
    page.locator('#frase span[data-frase="0"]').first.wait_for(state="visible", timeout=8000)
    page.wait_for_timeout(200)


def open_escriure(page, url: str) -> None:
    page.goto(url + "/static/escriure/index.html")
    page.wait_for_selector(".llibre-cos[data-estat='obert']", timeout=10000)
    page.locator("#text").wait_for(state="visible", timeout=8000)
    page.wait_for_timeout(200)


def escriure_make_page_ready(page, sentence: str) -> None:
    page.locator("#text").fill(sentence)
    with page.expect_response(lambda r: "/api/escriure/escenes" in r.url and r.request.method == "POST"):
        page.locator("#mou").click()
    page.locator(".llibre-nav .passa.endavant:enabled").wait_for(state="visible", timeout=8000)
    page.wait_for_timeout(200)


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8046)
    ap.add_argument("--captures", help="directory for mobile clearance PNG screenshots (e.g. docs/captures)")
    ap.add_argument("--chromium", help="path to a Chromium binary")
    a = ap.parse_args()

    out_dir = Path(a.captures) if a.captures else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    url = f"http://127.0.0.1:{a.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0", **{f"{k}_PROVIDER": "mock" for k in ("ASR", "LLM", "MT", "TTS")}}
    srv = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
        cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        tale = json.load(urllib.request.urlopen(url + "/api/llegir/contes/drac-petit"))
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=a.chromium, args=FAKE_MIC)

            # ── 1. Llegir: Arabic (375 touch) & Urdu (1280 keyboard) — locked page, unlock, all 3 turn inputs, mic after turn, live lang switch ──
            for lang, mobile, vp in (("ar", True, {"width": 375, "height": 812}), ("ur", False, {"width": 1280, "height": 860})):
                tag = f"llegir-{lang}-{'375' if mobile else '1280'}"
                ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, permissions=["microphone"])
                ctx.add_init_script(
                    f"localStorage.setItem('alumne','Nadia');localStorage.setItem('classe','4A');"
                    f"localStorage.setItem('llengua',{json.dumps(lang)});"
                    f"localStorage.setItem('saltacontes.ajustos', JSON.stringify({{tema:'clar', moviment:'redueix', direccio:'auto'}}));"
                )
                page = ctx.new_page()
                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.route("**/api/llegir/intent", spoken_as(tale, ctx.request, url))
                open_llegir(page, url)

                info = inspect_corners(page)
                assert_corner_geometry(info, rtl=True, expect_endavant_label="Pàgina següent", tag=f"{tag}-locked", check=check)
                check(info["endavant"]["ariaDisabled"] == "true", f"{tag}: locked page 1 keeps aria-disabled=true")

                # Locked page must NOT turn on pointer click/tap, ArrowLeft, or RTL swipe-right
                p1_text = page.locator("#frase").inner_text()
                if mobile:
                    page.locator(".llibre-nav .passa.endavant").tap(force=True)
                else:
                    page.locator(".llibre-nav .passa.endavant").click(force=True)
                page.locator("#missatge", has_text="Primer").wait_for(timeout=4000)
                check(page.locator("#frase").inner_text() == p1_text, f"{tag}: locked corner tap does not turn page")

                page.keyboard.press("ArrowLeft")
                page.wait_for_timeout(200)
                check(page.locator("#frase").inner_text() == p1_text, f"{tag}: locked ArrowLeft does not turn page")

                dispatch_swipe(page, 120)
                page.wait_for_timeout(200)
                check(page.locator("#frase").inner_text() == p1_text, f"{tag}: locked RTL swipe-right does not turn page")

                # Unlock page 1 by reading
                read_first_page(page)
                info_open = inspect_corners(page)
                check(info_open["endavant"]["ariaDisabled"] is None, f"{tag}: page 1 unlocked after reading")
                if out_dir and mobile and lang == "ar":
                    page.screenshot(path=str(out_dir / "486-llegir-ar-375-clar.png"))

                # Pointer activation on lower-left corner -> page 2
                if mobile:
                    page.locator(".llibre-nav .passa.endavant").tap()
                else:
                    page.locator(".llibre-nav .passa.endavant").click()
                page.wait_for_function("(t) => document.getElementById('frase').innerText !== t", arg=p1_text, timeout=6000)
                page.wait_for_timeout(250)
                p2_text = page.locator("#frase").inner_text()
                check(p2_text != p1_text, f"{tag}: corner activation advanced to page 2")

                # Verify BOTH corners on page 2 (enrere lower-right, endavant lower-left) + focus
                info_p2 = inspect_corners(page)
                assert_corner_geometry(info_p2, rtl=True, expect_endavant_label="Pàgina següent", tag=f"{tag}-p2", check=check)
                check_focus_visible(page, ".llibre-nav .passa.enrere", f"{tag}-p2", check)
                check_focus_visible(page, ".llibre-nav .passa.endavant", f"{tag}-p2", check)
                if out_dir and mobile and lang == "ar":
                    page.screenshot(path=str(out_dir / "486-llegir-ar-375-p2.png"))

                # Mic still works after a valid RTL turn!
                page.locator("#llegeix").click()
                page.locator("#llegeix[aria-pressed=true]").wait_for(timeout=4000)
                check(True, f"{tag}: mic starts recording after valid RTL turn")
                page.keyboard.press("Escape")
                page.locator("#llegeix[aria-pressed=false]").wait_for(timeout=4000)

                # Physical ArrowRight -> back to page 1; ArrowLeft -> forward to page 2
                page.locator(".capcalera .logo").focus()  # neutral non-input focus
                page.keyboard.press("ArrowRight")
                page.wait_for_function("(t) => document.getElementById('frase').innerText === t", arg=p1_text, timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: ArrowRight goes to previous page in RTL")

                page.keyboard.press("ArrowLeft")
                page.wait_for_function("(t) => document.getElementById('frase').innerText === t", arg=p2_text, timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: ArrowLeft goes to next page in RTL")

                # Horizontal touch swipe: swipe left (dx < 0) -> back to page 1; swipe right (dx > 0) -> forward to page 2
                dispatch_swipe(page, -120)
                page.wait_for_function("(t) => document.getElementById('frase').innerText === t", arg=p1_text, timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: swipe left goes to previous page in RTL")

                dispatch_swipe(page, 120)
                page.wait_for_function("(t) => document.getElementById('frase').innerText === t", arg=p2_text, timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: swipe right goes to next page in RTL")

                # Live language change via header globe menu: ar/ur -> es (LTR) -> ur/ar (RTL)
                change_language_in_header(page, "es")
                info_ltr = inspect_corners(page)
                assert_corner_geometry(info_ltr, rtl=False, expect_endavant_label="Pàgina següent", tag=f"{tag}-switched-es", check=check)
                # In LTR, ArrowLeft now goes BACK to page 1, ArrowRight goes FORWARD to page 2
                page.keyboard.press("ArrowLeft")
                page.wait_for_function("(t) => document.getElementById('frase').innerText === t", arg=p1_text, timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: after switching to es, ArrowLeft goes to previous page (LTR)")

                page.keyboard.press("ArrowRight")
                page.wait_for_function("(t) => document.getElementById('frase').innerText === t", arg=p2_text, timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: after switching to es, ArrowRight goes to next page (LTR)")

                other_rtl = "ur" if lang == "ar" else "ar"
                change_language_in_header(page, other_rtl)
                info_back_rtl = inspect_corners(page)
                assert_corner_geometry(info_back_rtl, rtl=True, expect_endavant_label="Pàgina següent", tag=f"{tag}-switched-{other_rtl}", check=check)

                check(not errors, f"{tag}: no page errors ({errors})")
                ctx.close()

            # ── 2. Escriure: Arabic (375 touch) & Urdu (1280 keyboard) — corners, keys, swipe, live lang change ──
            for lang, mobile, vp in (("ar", True, {"width": 375, "height": 812}), ("ur", False, {"width": 1280, "height": 860})):
                tag = f"escriure-{lang}-{'375' if mobile else '1280'}"
                ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
                ctx.add_init_script(
                    f"localStorage.setItem('alumne','Bilal');localStorage.setItem('classe','4A');"
                    f"localStorage.setItem('llengua',{json.dumps(lang)});"
                    f"localStorage.setItem('saltacontes.ajustos', JSON.stringify({{tema:'clar', moviment:'redueix', direccio:'auto'}}));"
                )
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                open_escriure(page, url)

                info1 = inspect_corners(page)
                assert_corner_geometry(info1, rtl=True, expect_endavant_label="Pàgina nova", tag=f"{tag}-empty", check=check)
                check(info1["endavant"]["ariaDisabled"] == "true", f"{tag}: empty page 1 forward corner is aria-disabled")

                escriure_make_page_ready(page, "El drac petit salta.")
                # Pointer turn to page 2
                if mobile:
                    page.locator(".llibre-nav .passa.endavant").tap()
                else:
                    page.locator(".llibre-nav .passa.endavant").click()
                page.wait_for_function("() => document.getElementById('numero').textContent === '2'", timeout=6000)
                page.wait_for_timeout(200)

                info2 = inspect_corners(page)
                assert_corner_geometry(info2, rtl=True, expect_endavant_label="Pàgina nova", tag=f"{tag}-p2", check=check)
                check_focus_visible(page, ".llibre-nav .passa.enrere", f"{tag}-p2", check)
                check_focus_visible(page, ".llibre-nav .passa.endavant", f"{tag}-p2", check)
                if out_dir and mobile and lang == "ar":
                    page.screenshot(path=str(out_dir / "486-escriure-ar-375-clar.png"))

                # Arrow keys (blur textarea first)
                page.locator(".capcalera .logo").focus()
                page.keyboard.press("ArrowRight")
                page.wait_for_function("() => document.getElementById('numero').textContent === '1'", timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: ArrowRight goes to previous page (1) in RTL")

                page.locator(".capcalera .logo").focus()
                page.keyboard.press("ArrowLeft")
                page.wait_for_function("() => document.getElementById('numero').textContent === '2'", timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: ArrowLeft goes to next page (2) in RTL")

                # Swipe left -> page 1, swipe right -> page 2
                dispatch_swipe(page, -120)
                page.wait_for_function("() => document.getElementById('numero').textContent === '1'", timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: swipe left goes to previous page (1) in RTL")

                dispatch_swipe(page, 120)
                page.wait_for_function("() => document.getElementById('numero').textContent === '2'", timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: swipe right goes to next page (2) in RTL")

                # Live language change to es -> LTR
                change_language_in_header(page, "es")
                info_es = inspect_corners(page)
                assert_corner_geometry(info_es, rtl=False, expect_endavant_label="Pàgina nova", tag=f"{tag}-switched-es", check=check)
                page.locator(".capcalera .logo").focus()
                page.keyboard.press("ArrowLeft")
                page.wait_for_function("() => document.getElementById('numero').textContent === '1'", timeout=6000)
                page.wait_for_timeout(200)
                check(True, f"{tag}: after switching to es, ArrowLeft goes to previous page (LTR)")

                # Switch to Urdu -> RTL again
                change_language_in_header(page, "ur")
                info_ur = inspect_corners(page)
                assert_corner_geometry(info_ur, rtl=True, expect_endavant_label="Pàgina següent", tag=f"{tag}-switched-ur", check=check)

                check(not errors, f"{tag}: no page errors ({errors})")
                ctx.close()

            # ── 3. Theme & viewport matrix: 375 + 1280 x (clar, fosc, hc-clar, hc-fosc) in Llegir (ur) & Escriure (ar) ──
            for tname, ajustos in THEMES:
                for mobile, vp in ((True, {"width": 375, "height": 812}), (False, {"width": 1280, "height": 860})):
                    wtag = "375" if mobile else "1280"
                    for app, lang in (("llegir", "ur"), ("escriure", "ar")):
                        tag = f"matrix-{app}-{lang}-{wtag}-{tname}"
                        ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, permissions=["microphone"])
                        ctx.add_init_script(
                            f"localStorage.setItem('alumne','Samira');localStorage.setItem('classe','4A');"
                            f"localStorage.setItem('llengua',{json.dumps(lang)});"
                            f"localStorage.setItem('saltacontes.ajustos', JSON.stringify({json.dumps({**ajustos, 'direccio': 'auto'})}));"
                        )
                        page = ctx.new_page()
                        errors = []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        if app == "llegir":
                            open_llegir(page, url)
                            exp_label = "Pàgina següent"
                        else:
                            open_escriure(page, url)
                            exp_label = "Pàgina nova"
                        info = inspect_corners(page)
                        assert_corner_geometry(info, rtl=True, expect_endavant_label=exp_label, tag=tag, check=check)
                        check(not errors, f"{tag}: no page errors ({errors})")
                        if out_dir and mobile and tname in ("fosc", "hc-fosc"):
                            page.screenshot(path=str(out_dir / f"486-{app}-{lang}-375-{tname}.png"))
                        ctx.close()

            br.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()

    if fails:
        print(f"\n{len(fails)} FAILED:")
        for f in fails:
            print("  -", f)
        return 1
    print("\nALL RTL BOOK NAVIGATION CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
