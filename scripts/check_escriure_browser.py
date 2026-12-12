"""Escriure demo check in a real browser (#200, #362): the Saturday demo's writing step on mock models.

  python scripts/check_escriure_browser.py [--url http://127.0.0.1:8200] [--port 8200] [--out DIR]

Starts the backend on mock models (unless --url is given) and drives the real Escriure page on desktop (1280 px) and
mobile (375 px touch):
  1. «El drac vola per sobre del castell.» → the castle is the set and the dragon flies across it above its top;
  2. «Hi havia un unicorn.» and «La nena portava un barret.» → the 🦄 and 👒 stickers appear on the stage;
  3. The book arrows (Pàgina nova, Pàgina anterior, Pàgina següent) replay each page's own scene, editing an earlier
     sentence rebuilds the scene, a rude word is refused kindly (the only 4xx allowed);
  4. a Classroom hand-in link (`?pagina=…&pagina=…`) writes the pages back and replays every page;
  5. «He acabat» → «Veu i sons» toggles, Classroom hand-in link is built, «Fes-ne un vídeo» records and offers download;
  6. on a 375 px touch phone: no horizontal scroll, touch targets ≥ 44 px, and full multi-page, sticker, sentence edit
     rebuild, «Veu i sons» toggle, «Fes-ne un vídeo» export, and `?pagina=` Classroom replay flows;
  7. desktop + 375 px mobile across light, dark, high contrast, RTL (ar) and a11y settings.
  9. the step-by-step spelling review (#429): «Fes-ho moure» → one note at a time, the word lit on the sheet,
     «Canvia-ho» / «Deixa-ho així» / «Canvia-les totes», light → dark toggled live, 1280 px and 375 px (no overflow,
     bubble inside the screen, contrast, ≥44 px targets);
 10. multi-sentence scene context (#429): the earlier pages travel as `context`, so «Salta molt alt.» on page 2 keeps
     the dragon and the castle of page 1; at 1280 px and 375 px.
  8. the page-turn corners (`.cantonada`) keep their exact box on hover (1280 px and 375 px, mouse) and still turn pages.
Fails on any console/page error or any 4xx/5xx response; the one 422 allowed is the deliberate rude-word request. Exits 1 with a FAIL line each.
Needs `pip install playwright && python -m playwright install chromium` (dev only, not in requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mobil import ROOT, wait_up  # noqa: E402

ESC = "/static/escriure/index.html"
RUDE = "Ets un idiota."
# position of an actor on the engine's stage (stage units; ground line is TERRA = 500)
ACTOR_Y = """async (id) => { const m = await import('/static/comu/escena.js');
  const e = m.escenaDe(document.getElementById('escenari')); const a = e && e.actors.find((x) => x.id === id);
  return a ? a.y + a.alt : null; }"""
# set id and an actor's position (x, feet y) on the stage
POS = """async (id) => { const m = await import('/static/comu/escena.js');
  const e = m.escenaDe(document.getElementById('escenari')); const a = e && e.actors.find((x) => x.id === id);
  return { lloc: e ? e.llocId : null, x: a ? a.x : null, y: a ? a.y + a.alt : null }; }"""
# the castle prop on the stage (comu/escena.js PROPS.castell): centre x, top y, width
CASTELL = {"x": 800, "cim": 225, "amplada": 180}
IDS = "[...document.querySelectorAll('#escenari .actor')].map((a) => a.dataset.id)"



# the book's turn arrows (comu/llibre.js) and the «finished tale» panel holding video and sound
NOVA, ENRERE = "button.passa.endavant", "button.passa.enrere"

# Computed layout, touch-target and WCAG contrast probe for desktop/mobile, dark, high-contrast, RTL and a11y modes
A11Y_PROBE = """() => {
  const cv = document.createElement('canvas');
  cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const parse = (str) => {
    if (!str || str === 'transparent' || str === 'rgba(0, 0, 0, 0)') return [0, 0, 0, 0];
    cx.clearRect(0, 0, 1, 1);
    cx.fillStyle = str;
    cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  };
  const blend = (fg, bg) => {
    const a = fg[3];
    return [fg[0] * a + bg[0] * (1 - a), fg[1] * a + bg[1] * (1 - a), fg[2] * a + bg[2] * (1 - a), 1];
  };
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  };
  const ratio = (a, b) => {
    const l1 = lum(a), l2 = lum(b);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };
  const effBg = (el) => {
    const layers = [];
    for (let cur = el; cur && cur.nodeType === 1; cur = cur.parentElement) {
      const bg = parse(getComputedStyle(cur).backgroundColor);
      if (bg[3] > 0) layers.push(bg);
    }
    let acc = [255, 255, 255, 1];
    for (let i = layers.length - 1; i >= 0; i--) acc = blend(layers[i], acc);
    return acc;
  };
  const effOp = (el) => {
    let op = 1;
    for (let cur = el; cur && cur.nodeType === 1; cur = cur.parentElement) op *= parseFloat(getComputedStyle(cur).opacity || '1');
    return op;
  };
  const contrastOf = (sel, pseudo = null) => {
    const el = document.querySelector(sel);
    if (!el || el.closest('[hidden]')) return null;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    const fgRaw = parse(getComputedStyle(el, pseudo).color);
    const bg = effBg(el);
    const fg = blend([fgRaw[0], fgRaw[1], fgRaw[2], fgRaw[3] * effOp(el)], bg);
    return { sel: sel + (pseudo || ''), cr: Math.round(ratio(fg, bg) * 100) / 100 };
  };

  const root = document.documentElement;
  const hscroll = root.scrollWidth > window.innerWidth + 1;
  const smallTargets = [];
  for (const el of document.querySelectorAll('button, a[href], textarea')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || el.closest('[hidden]')
        || el.classList.contains('salta') || el.classList.contains('logo')) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if (r.width < 44 || r.height < 44) {
      const name = el.id ? '#' + el.id : '.' + String(el.className).trim().replace(/\\s+/g, '.');
      smallTargets.push(`${name} ${Math.round(r.width)}x${Math.round(r.height)}`);
    }
  }
  const contrasts = [
    contrastOf('.buit p'), contrastOf('#text'), contrastOf('#text', '::placeholder'),
    contrastOf('.avisos'), contrastOf('.estat-mou'), contrastOf('#numero'),
    contrastOf('#obre-eines'), contrastOf('#video'), contrastOf('#so'),
    contrastOf('.suggeriment-text'), contrastOf('.suggeriment-text strong'),
    contrastOf('.suggeriment .xip'), contrastOf('#no-entes .xip'),
    contrastOf('.revisio-titol'), contrastOf('.revisio-perque'), contrastOf('.revisio-frase.abans s'),
    contrastOf('.revisio-frase.ara strong'), contrastOf('.revisio-etiqueta'), contrastOf('.revisio-fes'),
    contrastOf('.revisio-deixa'), contrastOf('.revisio-totes'),
  ].filter(Boolean);

  let ratlla = null;
  const qEl = document.querySelector('.quadern');
  if (qEl) {
    const probe = document.createElement('div');
    probe.style.color = 'var(--ratlla-color)';
    qEl.appendChild(probe);
    const rc = parse(getComputedStyle(probe).color);
    probe.remove();
    const bg = effBg(qEl);
    ratlla = Math.round(ratio(blend(rc, bg), bg) * 100) / 100;
  }

  const clipped = [];
  for (const sel of ['#panell-eines', '.bombolla-paper.suggeriment', '.bombolla-paper.revisio']) {
    const el = document.querySelector(sel);
    if (el && !el.hidden && getComputedStyle(el).display !== 'none') {
      const r = el.getBoundingClientRect();
      if (r.left < -1 || r.right > window.innerWidth + 1 || r.top < -1 || r.bottom > window.innerHeight + 1) {
        clipped.push(`${sel} [${Math.round(r.left)}..${Math.round(r.right)}, ${Math.round(r.top)}..${Math.round(r.bottom)}]`);
      }
    }
  }

  let nenOverlap = false;
  const nen = document.querySelector('.personatge');
  const ein = document.getElementById('obre-eines');
  if (nen && ein && getComputedStyle(nen).display !== 'none') {
    const nr = nen.getBoundingClientRect(), er = ein.getBoundingClientRect();
    nenOverlap = !(nr.right < er.left || nr.left > er.right || nr.bottom < er.top || nr.top > er.bottom);
  }
  return { hscroll, smallTargets, contrasts, ratlla, clipped, nenOverlap };
}"""

# (label, viewport, is_mobile, ajustos, llengua, doc_dir)
MODE_CASES = [
    ("desktop-light", {"width": 1280, "height": 860}, False, {"tema": "clar", "moviment": "redueix"}, "ca", None),
    ("desktop-dark", {"width": 1280, "height": 860}, False, {"tema": "fosc", "moviment": "redueix"}, "ca", None),
    ("desktop-hc-dark", {"width": 1280, "height": 860}, False, {"tema": "fosc", "contrast": True, "moviment": "redueix"}, "ca", None),
    ("desktop-rtl-ar", {"width": 1280, "height": 860}, False, {"tema": "clar", "direccio": "rtl", "moviment": "redueix"}, "ar", "rtl"),
    ("desktop-a11y", {"width": 1280, "height": 860}, False, {"tema": "clar", "lletra": "dislexia", "midaText": 5, "midaInterficie": "gran", "modeSimple": True, "moviment": "redueix"}, "ca", None),
    ("mobile-light", {"width": 375, "height": 812}, True, {"tema": "clar", "moviment": "redueix"}, "ca", None),
    ("mobile-dark", {"width": 375, "height": 812}, True, {"tema": "fosc", "moviment": "redueix"}, "ca", None),
    ("mobile-hc-light", {"width": 375, "height": 812}, True, {"tema": "clar", "contrast": True, "moviment": "redueix"}, "ca", None),
    ("mobile-hc-dark", {"width": 375, "height": 812}, True, {"tema": "fosc", "contrast": True, "moviment": "redueix"}, "ca", None),
    ("mobile-rtl-ar", {"width": 375, "height": 812}, True, {"tema": "clar", "direccio": "rtl", "moviment": "redueix"}, "ar", "rtl"),
    ("mobile-a11y", {"width": 375, "height": 812}, True, {"tema": "clar", "lletra": "dislexia", "midaText": 5, "midaInterficie": "gran", "modeSimple": True, "moviment": "redueix"}, "ca", None),
]


def gira(page, boto):
    """Turn the page with a book arrow and wait for the animated turn to land (the page number changes)."""
    abans = page.text_content("#numero")
    for _ in range(8):  # a click during the previous turn's push is ignored on purpose: try again, as a child would
        page.locator(boto).click()
        try:
            page.wait_for_function("(n) => document.getElementById('numero').textContent !== n", arg=abans, timeout=1500)
            break
        except Exception:
            continue
    else:
        raise AssertionError(f"the page did not turn with {boto}")
    page.wait_for_timeout(300)


def eines(page):
    """Open the finished-tale panel if it is closed."""
    if page.locator("#panell-eines").is_hidden():
        page.locator("#obre-eines").click()
        page.wait_for_selector("#panell-eines:not([hidden])", timeout=5000)


def main() -> int:
    for f in (sys.stdout, sys.stderr):  # a cp1252 Windows console cannot print «≥» or emoji: never crash on output
        f.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8200)
    ap.add_argument("--out", help="optional folder for screenshots")
    a = ap.parse_args()
    srv, url = None, a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0"}
        for k in ("ASR", "LLM", "MT", "TTS"):
            env[f"{k}_PROVIDER"] = "mock"
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                "--port", str(a.port)], cwd=ROOT / "backend", env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = Path(a.out) if a.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    fails: list[str] = []

    def check(ok: bool, what: str) -> None:
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            fails.append(what)

    try:
        wait_up(url)
        with sync_playwright() as p:
            br = p.chromium.launch()
            errors: list[str] = []
            refusals: list[str] = []
            expect = {"refusal": False}  # True only while the deliberate rude-word sentence is being answered

            def watch(page):
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("console", lambda m: errors.append(f"console: {m.text}")
                        if m.type == "error" and not (expect["refusal"] and "422" in m.text) else None)

                def resp(r):
                    if r.status >= 400:
                        mine = expect["refusal"] and r.status == 422 and r.url.endswith("/api/escriure/escenes")
                        (refusals if mine else errors).append(f"{r.status} {r.url}")
                page.on("response", resp)

            def shot(page, name):
                if out:
                    page.screenshot(path=str(out / name), full_page=True)

            def escriu(page, text, tap=False):
                if tap:
                    page.locator("#text").tap()
                else:
                    page.locator("#text").click()
                page.evaluate("() => { const t = document.getElementById('text'); t.focus(); t.setSelectionRange(t.value.length, t.value.length); }")
                page.keyboard.type(text + " ", delay=8)

            def espera_actor(page, actor_id, ms=12000):
                page.wait_for_function(f"(id) => {IDS}.includes(id)", arg=actor_id, timeout=ms)

            def espera_adhesiu(page, emoji, ms=12000):
                page.wait_for_function("(em) => (document.getElementById('escenari')?.innerHTML || '').includes(em)", arg=emoji, timeout=ms)

            def sense_overflow(page) -> bool:
                return not page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")

            # ---------- desktop: the demo flow ----------
            ctx = br.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True)
            page = ctx.new_page()
            watch(page)
            page.goto(url + "/")
            page.evaluate("localStorage.alumne = 'Prova200'; localStorage.classe = 'T200'")
            page.goto(url + ESC + "?moviment=ple")
            page.wait_for_selector("#text")

            escriu(page, "El drac vola per sobre del castell.")
            espera_actor(page, "drac")
            mostres = []
            for _ in range(120):  # sample the flight (~6 s)
                page.wait_for_timeout(30)
                mostres.append(page.evaluate(POS, "drac"))
            punts = [(m["x"], m["y"]) for m in mostres if m["y"] is not None]
            terra = max((y for _, y in punts), default=None)
            cim = min((y for _, y in punts), default=None)
            check(any(m["lloc"] == "castell" for m in mostres), "1. the castle is the scene's set")
            check(terra is not None and cim < terra - 80, f"1. the dragon flies (rose {round((terra or 0) - (cim or 0))} units)")
            mig = CASTELL["amplada"] / 2
            sobre = [(round(x), round(y)) for x, y in punts
                     if abs(x - CASTELL["x"]) <= mig and y < CASTELL["cim"]]
            xs = [x for x, _ in punts] or [0]
            check(bool(sobre), f"1. the dragon passes over the castle, above its top ({len(sobre)} samples over it, "
                               f"x {round(min(xs))}..{round(max(xs))}, top y {round(cim or 0)})")
            shot(page, "1-drac.png")

            escriu(page, "Hi havia un unicorn.")
            espera_actor(page, "extra:unicorn")
            sticker = page.locator('#escenari .actor[data-id="extra:unicorn"]').inner_html()
            check("🦄" in sticker, "2a. the unicorn sticker is on the stage")
            escriu(page, "La nena portava un barret.")
            espera_actor(page, "nena")
            espera_adhesiu(page, "👒")
            check("👒" in page.locator("#escenari").inner_html(), "2b. the barret sticker is worn on the stage")
            shot(page, "2-unicorn.png")

            # 3. pages, replay, edit, refusal
            check(page.get_attribute(NOVA, "aria-label") == "Pàgina nova", "3. forward arrow says «Pàgina nova» on last page")
            gira(page, NOVA)
            check(page.input_value("#text") == "" and page.text_content("#numero") == "2", "3a. a new page starts empty")
            escriu(page, "El gat salta.")
            espera_actor(page, "gat")
            check("drac" not in page.evaluate(IDS), "3b. the new page has its own scene")
            gira(page, ENRERE)
            espera_actor(page, "drac")
            espera_actor(page, "extra:unicorn")  # the page's scenes replay one after another
            espera_actor(page, "nena")
            check("castell" in page.input_value("#text") and "extra:unicorn" in page.evaluate(IDS)
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina següent",
                  "3c. «Pàgina anterior» replays page 1 with its text and scene")
            gira(page, NOVA)  # the forward arrow on an earlier page
            espera_actor(page, "gat")
            check("gat" in page.input_value("#text") and page.get_attribute(NOVA, "aria-label") == "Pàgina nova",
                  "3d. «Pàgina següent» replays page 2")
            gira(page, ENRERE)
            espera_actor(page, "drac")
            page.locator("#text").fill("El gat vola per sobre del castell. Hi havia un unicorn. ")
            page.locator("#text").dispatch_event("input")
            espera_actor(page, "gat")
            page.wait_for_function(f"() => !{IDS}.includes('drac')", timeout=12000)
            check(True, "3e. editing an earlier sentence rebuilds the scene (the cat replaces the dragon)")
            gira(page, NOVA)
            gira(page, NOVA)  # to a fresh third page
            expect["refusal"] = True
            escriu(page, RUDE)
            page.wait_for_function("() => /no fem servir/.test(document.getElementById('missatge').textContent)",
                                   timeout=8000)
            page.wait_for_timeout(500)
            expect["refusal"] = False
            check(len(refusals) == 1, f"3f. a rude word is refused kindly (one 422) {refusals}")
            shot(page, "3-refusal.png")

            # 5. sound toggle, Classroom hand-in link and video export
            eines(page)
            check(sense_overflow(page), "5. desktop: no horizontal overflow with «He acabat» open")
            cl_href = page.locator("#classroom a").get_attribute("href") or ""
            check("classroom.google.com/share" in cl_href and "pagina=" in urllib.parse.unquote(cl_href),
                  "5. «Lliura a Classroom» link encodes the pages")
            antes = page.get_attribute("#so", "aria-pressed")
            text_abans = page.text_content("#so")
            page.locator("#so").click()
            check(page.get_attribute("#so", "aria-pressed") != antes and page.text_content("#so") != text_abans,
                  "5a. «Veu i sons» toggles")
            page.locator("#so").click()
            gira(page, ENRERE)
            eines(page)
            page.wait_for_selector("#video:not([disabled])", timeout=10000)
            page.locator("#video").click()
            # the panel closes while recording; the link waits in «He acabat»
            page.wait_for_selector("#baixa:not([hidden])", state="attached", timeout=180000)
            eines(page)
            with page.expect_download() as d:
                page.locator("#baixa").click()
            check(d.value.suggested_filename.startswith("el-meu-conte."), "5b. the video is recorded and offered")
            ctx.close()

            # 4. a Classroom hand-in link replays every page (desktop)
            ctx = br.new_context(viewport={"width": 1280, "height": 860})
            page = ctx.new_page()
            watch(page)
            q = urllib.parse.urlencode([("pagina", "El drac vola per sobre del castell."), ("pagina", "El gat salta.")])
            page.goto(url + ESC + "?moviment=ple&" + q)
            espera_actor(page, "drac")
            # two pages: the book's forward arrow leads to the next one, not a new one
            check("drac" in page.input_value("#text")
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina següent"
                  and sense_overflow(page),
                  "4a. desktop Classroom link writes page 1 back and plays it")
            gira(page, NOVA)
            espera_actor(page, "gat")
            check("gat" in page.input_value("#text")
                  and "drac" not in page.evaluate(IDS)
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina nova"
                  and sense_overflow(page),
                  "4b. desktop Classroom link replays page 2 on «Pàgina següent»")
            gira(page, ENRERE)
            espera_actor(page, "drac")
            check("drac" in page.input_value("#text"), "4c. desktop Classroom link replays page 1 on «Pàgina anterior»")
            ctx.close()

            # 6. phone (375 px touch): full Escriure + Classroom + video flows
            ctx = br.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True, accept_downloads=True)
            page = ctx.new_page()
            watch(page)
            page.goto(url + "/")
            page.evaluate("localStorage.alumne = 'Prova362'; localStorage.classe = 'T362'")
            page.goto(url + ESC + "?moviment=ple")
            page.wait_for_selector("#text")
            escriu(page, "El drac vola per sobre del castell.", tap=True)
            espera_actor(page, "drac")
            check(sense_overflow(page), "6a. 375 px: no horizontal scroll")
            petits = page.evaluate("""() => ['button.passa.enrere', 'button.passa.endavant', '#obre-eines'].map((s) => [s, document.querySelector(s)])
              .filter(([, e]) => e && e.offsetParent).map(([s, e]) => [s, e.getBoundingClientRect()])
              .filter(([, r]) => r.height < 44 || r.width < 44).map(([s, r]) => `${s} ${Math.round(r.width)}x${Math.round(r.height)}`)""")
            check(not petits, f"6b. 375 px: touch targets >= 44 px {petits}")

            # stickers on 375 px
            escriu(page, "Hi havia un unicorn. La nena portava un barret.", tap=True)
            espera_actor(page, "extra:unicorn")
            espera_actor(page, "nena")
            espera_adhesiu(page, "👒")
            m_uni = page.locator('#escenari .actor[data-id="extra:unicorn"]').inner_html()
            m_esc = page.locator("#escenari").inner_html()
            check("🦄" in m_uni and "👒" in m_esc and sense_overflow(page),
                  "6c. 375 px: unicorn and barret stickers render with no overflow")

            # multi-page notebook on 375 px
            gira(page, NOVA)
            check(page.input_value("#text") == "" and page.text_content("#numero") == "2" and sense_overflow(page),
                  "6d. 375 px: «Pàgina nova» opens empty page 2")
            escriu(page, "El gat salta.", tap=True)
            espera_actor(page, "gat")
            check("drac" not in page.evaluate(IDS), "6e. 375 px: page 2 has its own scene")
            gira(page, ENRERE)
            espera_actor(page, "drac")
            espera_actor(page, "extra:unicorn")
            check("castell" in page.input_value("#text")
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina següent"
                  and sense_overflow(page),
                  "6f. 375 px: «Pàgina anterior» replays page 1")
            gira(page, NOVA)
            espera_actor(page, "gat")
            check("gat" in page.input_value("#text") and page.get_attribute(NOVA, "aria-label") == "Pàgina nova",
                  "6g. 375 px: «Pàgina següent» replays page 2")

            # sentence edit rebuild on 375 px
            gira(page, ENRERE)
            espera_actor(page, "drac")
            page.locator("#text").fill("El gos corre pel castell. Hi havia un unicorn. ")
            page.locator("#text").dispatch_event("input")
            espera_actor(page, "gos")
            page.wait_for_function(f"() => !{IDS}.includes('drac')", timeout=12000)
            check(sense_overflow(page), "6h. 375 px: editing an earlier sentence rebuilds the scene (dog replaces dragon)")

            # «He acabat»: Classroom link, «Veu i sons» toggle and «Fes-ne un vídeo» on 375 px
            eines(page)
            check(sense_overflow(page), "6i. 375 px: «He acabat» popover has no overflow")
            m_cl = page.locator("#classroom a").get_attribute("href") or ""
            check("classroom.google.com/share" in m_cl and "pagina=" in urllib.parse.unquote(m_cl),
                  "6j. 375 px: «Lliura a Classroom» link encodes the pages")
            m_so_abans = page.get_attribute("#so", "aria-pressed")
            page.locator("#so").click()
            check(page.get_attribute("#so", "aria-pressed") != m_so_abans, "6k. 375 px: «Veu i sons» toggles")
            page.locator("#so").click()
            page.wait_for_selector("#video:not([disabled])", timeout=10000)
            page.locator("#video").click()
            page.wait_for_selector("#baixa:not([hidden])", state="attached", timeout=180000)
            eines(page)
            with page.expect_download() as d:
                page.locator("#baixa").click()
            check(d.value.suggested_filename.startswith("el-meu-conte.") and sense_overflow(page),
                  "6l. 375 px: «Fes-ne un vídeo» records and offers download")
            shot(page, "6-mobil.png")
            ctx.close()

            # 6m. Classroom shared-link replay on 375 px
            ctx = br.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            watch(page)
            page.goto(url + ESC + "?moviment=ple&" + q)
            espera_actor(page, "drac")
            check("drac" in page.input_value("#text")
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina següent"
                  and sense_overflow(page),
                  "6m. 375 px: Classroom ?pagina= link replays page 1 with no overflow")
            gira(page, NOVA)
            espera_actor(page, "gat")
            check("gat" in page.input_value("#text")
                  and "drac" not in page.evaluate(IDS)
                  and page.get_attribute(NOVA, "aria-label") == "Pàgina nova"
                  and sense_overflow(page),
                  "6n. 375 px: Classroom ?pagina= link replays page 2 with no overflow")
            ctx.close()

            # 7. desktop + 375 px mobile across light, dark, high contrast, RTL (ar) and a11y settings
            for label, vp, mobile, ajustos, llengua, doc_dir in MODE_CASES:
                ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
                dir_js = (f"document.addEventListener('DOMContentLoaded', () => {{ document.documentElement.dir = {json.dumps(doc_dir)}; }});"
                          if doc_dir else "")
                ctx.add_init_script(
                    f"localStorage.setItem('alumne','Prova314');localStorage.setItem('classe','T314');"
                    f"localStorage.setItem('sessio','1');localStorage.setItem('llengua',{json.dumps(llengua)});"
                    f"localStorage.setItem('saltacontes.ajustos',{json.dumps(json.dumps(ajustos))});{dir_js}"
                )
                page = ctx.new_page()
                watch(page)
                page.goto(url + ESC)
                page.wait_for_selector("#text")
                page.wait_for_timeout(150)
                r0 = page.evaluate(A11Y_PROBE)

                # write a known + unknown verb so video enables and the suggestion bubble appears
                page.locator("#text").fill("El drac salta. El drac zigzagueja. ")
                page.locator("#text").dispatch_event("input")
                page.wait_for_selector(".bombolla-paper.suggeriment", timeout=6000)
                r_bub = page.evaluate(A11Y_PROBE)
                page.keyboard.press("Escape")
                kb_bub = page.locator(".bombolla-paper.suggeriment").count() == 0

                # open «He acabat» popover, verify contrast/bounds, then Escape returns focus to #obre-eines
                page.locator("#obre-eines").click()
                page.wait_for_selector("#panell-eines:not([hidden])", timeout=5000)
                r_pop = page.evaluate(A11Y_PROBE)
                page.keyboard.press("Escape")
                kb_pop = (page.locator("#panell-eines").is_hidden()
                          and page.evaluate("document.activeElement && document.activeElement.id === 'obre-eines'"))

                low_c = sorted({f"{c['sel']}={c['cr']}" for r in (r0, r_bub, r_pop) for c in r["contrasts"] if c["cr"] < 4.5})
                small = sorted({s for r in (r0, r_bub, r_pop) for s in r["smallTargets"]})
                clipped = sorted({c for r in (r0, r_bub, r_pop) for c in r["clipped"]})
                min_ratlla = 3.0 if ajustos.get("contrast") else 1.5
                ok = (not r0["hscroll"] and not r_bub["hscroll"] and not r_pop["hscroll"]
                      and not small and not low_c and not clipped
                      and (r0["ratlla"] or 0) >= min_ratlla
                      and not r0["nenOverlap"] and kb_bub and kb_pop)
                detail = []
                if r0["hscroll"] or r_bub["hscroll"] or r_pop["hscroll"]:
                    detail.append("hscroll")
                if small:
                    detail.append(f"small={small}")
                if low_c:
                    detail.append(f"low_contrast={low_c}")
                if clipped:
                    detail.append(f"clipped={clipped}")
                if (r0["ratlla"] or 0) < min_ratlla:
                    detail.append(f"ratlla={r0['ratlla']}<{min_ratlla}")
                if r0["nenOverlap"]:
                    detail.append("boy_overlaps_eines")
                if not (kb_bub and kb_pop):
                    detail.append(f"kb(bub={kb_bub},pop={kb_pop})")
                check(ok, f"7. {label}: layout, >=44px, contrast, lines, keyboard" + (f" ({', '.join(detail)})" if detail else ""))
                ctx.close()

            # 8. the page-turn corners keep their exact box on hover (#391) and a click still turns forward and back;
            # a mouse context (no touch) at 375 px too, so `(hover: hover)` applies to the 1-page layout
            caixa = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map((v) => Math.round(v * 10) / 10); }"
            for vp in ({"width": 1280, "height": 800}, {"width": 375, "height": 812}):
                ctx = br.new_context(viewport=vp)
                page = ctx.new_page()
                watch(page)
                page.goto(url + ESC + "?moviment=ple&" + q)
                espera_actor(page, "drac")
                pagines = page.get_attribute("#llibre", "data-pagines")
                res = []
                for sel, torna in ((".cantonada-dreta", "gat"), (".cantonada-esquerra", "drac")):
                    page.wait_for_selector(sel + ":not([hidden])", timeout=5000)
                    page.mouse.move(2, 2)
                    page.wait_for_timeout(400)
                    abans = page.evaluate(caixa, sel)
                    page.hover(sel)
                    page.wait_for_timeout(400)
                    sobre = page.evaluate(caixa, sel)
                    n = page.text_content("#numero")
                    page.click(sel)
                    try:
                        page.wait_for_function("(n) => document.getElementById('numero').textContent !== n", arg=n, timeout=4000)
                        espera_actor(page, torna)
                        girat = True
                    except Exception:
                        girat = False
                    page.wait_for_timeout(300)
                    res.append((sel, abans == sobre, girat, abans, sobre))
                ok = all(r[1] and r[2] for r in res)
                check(ok, f"8. {vp['width']} px ({pagines} pàg.): corners keep their box on hover and turn pages"
                      + ("" if ok else f" {res}"))
                ctx.close()


            # 9. the step-by-step spelling review (#429): rules on mock, so the notes are El / i / després
            ESCRIT = "el drac vola per sobre del castell y despres el gat salta"
            for vp, mobile in (({"width": 1280, "height": 860}, False), ({"width": 375, "height": 812}, True)):
                et = f"{vp['width']} px"
                ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
                ctx.add_init_script("localStorage.setItem('alumne','Prova429');localStorage.setItem('classe','T429');"
                                    "localStorage.setItem('sessio','1');"
                                    f"localStorage.setItem('saltacontes.ajustos',{json.dumps(json.dumps({'tema': 'clar', 'moviment': 'redueix'}))});")
                page = ctx.new_page()
                watch(page)
                page.goto(url + ESC)
                page.wait_for_selector("#text")
                page.locator("#text").fill(ESCRIT)
                page.locator("#text").dispatch_event("input")
                page.locator("#mou").click()
                page.wait_for_selector(".bombolla-paper.revisio .revisio-fes", timeout=10000)
                lit = "document.querySelector('#mirall .revisant')?.textContent"
                check(page.evaluate(lit) == "el" and "3 coses" in page.text_content(".revisio-titol")
                      and page.locator(".revisio-passos li").count() == 3,
                      f"9a. {et}: the review opens on the first note with the word lit on the sheet")
                check(page.text_content(".revisio-frase.ara strong") == "El"
                      and page.locator(".revisio-fes").get_attribute("aria-label").startswith("Canvia «el»"),
                      f"9b. {et}: «Millor així» shows the fix and the button says what it changes")
                r1 = page.evaluate(A11Y_PROBE)
                shot(page, f"9-revisio-clar-{vp['width']}.png")
                # light → dark while the bubble is open: it follows, still readable
                page.evaluate("import('/static/comu/ajustos.js').then((m) => m.desa('tema', 'fosc'))")
                page.wait_for_function("document.documentElement.dataset.tema === 'fosc'", timeout=3000)
                page.wait_for_timeout(200)
                r2 = page.evaluate(A11Y_PROBE)
                shot(page, f"9-revisio-fosc-{vp['width']}.png")
                dolents = sorted({f"{c['sel']}={c['cr']}" for r in (r1, r2) for c in r["contrasts"] if c["cr"] < 4.5})
                menuts = sorted({t for r in (r1, r2) for t in r["smallTargets"]})
                retallat = sorted({t for r in (r1, r2) for t in r["clipped"]})
                check(not dolents and not menuts and not retallat and not r1["hscroll"] and not r2["hscroll"],
                      f"9c. {et}: light and dark: no overflow, bubble on screen, contrast >= 4.5, targets >= 44 px"
                      + (f" {dolents} {menuts} {retallat}" if dolents or menuts or retallat else ""))
                page.evaluate("import('/static/comu/ajustos.js').then((m) => m.desa('tema', 'clar'))")
                page.locator(".revisio-fes").click()  # El
                page.wait_for_function(f"() => {lit} === 'y'", timeout=4000)
                check(page.input_value("#text").startswith("El drac") and page.evaluate("[...document.querySelectorAll('.revisio-passos li')].findIndex((li) => li.classList.contains('ara'))") == 1,
                      f"9d. {et}: «Canvia-ho» fixes the capital and moves on to «y»")
                page.locator(".revisio-deixa").click()
                page.wait_for_function(f"() => {lit} === 'despres'", timeout=4000)
                check(" y despres " in page.input_value("#text"), f"9e. {et}: «Deixa-ho així» leaves «y» as it was")
                page.locator(".revisio-fes").click()
                page.wait_for_selector(".bombolla-paper.revisio.acaba", timeout=4000)
                check(page.input_value("#text") == "El drac vola per sobre del castell y després el gat salta."
                      and "repassat" in page.text_content(".revisio-titol") and page.evaluate(lit) is None,
                      f"9f. {et}: the last fix lands, the word light goes out and he closes kindly")
                page.wait_for_selector(".bombolla-paper.revisio", state="detached", timeout=5000)
                # «Canvia-les totes»: every note in one go, without breaking the text
                page.locator("#text").fill("hi havia un gos y un gat tambe")
                page.locator("#text").dispatch_event("input")
                page.locator("#mou").click()
                page.wait_for_selector(".revisio-totes", timeout=10000)
                page.locator(".revisio-totes").click()
                page.wait_for_selector(".bombolla-paper.revisio.acaba", timeout=4000)
                check(page.input_value("#text") == "Hi havia un gos i un gat també.",
                      f"9g. {et}: «Canvia-les totes» applies every note from the end of the text")
                ok_ = sense_overflow(page)
                check(ok_, f"9h. {et}: no horizontal overflow after the review")
                ctx.close()

            # 10. multi-sentence context (#429): earlier pages travel along, the next page keeps the cast and the place
            for vp, mobile in (({"width": 1280, "height": 860}, False), ({"width": 375, "height": 812}, True)):
                et = f"{vp['width']} px"
                ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
                ctx.add_init_script("localStorage.setItem('alumne','Prova429b');localStorage.setItem('classe','T429');"
                                    "localStorage.setItem('sessio','1');")
                page = ctx.new_page()
                watch(page)
                enviats: list[dict] = []
                page.on("request", lambda r: enviats.append(r.post_data_json)
                        if r.url.endswith("/api/escriure/escenes") and r.method == "POST" else None)
                page.goto(url + ESC + "?moviment=ple")
                page.wait_for_selector("#text")
                escriu(page, "El drac és al castell. El drac està content.", tap=mobile)
                espera_actor(page, "drac")
                page.wait_for_function("() => !document.getElementById('pensant').textContent", timeout=12000)
                gira(page, NOVA)
                escriu(page, "Salta molt alt.", tap=mobile)
                espera_actor(page, "drac")  # nobody is named on this page: the dragon comes from the story so far
                mostres = [page.evaluate(POS, "drac") for _ in range(6)]
                check(enviats and "drac" in enviats[-1].get("context", "") and "castell" in enviats[-1]["context"]
                      and "Salta molt alt" in enviats[-1]["text"] and "context" in enviats[0],
                      f"10a. {et}: page 2 sends page 1 as `context` (and page 1 sends an empty one)")
                check(any(m["lloc"] == "castell" for m in mostres),
                      f"10b. {et}: «Salta molt alt.» keeps the dragon and the castle of the earlier page")
                check(sense_overflow(page), f"10c. {et}: no horizontal overflow on page 2")
                # editing page 1 later changes what page 2 gets: the context is the current text, not a stale copy
                gira(page, ENRERE)
                page.locator("#text").fill("El gat és al bosc. ")
                page.locator("#text").dispatch_event("input")
                espera_actor(page, "gat")
                gira(page, NOVA)
                page.locator("#text").fill("Salta ben alt. ")
                page.locator("#text").dispatch_event("input")
                espera_actor(page, "gat")
                check("gat" in enviats[-1].get("context", "") and "drac" not in enviats[-1].get("context", ""),
                      f"10d. {et}: editing page 1 updates the context page 2 sends")
                ctx.close()

            br.close()
            check(not errors, f"no console/page errors and no 4xx/5xx {errors[:5]}")
    finally:
        if srv:
            srv.terminate()
    print("PASS" if not fails else f"{len(fails)} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
