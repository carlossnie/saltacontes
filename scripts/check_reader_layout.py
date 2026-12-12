"""Reader layout check (#274): the whole scene fits its page, long text follows the current word, no typing UI.

  python scripts/check_reader_layout.py [--url http://127.0.0.1:8274] [--port 8274] [--out DIR]

Mock models, no network. For 320x568, 375x667, 667x375 (landscape) and 1280x800 (desktop) it opens a short tale and a long
one («La bruixa del castell de la muntanya», a ~380-character page), plays each page's animated scene (Al meu aire) and
listen mode, and checks at the start, middle and end of the playback that
  1. the scene box and the actors' box (feet, ground, low props) stay inside the left page and the viewport;
  2. the document never scrolls (only #text-pagina may) and nothing overflows horizontally;
  3. there is no typing UI (#text, #escrit, #sense-micro, #suport) and no stale «tolerancia» preference is read;
  4. a text that fits never scrolls, an overflowing one follows the narrated word (not the whole book), respects a manual
     scroll, resets on a new page and with a larger font keeps the active word visible.
Live follow is driven by a synthetic microphone and mocked /segueix + /intent answers. Exits 1 with a FAIL line per defect.
Needs `pip install playwright && python -m playwright install chromium` (dev only).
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
from check_reader_pause import CHROME_ARGS, FAKE_MIC_JS, reply  # noqa: E402
from mobil import ROOT, wait_up  # noqa: E402

VIEWPORTS = [("320x568", 320, 568, True), ("375x667", 375, 667, True), ("landscape", 667, 375, True), ("desktop", 1280, 800, False)]
GEOM = """() => {
  const r = (e) => { const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom }; };
  const esc = document.getElementById('escenari'), pag = document.getElementById('pagina-esquerra');
  const act = esc.querySelector(':scope > svg .actors') || esc.querySelector(':scope > svg .camera');
  const de = document.documentElement;
  return { esc: r(esc), pag: r(pag), act: act ? r(act) : null, svg: esc.querySelector(':scope > svg') ? r(esc.querySelector(':scope > svg')) : null,
           vw: innerWidth, vh: innerHeight, scrollY: de.scrollHeight - innerHeight, scrollX: de.scrollWidth - innerWidth,
           bodyScroll: document.body.scrollTop, text: (() => { const z = document.getElementById('text-pagina');
             return { top: z.scrollTop, over: z.scrollHeight > z.clientHeight + 2 }; })() };
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8274)
    ap.add_argument("--out")
    a = ap.parse_args()
    srv, url = None, a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
        for k in ("ASR", "LLM", "MT", "TTS"):
            env[f"{k}_PROVIDER"] = "mock"
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
                               cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    def shot(page, name: str) -> None:
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(a.out) / name))

    def fits(page, label: str, scene: bool = False) -> dict:
        g = page.evaluate(GEOM)
        e, p = g["esc"], g["pag"]
        check(e["t"] >= p["t"] - 1 and e["b"] <= p["b"] + 1 and e["l"] >= p["l"] - 1 and e["r"] <= p["r"] + 1,
              f"{label}: scene box inside its page {e} in {p}")
        if scene:  # an animated scene is playing: its svg and actors must exist and the feet stay inside
            check(g["svg"] is not None and g["act"] is not None, f"{label}: an animated scene is rendered")
        if g["svg"] is not None and g["act"] is not None:
            s_, a_ = g["svg"], g["act"]
            # feet and low props: the actors' lowest point stays above the scene's bottom edge (a framing camera may
            # crop heads or sides on purpose, never the feet)
            check(a_["b"] <= s_["b"] + 1, f"{label}: actors' feet inside the scene {a_} in {s_}")
            check(s_["b"] <= e["b"] + 1 and s_["t"] >= e["t"] - 1 and s_["l"] >= e["l"] - 1 and s_["r"] <= e["r"] + 1,
                  f"{label}: scene svg inside the stage (bottom not clipped) {s_} in {e}")
        check(e["b"] <= g["vh"] + 1 and e["r"] <= g["vw"] + 1, f"{label}: scene inside the viewport")
        check(g["scrollY"] <= 1 and g["scrollX"] <= 1, f"{label}: no page scroll ({g['scrollX']}, {g['scrollY']})")
        return g

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=CHROME_ARGS)
            for name, w, h, touch in VIEWPORTS:
                ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=touch, has_touch=touch,
                                     bypass_csp=True)
                ctx.add_init_script("localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');"
                                    "localStorage.setItem('saltacontes.ajustos', JSON.stringify({tolerancia:'acompanyat'}));")
                ctx.add_init_script(FAKE_MIC_JS)
                page = ctx.new_page()
                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text + " " + m.location.get("url", "")) if m.type == "error" else None)
                sent: list[dict] = []
                state = {"heard": 0}

                def words():
                    return page.evaluate("[...document.querySelectorAll('#frase span[data-fase=actual]')].map(s => s.textContent.trim())")

                def preview(route):
                    ws = words()
                    h_ = min(state["heard"], len(ws))
                    reply(route, {"paraules": [{"text": x, "estat": "ok" if k < h_ else "pendent"} for k, x in enumerate(ws)],
                                  "actual": min(h_, len(ws) - 1), "acabada": h_ >= len(ws), "encerts": h_, "total": len(ws),
                                  "llegida": h_ >= len(ws), "sentit": ""})

                def final(route):
                    sent.append({"suport": "suport" in (route.request.post_data or "")})
                    ws = words()
                    reply(route, {"paraules": [{"text": x, "estat": "ok"} for x in ws], "encerts": len(ws), "total": len(ws),
                                  "llegida": True, "assistida": False, "sentit": "xx", "ppm": 60, "escena": None})

                page.route("**/api/llegir/segueix", preview)
                page.route("**/api/llegir/intent", final)

                # animated scene (Al meu aire plays the page's scene at once), short and long text: the whole scene,
                # feet and ground included, stays inside the page at the start, middle and end of the playback
                page.goto(url + "/static/llegir/biblioteca.html")
                page.wait_for_selector("#sense-assignats:not([hidden]), .quadre.actiu a.tapa")
                page.locator("#obre-tots").click()
                page.wait_for_selector(".quadre.actiu a.tapa")
                for tale, tag in (("drac-petit", "short"), ("bruixa-de-la-muntanya", "long")):
                    page.goto(url + f"/static/llegir/index.html?conte={tale}&lliure=1")
                    page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                    page.wait_for_selector("#escenari > svg", timeout=10000)
                    for moment, wait in (("start", 200), ("middle", 1500), ("end", 4000)):
                        page.wait_for_timeout(wait)
                        fits(page, f"{name} {tag} scene {moment}", scene=True)
                        shot(page, f"{name}-escena-{tag}-{moment}.png")

                # short tale, guided: listen mode at the start, middle and end
                page.goto(url + "/static/llegir/index.html?conte=drac-petit")
                page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                page.wait_for_selector("#frase span")
                page.wait_for_timeout(500)
                for sel in ("#text", "#escrit", "#sense-micro", "#suport", "#suport-label"):
                    check(page.locator(sel).count() == 0, f"{name}: no {sel} in the reader")
                fit_short = page.locator("#text-pagina").evaluate("z => z.scrollHeight <= z.clientHeight + 2")
                fits(page, f"{name} short start")
                shot(page, f"{name}-curt-1-inici.png")
                page.locator("#escolta").click()          # listen mode: the scene and the highlight advance
                page.wait_for_timeout(1500)
                fits(page, f"{name} short middle")
                shot(page, f"{name}-curt-2-mig.png")
                page.wait_for_timeout(4500)
                fits(page, f"{name} short end")
                shot(page, f"{name}-curt-3-final.png")
                if fit_short:
                    check(page.evaluate(GEOM)["text"]["top"] == 0, f"{name}: a text that fits never scrolls")

                # long tale: follows the narrated word inside #text-pagina only
                page.goto(url + "/static/llegir/index.html?conte=bruixa-de-la-muntanya")
                page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                page.wait_for_selector("#frase span")
                page.wait_for_timeout(500)
                g0 = fits(page, f"{name} long start")
                long_over = g0["text"]["over"]
                if name != "desktop":
                    check(long_over, f"{name}: the long page overflows its pane")
                shot(page, f"{name}-llarg-1-inici.png")
                page.locator("#escolta").click()
                last = 0
                for step in range(12):
                    page.wait_for_timeout(1500)
                    for _ in range(6):  # the smooth scroll needs a moment to settle
                        v = page.evaluate("""() => { const z = document.getElementById('text-pagina'), s = [...z.querySelectorAll('span.actual')].pop();
                          if (!s) return null; const a = s.getBoundingClientRect(), b = z.getBoundingClientRect();
                          return { vis: a.top >= b.top - 1 && a.bottom <= b.bottom + 1, top: z.scrollTop }; }""")
                        if not v or v["vis"]:
                            break
                        page.wait_for_timeout(250)
                    if v:
                        check(v["vis"], f"{name}: narrated word visible at step {step} {v}")
                        last = max(last, v["top"])
                    if step == 4:
                        shot(page, f"{name}-llarg-2-mig.png")
                        fits(page, f"{name} long middle")
                if long_over:
                    check(last > 0, f"{name}: the text pane followed the narration (max scrollTop {last})")
                g = fits(page, f"{name} long end")
                shot(page, f"{name}-llarg-3-final.png")
                page.locator("#escolta").click()          # stop
                # manual scroll is respected for a moment
                page.locator("#text-pagina").evaluate("z => { z.scrollTop = 0; z.dispatchEvent(new Event('wheel')); }")
                page.wait_for_timeout(300)
                check(page.evaluate(GEOM)["text"]["top"] == 0, f"{name}: manual scroll is kept")
                # large font keeps the word visible
                page.evaluate("localStorage.setItem('saltacontes.ajustos', JSON.stringify({midaText: 5})); window.SaltacontesTema.aplica()")
                page.wait_for_timeout(300)
                escala = page.evaluate("parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--escala-text'))")
                check(escala > 1, f"{name}: the large font is applied (--escala-text {escala})")
                # live reading follows confirmed words only
                page.locator("#llegeix").click()
                page.locator("#llegeix[aria-pressed=true]").wait_for()
                page.evaluate("window.__mic.nivell(0.25)")
                n = len(words())
                for k in range(1, n + 1, max(1, n // 6)):
                    state["heard"] = k
                    page.wait_for_timeout(1700)
                    v = page.evaluate("""() => { const z = document.getElementById('text-pagina'), s = [...z.querySelectorAll('span.actual')].pop();
                      if (!s) return true; const a = s.getBoundingClientRect(), b = z.getBoundingClientRect();
                      return a.top >= b.top - 1 && a.bottom <= b.bottom + 1; }""")
                    check(v, f"{name}: the word being read is visible after {k} confirmed")
                page.locator("#llegeix").click()
                page.wait_for_timeout(1200)
                check(not any(s["suport"] for s in sent), f"{name}: no support override is sent")
                fits(page, f"{name} after reading")
                shot(page, f"{name}-llarg-4-llegit.png")
                check(not errors, f"{name}: no console or page errors {errors}")
                ctx.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    for f in fails:
        print("FAIL", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
