"""Screenshots of the library (#289) in every state the team iterates on.

  python scripts/capturas_biblioteca.py [--out docs/captures/biblioteca] [--url http://127.0.0.1:8019] [--chromium /path/to/chrome]

Starts the backend on mock models (unless --url is given) and saves PNGs: desktop 1440x900 and phone 390x844 (touch),
light and dark; the profile menu open; the carousel moved; the filter sheet; a mode explained; the mastery frames
(the API reply is edited in the browser so six tales show levels 0-5; nothing is written to the server); and frames
of the boy's jumps into a painting (each type forced in turn). Needs Playwright (dev only, see scripts/mobil.py).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PERFIL = "localStorage.setItem('alumne','Aya');localStorage.setItem('classe','4A');localStorage.setItem('sessio','1');"
ESCRIPTORI = {"viewport": {"width": 1440, "height": 900}}
MOBIL = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "device_scale_factor": 2}
SALTS = ["capbussada", "bomba", "estrella", "tirabuixo", "llegendari"]


def wait_up(url: str, secs: float = 25) -> None:
    end = time.time() + secs
    while time.time() < end:
        try:
            urllib.request.urlopen(url + "/api/estat", timeout=1)
            return
        except Exception:
            time.sleep(0.3)
    raise SystemExit(f"server not answering at {url}")


def ajustos(tema: str) -> str:
    return f"localStorage.setItem('saltacontes.ajustos', JSON.stringify({{tema: '{tema}', moviment: 'ple'}}));"


IDS: list[str] = []  # the first six tales as the page orders them, filled on the first load


def assigna(data: dict, n: int = 14) -> None:
    """«Per a tu» shows the teacher's tales: the first `n` count as assigned (in the browser only)."""
    for c in data.get("contes", [])[:n]:
        c["assignat"] = True
        c["mode_assignat"] = c.get("mode_assignat") or "veu"


def amb_mestra(route) -> None:
    r = route.fetch()
    data = r.json()
    assigna(data)
    route.fulfill(response=r, body=json.dumps(data), headers={**r.headers, "content-type": "application/json"})


