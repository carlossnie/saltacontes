"""Reader horizontal overflow & pronunciation practice stack check (#300).

  python scripts/check_reader_overflow.py [--port 8300] [--out DIR] [--tag before|after]

Mock models, no network. Checks on 320x568, 375x667, 667x375 (landscape) and 1280x800 (desktop):
  1. Reading text pane (#text-pagina) and document never overflow horizontally (scrollWidth <= clientWidth + 1)
     across short tales, long tales, unbroken long strings, punctuation, enlarged text (midaText=5),
     inline #escolta button, and highlighted spans (.actual, .ok, .aprox, .falta, .incorrecta, .cascada, .onada).
  2. Selected font size is not shrunk to hide overflow, text wraps inside the pane without clipping,
     and the last line + #escolta remain reachable by vertical scrolling.
  3. Pronunciation practice (#practica-paraula): #practica-grava stays directly below #practica-escolta
     in a single column on mobile, landscape and desktop, with stable button dimensions/spacing across
     ready, disabled, preparing, recording (hold-to-record under pointer), processing and retry states,
     without clipping enlarged labels or collapsing the panel.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_reader_pause import CHROME_ARGS, FAKE_MIC_JS, reply  # noqa: E402
from mobil import ROOT, wait_up  # noqa: E402

VIEWPORTS = [
    ("320x568", 320, 568, True),
    ("375x667", 375, 667, True),
    ("landscape", 667, 375, True),
    ("desktop", 1280, 800, False),
]

UNBROKEN_TALE = {
    "id": "prova-llarga-300",
    "titol": "Prova de paraules llargues",
    "autor": "Saltacontes",
    "nivell": 1,
    "portada": "",
    "frases": [
        {
            "text": (
                "La supercalifragilisticexpialidociosament-extraordinaria bruixa va dir: "
                "«Anticonstitucionalmentissimament, esternocleidomastoïdal!» "
                "I després va saltar per sobre de https://saltacontes.cat/contes/un-cami-molt-llarg-sense-espais-ni-salts "
                "amb molta alegria, música, rialles i una cua brillantíssima."
            ),
            "escena": None,
        },
        {
            "text": (
                "Després van caminar tot el dia per camins plens de flors, pedres, ocells i arbres alts "
                "fins que van arribar a la darrera línia del conte on tothom va celebrar amb un gran somriure."
            ),
            "escena": None,
        },
    ],
    "pagines": [
        {
            "frases": [0, 1],
            "text": (
                "La supercalifragilisticexpialidociosament-extraordinaria bruixa va dir: "
                "«Anticonstitucionalmentissimament, esternocleidomastoïdal!» "
                "I després va saltar per sobre de https://saltacontes.cat/contes/un-cami-molt-llarg-sense-espais-ni-salts "
                "amb molta alegria, música, rialles i una cua brillantíssima. "
                "Després van caminar tot el dia per camins plens de flors, pedres, ocells i arbres alts "
                "fins que van arribar a la darrera línia del conte on tothom va celebrar amb un gran somriure."
            ),
            "escena": None,
        }
    ],
}

MEASURE_TEXT_JS = """() => {
  const de = document.documentElement;
  const z = document.getElementById('text-pagina');
  const zr = z.getBoundingClientRect();
  const spans = [...document.querySelectorAll('#frase span')];
  const esc = document.getElementById('escolta');
  const er = esc ? esc.getBoundingClientRect() : null;
  let maxRightOver = 0, maxLeftOver = 0;
  for (const s of spans) {
    const r = s.getBoundingClientRect();
    maxRightOver = Math.max(maxRightOver, r.right - zr.right);
    maxLeftOver = Math.max(maxLeftOver, zr.left - r.left);
  }
  const escRightOver = er ? er.right - zr.right : 0;
  const escLeftOver = er ? zr.left - er.left : 0;
  const lectura = document.querySelector('.lectura');
  const fs = lectura ? parseFloat(getComputedStyle(lectura).fontSize) : 0;
  return {
    docOverflowX: de.scrollWidth - innerWidth,
    paneOverflowX: z.scrollWidth - z.clientWidth,
    paneScrollW: z.scrollWidth,
    paneClientW: z.clientWidth,
    paneScrollH: z.scrollHeight,
    paneClientH: z.clientHeight,
    maxRightOver: Math.round(maxRightOver * 10) / 10,
    maxLeftOver: Math.round(maxLeftOver * 10) / 10,
    escRightOver: Math.round(escRightOver * 10) / 10,
    escLeftOver: Math.round(escLeftOver * 10) / 10,
    fontSize: Math.round(fs * 10) / 10,
  };
}"""

MEASURE_PRACTICA_JS = """() => {
  const p = document.getElementById('practica-paraula');
  const e = document.getElementById('practica-escolta');
  const g = document.getElementById('practica-grava');
  const pr = p.getBoundingClientRect(), er = e.getBoundingClientRect(), gr = g.getBoundingClientRect();
  return {
    hidden: p.hidden,
    panel: { t: Math.round(pr.top), b: Math.round(pr.bottom), h: Math.round(pr.height), w: Math.round(pr.width) },
    escolta: {
      l: Math.round(er.left), r: Math.round(er.right), t: Math.round(er.top), b: Math.round(er.bottom),
      w: Math.round(er.width), h: Math.round(er.height),
      overX: e.scrollWidth - e.clientWidth, overY: e.scrollHeight - e.clientHeight,
      text: e.textContent.trim(), disabled: e.disabled,
    },
    grava: {
      l: Math.round(gr.left), r: Math.round(gr.right), t: Math.round(gr.top), b: Math.round(gr.bottom),
      w: Math.round(gr.width), h: Math.round(gr.height),
      overX: g.scrollWidth - g.clientWidth, overY: g.scrollHeight - g.clientHeight,
      text: g.textContent.trim(), disabled: g.disabled, pressed: g.getAttribute('aria-pressed'),
    },
  };
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8300)
    ap.add_argument("--out", help="Optional directory to save screenshots")
    ap.add_argument("--tag", default="after", help="Prefix tag for screenshots (e.g. before or after)")
    a = ap.parse_args()

    url = f"http://127.0.0.1:{a.port}"
    env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
    for k in ("ASR", "LLM", "MT", "TTS"):
        env[f"{k}_PROVIDER"] = "mock"
    srv = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
        cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    def shot(page, name: str) -> None:
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(a.out) / f"{a.tag}-{name}.png"))

    def assert_no_x_overflow(page, label: str) -> dict:
        m = page.evaluate(MEASURE_TEXT_JS)
        check(m["docOverflowX"] <= 1, f"{label}: document scrollWidth <= innerWidth (diff={m['docOverflowX']})")
        check(m["paneOverflowX"] <= 1, f"{label}: #text-pagina scrollWidth <= clientWidth (diff={m['paneOverflowX']}, {m['paneScrollW']}/{m['paneClientW']})")
        check(m["maxRightOver"] <= 1 and m["maxLeftOver"] <= 1,
              f"{label}: spans stay inside pane horizontally (leftOver={m['maxLeftOver']}, rightOver={m['maxRightOver']})")
        check(m["escRightOver"] <= 1 and m["escLeftOver"] <= 1,
              f"{label}: #escolta stays inside pane horizontally (leftOver={m['escLeftOver']}, rightOver={m['escRightOver']})")
        return m

    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=CHROME_ARGS)
            for name, w, h, touch in VIEWPORTS:
                ctx = br.new_context(
                    viewport={"width": w, "height": h},
                    device_scale_factor=1,
                    is_mobile=touch,
                    has_touch=touch,
                    bypass_csp=True,
                )
                ctx.add_init_script(
                    "localStorage.setItem('alumne','Aya');"
                    "localStorage.setItem('classe','4A');"
                    "localStorage.setItem('practica_pronunciacio','1');"
                )
                ctx.add_init_script(FAKE_MIC_JS)
                page = ctx.new_page()
                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

                # ── 1. Short tale ──
                page.goto(url + "/static/llegir/index.html?conte=drac-petit")
                page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                page.wait_for_selector("#frase span")
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(200)
                assert_no_x_overflow(page, f"[{name}] short tale")

                # ── 2. Long tale (normal + highlighting + enlarged text + last line reachable) ──
                page.goto(url + "/static/llegir/index.html?conte=bruixa-de-la-muntanya")
                page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                page.wait_for_selector("#frase span")
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(250)
                m_norm = assert_no_x_overflow(page, f"[{name}] long tale normal")

                # Mark all words with ok/aprox/falta/actual classes to test checkmark ::after & highlights
                page.evaluate("""() => {
                  const spans = [...document.querySelectorAll('#frase span')];
                  spans.forEach((s, k) => {
                    const cls = ['ok', 'aprox', 'falta', 'ok actual'][k % 4];
                    s.className = cls;
                  });
                }""")
                page.wait_for_timeout(150)
                assert_no_x_overflow(page, f"[{name}] long tale highlighted")
                if name in ("375x667", "desktop"):
                    shot(page, f"{name}-long-highlighted")

                # Enlarged text (midaText: 5 => --escala-text: 1.25)
                page.evaluate("localStorage.setItem('saltacontes.ajustos', JSON.stringify({midaText: 5})); window.SaltacontesTema.aplica();")
                page.wait_for_timeout(200)
                m_big = assert_no_x_overflow(page, f"[{name}] long tale enlarged (midaText=5)")
                check(m_big["fontSize"] > m_norm["fontSize"] + 1,
                      f"[{name}] enlarged text actually grew ({m_norm['fontSize']}px -> {m_big['fontSize']}px)")
                if name in ("320x568", "375x667"):
                    shot(page, f"{name}-long-enlarged")

                # Last line + #escolta reachable when scrolling to bottom
                reach = page.evaluate("""() => {
                  const z = document.getElementById('text-pagina');
                  z.scrollTop = z.scrollHeight;
                  const zr = z.getBoundingClientRect();
                  const spans = [...document.querySelectorAll('#frase span')];
                  const last = spans[spans.length - 1].getBoundingClientRect();
                  const esc = document.getElementById('escolta').getBoundingClientRect();
                  return {
                    lastVis: last.bottom <= zr.bottom + 1 && last.top >= zr.top - 1,
                    escVis: esc.bottom <= zr.bottom + 1 && esc.top >= zr.top - 1,
                  };
                }""")
                check(reach["lastVis"] and reach["escVis"], f"[{name}] last line and #escolta reachable at bottom ({reach})")

                # Translation hint bubble still works on word click
                page.locator("#text-pagina").evaluate("z => { z.scrollTop = 0; }")
                page.locator("#frase span").first.click()
                page.wait_for_timeout(200)
                has_pista = page.locator(".bombolla-paper.pista").count() > 0
                check(has_pista, f"[{name}] word click opens translation hint bubble")
                page.keyboard.press("Escape")

                # ── 3. Unbroken long strings & punctuation with enlarged text ──
                page.route("**/api/llegir/contes/prova-llarga-300", lambda route: reply(route, UNBROKEN_TALE))
                page.goto(url + "/static/llegir/index.html?conte=prova-llarga-300")
                page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                page.wait_for_selector("#frase span")
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(200)
                assert_no_x_overflow(page, f"[{name}] unbroken strings enlarged")
                page.evaluate("""() => {
                  document.querySelectorAll('#frase span').forEach((s, k) => {
                    s.className = k % 2 === 0 ? 'ok' : 'falta actual';
                  });
                }""")
                page.wait_for_timeout(150)
                assert_no_x_overflow(page, f"[{name}] unbroken strings highlighted")
                if name in ("320x568", "landscape"):
                    shot(page, f"{name}-unbroken")

                # ── 4. Pronunciation practice button stacking & press-and-hold stability ──
                # Reset text size to normal first, then also check enlarged text
                for size_tag, mida in (("normal", 3), ("enlarged", 5)):
                    page.evaluate(f"localStorage.setItem('saltacontes.ajustos', JSON.stringify({{midaText: {mida}}})); window.SaltacontesTema.aplica();")
                    page.goto(url + "/static/llegir/index.html?conte=drac-petit&pronunciacio=1")
                    page.wait_for_selector(".llibre-cos[data-estat=obert]", timeout=10000)
                    page.wait_for_selector("#frase span")
                    page.evaluate("document.fonts.ready")
                    page.wait_for_timeout(150)

                    # Mark word 1 as incorrecta so clicking it opens #practica-paraula
                    page.evaluate("""() => {
                      const s = document.querySelectorAll('#frase span')[1];
                      s.className = 'incorrecta';
                      s.dataset.estat = 'incorrecta';
                    }""")
                    page.locator("#frase span").nth(1).click()
                    page.wait_for_selector("#practica-paraula:not([hidden])", timeout=5000)
                    page.wait_for_timeout(350)  # wait for open animation to settle
                    page.locator("#practica-grava").scroll_into_view_if_needed()

                    m_ready = page.evaluate(MEASURE_PRACTICA_JS)
                    e0, g0 = m_ready["escolta"], m_ready["grava"]
                    check(g0["t"] >= e0["b"] - 1,
                          f"[{name} {size_tag}] practica ready: #practica-grava below #practica-escolta (grava.top={g0['t']}, escolta.bottom={e0['b']})")
                    check(abs(g0["l"] - e0["l"]) <= 1 and abs(g0["w"] - e0["w"]) <= 1,
                          f"[{name} {size_tag}] practica ready: single column alignment (escolta={e0['l']}/{e0['w']}, grava={g0['l']}/{g0['w']})")
                    check(e0["overX"] <= 1 and e0["overY"] <= 1 and g0["overX"] <= 1 and g0["overY"] <= 1,
                          f"[{name} {size_tag}] practica ready: labels not clipped (e={e0['overX']}/{e0['overY']}, g={g0['overX']}/{g0['overY']})")

                    if size_tag == "normal" and name in ("375x667", "desktop"):
                        shot(page, f"{name}-practica-ready")

                    # Check disabled state while reference TTS is in flight (deferred in-page so no ERR_FAILED)
                    page.evaluate("""() => {
                      const orig = window.fetch;
                      window.__origFetch = orig;
                      window.__releaseTts = null;
                      window.fetch = (input, init) => {
                        if (String(input).includes('/api/tts')) {
                          return new Promise((res) => { window.__releaseTts = () => res(orig(input, init)); });
                        }
                        return orig(input, init);
                      };
                    }""")
                    page.locator("#practica-escolta").click()
                    page.wait_for_timeout(80)
                    m_dis = page.evaluate(MEASURE_PRACTICA_JS)
                    gd, ed = m_dis["grava"], m_dis["escolta"]
                    check(gd["disabled"], f"[{name} {size_tag}] practica disabled: #practica-grava disabled while listening")
                    check(gd["t"] >= ed["b"] - 1 and abs(gd["w"] - g0["w"]) <= 2 and abs(gd["h"] - g0["h"]) <= 2,
                          f"[{name} {size_tag}] practica disabled: stacked & stable ({g0['w']}x{g0['h']} -> {gd['w']}x{gd['h']})")
                    page.evaluate("""() => {
                      if (window.__releaseTts) window.__releaseTts();
                      if (window.__origFetch) window.fetch = window.__origFetch;
                    }""")
                    page.wait_for_selector("#practica-grava:not([disabled])", timeout=5000)
                    page.locator("#practica-grava").scroll_into_view_if_needed()
                    m_ready = page.evaluate(MEASURE_PRACTICA_JS)
                    e0, g0 = m_ready["escolta"], m_ready["grava"]

                    # Test hold-to-record stability across preparing -> recording -> processing -> retry
                    practica_called = {"count": 0}
                    release_api = threading.Event()

                    def stub_practica(route):
                        practica_called["count"] += 1
                        # Hold briefly so we can inspect the processing ("Escoltant…") state
                        release_api.wait(timeout=2.0)
                        reply(route, {"corregida": False, "missatge": "Gairebé! Torna-ho a provar a poc a poc."})

                    page.route("**/api/llegir/practica", stub_practica)

                    # Pointer coordinates at center of #practica-grava
                    px = g0["l"] + g0["w"] / 2
                    py = g0["t"] + g0["h"] / 2

                    # Press and hold with mouse (pointerdown)
                    page.mouse.move(px, py)
                    page.mouse.down()
                    page.wait_for_timeout(300)
                    m_rec = page.evaluate(MEASURE_PRACTICA_JS)
                    gr = m_rec["grava"]
                    er = m_rec["escolta"]
                    check(gr["pressed"] == "true", f"[{name} {size_tag}] practica recording: aria-pressed=true ({gr['text']})")
                    check(gr["t"] >= er["b"] - 1,
                          f"[{name} {size_tag}] practica recording: #practica-grava stays below #practica-escolta ({gr['t']} >= {er['b']})")
                    check(gr["l"] <= px <= gr["r"] and gr["t"] <= py <= gr["b"],
                          f"[{name} {size_tag}] practica recording: button stays under pointer ({px},{py}) in ({gr['l']}..{gr['r']}, {gr['t']}..{gr['b']})")
                    check(abs(gr["t"] - g0["t"]) <= 2 and abs(gr["w"] - g0["w"]) <= 2 and abs(gr["h"] - g0["h"]) <= 2,
                          f"[{name} {size_tag}] practica recording: stable geometry (ready={g0} vs rec={gr})")
                    check(abs(m_rec["panel"]["h"] - m_ready["panel"]["h"]) <= 2,
                          f"[{name} {size_tag}] practica recording: panel does not collapse ({m_ready['panel']['h']} -> {m_rec['panel']['h']})")

                    if size_tag == "normal" and name in ("375x667", "desktop"):
                        shot(page, f"{name}-practica-recording")

                    # Feed synthetic audio then release -> processing state
                    page.evaluate("window.__mic.nivell(0.25)")
                    page.wait_for_timeout(150)
                    page.mouse.up()
                    page.wait_for_timeout(120)
                    m_proc = page.evaluate(MEASURE_PRACTICA_JS)
                    gp, ep = m_proc["grava"], m_proc["escolta"]
                    check(gp["t"] >= ep["b"] - 1,
                          f"[{name} {size_tag}] practica processing: #practica-grava stays below #practica-escolta ({gp['t']} >= {ep['b']})")
                    check(abs(gp["w"] - g0["w"]) <= 2 and abs(gp["h"] - g0["h"]) <= 2,
                          f"[{name} {size_tag}] practica processing: stable button dimensions ({g0['w']}x{g0['h']} -> {gp['w']}x{gp['h']})")

                    release_api.set()
                    page.wait_for_timeout(400)
                    m_retry = page.evaluate(MEASURE_PRACTICA_JS)
                    gt, et = m_retry["grava"], m_retry["escolta"]
                    check(practica_called["count"] >= 1, f"[{name} {size_tag}] practica hold-to-record sent /api/llegir/practica")
                    check(gt["t"] >= et["b"] - 1 and abs(gt["w"] - g0["w"]) <= 2 and abs(gt["h"] - g0["h"]) <= 2,
                          f"[{name} {size_tag}] practica retry: stacked & stable ({gt['l']},{gt['t']} {gt['w']}x{gt['h']})")
                    page.unroute("**/api/llegir/practica")

                check(not errors, f"[{name}] no console or page errors: {errors}")
                ctx.close()
            br.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)

    print(f"\ncheck_reader_overflow: {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
