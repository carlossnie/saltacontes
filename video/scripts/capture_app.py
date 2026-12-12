"""Record the working app (mock models, invented data) for the plan-B demo video.

Usage: python video/scripts/capture_app.py [base_url]   (backend already running; default http://127.0.0.1:8000)
Uses invented child Nur (class 3A, Ukrainian home language) on local mock models.
Writes video/public/demo/app.mp4 and video/src/demo/marks.json (second at which each scene starts in the recording).
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "demo"
OUT.mkdir(parents=True, exist_ok=True)
TALE = "drac-petit"
CLASSE = "3A"
tale = json.load(urllib.request.urlopen(f"{BASE}/api/llegir/contes/{TALE}"))
sentences = [f["text"] for f in tale["frases"]]

CURSOR = """
(() => {
  const d = document.createElement('div');
  d.style.cssText = 'position:fixed;z-index:99999;width:26px;height:26px;border-radius:50%;background:rgba(255,140,0,.55);border:3px solid #c25a00;pointer-events:none;left:-50px;top:-50px;transition:left .35s,top .35s,transform .15s';
  addEventListener('DOMContentLoaded', () => document.body.appendChild(d));
  addEventListener('mousemove', e => { d.style.left = e.clientX - 13 + 'px'; d.style.top = e.clientY - 13 + 'px'; }, true);
  addEventListener('mousedown', () => d.style.transform = 'scale(.6)', true);
  addEventListener('mouseup', () => d.style.transform = 'scale(1)', true);
})();
"""

# Synthetic microphone so #llegeix (Llegeix en veu alta) records and pulses cleanly in headless Chromium.
FAKE_MIC_JS = """
(() => {
  const AC = window.AudioContext || window.webkitAudioContext;
  const ctx = new AC(), osc = ctx.createOscillator(), gain = ctx.createGain(), dest = ctx.createMediaStreamDestination();
  osc.frequency.value = 220; gain.gain.value = 0;
  osc.connect(gain); gain.connect(dest); osc.start();
  window.__mic = { nivell(x) { gain.gain.value = x; ctx.resume(); } };
  navigator.mediaDevices.getUserMedia = async () => { await ctx.resume(); return dest.stream.clone(); };
})();
"""

marks = {}
t0 = None
next_spoken: list[str] = []


def mark(name):
    marks[name] = round(time.time() - t0, 2)


with sync_playwright() as p:
    launch_args = ["--autoplay-policy=no-user-gesture-required"]
    channel = os.environ.get("BROWSER_CHANNEL")
    if channel is None:
        try:
            b = p.chromium.launch(channel="msedge", args=launch_args)
        except Exception:
            b = p.chromium.launch(args=launch_args)
    elif channel:
        b = p.chromium.launch(channel=channel, args=launch_args)
    else:
        b = p.chromium.launch(args=launch_args)

    ctx = b.new_context(
        viewport={"width": 1280, "height": 720},
        record_video_dir=str(OUT / "raw"),
        record_video_size={"width": 1280, "height": 720},
        locale="ca-ES",
    )
    ctx.add_init_script(CURSOR)
    ctx.add_init_script(FAKE_MIC_JS)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
    pg.on("console", lambda msg: errors.append(f"console.error: {msg.text}") if msg.type == "error" else None)

    # Replay simulated voice through the real /api/llegir/intent endpoint (using the `text` field) so mock ASR
    # (which always hears sentence 0) does not block later sentences, while PROGRES records real reading metrics.
    def _field(body: bytes, name: str) -> str | None:
        m = re.search(rb'name="%s"\r\n\r\n([^\r]*)' % name.encode(), body)
        return m.group(1).decode("utf-8", errors="replace") if m else None

    def spoken_as_text(route):
        body = route.request.post_data_buffer or b""
        frase_s = _field(body, "frase")
        frase = int(frase_s) if frase_s is not None else 0
        spoken = next_spoken.pop(0) if next_spoken else sentences[frase]
        form = {"conte": _field(body, "conte") or TALE, "frase": str(frase), "text": spoken}
        for extra in ("alumne", "classe", "durada_ms"):
            val = _field(body, extra)
            if val is not None:
                form[extra] = val
        real = ctx.request.post(BASE + "/api/llegir/intent", multipart=form)
        route.fulfill(status=real.status, content_type="application/json", body=real.body())

    def preview_as_text(route):
        body = route.request.post_data_buffer or b""
        frase_s = _field(body, "frase")
        frase = int(frase_s) if frase_s is not None else 0
        spoken = next_spoken[0] if next_spoken else sentences[frase]
        words = spoken.split()
        partial = " ".join(words[: max(1, len(words) // 2)])
        form = {"conte": _field(body, "conte") or TALE, "frase": str(frase), "text": partial}
        real = ctx.request.post(BASE + "/api/llegir/segueix", multipart=form)
        route.fulfill(status=real.status, content_type="application/json", body=real.body())

    pg.route("**/api/llegir/intent", spoken_as_text)
    pg.route("**/api/llegir/segueix", preview_as_text)

    t0 = time.time()

    def click(sel, wait=900):
        pg.hover(sel)
        pg.wait_for_timeout(300)
        pg.click(sel)
        pg.wait_for_timeout(wait)

    # 1. entrar: invented profile (Nur, class 3A), no email or password
    mark("entrar")
    pg.goto(BASE + "/static/entrar/index.html")
    pg.wait_for_timeout(1200)
    pg.click("#alumne")
    pg.keyboard.type("Nur", delay=110)
    pg.keyboard.press("Tab")
    pg.keyboard.type(CLASSE, delay=110)
    pg.wait_for_timeout(400)
    click("#boto-entra", 1400)

    # 2. inici (two-doors home): select Ukrainian via header globe
    pg.wait_for_selector("#porta-llegir", timeout=10000)
    mark("inici")
    pg.wait_for_timeout(800)
    click(".boto-icona.globus", 600)
    click('li[data-codi="uk"]', 1000)
    pg.hover("#porta-llegir")
    pg.wait_for_timeout(1400)

    # 3. configuracio — Armari wardrobe showroom + themed sets (#288, #330)
    click("button.avatar", 500)
    click('li[role="menuitem"]:has-text("Configuració")', 1200)
    pg.wait_for_selector("#seccions-ajustos", timeout=10000)
    mark("armari")
    click('#pestanyes a[href="#armari"]', 1000)
    click('[data-pose="saluda"]', 900)
    click('#parts [data-part="conjunt"]', 800)
    click('#peces [data-id="conjunt:drac-petit"]', 1800)

    # 4. configuracio — Veu i so (levelled voice, music & effects, #283)
    mark("so")
    click('#pestanyes a[href="#so"]', 2200)

    # 5. redesigned one-screen Library carousel with hopping mascot (#289)
    pg.goto(BASE + "/static/llegir/biblioteca.html")
    pg.wait_for_selector('#coleccions [data-coleccio="nous"]', timeout=10000)
    mark("biblioteca")
    click('#coleccions [data-coleccio="nous"]', 1000)
    pg.wait_for_selector("#pista li.quadre:not(.esquelet)", timeout=10000)
    pg.wait_for_timeout(900)
    click("#seguent", 1100)
    click("#seguent", 1300)

    # 6. open-book reader: live reading aloud via the round mic button (#llegeix)
    pg.goto(BASE + f"/static/llegir/index.html?conte={TALE}")
    pg.wait_for_selector('.llibre-cos[data-estat="obert"]', timeout=10000)
    pg.wait_for_selector("#llegeix:not([disabled])", timeout=10000)
    pg.wait_for_timeout(800)
    mark("llegir")

    def phrase():
        return " ".join(
            t.strip() for t in pg.locator('#frase span[data-fase="actual"]').all_inner_texts() if t.strip()
        )

    def read_aloud(spoken_text, hold_ms=900, after_ms=1600):
        next_spoken.append(spoken_text)
        with pg.expect_response(lambda r: "/api/llegir/intent" in r.url and r.request.method == "POST"):
            pg.hover("#llegeix")
            pg.wait_for_timeout(200)
            for _ in range(5):
                pg.click("#llegeix")
                try:
                    pg.locator('#llegeix[aria-pressed="true"]').wait_for(timeout=2000)
                    break
                except Exception:
                    pass
            pg.locator('#llegeix[aria-pressed="true"]').wait_for(timeout=5000)
            pg.evaluate("window.__mic.nivell(0.25)")
            pg.wait_for_timeout(hold_ms)
            pg.evaluate("window.__mic.nivell(0)")
            pg.click("#llegeix")
        pg.locator('#llegeix[aria-pressed="false"]').wait_for(timeout=5000)
        pg.wait_for_timeout(after_ms)

    first = phrase()
    words = first.split()
    missed = " ".join(words[:2] + ["xyz"] + words[3:]) if len(words) > 3 else first + " xyz"
    read_aloud(missed, hold_ms=1000, after_ms=2200)  # gentle amber word, never red
    read_aloud(first, hold_ms=900, after_ms=1800)
    for _ in range(6):  # finish page 1 so the scene animates on the left page
        if not pg.is_disabled(".passa.endavant"):
            break
        cur = phrase()
        if not cur:
            break
        read_aloud(cur, hold_ms=700, after_ms=1100)

    # 7. animated scene on the left page
    mark("escena")
    pg.wait_for_timeout(4200)

    # 8. tap a word («drac»): instant Ukrainian hint («дракон»)
    mark("pista")
    drac = pg.locator("#frase span", has_text="drac").first
    drac.hover()
    pg.wait_for_timeout(300)
    drac.click()
    pg.wait_for_timeout(3000)

    # 9. listen mode (Matxa)
    mark("escolta")
    click("#escolta", 3400)

    # 10. next page: 3D page turn, read page 2 with round mic, scene continues
    mark("escena2")
    if not pg.is_disabled(".passa.endavant"):
        click(".passa.endavant", 1500)
        for _ in range(6):
            if not pg.is_disabled(".passa.endavant"):
                break
            cur = phrase()
            if not cur:
                break
            read_aloud(cur, hold_ms=700, after_ms=1100)
        pg.wait_for_timeout(4000)

    # 11. write in the notebook book: dragon over the castle, then audited unicorn sticker (#315)
    mark("escriure")
    pg.goto(BASE + "/static/escriure/index.html")
    pg.wait_for_selector("#text", timeout=10000)
    pg.wait_for_timeout(1400)
    pg.click("#text")
    pg.keyboard.type("El drac vola per sobre del castell. ", delay=70)
    pg.wait_for_timeout(4200)
    pg.keyboard.type("Hi havia un unicorn. ", delay=70)
    pg.wait_for_timeout(2800)
    mark("unicorn")
    pg.wait_for_timeout(3800)

    # 12. teacher report (class 3A, refreshed so Nur's reading & writing appear)
    mark("mestre")
    pg.goto(BASE + f"/static/mestre/index.html?classe={CLASSE}")
    pg.wait_for_timeout(800)
    click("#actualitza", 600)
    pg.mouse.wheel(0, 330)
    pg.wait_for_timeout(3600)
    pg.mouse.wheel(0, 300)
    pg.wait_for_timeout(2400)
    click("#tab-alumnes", 3500)
    mark("fi")

    video = pg.video
    ctx.close()
    b.close()
    src = Path(video.path())

if errors:
    raise RuntimeError("Browser errors during capture:\n" + "\n".join(errors))

subprocess.run(
    [
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
        "-c:v", "libx264", "-crf", "20", "-vf", "scale=1440:810:flags=lanczos",
        "-pix_fmt", "yuv420p", "-r", "30", str(OUT / "app.mp4"),
    ],
    check=True,
)
src.unlink()
(ROOT / "src" / "demo").mkdir(exist_ok=True)
(ROOT / "src" / "demo" / "marks.json").write_text(json.dumps(marks, indent=1) + "\n")
print(marks)
