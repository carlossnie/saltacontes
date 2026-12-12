"""The phone's photo button, end to end: each test photo goes through the real cleanup (movil/nucli/lletra.js
`prepara`, in Chromium) and the server's reader (POST /api/escriure/foto). Prints how close each reading is to the
page's text, raw photo vs cleaned, and fails under 0.9 on a cleaned one. Needs Tesseract and Playwright's Chromium.

    python scripts/check_ocr_foto.py [--chromium PATH] [--port 8091]
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

ARREL = Path(__file__).resolve().parents[1]
DIR = ARREL / "tests" / "fixtures" / "ocr"
PREPARA = """async (b64) => { const { prepara } = await import('/movil/nucli/lletra.js');
  const bin = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const t0 = performance.now();
  const cv = await prepara(new File([bin], 'f.jpg', { type: 'image/jpeg' }));
  const ms = performance.now() - t0;
  return [cv.toDataURL('image/jpeg', 0.9), ms]; }"""


def nota(a: str, b: str) -> float:
    n = lambda s: " ".join("".join(c.lower() if c.isalnum() else " " for c in s).split())
    return SequenceMatcher(None, n(a), n(b)).ratio()


def llegeix(base: str, data: bytes) -> str:
    limit = b"----ocr"
    cos = (b"--" + limit + b'\r\nContent-Disposition: form-data; name="imatge"; filename="p.jpg"\r\n'
           b"Content-Type: image/jpeg\r\n\r\n" + data + b"\r\n--" + limit + b"--\r\n")
    req = urllib.request.Request(base + "/api/escriure/foto", data=cos, headers={"Content-Type": "multipart/form-data; boundary=" + limit.decode()})
    return json.load(urllib.request.urlopen(req, timeout=60)).get("text", "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chromium")
    ap.add_argument("--port", type=int, default=8091)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    base = f"http://127.0.0.1:{a.port}"
    srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(a.port), "--log-level", "warning"],
                           cwd=ARREL / "backend", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    mal = 0
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/api/salut", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=a.chromium, env=env) if a.chromium else p.chromium.launch(env=env)
            pg = b.new_page()
            pg.goto(base + "/movil/?sensesw#/hola")
            for nom, text in json.loads((DIR / "textos.json").read_text(encoding="utf-8")).items():
                foto = (DIR / f"foto-{nom}.jpg").read_bytes()
                url, ms = pg.evaluate(PREPARA, base64.b64encode(foto).decode())
                net = base64.b64decode(url.split(",", 1)[1])
                cru, bo = nota(text, llegeix(base, foto)), nota(text, llegeix(base, net))
                mal += bo < 0.9
                print(f"{nom:18} foto crua {cru:.2f}   neta {bo:.2f}   neteja {ms:.0f} ms")
            b.close()
    finally:
        srv.terminate()
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
