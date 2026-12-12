"""Tap every button of every phone-app screen, like a child on a real phone, and fail if one does nothing or errors.

For each screen it lists the visible tappable things, then for each one: open the screen fresh, tap it with a touch
event, wait, and record whether anything happened (route, page content, an open sheet, a network call, audio) and
whether the page threw, logged an error or got an HTTP error. A button that changes nothing is reported as dead.

    python scripts/check_movil_botons.py [--chromium PATH] [--https] [--url URL] [--nomes inici,escriure]

--https serves the app over TLS on a made-up public host (like a cloudflared tunnel), so the browser is in a secure
context on a non-localhost origin, as on a real phone. Exit code 1 when anything failed.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import ssl
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HOST = "prova.trycloudflare.com"

# (route, needs a finished first run)
PANTALLES = [
    ("#/hola", False), ("#/", True), ("#/biblioteca", True), ("#/llegir/drac-petit", True),
    ("#/llegir/drac-petit/lliure", True), ("#/escriure", True), ("#/jocs", True), ("#/jocs/troba", True),
    ("#/jocs/parelles", True), ("#/parlar", True), ("#/parlar/drac-petit", True), ("#/ajustos", True),
]
PERFIL = {"benvingut": True, "alumne": "Aya", "classe": "DEMO", "llengua": "ar"}

# the tappable things of the screen, in a stable order, each with a short label
LLISTA_JS = r"""() => {
  const vis = (el) => { const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return r.width > 4 && r.height > 4 && cs.visibility !== 'hidden' && cs.display !== 'none' && !el.closest('[hidden], dialog:not([open])') && !(el.closest('details:not([open])') && !el.closest('summary')); };
  const els = [...document.querySelectorAll('#app button, #app a[href], #app [role=button], #app input[type=checkbox], #app input[type=radio], #app select, #app .carta')]
    .filter((el, i, a) => vis(el) && !el.disabled && el.getAttribute('aria-pressed') !== 'true' && a.indexOf(el) === i && !a.some((p) => p !== el && p.contains(el)));
  return els.map((el, i) => (el.getAttribute('aria-label') || el.textContent || el.getAttribute('title') || el.className || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 40));
}"""
TOCA_JS = r"""(i) => {
  const vis = (el) => { const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return r.width > 4 && r.height > 4 && cs.visibility !== 'hidden' && cs.display !== 'none' && !el.closest('[hidden], dialog:not([open])') && !(el.closest('details:not([open])') && !el.closest('summary')); };
  const els = [...document.querySelectorAll('#app button, #app a[href], #app [role=button], #app input[type=checkbox], #app input[type=radio], #app select, #app .carta')]
    .filter((el, j, a) => vis(el) && !el.disabled && el.getAttribute('aria-pressed') !== 'true' && a.indexOf(el) === j && !a.some((p) => p !== el && p.contains(el)));
  const el = els[i]; if (!el) return null;
  el.scrollIntoView({ block: 'center' });
  el.setAttribute('data-provatoca', '1');
  return true;
}"""
ESTAT_JS = r"""() => {
  const audio = [...document.querySelectorAll('audio')].some((a) => !a.paused);
  return JSON.stringify([location.hash, document.querySelector('#app').innerHTML.length,
    document.querySelector('#app').innerText, [...document.querySelectorAll('dialog[open]')].map((d) => d.innerText),
    document.activeElement?.className || '', audio, window.__parla || 0, document.documentElement.className,
    document.documentElement.getAttribute('style') || '', [...document.querySelectorAll('#app *')].map((e) => e.className).join(' '),
    JSON.stringify(document.documentElement.dataset), [...document.querySelectorAll('[aria-pressed],[aria-checked],[aria-selected]')].map((e) => (e.getAttribute('aria-pressed') || '') + (e.getAttribute('aria-checked') || '') + (e.getAttribute('aria-selected') || '')).join(),
    document.querySelector('.avis-flotant.vist')?.textContent || '']);
}"""
# count speech and audio starts the page asks for (TTS may be the only visible reaction)
ESPIA_JS = r"""
window.__parla = 0;
const _p = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () { window.__parla++; return _p.call(this).catch(() => {}); };
if (window.speechSynthesis) { const _s = speechSynthesis.speak.bind(speechSynthesis); speechSynthesis.speak = (u) => { window.__parla++; try { _s(u); } catch {} }; }
const _ac = window.AudioContext && AudioContext.prototype.createBufferSource;
if (_ac) AudioContext.prototype.createBufferSource = function () { window.__parla++; return _ac.call(this); };
const _osc = window.AudioContext && AudioContext.prototype.createOscillator;
if (_osc) AudioContext.prototype.createOscillator = function () { window.__parla++; return _osc.call(this); };
navigator.mediaDevices && (navigator.mediaDevices.getUserMedia = async () => { window.__parla++;
  const ctx = new AudioContext(); const o = ctx.createOscillator(); const d = ctx.createMediaStreamDestination(); o.connect(d); o.start(); return d.stream; });
