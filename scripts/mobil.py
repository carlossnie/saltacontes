"""Phone check (375 px, touch): home, library, reader, settings, family, Jocs and Parlar.

  python scripts/mobil.py [--out docs/captures/mobil] [--url http://127.0.0.1:8018] [--chromium /path/to/chrome]

Starts the backend on mock models (unless --url is given), opens Chromium as a 375x812 touch phone with a fake
microphone, saves screenshots and checks: no horizontal scroll, tapping a word asks for a hint, holding
«Mantén premut i llegeix» with a finger records and sends the attempt on release. The fixture uses mock audio.
Exits 1 if a check fails.
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REPEAT_TAP_PAUSE_MS = 450  # Allow a second tap on the same control past tactil.js's 400 ms guard.


def wait_up(url: str, secs: float = 20) -> None:
    end = time.time() + secs
    while time.time() < end:
        try:
            urllib.request.urlopen(url + "/api/estat", timeout=1)
            return
        except Exception:
            time.sleep(0.3)
    raise SystemExit(f"server not answering at {url}")


def no_hscroll(page) -> bool:
    return page.evaluate("""() => {
        const root = document.documentElement;
        return root.clientWidth === 375 && root.scrollWidth <= root.clientWidth + 1;
    }""")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "captures" / "mobil"))
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8018)
    ap.add_argument("--chromium", help="path to a Chromium binary (default: Playwright's own)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    srv = None
    url = a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
        for k in ("ASR", "LLM", "MT", "TTS"):
            env[f"{k}_PROVIDER"] = "mock"
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                "--port", str(a.port)], cwd=ROOT / "backend", env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=a.chromium, args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True,
                                 has_touch=True, permissions=["microphone"])
            ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');localStorage.setItem('sessio','1');")
            page = ctx.new_page()

            page.goto(url + "/")
            page.wait_for_load_state("networkidle")
            page.screenshot(path=str(out / "1-inici.png"), full_page=True)
            check(no_hscroll(page), "home: no horizontal scroll")

            page.goto(url + "/static/llegir/biblioteca.html")
            page.locator("#sense-assignats [data-obre-tots]").tap()  # No assigned tales: glide down to the full library.
            page.wait_for_selector("#graella .quadre a.tapa img.carregada")
            page.wait_for_timeout(700)
            page.screenshot(path=str(out / "2-biblioteca.png"), full_page=True)
            check(no_hscroll(page), "library: no horizontal scroll")
            check(page.evaluate("document.getElementById('tots').getBoundingClientRect().top < innerHeight / 2"), "library: the button glides down to every tale")
            n0 = page.locator("#graella .quadre").count()
            page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(800)
            check(n0 == 20 and page.locator("#graella .quadre").count() > n0, "library: every tale, 20 more on scrolling down")
            page.locator("#graella .quadre a.tapa").first.tap()
            page.wait_for_url("**/llegir/index.html?conte=*")
            # the team's demo tale (hidden from the library unless assigned, #289) is the one the reader checks use
            page.goto(url + "/static/llegir/index.html?conte=drac-petit")
            page.wait_for_selector("#frase span")
            page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=8000)
            page.wait_for_timeout(600)
            page.screenshot(path=str(out / "3-lector.png"), full_page=True)
            check(no_hscroll(page), "reader: no horizontal scroll")
            page.locator("#frase span").nth(1).tap()
            page.wait_for_selector(".bombolla-paper.pista", timeout=5000)
            check(page.locator(".bombolla-paper.pista").count() == 1, "tap a word: hint bubble shown")
            page.screenshot(path=str(out / "4-lector-pista.png"), full_page=True)

            page.locator("#escolta").tap()
            page.locator("#frase span.actual").wait_for()
            with page.expect_response("**/api/llegir/pista") as hint:
                page.locator("#frase").get_by_text("trist", exact=True).tap()
            check(hint.value.ok and bool(hint.value.json().get("traduccio")),
                  "listen: a tap in the second sentence gives a hint")
            if hint.value.ok:
                page.locator(".bombolla-paper.pista").filter(has_text="trist").wait_for()
            page.locator("#escolta[aria-pressed=true]").tap()

            page.locator("#obre-opcions").tap()
            page.locator("#lliure").check()
            page.keyboard.press("Escape")
            check(page.locator("#llegeix").is_hidden() and page.locator(".llibre-nav .passa.endavant").is_enabled(),
                  "free reading: can turn the page without a microphone")
            with page.expect_response("**/api/llegir/pista") as hint:
                page.locator("#frase").get_by_text("trist", exact=True).tap()
            check(hint.value.ok and hint.value.request.post_data_json["lliure"],
                  "free reading: a tap requests a hint without tracking it")
            page.wait_for_timeout(REPEAT_TAP_PAUSE_MS)
            page.locator("#obre-opcions").tap()
            page.locator("#lliure").uncheck()
            page.keyboard.press("Escape")

            mic = page.locator("#llegeix")
            box = mic.bounding_box()
            check(box is not None and box["height"] >= 44, "reader: hold button is a big touch target (>= 44 px)")

            cdp = ctx.new_cdp_session(page)
            def hold_to_read(hold_ms, capture=None):
                page.locator("#llegeix[aria-pressed=false]:enabled").wait_for()
                mic.scroll_into_view_if_needed()
                rect = mic.bounding_box()
                x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
                with page.expect_response("**/api/llegir/intent", timeout=10000) as attempt:
                    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
                    page.locator("#llegeix[aria-pressed=true]").wait_for()
                    page.wait_for_timeout(hold_ms)
                    if capture:
                        page.screenshot(path=str(out / capture))
                    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                return attempt.value

            attempt = hold_to_read(2500, "5-lector-gravant.png")
            check(attempt.ok and attempt.json()["llegida"], "hold to read: mock reading accepted on release")
            check(mic.get_attribute("aria-pressed") == "false", "hold to read: button released")

            # #458: the page has a second sentence still to read, so the lower-right corner stays (aria-)disabled and a
            # tap on it says why instead of doing nothing; no bar under the book
            corner = page.locator(".llibre-nav .passa.endavant")
            page.locator('#frase span[data-frase="1"][data-fase="actual"]').first.wait_for()
            check(corner.get_attribute("aria-disabled") == "true",
                  f"corner: forward locked while the page is unread (aria-disabled={corner.get_attribute('aria-disabled')!r}, disabled={corner.is_disabled()})")
            cb = corner.bounding_box()
            bk = page.locator(".llibre-cos").bounding_box()
            check(cb is not None and cb["width"] >= 48 and abs((cb["x"] + cb["width"]) - (bk["x"] + bk["width"])) < 2
                  and abs((cb["y"] + cb["height"]) - (bk["y"] + bk["height"])) < 2,
                  f"corner: forward is a >= 48 px button in the book's lower-right corner ({cb} in {bk})")
            corner.tap(force=True)  # aria-disabled: Playwright would wait for it to be enabled
            page.locator("#missatge", has_text="Primer").wait_for()
            check(True, "corner: a locked tap explains why (Primer llegeix…)")
            mic_box = mic.bounding_box()
            check(mic_box["x"] + mic_box["width"] <= cb["x"] + 2 or mic_box["y"] + mic_box["height"] <= cb["y"] + 2,
                  "corner: the mic does not overlap the forward corner")
            check(page.locator(".llibre-nav").evaluate("n => getComputedStyle(n).position") == "absolute"
                  and (page.locator(".llibre-nav").bounding_box()["height"] - bk["height"]) < 2,
                  "no bottom bar: the corners live inside the book")

            # Mock ASR always hears the first sentence. Forward the remaining sentences as text to the real endpoint.
            tale = ctx.request.get(url + "/api/llegir/contes/drac-petit").json()

            def spoken_as_text(route):
                body = route.request.post_data_buffer or b""
                fields = dict(re.findall(rb'name="(conte|frase|alumne|classe|durada_ms)"\r\n\r\n([^\r]*)', body))
                form = {name.decode(): value.decode() for name, value in fields.items()}
                form["text"] = tale["frases"][int(form["frase"])]["text"]
                route.fulfill(response=ctx.request.post(route.request.url, multipart=form))

            for sentence in tale["pagines"][0]["frases"][1:]:
                page.locator(f'#frase span[data-frase="{sentence}"][data-fase="actual"]').first.wait_for()
                page.route("**/api/llegir/intent", spoken_as_text, times=1)
                attempt = hold_to_read(600)
                check(attempt.ok and attempt.json()["llegida"], f"hold to read: sentence {sentence + 1} accepted")

            page.locator(".llibre-nav .passa.endavant:enabled").wait_for(state="visible")
            check(corner.get_attribute("aria-disabled") is None, "corner: forward unlocked once the page is read")
            page.screenshot(path=str(out / "6-lector-resultat.png"), full_page=True)
            check(no_hscroll(page), "reader with a completed page: no horizontal scroll")

            page.goto(url + "/static/familia/index.html")
            page.locator("#llista-contes li").filter(has_text="El drac petit:").wait_for()
            page.screenshot(path=str(out / "7-familia.png"), full_page=True)
            check(no_hscroll(page), "family report: no horizontal scroll")

            # Settings, Jocs and Parlar: check for console and page errors.
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)

            page.goto(url + "/static/configuracio/index.html")
            page.locator("#pestanyes a").first.wait_for()
            page.wait_for_load_state("networkidle")
            page.screenshot(path=str(out / "8-configuracio.png"), full_page=True)
            check(no_hscroll(page), "settings: no horizontal scroll")
            page.locator("#cerca").fill("lectura")
            check(no_hscroll(page), "settings search: no horizontal scroll")
            check(not errors, f"settings: no console or page errors {errors}")

            def small_targets(sel: str) -> list[str]:
                return page.evaluate("""(sel) => [...document.querySelectorAll(sel)].filter(e => !e.hidden && e.offsetParent)
                    .map(e => [e, e.getBoundingClientRect()]).filter(([e, r]) => r.height < 44 || r.width < 44)
                    .map(([e, r]) => (e.id || e.textContent.trim().slice(0, 20)) + ` ${Math.round(r.width)}x${Math.round(r.height)}`)""", sel)

            page.goto(url + "/static/jocs/index.html")
            page.wait_for_selector("[data-joc]")
            page.screenshot(path=str(out / "8-jocs.png"), full_page=True)
            check(no_hscroll(page), "jocs: no horizontal scroll")
            bad = small_targets("[data-joc], #repas button")
            check(not bad, f"jocs: game cards >= 44 px {bad}")
            page.locator("[data-joc=memory]").tap()
            page.locator(".cartes button").first.wait_for()
            bad = small_targets(".cartes button")
            check(not bad, f"jocs memory: cards >= 44 px {bad}")
            page.locator(".cartes button").nth(0).tap()
            page.locator(".cartes button").nth(1).tap()
            page.locator("#avis-joc:not(:empty)").wait_for()
            page.screenshot(path=str(out / "9-jocs-memory.png"), full_page=True)
            check(no_hscroll(page), "jocs memory: no horizontal scroll")

            page.goto(url + "/static/parlar/index.html?conte=drac-petit")
            page.locator("#diu:not(:empty)").wait_for()
            page.wait_for_timeout(600)
            page.screenshot(path=str(out / "10-parlar.png"), full_page=True)
            check(no_hscroll(page), "parlar: no horizontal scroll")
            bad = small_targets("#escolta, #parla, #torna")
            check(not bad, f"parlar: primary buttons >= 44 px {bad}")
            page.locator("#sense-micro summary").tap()
            send = page.locator("#envia")
            page.locator("#text").fill("Un drac petit estava trist i trobà un amic")
            with page.expect_response("**/api/parlar/explica") as ret:
                send.tap()
            check(ret.value.ok, "parlar: retelling accepted")
            first_question = ret.value.json()["preguntes"][0]["pregunta"]
            page.locator("#diu").filter(has_text=first_question).wait_for()
            page.wait_for_timeout(REPEAT_TAP_PAUSE_MS)
            page.locator("#text").fill("Al bosc")
            with page.expect_response("**/api/parlar/respon") as resp:
                send.tap()
            check(resp.value.ok and resp.value.json()["encert"], "parlar: answer accepted")
            if resp.value.ok:
                page.locator("#diu").filter(has_text=resp.value.json()["resposta"]).wait_for()
            page.wait_for_timeout(600)
            page.screenshot(path=str(out / "11-parlar-resposta.png"), full_page=True)
            check(no_hscroll(page), "parlar after answering: no horizontal scroll")
            check(not errors, f"jocs/parlar: no console or page errors {errors}")
            br.close()
    finally:
        if srv:
            srv.terminate()
            srv.wait(timeout=5)
    print(f"screenshots in {out}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
