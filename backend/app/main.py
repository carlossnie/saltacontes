"""FastAPI app and web server.

Only wiring lives here: core endpoints plus every feature listed in FEATURES.
"""

from __future__ import annotations

import atexit
import hashlib
import importlib
import logging
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .core import api as core_api
from .core import perf, persist
from .core.config import FRONTEND_DIR, MOVIL_DIR, ROOT_DIR
from .core.context import get_context
from .core.security import install as install_security
from .core.security import protect_routes
from .domain import demo
from .domain.progres import PROGRES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")

ctx = get_context()
perf.instrumenta(ctx.models)

_pub = ctx.settings.public
# Public deploys expose no interactive API docs or schema.
app = FastAPI(title="Saltacontes", version="0.1.0", docs_url=None if _pub else "/docs",
              redoc_url=None if _pub else "/redoc", openapi_url=None if _pub else "/openapi.json")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_origins=list(ctx.settings.cors_origins),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
install_security(app, ctx.settings)  # outermost: access code, rate limits, body caps, security headers


@app.middleware("http")
async def timing(request, call_next):
    t0 = time.perf_counter()
    fases = perf.inicia()  # phases and model calls of this request (core/perf.py)
    response = await call_next(request)
    ms = (time.perf_counter() - t0) * 1000
    response.headers["X-Temps-ms"] = f"{ms:.0f}"
    if not _pub:  # developer tool: public deploys do not reveal their inner timings
        response.headers["Server-Timing"] = perf.capcalera(fases, ms)
    return response


@app.get("/api/salut")
def salut():
    """Health check for the proxy/orchestrator: open even behind the access code, reveals nothing."""
    return {"ok": True}


def _ruta_estat(valor: str) -> Path:
    """PERSIST_PATH: relative to the repo root, and never inside a publicly served directory."""
    p = (ROOT_DIR / valor).resolve()
    if any(p.is_relative_to(root.resolve()) for root in (FRONTEND_DIR, MOVIL_DIR)):
        log.warning("PERSIST_PATH is inside a served directory: using estat-demo.json at the repo root instead")
        p = ROOT_DIR / "estat-demo.json"
    return p


_persist = None
if ctx.settings.persist:  # demo server: teacher data survives restarts (core/persist.py); children's progress only on request
    _persist = persist.activa(_ruta_estat(ctx.settings.persist_path))
    _persist.registra("progres", lambda: PROGRES.instantania(ctx.settings.persist_progres),
                      lambda d: PROGRES.restaura(d if ctx.settings.persist_progres else {k: v for k, v in d.items() if k != "alumnes"}))

core_router = core_api.router(ctx)
protect_routes(core_router)
app.include_router(core_router)
home = None
for name in ctx.settings.features:
    feature = importlib.import_module(f".features.{name}", __package__)
    feature_router = feature.router(ctx)
    protect_routes(feature_router)
    app.include_router(feature_router)
    home = home or getattr(feature, "PAGE", None)
    log.info("Feature mounted: %s", name)

if _persist is not None:
    _persist.carrega()
if ctx.settings.demo_seed:
    demo.sembra()  # after loading the saved state: it only fills class DEMO when it is empty
if _persist is not None:
    _persist.inicia()
    app.router.on_shutdown.append(_persist.atura)  # uvicorn re-raises SIGTERM after this, so atexit alone is not enough
    atexit.register(_persist.atura)


if MOVIL_DIR.exists():
    # The phone app is a single page with its own service worker (scope /movil/); its code never comes from /static.
    @app.get("/movil")
    def movil_arrel():
        return RedirectResponse("/movil/", status_code=308)

    _versio_movil: dict = {}

    @app.get("/api/movil/versio")
    def movil_versio():
        """The phone app's version (a hash of its files) and the files its service worker keeps. The phone asks on
        every opening: a new hash installs the new version at once, so a phone never stays on old code."""
        fitxers = sorted(f for f in MOVIL_DIR.rglob("*") if f.is_file() and f.suffix != ".md" and not f.name.startswith("."))
        signatura = tuple((str(f), f.stat().st_mtime_ns, f.stat().st_size) for f in fitxers)
        if _versio_movil.get("signatura") != signatura:
            h = hashlib.sha256()
            for f in fitxers:
                h.update(f.relative_to(MOVIL_DIR).as_posix().encode() + b"\0" + f.read_bytes())
            _versio_movil.update(signatura=signatura, versio=h.hexdigest()[:12],
                                 fitxers=["/movil/"] + [f"/movil/{f.relative_to(MOVIL_DIR).as_posix()}" for f in fitxers if f.name != "sw.js"])
        return {"versio": _versio_movil["versio"], "fitxers": _versio_movil["fitxers"]}

    app.mount("/movil", StaticFiles(directory=MOVIL_DIR, html=True), name="movil")

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def index():
        # no-cache: after an update the browser must ask again, never show a remembered old home
        start = ctx.settings.home_page
        arrel = FRONTEND_DIR.resolve()
        ok = bool(start) and (FRONTEND_DIR / start).resolve().is_relative_to(arrel) and (FRONTEND_DIR / start).is_file()
        page = start if ok else (home or "inici/index.html")  # HOME_PAGE never reaches outside frontend/
        return FileResponse(FRONTEND_DIR / page, headers={"Cache-Control": "no-cache"})