"""


def espera(url: str, ctx=None) -> None:
    for _ in range(60):
        try:
            urllib.request.urlopen(url + "/api/salut", timeout=2, context=ctx)
            return
        except Exception:
            time.sleep(0.5)
    raise SystemExit(f"server not answering at {url}")


def certificat(dir_: Path) -> tuple[str, str]:
    k, c = dir_ / "k.pem", dir_ / "c.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(k), "-out", str(c),
                    "-days", "1", "-subj", f"/CN={HOST}"], check=True, capture_output=True)
    return str(k), str(c)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="use a running server (http://127.0.0.1:8000)")
    ap.add_argument("--port", type=int, default=8032)
    ap.add_argument("--https", action="store_true", help="TLS on a made-up public host, like a tunnel")
    ap.add_argument("--chromium", default=os.environ.get("CHROMIUM"))
    ap.add_argument("--nomes", help="comma-separated route prefixes, e.g. inici,escriure")
    ap.add_argument("--espera", type=float, default=0.9, help="seconds to wait after a tap")
    a = ap.parse_args()

    srv = None
    tmp = Path(tempfile.mkdtemp())
    if a.url:
        base = a.url.rstrip("/")
    else:
        cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.port), "--log-level", "warning"]
        if a.https:
            k, c = certificat(tmp)
            cmd += ["--ssl-keyfile", k, "--ssl-certfile", c]
        srv = subprocess.Popen(cmd, cwd=ROOT / "backend", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        local = f"{'https' if a.https else 'http'}://127.0.0.1:{a.port}"
        espera(local, ssl._create_unverified_context() if a.https else None)
        base = f"https://{HOST}:{a.port}" if a.https else local
    args = ["--no-proxy-server", f"--host-resolver-rules=MAP {HOST} 127.0.0.1", "--ignore-certificate-errors",
            "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
    problemes: list[str] = []
    total = 0
    try:
        with sync_playwright() as p:
            # the browser talks straight to the local server (a corporate HTTPS proxy would reset the made-up host)
            env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
            b = p.chromium.launch(executable_path=a.chromium or None, args=args, env=env)
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                ignore_https_errors=True, permissions=["microphone", "camera"],
                                user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
            ctx.add_init_script(ESPIA_JS)
            pg = ctx.new_page()
            errs: list[str] = []
            reqs: list[str] = []
            pg.on("pageerror", lambda e: errs.append(f"JS: {e}"))
            pg.on("console", lambda m: m.type == "error" and errs.append(f"console: {m.text[:200]}"))
            pg.on("response", lambda r: r.status >= 400 and errs.append(f"HTTP {r.status} {r.request.method} {r.url.split(HOST)[-1][:90]}"))
            pg.on("request", lambda r: reqs.append(r.url))

            def obre(ruta: str, perfil: bool) -> None:
                pg.goto(base + "/movil/" + ruta, wait_until="load")
                pg.evaluate("(p) => { localStorage.setItem('saltacontes.movil', JSON.stringify(p)); }", PERFIL if perfil else {})
                pg.reload(wait_until="load")
                pg.wait_for_timeout(900)

            for ruta, perfil in PANTALLES:
                if a.nomes and not any(ruta.lstrip("#/").startswith(n) or (n == "inici" and ruta == "#/") for n in a.nomes.split(",")):
                    continue
                errs.clear()
                obre(ruta, perfil)
                if errs:
                    problemes += [f"{ruta} (en obrir): {e}" for e in errs]
                if ruta == "#/":
                    # with a model missing on the laptop, the home must say so to the adult (never fail in silence)
                    est = pg.evaluate("() => fetch('/api/estat').then(r => r.json())")
                    falta = "mock" in est.get("models", {}).values() or not all(est.get("eines", {}).values())
                    if falta and not pg.locator(".avis-adult").count():
                        problemes.append("#/: falten models o eines al servidor i la pantalla no ho diu")
                noms = pg.evaluate(LLISTA_JS)
                print(f"{ruta}: {len(noms)} elements", flush=True)
                for i, nom in enumerate(noms):
                    total += 1
                    obre(ruta, perfil)
                    errs.clear()
                    if not pg.evaluate(TOCA_JS, i):
                        problemes.append(f"{ruta} [{nom}]: ja no hi és")
                        continue
                    abans = pg.evaluate(ESTAT_JS)
                    n0 = len(reqs)
                    loc = pg.locator("[data-provatoca]").first
                    try:
                        if loc.evaluate("e => e.tagName") == "SELECT":
                            vals = loc.evaluate("e => [...e.options].map(o => o.value)")
                            loc.select_option(vals[-1] if vals and vals[-1] != loc.input_value() else vals[0])
                        else:
                            loc.tap(timeout=3000)
                    except Exception as e:  # covered by another element, not tappable
                        problemes.append(f"{ruta} [{nom}]: no es pot tocar ({str(e).splitlines()[0][:120]})")
                        continue
                    pg.wait_for_timeout(int(a.espera * 1000))
                    despres = pg.evaluate(ESTAT_JS) if not pg.is_closed() else abans
                    xarxa = [u for u in reqs[n0:] if "/api/" in u or "/static/" in u]
                    viu = despres != abans or xarxa
                    marca = "ok" if viu and not errs else ("ERROR" if errs else "MORT")
                    avis = json.loads(despres)[-1]
                    print(f"  {marca:5} {nom}" + (f"  ← {errs[0]}" if errs else "") + (f"  [avís: {avis}]" if avis else ""), flush=True)
                    if errs:
                        problemes += [f"{ruta} [{nom}]: {e}" for e in errs]
                    elif not viu:
                        problemes.append(f"{ruta} [{nom}]: no fa res")
            b.close()
    finally:
        if srv:
            srv.terminate()
    print(json.dumps({"botons": total, "problemes": problemes}, ensure_ascii=False, indent=1))
    return 1 if problemes else 0


if __name__ == "__main__":
    sys.exit(main())
