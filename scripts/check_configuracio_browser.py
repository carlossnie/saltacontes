"""Browser verification for Settings, Wardrobe, coin shop, and themed sets (#288, #330, #354).

  python scripts/check_configuracio_browser.py [--url http://127.0.0.1:8354] [--port 8354] [--out DIR]

Starts the backend on mock models (unless --url is given) and drives /static/configuracio/index.html
on desktop (1280x800) and mobile touch (375x812):
  1. Sticky header stays visible on scroll with 0 horizontal overflow.
  2. Wardrobe & coin shop: equip free piece, buy a paid piece, inspect a locked themed set, buy and
     switch unlocked themed sets, verify showroom (#escenari) and portrait (#retrat) previews update.
  3. Drawing-style preview (Aparença) renders and updates when switching style.
  4. Visible voice and sound-effects tests (Veu i so) display status feedback without JS errors.
  5. Dark mode and accessibility toggles (Lletra espaiada, Contrast alt, Regle de lectura, Mode senzill)
     apply cleanly with 0 horizontal overflow.
  6. Wardrobe, coin balance, drawing style, dark mode, and accessibility state persist across reload.
Fails on any console/page error or any 4xx/5xx response. Exits 1 on any failure.
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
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

CONFIG = "/static/configuracio/index.html"
VIEWPORTS = [
    ("desktop", {"width": 1280, "height": 800}, False),
    ("mobile", {"width": 375, "height": 812}, True),
]


def seed_progress(req, url: str, alumne: str, classe: str) -> None:
    """Seed reading and game progress on the mock server so coins accumulate and two themed sets unlock."""
    pupil = {"alumne": alumne, "classe": classe}
    for conte_id in ("drac-petit", "el-peix-al-mar"):
        tale = req.get(f"{url}/api/llegir/contes/{conte_id}").json()
        for idx in tale["pagines"][0]["frases"]:
            resp = req.post(
                f"{url}/api/llegir/intent",
                form={**pupil, "conte": conte_id, "frase": str(idx),
                      "text": tale["frases"][idx]["text"], "durada_ms": "5000"},
            )
            assert resp.ok, f"seed intent failed for {conte_id}: {resp.status}"
    for _ in range(25):
        resp = req.post(
            f"{url}/api/jocs/partida",
            data={**pupil, "joc": "memory", "encerts": 6, "intents": 8, "paraules": ["gat"]},
        )
        assert resp.ok, f"seed game failed: {resp.status}"


def overflow_info(page) -> tuple[bool, list[int]]:
    sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    return sw <= iw + 1, [sw, iw]


def sticky_header_ok(page) -> tuple[bool, dict]:
    return page.evaluate("""() => {
      const h = document.querySelector('body > .capcalera');
      if (!h) return [false, { missing: true }];
      const cs = getComputedStyle(h);
      const r = h.getBoundingClientRect();
      const ok = cs.position === 'sticky' && cs.visibility !== 'hidden' && cs.display !== 'none'
        && r.top >= -1 && r.top <= 2 && r.height > 20 && r.bottom <= window.innerHeight;
      return [ok, { position: cs.position, top: Math.round(r.top), bottom: Math.round(r.bottom), height: Math.round(r.height) }];
    }""")


def click_control(page, selector: str, mobile: bool) -> None:
    loc = page.locator(selector)
    loc.scroll_into_view_if_needed()
    if mobile:
        loc.tap()
    else:
        loc.click()


def run_viewport(browser, url: str, label: str, vp: dict, mobile: bool, out: Path | None, check, errors: list[str]) -> None:
    alumne = f"Conf{uuid.uuid4().hex[:5]}"
    classe = f"C{uuid.uuid4().hex[:6].upper()}"
    ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
    try:
        seed_progress(ctx.request, url, alumne, classe)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"[{label}] pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"[{label}] console: {m.text}") if m.type == "error" else None)
        page.on("response", lambda r: errors.append(f"[{label}] {r.status} {r.url}") if r.status >= 400 else None)

        def shot(name: str) -> None:
            if out:
                page.screenshot(path=str(out / f"{label}-{name}.png"), full_page=False)

        # Prime session in localStorage without overwriting settings on subsequent reloads
        page.goto(url + "/static/benvinguda/index.html")
        page.evaluate(
            "([a, c]) => { localStorage.setItem('sessio', '1'); localStorage.setItem('alumne', a); localStorage.setItem('classe', c); }",
            [alumne, classe],
        )

        page.goto(url + CONFIG)
        page.wait_for_selector("#armari #escenari svg", timeout=10000)
        # Wait for armari.actualitza() to fetch progress and add earned coins (> 10 welcome coins)
        page.wait_for_function("() => Number(document.getElementById('saldo')?.textContent || 0) >= 80", timeout=10000)
        page.wait_for_timeout(150)

        # 1. Initial 0 horizontal overflow & sticky header on scroll
        ok_ov0, dims0 = overflow_info(page)
        check(ok_ov0, f"{label}: 1a. initial 0 horizontal overflow {dims0}")
        page.evaluate("window.scrollTo(0, 1400)")
        page.wait_for_timeout(150)
        ok_sticky, hinfo = sticky_header_ok(page)
        check(ok_sticky, f"{label}: 1b. sticky header stays visible on scroll {hinfo}")
        ok_ovs, dimss = overflow_info(page)
        check(ok_ovs, f"{label}: 1c. 0 horizontal overflow while scrolled {dimss}")
        shot("1-scrolled")

        # 2. Wardrobe & coin shop & themed sets
        page.locator("#armari").scroll_into_view_if_needed()
        esc_0 = page.locator("#escenari").inner_html()
        ret_0 = page.locator("#retrat").inner_html()

        # 2a. Equip a free piece (skin tone)
        click_control(page, 'button.peca[data-id="pell:rosada"]', mobile)
        page.wait_for_timeout(100)
        esc_1 = page.locator("#escenari").inner_html()
        ret_1 = page.locator("#retrat").inner_html()
        pell_checked = page.get_attribute('button.peca[data-id="pell:rosada"]', "aria-checked") == "true"
        check(pell_checked and esc_1 != esc_0 and ret_1 != ret_0,
              f"{label}: 2a. equip free wardrobe piece updates showroom and portrait previews")

        # 2b. Buy a paid piece in the coin shop (ulleres:rodones costs 8 coins)
        saldo_before = int(page.text_content("#saldo") or "0")
        click_control(page, 'button.part[data-part="ulleres"]', mobile)
        click_control(page, 'button.peca[data-id="ulleres:rodones"]', mobile)
        page.wait_for_selector("#emprovador:not([hidden]) button.compra", timeout=5000)
        click_control(page, "#emprovador button.compra", mobile)
        page.wait_for_selector("#emprovador", state="hidden", timeout=5000)
        saldo_after_glasses = int(page.text_content("#saldo") or "0")
        glasses_owned = page.locator('button.peca[data-id="ulleres:rodones"].meva[aria-checked="true"]').count() == 1
        check(glasses_owned and saldo_after_glasses == saldo_before - 8,
              f"{label}: 2b. buy paid piece (ulleres:rodones, {saldo_before} -> {saldo_after_glasses} coins)")

        # 2c. Themed sets: try locked set, then buy & switch two unlocked sets
        click_control(page, 'button.part[data-part="conjunt"]', mobile)
        click_control(page, 'button.peca[data-id="conjunt:bruixa-de-la-muntanya"]', mobile)
        page.wait_for_selector("#emprovador:not([hidden]) a.compra", timeout=5000)
        locked_txt = page.text_content("#emprovador") or ""
        check("S'obre quan llegeixes" in locked_txt, f"{label}: 2c. locked themed set shows tale unlock prompt")
        click_control(page, '#emprovador button:has-text("Treu-t\'ho")', mobile)
        page.wait_for_selector("#emprovador", state="hidden", timeout=5000)

        esc_pre_set = page.locator("#escenari").inner_html()
        click_control(page, 'button.peca[data-id="conjunt:drac-petit"]', mobile)
        page.wait_for_selector("#emprovador:not([hidden]) button.compra", timeout=5000)
        click_control(page, "#emprovador button.compra", mobile)
        page.wait_for_selector("#emprovador", state="hidden", timeout=5000)
        saldo_after_drac = int(page.text_content("#saldo") or "0")
        esc_drac = page.locator("#escenari").inner_html()
        ret_drac = page.locator("#retrat").inner_html()
        drac_worn = page.get_attribute('button.peca[data-id="conjunt:drac-petit"]', "aria-checked") == "true"
        check(drac_worn and saldo_after_drac < saldo_after_glasses and esc_drac != esc_pre_set,
              f"{label}: 2d. buy unlocked themed set (drac-petit, {saldo_after_glasses} -> {saldo_after_drac} coins)")

        click_control(page, 'button.peca[data-id="conjunt:el-peix-al-mar"]', mobile)
        page.wait_for_selector("#emprovador:not([hidden]) button.compra", timeout=5000)
        click_control(page, "#emprovador button.compra", mobile)
        page.wait_for_selector("#emprovador", state="hidden", timeout=5000)
        saldo_after_pirata = int(page.text_content("#saldo") or "0")
        esc_pirata = page.locator("#escenari").inner_html()
        ret_pirata = page.locator("#retrat").inner_html()
        pirata_worn = (page.get_attribute('button.peca[data-id="conjunt:el-peix-al-mar"]', "aria-checked") == "true"
                       and page.get_attribute('button.peca[data-id="conjunt:drac-petit"]', "aria-checked") == "false")
        check(pirata_worn and saldo_after_pirata < saldo_after_drac and esc_pirata != esc_drac and ret_pirata != ret_drac,
              f"{label}: 2e. buy second themed set (el-peix-al-mar, {saldo_after_drac} -> {saldo_after_pirata} coins)")

        # Switch back to drac-petit (owned: no coins spent, preview updates back)
        click_control(page, 'button.peca[data-id="conjunt:drac-petit"]', mobile)
        page.wait_for_timeout(100)
        saldo_after_switch = int(page.text_content("#saldo") or "0")
        esc_back = page.locator("#escenari").inner_html()
        switched_back = (page.get_attribute('button.peca[data-id="conjunt:drac-petit"]', "aria-checked") == "true"
                         and saldo_after_switch == saldo_after_pirata and esc_back != esc_pirata)
        check(switched_back, f"{label}: 2f. switch between owned themed sets updates preview with 0 cost")
        shot("2-armari")

        # 3. Drawing-style preview (Aparença)
        page.locator("#aparenca").scroll_into_view_if_needed()
        page.wait_for_selector("#mostra-estil[data-estil]", timeout=10000)
        page.wait_for_function("() => document.querySelectorAll('#mostra-estil *').length > 0", timeout=10000)
        estil_0 = page.get_attribute("#mostra-estil", "data-estil")
        click_control(page, '#aparenca label.xip:has(input[name="estil"][value="paper"])', mobile)
        page.wait_for_function("() => document.getElementById('mostra-estil')?.dataset.estil === 'paper'", timeout=10000)
        page.wait_for_function("() => document.querySelectorAll('#mostra-estil *').length > 0", timeout=10000)
        estil_ls = page.evaluate("localStorage.getItem('estil')")
        check(estil_0 != "paper" and estil_ls == "paper",
              f"{label}: 3. Aparença drawing-style preview renders and updates ({estil_0} -> {estil_ls})")

        # 4. Visible voice and sound-effects tests (Veu i so)
        page.locator("#so").scroll_into_view_if_needed()
        click_control(page, '#so [data-clau="volumVeu"] button.prova', mobile)
        page.wait_for_function(
            "() => (document.querySelector('#so [data-clau=\"volumVeu\"] .avis-prova')?.textContent || '').trim().length > 0",
            timeout=10000,
        )
        veu_msg = page.text_content('#so [data-clau="volumVeu"] .avis-prova') or ""
        check(bool(veu_msg.strip()), f"{label}: 4a. Veu i so visible voice test feedback shown")

        click_control(page, '#so [data-clau="volumEfectes"] button.prova', mobile)
        page.wait_for_function(
            "() => (document.querySelector('#so [data-clau=\"volumEfectes\"] .avis-prova')?.textContent || '').includes('Efectes al')",
            timeout=5000,
        )
        check(True, f"{label}: 4b. Veu i so sound-effects test feedback shown")

        # 5. Dark mode & key accessibility toggles
        click_control(page, '#aparenca label.xip:has(input[name="tema"][value="fosc"])', mobile)
        click_control(page, '#accessibilitat label.xip:has(input[name="lletra"][value="dislexia"])', mobile)
        click_control(page, '#accessibilitat [data-clau="contrast"] input[type="checkbox"]', mobile)
        click_control(page, '#accessibilitat [data-clau="regla"] input[type="checkbox"]', mobile)
        click_control(page, '#accessibilitat [data-clau="modeSimple"] input[type="checkbox"]', mobile)
        page.wait_for_timeout(150)

        ds = page.evaluate("""() => {
          const d = document.documentElement.dataset;
          const r = document.querySelector('.regla');
          return {
            tema: d.tema, colorScheme: document.documentElement.style.colorScheme,
            lletra: d.lletra, contrast: d.contrast, regla: d.regla, simple: d.simple,
            reglaVisible: !!(r && getComputedStyle(r).display !== 'none'),
          };
        }""")
        toggles_ok = (
            ds["tema"] == "fosc" and ds["colorScheme"] == "dark"
            and ds["lletra"] == "dislexia" and ds["contrast"] == "alt"
            and ds["regla"] == "si" and ds["reglaVisible"]
            and ds["simple"] == "si"
        )
        check(toggles_ok, f"{label}: 5a. dark mode + a11y toggles apply cleanly {ds}")
        ok_ov_a11y, dims_a11y = overflow_info(page)
        check(ok_ov_a11y, f"{label}: 5b. 0 horizontal overflow with dark + a11y modes {dims_a11y}")
        ok_sticky_a11y, hinfo_a11y = sticky_header_ok(page)
        check(ok_sticky_a11y, f"{label}: 5c. sticky header intact with dark + a11y modes {hinfo_a11y}")
        shot("5-dark-a11y")

        # 6. Persistence across reload
        page.reload()
        page.wait_for_selector("#armari #escenari svg", timeout=10000)
        page.wait_for_timeout(200)
        saldo_reloaded = int(page.text_content("#saldo") or "0")
        click_control(page, 'button.part[data-part="conjunt"]', mobile)
        drac_persisted = page.locator('button.peca[data-id="conjunt:drac-petit"].meva[aria-checked="true"]').count() == 1
        persisted = page.evaluate("""() => {
          const d = document.documentElement.dataset;
          const arm = JSON.parse(localStorage.getItem('saltacontes.armari') || '{}');
          const aju = JSON.parse(localStorage.getItem('saltacontes.ajustos') || '{}');
          return {
            tema: d.tema, lletra: d.lletra, contrast: d.contrast, regla: d.regla, simple: d.simple,
            estil: localStorage.getItem('estil'),
            comprats: arm.comprats || [],
            vestit: aju.vestit || {},
          };
        }""")
        persist_ok = (
            saldo_reloaded == saldo_after_switch
            and drac_persisted
            and persisted["tema"] == "fosc"
            and persisted["lletra"] == "dislexia"
            and persisted["contrast"] == "alt"
            and persisted["regla"] == "si"
            and persisted["simple"] == "si"
            and persisted["estil"] == "paper"
            and "ulleres:rodones" in persisted["comprats"]
            and "barret:drac" in persisted["comprats"]
            and "barret:pirata" in persisted["comprats"]
            and persisted["vestit"].get("pell") == "rosada"
            and persisted["vestit"].get("barret") == "drac"
        )
        check(persist_ok, f"{label}: 6a. wardrobe, coins, sets, style, dark + a11y persist across reload")
        ok_ov_rel, dims_rel = overflow_info(page)
        check(ok_ov_rel, f"{label}: 6b. 0 horizontal overflow after reload {dims_rel}")
    finally:
        ctx.close()


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", help="existing server URL (otherwise starts local mock server)")
    ap.add_argument("--port", type=int, default=8354)
    ap.add_argument("--out", type=Path, help="optional folder for screenshots")
    args = ap.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)

    srv, url = None, args.url
    if not url:
        url = f"http://127.0.0.1:{args.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0",
               **{f"{k}_PROVIDER": "mock" for k in ("ASR", "LLM", "MT", "TTS")}}
        srv = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
            cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        if srv and srv.poll() is not None:
            raise RuntimeError(f"The test port {args.port} is already in use")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            errors: list[str] = []
            try:
                for label, vp, mobile in VIEWPORTS:
                    run_viewport(browser, url, label, vp, mobile, args.out, check, errors)
                check(not errors, f"no JS console/page errors and no 4xx/5xx {errors[:5]}")
            finally:
                browser.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=10)

    print("PASS" if not fails else f"{len(fails)} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