def mestria(route) -> None:
    """The first six tales get levels 0-5: pages read edited into the API reply (games go in localStorage)."""
    r = route.fetch()
    data = r.json()
    assigna(data)
    for c in data.get("contes", []):
        if c["id"] in IDS:
            k = IDS.index(c["id"])
            c["pagines"] = c.get("pagines") or 6
            c["pagines_llegides"] = 0 if k == 0 else (max(1, c["pagines"] // 2) if k == 1 else c["pagines"])
    route.fulfill(response=r, body=json.dumps(data), headers={**r.headers, "content-type": "application/json"})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/captures/biblioteca")
    ap.add_argument("--url")
    ap.add_argument("--port", type=int, default=8019)
    ap.add_argument("--chromium")
    ap.add_argument("--nomes", choices=["tot", "salts", "tots"], default="tot", help="only the jumps (slowed down 3x)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    srv, url = None, a.url
    if not url:
        url = f"http://127.0.0.1:{a.port}"
        env = {**os.environ, "DOTENV": "0", "PUBLIC": "0", **{f"{k}_PROVIDER": "mock" for k in ("ASR", "LLM", "MT", "TTS")}}
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port)],
                               cwd=ROOT / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fets: list[str] = []
    try:
        wait_up(url)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=a.chromium, args=["--use-fake-ui-for-media-stream"])

            def obre(nom_disp: str, tema: str, extra: str = "", mestres: bool = False, mestra: bool = True):
                ctx = br.new_context(**(ESCRIPTORI if nom_disp == "escriptori" else MOBIL), color_scheme="dark" if tema == "fosc" else "light")
                ctx.add_init_script(PERFIL + ajustos(tema) + "sessionStorage.removeItem('saltacontes.biblioteca.on');" + extra)
                page = ctx.new_page()
                if mestres:
                    page.route("**/api/llegir/biblioteca*", mestria)
                elif mestra:
                    page.route("**/api/llegir/biblioteca*", amb_mestra)
                page.goto(url + "/static/llegir/biblioteca.html")
                page.wait_for_selector(".quadre.actiu img.carregada" if mestra or mestres else "#sense-assignats:not([hidden])", timeout=15000)
                page.wait_for_timeout(700)
                return ctx, page

            def foto(page, nom: str) -> None:
                p = out / f"{nom}.png"
                try:
                    page.screenshot(path=str(p))
                    fets.append(p.name)
                except Exception as e:  # the page can be mid-navigation at the end of a jump
                    print("skip", nom, str(e).splitlines()[0])

            for disp in ("escriptori", "mobil") if a.nomes == "tot" else ():
                for tema in ("clar", "fosc"):
                    ctx, page = obre(disp, tema)
                    foto(page, f"{disp}-{tema}-inici")
                    scroll = page.evaluate("[document.documentElement.scrollHeight, innerHeight, document.documentElement.scrollWidth, innerWidth]")
                    print(disp, tema, "scrollHeight/innerHeight/scrollWidth/innerWidth", scroll)
                    page.keyboard.press("ArrowRight")
                    page.wait_for_timeout(250)
                    foto(page, f"{disp}-{tema}-carrusel-movent")
                    page.wait_for_timeout(700)
                    page.keyboard.press("ArrowRight")
                    page.wait_for_timeout(900)
                    foto(page, f"{disp}-{tema}-carrusel-2")
                    page.click(".capcalera .avatar")
                    page.wait_for_timeout(300)
                    foto(page, f"{disp}-{tema}-menu-perfil")
                    page.keyboard.press("Escape")
                    page.click("#obre-filtres")
                    page.wait_for_timeout(400)
                    foto(page, f"{disp}-{tema}-filtres")
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(300)
                    lliure = page.locator(".modes [data-mode='lliure']")
                    if disp == "escriptori":
                        lliure.hover()
                    else:
                        lliure.tap()
                    page.wait_for_timeout(400)
                    foto(page, f"{disp}-{tema}-mode-explicat")
                    ctx.close()

            # «Per a tu» with nothing assigned (the boy wonders, then gets bored), the line at the bottom, every tale
            for disp in ("escriptori", "mobil") if a.nomes in ("tot", "tots") else ():
                for tema in ("clar", "fosc"):
                    ctx, page = obre(disp, tema, mestra=False)
                    page.wait_for_timeout(500)
                    foto(page, f"{disp}-{tema}-sense-assignats-dubte")
                    page.wait_for_timeout(2600)
                    foto(page, f"{disp}-{tema}-sense-assignats-avorrit")
                    page.click("#obre-tots")
                    page.wait_for_timeout(900)
                    foto(page, f"{disp}-{tema}-tots-els-contes")
                    n0 = page.locator("#graella .quadre").count()
                    for _ in range(3):
                        page.locator("#tots-cos").evaluate("e => e.scrollTo(0, e.scrollHeight)")
                        page.wait_for_timeout(700)
                    n1 = page.locator("#graella .quadre").count()
                    print(disp, tema, "all tales: shown", n0, "then", n1)
                    foto(page, f"{disp}-{tema}-tots-els-contes-mes")
                    ctx.close()

            # mastery frames 0-5 (the boy at the start, six frames side by side as the carousel moves)
            for disp in ("escriptori", "mobil") if a.nomes == "tot" else ():
                for tema in ("clar", "fosc"):
                    ctx, page = obre(disp, tema, mestres=True)
                    for _ in range(3):
                        page.keyboard.press("ArrowRight")
                        page.wait_for_timeout(500)
                    ids = page.evaluate("[...document.querySelectorAll('.quadre')].sort((a, b) => a.dataset.i - b.dataset.i).map(li => li.querySelector('a.tapa').dataset.id)")
                    IDS[:] = ids[:6]
                    # games played: tale 3 -> 1, 4 -> 2, 5 -> 4 (written before a reload so the frames pick them up)
                    page.evaluate("""(ids) => { const j = {}; const n = [0,0,0,1,2,4];
                        ids.slice(0,6).forEach((id,k) => { if (n[k]) j[id] = ['paraules','memoria','sons','frases'].slice(0,n[k]); });
                        localStorage.setItem('saltacontes.jocs_contes', JSON.stringify(j)); }""", ids)
                    page.reload()
                    page.wait_for_selector(".quadre.actiu img.carregada", timeout=15000)
                    page.wait_for_timeout(600)
                    for k in range(6):
                        if k:
                            page.keyboard.press("ArrowRight")
                            page.wait_for_timeout(800)
                        if disp == "escriptori" and k % 2 == 0 or disp == "mobil":
                            foto(page, f"{disp}-{tema}-mestria-{k}")
                    ctx.close()

            # the jumps: each type forced, frames every ~120 ms
            for disp in ("escriptori", "mobil") if a.nomes in ("tot", "salts") else ():
                for tipus in SALTS:
                    seq = [0.01] if tipus == "llegendari" else [0.5, (SALTS.index(tipus) + 0.5) / 4]
                    ctx, page = obre(disp, "clar")
                    page.evaluate("""(seq) => { const r = Math.random; let k = 0; Math.random = () => (k < seq.length ? seq[k++] : r()); }""", seq)
                    page.route("**/static/llegir/index.html*", lambda r: r.abort())
                    # the page's clock runs 3x slower so the frames catch the whole arc
                    page.evaluate("""() => { const f = 3, pn = performance.now.bind(performance), raf = requestAnimationFrame.bind(window);
                        performance.now = () => pn() / f; window.requestAnimationFrame = (cb) => raf((t) => cb(t / f)); }""")
                    page.click(".quadre.actiu a.tapa", no_wait_after=True)
                    for f in range(16):
                        page.wait_for_timeout(110)
                        foto(page, f"{disp}-salt-{tipus}-{f:02d}")
                    ctx.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    print(f"{len(fets)} captures in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
