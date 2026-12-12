"""End-to-end Playwright check for the redesigned Library carousel (issue #343 / #289).

Run: python scripts/check_biblioteca_carousel.py [--port 8343] [--out docs/captures/biblioteca]

Starts the backend on mock models, then checks `/static/llegir/biblioteca.html` on:
- Desktop (1280x800) and mobile (375x812 with touch)
- Light, dark, and high-contrast themes
- Zero uncaught JS errors, zero console errors, zero horizontal overflow
- Carousel navigation (arrows, keyboard, side-painting click, touch), collection chips
  (including «De la mestra» and «Preferits»), search input, «Filtres» dialog
  (level / topic / duration / clear / apply), reading-mode toggle, mastery frames,
  and opening a tale link into the reader.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

URL_PATH = "/static/llegir/biblioteca.html"
THEMES = {
    "light": ({"tema": "clar"}, {}),
    "dark": ({"tema": "fosc"}, {"tema": "fosc"}),
    "high-contrast": ({"tema": "clar", "contrast": True}, {"contrast": "alt"}),
}

LAYOUT_CHECK = """expectedWidth => {
  const root = document.documentElement;
  const issues = [];
  if (root.clientWidth !== expectedWidth)
    issues.push(`clientWidth ${root.clientWidth} != ${expectedWidth}`);
  if (root.scrollWidth > root.clientWidth + 1)
    issues.push(`horizontal overflow: scrollWidth=${root.scrollWidth} > clientWidth=${root.clientWidth}`);
  const body = document.body;
  if (body.scrollWidth > root.clientWidth + 1)
    issues.push(`body horizontal overflow: ${body.scrollWidth} > ${root.clientWidth}`);
  if (root.scrollHeight > root.clientHeight + 1)
    issues.push(`vertical overflow: scrollHeight=${root.scrollHeight} > clientHeight=${root.clientHeight}`);
  const dialog = document.getElementById("filtres");
  if (dialog && dialog.open && dialog.scrollWidth > dialog.clientWidth + 1)
    issues.push(`filtres dialog horizontal overflow: ${dialog.scrollWidth} > ${dialog.clientWidth}`);
  return issues;
}"""


def press(locator, mobile: bool) -> None:
    if mobile:
        locator.tap()
    else:
        locator.click()


def check_no_overflow(page, mobile: bool, label: str) -> None:
    page.evaluate("document.fonts.ready.then(() => null)")
    width = 375 if mobile else 1280
    issues = page.evaluate(LAYOUT_CHECK, width)
    assert not issues, f"{label}: {issues}"


def seed_library(req, url: str, classe: str, alumne: str) -> dict:
    """Seed teacher assignments and reading progress so mastery frames and «De la mestra» appear."""
    catalog = req.get(url + "/api/llegir/contes").json()["contes"]
    # Pick curated tales (not by Equip MondongoTV unless assigned, and small page counts for fast seeding).
    by_id = {c["id"]: c for c in catalog}
    started_id = "drac-petit" if "drac-petit" in by_id else catalog[0]["id"]
    others = [c for c in catalog if c["id"] != started_id and c.get("autor") != "Equip MondongoTV"]
    others.sort(key=lambda c: c.get("pagines", 99))
    finished_id = others[0]["id"]
    rainbow_id = others[1]["id"]
    unstarted_id = others[2]["id"]

    # Assign two tales: one aloud ("veu") and one free ("lliure").
    resp = req.post(url + "/api/mestre/assignats", data={
        "classe": classe,
        "contes": [
            {"id": started_id, "mode": "veu"},
            {"id": finished_id, "mode": "lliure"},
        ],
    })
    assert resp.ok, resp.text()

    # Mark page 0 of started_id as read -> mastery m1 (copper, with progress ribbon).
    started_tale = req.get(url + f"/api/llegir/contes/{started_id}").json()
    for idx in started_tale["pagines"][0]["frases"]:
        r = req.post(url + "/api/llegir/intent", form={
            "alumne": alumne, "classe": classe, "conte": started_id,
            "frase": str(idx), "text": started_tale["frases"][idx]["text"], "durada_ms": "4000",
        })
        assert r.ok, r.text()

    # Mark every sentence of finished_id and rainbow_id as read -> mastery m2 and m5 (with 4 games in LS).
    for tid in (finished_id, rainbow_id):
        tale = req.get(url + f"/api/llegir/contes/{tid}").json()
        for idx, frase in enumerate(tale["frases"]):
            r = req.post(url + "/api/llegir/intent", form={
                "alumne": alumne, "classe": classe, "conte": tid,
                "frase": str(idx), "text": frase["text"], "durada_ms": "4000",
            })
            assert r.ok, r.text()

    return {
        "started_id": started_id,
        "finished_id": finished_id,
        "rainbow_id": rainbow_id,
        "unstarted_id": unstarted_id,
        "started_title": by_id[started_id]["titol"],
    }


def new_context(browser, mobile: bool, classe: str, alumne: str, settings: dict,
                extra_ls: dict | None = None, reduced_motion: str = "no-preference"):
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
        "llengua": "es",
        "sessio": "1",
        "saltacontes.ajustos": json.dumps(settings),
    }
    if extra_ls:
        ls.update(extra_ls)
    context.add_init_script(
        f"for (const [k, v] of Object.entries({json.dumps(ls)})) localStorage.setItem(k, v);"
    )
    page = context.new_page()
    errors: list[str] = []
    requests: list[str] = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
    page.on("request", lambda r: requests.append(r.url))
    return context, page, errors, requests


def open_library(page, url: str) -> None:
    with page.expect_response("**/api/llegir/biblioteca?*") as resp_info:
        page.goto(url + URL_PATH)
    assert resp_info.value.ok, resp_info.value.status
    expect(page.locator("#pista .quadre.actiu")).to_have_count(1)
    expect(page.locator("#comptador")).not_to_be_empty()
    expect(page.locator("#error")).to_be_hidden()


def check_theme_sweep(browser, url: str, mobile: bool, theme_name: str, settings: dict,
                      attrs: dict, classe: str, alumne: str, extra_ls: dict, out: Path | None) -> None:
    device = "mobile" if mobile else "desktop"
    label = f"{device} {theme_name}"
    context, page, errors, requests = new_context(browser, mobile, classe, alumne, settings, extra_ls=extra_ls)
    try:
        open_library(page, url)
        for name, val in attrs.items():
            expect(page.locator("html")).to_have_attribute(f"data-{name}", val)
        expect(page.locator("#terra svg")).to_be_visible()
        check_no_overflow(page, mobile, f"{label} initial")
        if out:
            page.screenshot(path=str(out / f"{device}-{theme_name}.png"))

        # Open filter dialog in every theme/viewport and verify no overflow.
        press(page.locator("#obre-filtres"), mobile)
        expect(page.locator("#filtres")).to_be_visible()
        check_no_overflow(page, mobile, f"{label} filtres dialog")
        press(page.locator("#tanca-filtres"), mobile)
        expect(page.locator("#filtres")).to_be_hidden()

        external = [r for r in requests if not r.startswith((url + "/", "data:", "blob:"))]
        assert not external, f"{label} unexpected external requests: {external}"
        assert not errors, f"{label} errors: {errors}"
        print(f"ok   {label}: layout, theme and filter dialog")
    finally:
        context.close()


def check_interactions(browser, url: str, mobile: bool, classe: str, alumne: str, seeded: dict) -> None:
    device = "mobile" if mobile else "desktop"
    extra_ls = {
        "saltacontes.jocs_contes": json.dumps({
            seeded["rainbow_id"]: ["troba", "pont", "memory", "completa"],
        }),
    }
    context, page, errors, requests = new_context(browser, mobile, classe, alumne, {"tema": "clar"}, extra_ls=extra_ls)
    try:
        open_library(page, url)
        check_no_overflow(page, mobile, f"{device} interactions initial")

        counter = page.locator("#comptador")
        initial_count_text = counter.inner_text()
        assert initial_count_text.startswith("1 de "), initial_count_text
        total = int(initial_count_text.split(" de ")[1])
        assert total >= 4, f"expected at least 4 tales, got {total}"

        # 1. Carousel navigation: edge buttons, keyboard (desktop), side painting click.
        expect(page.locator("#anterior")).to_be_disabled()
        expect(page.locator("#seguent")).to_be_enabled()

        press(page.locator("#seguent"), mobile)
        expect(counter).to_have_text(f"2 de {total}")
        expect(page.locator('#pista .quadre[data-i="1"]')).to_have_class(r"quadre actiu")
        expect(page.locator("#anterior")).to_be_enabled()

        press(page.locator("#anterior"), mobile)
        expect(counter).to_have_text(f"1 de {total}")
        expect(page.locator('#pista .quadre[data-i="0"]')).to_have_class(r"quadre actiu")

        if not mobile:
            page.keyboard.press("ArrowRight")
            expect(counter).to_have_text(f"2 de {total}")
            page.keyboard.press("ArrowLeft")
            expect(counter).to_have_text(f"1 de {total}")

            # Click a side painting to bring it to the centre.
            page.locator('#pista .quadre[data-i="1"] a.tapa').click()
            expect(counter).to_have_text(f"2 de {total}")
            press(page.locator("#anterior"), mobile)
            expect(counter).to_have_text(f"1 de {total}")
        else:
            # Drag/swipe across the carousel: advances without opening a tale.
            box = page.locator("#pista").bounding_box()
            y = box["y"] + box["height"] / 2
            page.mouse.move(box["x"] + box["width"] * 0.78, y)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] * 0.15, y, steps=8)
            page.mouse.up()
            expect(counter).not_to_have_text(f"1 de {total}")
            assert page.url.endswith(URL_PATH), f"swipe opened tale unexpectedly: {page.url}"
            while True:
                cur = int(counter.inner_text().split(" de ")[0])
                if cur <= 1:
                    break
                press(page.locator("#anterior"), mobile)
                expect(counter).to_have_text(f"{cur - 1} de {total}")
            expect(counter).to_have_text(f"1 de {total}")

        # 2. Mastery frames: verify m1 (started + ribbon), m2 (finished + sparkles), m5 (rainbow + sparkles), m0.
        # First two items are assigned: started_id (m1) and finished_id (m2).
        q0 = page.locator('#pista .quadre[data-i="0"]')
        expect(q0).to_have_attribute("data-mestria", "1")
        expect(q0.locator(".marc.m1")).to_be_visible()
        expect(q0.locator(".cinta")).to_be_visible()
        expect(q0.locator(".segell")).to_be_visible()

        q1 = page.locator('#pista .quadre[data-i="1"]')
        expect(q1).to_have_attribute("data-mestria", "2")
        expect(q1.locator(".marc.m2")).to_be_visible()
        expect(q1.locator(".particules")).to_be_visible()
        expect(q1.locator(".segell")).to_be_visible()

        # Check «De la mestra» collection chip filters to the 2 assigned tales.
        mestra_chip = page.locator('[data-coleccio="mestra"]')
        expect(mestra_chip).to_be_visible()
        press(mestra_chip, mobile)
        expect(mestra_chip).to_have_attribute("aria-checked", "true")
        expect(counter).to_have_text("1 de 2")
        # Assigned tales keep their teacher-assigned mode regardless of toggle.
        href_veu = page.locator('#pista .quadre[data-i="0"] a.tapa').get_attribute("href")
        assert f"conte={seeded['started_id']}" in href_veu and "lliure=1" not in href_veu, href_veu
        href_lliure = page.locator('#pista .quadre[data-i="1"] a.tapa').get_attribute("href")
        assert f"conte={seeded['finished_id']}" in href_lliure and "lliure=1" in href_lliure, href_lliure

        # Back to «Per a tu».
        press(page.locator('[data-coleccio="tots"]'), mobile)
        expect(counter).to_have_text(f"1 de {total}")

        # 3. Reading-mode toggle updates non-assigned tale links.
        # Navigate to a non-assigned painting (index 2).
        press(page.locator("#seguent"), mobile)
        press(page.locator("#seguent"), mobile)
        expect(counter).to_have_text(f"3 de {total}")
        tapa_non_assigned = page.locator('#pista .quadre[data-i="2"] a.tapa')
        assert "lliure=1" not in (tapa_non_assigned.get_attribute("href") or "")

        btn_lliure = page.locator('.modes button[data-mode="lliure"]')
        btn_veu = page.locator('.modes button[data-mode="veu"]')
        press(btn_lliure, mobile)
        expect(btn_lliure).to_have_attribute("aria-checked", "true")
        expect(btn_veu).to_have_attribute("aria-checked", "false")
        assert "lliure=1" in (tapa_non_assigned.get_attribute("href") or "")

        press(btn_veu, mobile)
        expect(btn_veu).to_have_attribute("aria-checked", "true")
        assert "lliure=1" not in (tapa_non_assigned.get_attribute("href") or "")

        # 4. Favourite heart + «Preferits» chip.
        cor = page.locator('#pista .quadre[data-i="2"] .cor')
        press(cor, mobile)
        expect(cor).to_have_attribute("aria-pressed", "true")
        press(page.locator('[data-coleccio="preferits"]'), mobile)
        expect(counter).to_have_text("1 de 1")
        press(page.locator('[data-coleccio="tots"]'), mobile)
        expect(counter).to_have_text(f"1 de {total}")

        # 5. Search input: unfold, find rainbow_id (verify m5 frame), then empty state + reset.
        press(page.locator("#obre-cerca"), mobile)
        expect(page.locator("#cerca")).to_have_class("cerca oberta")
        expect(page.locator("#obre-cerca")).to_have_attribute("aria-expanded", "true")
        q_input = page.locator("#q")
        q_input.fill(seeded["started_title"])
        expect(counter).not_to_have_text(f"1 de {total}")
        expect(page.locator('#pista .quadre.actiu a.tapa')).to_have_attribute("data-id", seeded["started_id"])
        check_no_overflow(page, mobile, f"{device} search active")

        # Nonsense query shows empty state and «Treu els filtres» resets.
        q_input.fill("zzzznoexisteix999")
        expect(page.locator("#buit")).to_be_visible()
        press(page.locator("#buit .treu-filtres"), mobile)
        expect(page.locator("#buit")).to_be_hidden()
        expect(counter).to_have_text(f"1 de {total}")

        # Verify unstarted mastery frame (m0) on a non-assigned tale (index 2).
        q2 = page.locator('#pista .quadre[data-i="2"]')
        if q2.get_attribute("data-mestria") == "0":
            expect(q2.locator(".marc.m0")).to_be_visible()

        # Verify rainbow mastery frame (m5) by searching by title.
        rainbow_title = page.evaluate(
            f"fetch('/api/llegir/contes/{seeded['rainbow_id']}').then(r => r.json()).then(d => d.titol)"
        )
        press(page.locator("#obre-cerca"), mobile)
        q_input.fill(rainbow_title)
        rainbow_card = page.locator(f'#pista .quadre a.tapa[data-id="{seeded["rainbow_id"]}"]').locator("..")
        expect(rainbow_card).to_have_attribute("data-mestria", "5")
        expect(rainbow_card.locator(".marc.m5")).to_be_visible()
        expect(rainbow_card.locator(".particules")).to_be_visible()
        # Clear search via Escape.
        q_input.press("Escape")
        expect(counter).to_have_text(f"1 de {total}")

        # 6. «Filtres» dialog: level, topic (genre), duration, clear, apply.
        press(page.locator("#obre-filtres"), mobile)
        dialog = page.locator("#filtres")
        expect(dialog).to_be_visible()

        level_chip = dialog.locator("#nivells-botons .xip").first
        genre_chip = dialog.locator("#generes-botons .xip").first
        dur_chip = dialog.locator("#durades-botons .xip").first

        press(level_chip, mobile)
        expect(level_chip).to_have_attribute("aria-pressed", "true")
        press(genre_chip, mobile)
        expect(genre_chip).to_have_attribute("aria-pressed", "true")
        press(dur_chip, mobile)
        expect(dur_chip).to_have_attribute("aria-pressed", "true")
        expect(dialog.locator("#n-esborrany")).not_to_be_empty()

        # Reset draft filters, then apply a single level filter that is guaranteed non-empty.
        press(dialog.locator("#treu-filtres"), mobile)
        expect(level_chip).to_have_attribute("aria-pressed", "false")
        expect(genre_chip).to_have_attribute("aria-pressed", "false")
        expect(dur_chip).to_have_attribute("aria-pressed", "false")

        press(level_chip, mobile)
        press(dialog.locator("#mostra"), mobile)
        expect(dialog).to_be_hidden()
        expect(page.locator("#n-filtres")).to_be_visible()
        expect(page.locator("#n-filtres")).to_have_text("1")
        filtered_text = counter.inner_text()
        assert filtered_text.startswith("1 de "), filtered_text
        filtered_total = int(filtered_text.split(" de ")[1])
        assert 1 <= filtered_total <= total

        # Also apply a topic + duration filter and verify the badge shows 2 active filters.
        press(page.locator("#obre-filtres"), mobile)
        press(dialog.locator("#treu-filtres"), mobile)
        press(genre_chip, mobile)
        press(dur_chip, mobile)
        press(dialog.locator("#mostra"), mobile)
        expect(dialog).to_be_hidden()
        expect(page.locator("#n-filtres")).to_be_visible()
        expect(page.locator("#n-filtres")).to_have_text("2")

        # Clear filters again via dialog.
        press(page.locator("#obre-filtres"), mobile)
        press(dialog.locator("#treu-filtres"), mobile)
        press(dialog.locator("#mostra"), mobile)
        expect(page.locator("#n-filtres")).to_be_hidden()
        expect(counter).to_have_text(f"1 de {total}")

        # 7. Opening a tale link: click/tap the centre painting and verify navigation to reader.
        active_link = page.locator('#pista .quadre.actiu a.tapa')
        expected_id = active_link.get_attribute("data-id")
        with page.expect_navigation(url="**/static/llegir/index.html?*", timeout=10000):
            press(active_link, mobile)
        parsed = urlparse(page.url)
        assert parsed.path == "/static/llegir/index.html", page.url
        assert parse_qs(parsed.query).get("conte") == [expected_id], page.url
        portada = page.evaluate("sessionStorage.getItem('saltacontes.portada')")
        assert portada and json.loads(portada)["id"] == expected_id, portada

        external = [r for r in requests if not r.startswith((url + "/", "data:", "blob:"))]
        assert not external, f"{device} unexpected external requests: {external}"
        assert not errors, f"{device} interaction errors: {errors}"
        print(f"ok   {device} interactions: carousel, mastery, modes, search, filters, open tale")
    finally:
        context.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8343)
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
    try:
        wait_up(url)
        if server.poll() is not None:
            raise RuntimeError("The test port is already in use")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                classe = "B" + uuid.uuid4().hex[:8].upper()
                alumne = "Nora"
                seed_ctx = browser.new_context()
                try:
                    seeded = seed_library(seed_ctx.request, url, classe, alumne)
                finally:
                    seed_ctx.close()

                extra_ls = {
                    "saltacontes.jocs_contes": json.dumps({
                        seeded["rainbow_id"]: ["troba", "pont", "memory", "completa"],
                    }),
                }
                for mobile in (False, True):
                    for theme_name, (settings, attrs) in THEMES.items():
                        check_theme_sweep(browser, url, mobile, theme_name, settings, attrs,
                                          classe, alumne, extra_ls, args.out)
                    check_interactions(browser, url, mobile, classe, alumne, seeded)
            finally:
                browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    print("ALL LIBRARY CAROUSEL CHECKS PASSED")


if __name__ == "__main__":
    main()
