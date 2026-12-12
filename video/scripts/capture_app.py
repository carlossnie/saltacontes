"""Record the working app (mock models, invented data) for the plan-B demo video.

Usage: python scripts/capture_app.py [base_url]   (backend already running; default http://127.0.0.1:8000)
Flow follows docs/guio-demo.md. Writes public/demo/app.mp4 and src/demo/marks.json (second at which each scene starts in the recording).
"""
import json
import os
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

marks = {}
t0 = None


def mark(name):
    marks[name] = round(time.time() - t0, 2)


with sync_playwright() as p:
    channel = os.environ.get("BROWSER_CHANNEL")
    if channel is None:
        try:
            b = p.chromium.launch(channel="msedge")
        except Exception:
            b = p.chromium.launch()
    elif channel:
        b = p.chromium.launch(channel=channel)
    else:
        b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(OUT / "raw"), record_video_size={"width": 1280, "height": 720}, locale="ca-ES")
    ctx.add_init_script(CURSOR)
    pg = ctx.new_page()
    t0 = time.time()

    def click(sel, wait=900):
        pg.hover(sel); pg.wait_for_timeout(300); pg.click(sel); pg.wait_for_timeout(wait)

    # 1. entrar: invented profile (Nur, class DEMO), no email or password
    mark("entrar")
    pg.goto(BASE + "/static/entrar/index.html"); pg.wait_for_timeout(1200)
    pg.click("#alumne"); pg.keyboard.type("Nur", delay=110); pg.keyboard.press("Tab")
    pg.keyboard.type("DEMO", delay=110); pg.wait_for_timeout(400)
    click("#boto-entra", 1400)  # lands on / (redesigned two-doors inici)

    # 2. inici (two-doors home): select Ukrainian via header globe
    pg.wait_for_selector("#porta-llegir", timeout=10000)
    mark("inici")
    pg.wait_for_timeout(800)
    click(".boto-icona.globus", 600)
    click('li[data-codi="uk"]', 1000)
    pg.hover("#porta-llegir"); pg.wait_for_timeout(1500)

    # 2. configuracio: opened from the header profile menu, then Lectura live preview
    mark("configuracio")
    click("button.avatar", 500)
    click('li[role="menuitem"]:has-text("Configuració")', 1400)
    pg.wait_for_selector("#seccions-ajustos", timeout=10000)
    click('#pestanyes a[href="#lectura"]', 1800)

    # 3. library shelves, then the open-book tale
    mark("biblioteca")
    pg.goto(BASE + "/static/llegir/biblioteca.html"); pg.wait_for_selector("#graella li", timeout=10000)
    pg.wait_for_timeout(1200)
    pg.mouse.wheel(0, 340); pg.wait_for_timeout(2200)
    pg.goto(BASE + f"/static/llegir/index.html?conte={TALE}")
    pg.wait_for_selector('.llibre-cos[data-estat="obert"]', timeout=10000)
    pg.wait_for_timeout(1000)

    # 4. read aloud (typed fallback stands in for the microphone on mock models)
    mark("llegir")
    click("#sense-micro summary", 500)

    def say(text, wait):
        pg.fill("#text", ""); pg.click("#text"); pg.keyboard.type(text, delay=35)
        click("#escrit button", wait)

    def phrase():
        return " ".join(
            t.strip() for t in pg.locator('#frase span[data-fase="actual"]').all_inner_texts() if t.strip()
        )

    first = phrase()
    words = first.split()
    say(" ".join(words[:2] + ["xyz"] + words[3:]) if len(words) > 3 else first + " xyz", 2200)  # a missed word: gentle amber
    say(first, 2200)
    for _ in range(6):  # finish the page: the rich scene plays on the left page
        if not pg.is_disabled(".passa.endavant"):
            break
        cur = phrase()
        if not cur:
            break
        say(cur, 1200)
    mark("escena")
    pg.wait_for_timeout(4500)

    # 5. tap a word in the glossary («drac»): Ukrainian hint («дракон»)
    mark("pista")
    drac = pg.locator("#frase span", has_text="drac").first
    drac.hover(); pg.wait_for_timeout(300); drac.click(); pg.wait_for_timeout(3000)

    # 6. listen mode
    mark("escolta")
    click("#escolta", 3500)

    # 7. next page: 3D page turn in the open book, the scene carries on
    mark("escena2")
    if not pg.is_disabled(".passa.endavant"):
        click(".passa.endavant", 1500)
        for _ in range(6):
            if not pg.is_disabled(".passa.endavant"):
                break
            cur = phrase()
            if not cur:
                break
            say(cur, 1200)
        pg.wait_for_timeout(4500)

    # 8. write in the redesigned notebook book: dragon over the castle, then unicorn sticker
    mark("escriure")
    pg.goto(BASE + "/static/escriure/index.html"); pg.wait_for_selector("#text", timeout=10000)
    pg.wait_for_timeout(1500)
    pg.click("#text"); pg.keyboard.type("El drac vola per sobre del castell. ", delay=70)
    pg.wait_for_timeout(4500)
    pg.keyboard.type("Hi havia un unicorn. ", delay=70)
    pg.wait_for_timeout(3000)
    mark("unicorn")
    pg.wait_for_timeout(4000)

    # 9. teacher report (class DEMO, refreshed so Nur's work shows up)
    mark("mestre")
    pg.goto(BASE + "/static/mestre/index.html?classe=DEMO"); pg.wait_for_timeout(800)
    click("#actualitza", 500)
    pg.mouse.wheel(0, 330); pg.wait_for_timeout(4000)
    pg.mouse.wheel(0, 300); pg.wait_for_timeout(2500)
    click("#tab-alumnes", 3500)
    mark("fi")
    video = pg.video
    ctx.close(); b.close()
    src = Path(video.path())

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-crf", "20", "-vf", "scale=1440:810:flags=lanczos", "-pix_fmt", "yuv420p", "-r", "30", str(OUT / "app.mp4")], check=True)
src.unlink()
(ROOT / "src" / "demo").mkdir(exist_ok=True)
(ROOT / "src" / "demo" / "marks.json").write_text(json.dumps(marks, indent=1))
print(marks)
