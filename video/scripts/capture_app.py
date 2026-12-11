"""Record the working app (mock models, invented data) for the plan-B demo video.

Usage: python scripts/capture_app.py [base_url]   (backend already running; default http://127.0.0.1:8000)
Writes public/demo/app.mp4 and src/demo/marks.json (second at which each scene starts in the recording).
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
    b = p.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL", "msedge"))  # or "chrome"
    ctx = b.new_context(viewport={"width": 960, "height": 540}, record_video_dir=str(OUT / "raw"), record_video_size={"width": 960, "height": 540}, locale="ca-ES")
    ctx.add_init_script(CURSOR)
    pg = ctx.new_page()
    t0 = time.time()

    def click(sel, wait=900):
        pg.hover(sel); pg.wait_for_timeout(300); pg.click(sel); pg.wait_for_timeout(wait)

    # 1. home: invented profile
    mark("inici")
    pg.goto(BASE + "/"); pg.wait_for_timeout(1200)
    pg.click("#alumne"); pg.keyboard.type("Nur", delay=120); pg.keyboard.press("Tab")
    pg.select_option("#llengua", "es")
    pg.wait_for_timeout(1500)

    # 2. library + reading with word following
    mark("biblioteca")
    pg.goto(BASE + "/static/llegir/index.html"); pg.wait_for_timeout(1500)
    pg.hover("#conte"); pg.wait_for_timeout(1500)
    pg.select_option("#conte", TALE); pg.wait_for_timeout(1500)
    mark("llegir")
    pg.click("summary"); pg.wait_for_timeout(500)
    def say(text, wait):
        pg.fill("#text", ""); pg.click("#text"); pg.keyboard.type(text, delay=35)
        click("#escrit button", wait)

    first = sentences[0]
    words = first.split()
    say(" ".join(words[:3] + ["xyz"] + words[4:]), 2200)   # a missed word: gentle amber, try again
    say(first, 2200)
    say(sentences[1], 600)
    mark("escena")                                          # page read -> its scene plays
    pg.wait_for_timeout(5000)

    # 3. tap a word: home language
    mark("pista")
    click("#frase span:nth-child(2)", 2800)

    # 4. listen mode
    mark("escolta")
    click("#escolta", 2500)

    # 5. next page: the scene carries on
    mark("escena2")
    click("#seguent", 800)
    say(sentences[2], 1800)
    say(sentences[3], 600)
    pg.wait_for_timeout(6000)

    # 6. write and see it move
    mark("escriure")
    pg.goto(BASE + "/static/escriure/index.html"); pg.wait_for_timeout(1500)
    pg.fill("#text", "")
    pg.click("#text"); pg.keyboard.type("El drac vola per sobre del castell. La nena riu.", delay=60)
    pg.wait_for_timeout(600)
    click("#form button", 1500)
    pg.mouse.wheel(0, 400); pg.wait_for_timeout(5500)

    # 7. teacher report
    mark("mestre")
    pg.goto(BASE + "/static/mestre/index.html"); pg.wait_for_timeout(1200)
    pg.fill("#classe", "DEMO"); click("#form button", 3500)
    pg.mouse.wheel(0, 500); pg.wait_for_timeout(2500)
    mark("fi")
    video = pg.video
    ctx.close(); b.close()
    src = Path(video.path())

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-crf", "20", "-vf", "scale=1440:810:flags=lanczos", "-pix_fmt", "yuv420p", "-r", "30", str(OUT / "app.mp4")], check=True)
src.unlink()
(ROOT / "src" / "demo").mkdir(exist_ok=True)
(ROOT / "src" / "demo" / "marks.json").write_text(json.dumps(marks, indent=1))
print(marks)
