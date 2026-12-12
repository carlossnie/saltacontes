"""Public-deploy protections, as one pure-ASGI middleware (SSE-safe): headers, body caps, rate limits, access code.

Everything is configured from `Settings` (env vars, see `.env.example` and docs/desplegament.md). With the defaults
(`PUBLIC=0`) it only adds the security headers and the body-size cap, so local development behaves as before.

* **Rate limit** per client IP, sliding window of 60 s, two tiers: *heavy* (endpoints that spend model quota or CPU)
  and *general* (every other `/api` call). Protects the AINA key quota. In memory, so run a single worker.
* **Access code** (`ACCESS_CODE`): one shared secret, no accounts. `/acces` shows a form and sets an HttpOnly cookie
  holding an HMAC of the code (never the code itself); API clients may send `X-Access-Code` instead. `/api/salut`
  (health check) stays open. Attempts at `/acces` are rate limited to slow down guessing.
* **Client IP** comes from the socket, or from `CF-Connecting-IP` / the last `X-Forwarded-For` hop when
  `TRUST_PROXY=1` (only set it behind Caddy or a Cloudflare tunnel, otherwise anyone could forge it).
"""

from __future__ import annotations

import hashlib
import hmac
import html
import json
import logging
import re
import time
from collections import defaultdict, deque
from contextlib import aclosing
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlsplit

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartParser
from starlette.routing import request_response

log = logging.getLogger("app.security")

COOKIE = "app_acces"
OPEN_PATHS = ("/api/salut", "/acces")
# POSTs that call a model or burn CPU: the AINA quota lives here. A feature adds its own with `heavy("/api/x/")`.
HEAVY_PREFIXES: list[str] = ["/api/transcriu", "/api/tts"]
# POST prefixes allowed a body up to MAX_UPLOAD_MB (long recordings, documents); others get the small caps.
UPLOAD_PREFIXES: list[str] = []
WINDOW = 60.0

# Strictly self-hosted assets (Product Rule 4: no external CDN/font/script dependencies).
CSP = ("default-src 'self'; script-src 'self'; "
       "style-src 'self' 'unsafe-inline'; "
       "font-src 'self' data:; img-src 'self' data: blob:; "
       "media-src 'self' blob: data:; connect-src 'self'; "
       "worker-src 'self' blob:; object-src 'none'; base-uri 'self'; "
       "form-action 'self'; frame-ancestors 'self'")


def _unsafe_input(value, key=""):
    """Reject markup and control characters before user data reaches any API feature."""
    if isinstance(value, str):
        limit = 128 if key in {"nom", "alumne", "classe"} else 10000
        return (len(value) > limit or bool(re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|<\s*/?\s*[a-zA-Z!][^>]*>", value)))
    if isinstance(value, dict):
        return any(_unsafe_input(k) or _unsafe_input(v, k) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return any(_unsafe_input(v, key) for v in value)
    return False


class SafeInputRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def checked(request: Request):
            if request.url.path.startswith("/api/"):
                if any(_unsafe_input(k) or _unsafe_input(v, k) for k, v in request.query_params.multi_items()):
                    return JSONResponse(status_code=422, content={"detail": "Entrada no vàlida."})
                ctype = request.headers.get("content-type", "").lower()
                if "application/json" in ctype:
                    try:
                        body = await request.json()
                    except (ValueError, UnicodeDecodeError, RecursionError):
                        body = None  # FastAPI handles malformed JSON
                    try:
                        invalid = _unsafe_input(body)
                    except RecursionError:
                        invalid = True
                    if invalid:
                        return JSONResponse(status_code=422, content={"detail": "Entrada no vàlida."})
                elif "multipart/form-data" in ctype or "application/x-www-form-urlencoded" in ctype:
                    try:
                        if "multipart/form-data" in ctype and not request.url.path.startswith(tuple(UPLOAD_PREFIXES)):
                            # The middleware caps these bodies at 12 MiB. Keep audio in memory,
                            # including uploads larger than Starlette's default 1 MiB spool threshold.
                            async with aclosing(request.stream()) as stream:
                                parser = MultiPartParser(request.headers, stream)
                                parser.spool_max_size = 12 * 1024 * 1024
                                parser.max_file_size = 12 * 1024 * 1024  # Starlette before spool_max_size
                                request._form = await parser.parse()
                            form = request._form
                        else:
                            form = await request.form()
                    except Exception:
                        return JSONResponse(status_code=400, content={"detail": "Formulari no vàlid."})
                    if any(_unsafe_input(k) or (not isinstance(v, UploadFile) and _unsafe_input(v, k))
                           for k, v in form.multi_items()):
                        await form.close()
                        return JSONResponse(status_code=422, content={"detail": "Entrada no vàlida."})
            return await handler(request)

        return checked


async def _validation_error(request: Request, exc: RequestValidationError):
    # Pydantic's default error includes the submitted value, which may contain a secret or child data.
    return JSONResponse(status_code=422, content={"detail": "Entrada no vàlida."})


async def _server_error(request: Request, exc: Exception):
    # Never echo the exception: its message may hold a key, an env value, a path or a child's text. Type only in the log.
    log.error("Unhandled %s on %s %s", type(exc).__name__, request.method, request.url.path)
    return JSONResponse(status_code=500, content={"error": "Alguna cosa no ha anat bé. Torna-ho a provar."})


class SlidingWindow:
    """Allow `limit` hits per key per `WINDOW` seconds. `limit <= 0` means unlimited."""

    def __init__(self) -> None:
        self.hits: dict[str, deque[float]] = defaultdict(deque)
        self._last_gc = time.monotonic()

    def allow(self, key: str, limit: int, now: float | None = None) -> tuple[bool, int]:
        """Returns (allowed, retry_after_seconds)."""
        if limit <= 0:
            return True, 0
        now = time.monotonic() if now is None else now
        if now - self._last_gc > 300:  # drop idle keys so the table cannot grow without bound
            self._last_gc = now
            for k in [k for k, q in self.hits.items() if not q or now - q[-1] > WINDOW]:
                del self.hits[k]
        q = self.hits[key]
        while q and now - q[0] > WINDOW:
            q.popleft()
        if len(q) >= limit:
            return False, max(1, int(WINDOW - (now - q[0])) + 1)
        q.append(now)
        return True, 0


def heavy(*prefixes: str) -> None:
    """Mark POST endpoints that call a model or burn CPU: they get the stricter per-IP limit (RATE_HEAVY_PER_MIN).
    Call it from a feature's `router(ctx)`."""
    HEAVY_PREFIXES.extend(p for p in prefixes if p not in HEAVY_PREFIXES)


def upload(*prefixes: str) -> None:
    """Mark POST endpoints that take large uploads (up to MAX_UPLOAD_MB). Call it from a feature's `router(ctx)`."""
    UPLOAD_PREFIXES.extend(p for p in prefixes if p not in UPLOAD_PREFIXES)


def token_for(code: str) -> str:
    return hmac.new(code.encode(), b"app-acces-v1", hashlib.sha256).hexdigest()


def check_service_url(url: str, what: str = "URL") -> str:
    """Validate an operator-configured service URL (diarization, models): http(s) only, no embedded credentials.
    No endpoint takes a URL from a user, so this is the whole SSRF surface; httpx does not follow redirects here."""
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise ValueError(f"{what} no és vàlida (cal http(s)://host sense credencials).")
    return url


def _login_page(error: str = "") -> bytes:
    err = f'<p class="e">{html.escape(error)}</p>' if error else ""
    return (f"""<!doctype html><html lang="ca"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Saltacontes · accés</title><style>body{{font:16px/1.5 system-ui,sans-serif;max-width:22rem;margin:18vh auto;padding:0 1rem}}
input,button{{font:inherit;padding:.6rem .8rem;width:100%;box-sizing:border-box;margin-top:.6rem}}.e{{color:#a1260d}}</style>
<h1>Saltacontes</h1><p>Introdueix el codi d'accés per entrar.</p>{err}
<form method="post" action="/acces"><input type="password" name="codi" autocomplete="current-password" autofocus required>
<button>Entra</button></form></html>""").encode()


class SecurityMiddleware:
    def __init__(self, app, settings):
        self.app, self.s = app, settings
        self.limiter = SlidingWindow()
        self.max_json = 2 * 1024 * 1024
        self.max_audio = 12 * 1024 * 1024
        self.max_upload = settings.max_upload_mb * 1024 * 1024 + (1 << 20)
        self.token = token_for(settings.access_code) if settings.access_code else ""

    # --- helpers -------------------------------------------------------------------------------------------
    def _ip(self, scope, h: dict) -> str:
        if self.s.trust_proxy:
            if h.get("cf-connecting-ip"):
                return h["cf-connecting-ip"].strip()
            xff = h.get("x-forwarded-for")
            if xff:
                return xff.split(",")[-1].strip()
        c = scope.get("client")
        return c[0] if c else "?"

    def _limit_for(self, method: str, path: str) -> tuple[str, int]:
        if method == "POST" and path.startswith(tuple(HEAVY_PREFIXES)):
            return "heavy", self.s.rate_heavy_per_min
        return "gen", self.s.rate_per_min

    def _body_cap(self, path: str, ctype: str) -> int:
        if UPLOAD_PREFIXES and path.startswith(tuple(UPLOAD_PREFIXES)) and "multipart" in ctype:
            return self.max_upload
        if "multipart" in ctype or "audio" in ctype:
            return self.max_audio
        return self.max_json

    def _autoritzat(self, h: dict) -> bool:
        if not self.token:
            return True
        if hmac.compare_digest(h.get("x-access-code", "") and token_for(h["x-access-code"]), self.token):
            return True
        c = SimpleCookie(h.get("cookie", ""))
        return COOKIE in c and hmac.compare_digest(c[COOKIE].value, self.token)

    @staticmethod
    async def _send(send, status: int, body: bytes, ctype: str = "application/json", extra: list | None = None):
        headers = [(b"content-type", ctype.encode()), (b"content-length", str(len(body)).encode())] + (extra or [])
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    def _err(self, send, status: int, msg: str, retry: int = 0, extra=None):
        ex = list(extra or [])
        if retry:
            ex.append((b"retry-after", str(retry).encode()))
        return self._send(send, status, json.dumps({"error": msg}, ensure_ascii=False).encode(), extra=ex)

    # --- ASGI ----------------------------------------------------------------------------------------------
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        method, path = scope["method"], scope["path"]
        h = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        ip = self._ip(scope, h)
        https = h.get("x-forwarded-proto") == "https" and self.s.trust_proxy

        async def send_h(msg):  # security headers on every response
            if msg["type"] == "http.response.start":
                hd = list(msg.get("headers", []))
                names = {k.lower() for k, _ in hd}
                add = {b"x-content-type-options": b"nosniff", b"x-frame-options": b"SAMEORIGIN",
                       b"referrer-policy": b"no-referrer",
                       b"permissions-policy": b"microphone=(self), camera=(), geolocation=()",
                       b"cross-origin-opener-policy": b"same-origin", b"content-security-policy": CSP.encode()}
                if https:
                    add[b"strict-transport-security"] = b"max-age=15552000"
                if path.startswith("/api/"):
                    add[b"cache-control"] = b"no-store"
                hd += [(k, v) for k, v in add.items() if k not in names]
                msg = {**msg, "headers": hd}
            await send(msg)

        if method == "OPTIONS":  # CORS preflight: CORSMiddleware (inside us) answers it
            return await self.app(scope, receive, send_h)

        # access code
        if path == "/acces":
            return await self._acces(scope, receive, send_h, method, ip, h, https)
        if path not in OPEN_PATHS and not self._autoritzat(h):
            if path.startswith("/api/"):
                return await self._err(send_h, 401, "Cal el codi d'accés.")
            return await self._send(send_h, 303, b"", "text/plain", [(b"location", b"/acces")])

        # rate limit
        if path.startswith("/api/") and path != "/api/salut":
            tier, lim = self._limit_for(method, path)
            ok, retry = self.limiter.allow(f"{tier}:{ip}", lim)
            if not ok:
                log.warning("Rate limit (%s)", tier)
                return await self._err(send_h, 429, "Massa peticions. Espera un moment i torna-ho a provar.", retry)

        # body cap: Content-Length up front, and counted while streaming for chunked bodies
        cap = self._body_cap(path, h.get("content-type", ""))
        cl = h.get("content-length")
        if method in ("POST", "PUT", "PATCH"):
            if cl and cl.isdigit() and int(cl) > cap:
                return await self._err(send_h, 413, "La petició és massa gran.")
        seen = 0

        class TooBig(Exception):
            pass

        async def recv():
            nonlocal seen
            m = await receive()
            if m["type"] == "http.request":
                seen += len(m.get("body", b""))
                if seen > cap:
                    raise TooBig
            return m

        started = False

        async def send_t(msg):
            nonlocal started
            started = started or msg["type"] == "http.response.start"
            await send_h(msg)

        try:
            await self.app(scope, recv if method in ("POST", "PUT", "PATCH") else receive, send_t)
        except TooBig:
            if not started:
                await self._err(send_h, 413, "La petició és massa gran.")

    async def _acces(self, scope, receive, send, method, ip, h, https):
        if not self.token:
            return await self._send(send, 303, b"", "text/plain", [(b"location", b"/")])
        if method == "POST":
            ok, retry = self.limiter.allow(f"acces:{ip}", 8)
            if not ok:
                return await self._err(send, 429, "Massa intents. Espera un minut.", retry)
            body = b""
            while True:
                m = await receive()
                body += m.get("body", b"")
                if len(body) > 4096:
                    return await self._err(send, 413, "Massa gran.")
                if not m.get("more_body"):
                    break
            codi = parse_qs(body.decode("utf-8", "ignore")).get("codi", [""])[0]
            if hmac.compare_digest(token_for(codi), self.token):
                cookie = f"{COOKIE}={self.token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000" + ("; Secure" if https else "")
                return await self._send(send, 303, b"", "text/plain",
                                        [(b"location", b"/"), (b"set-cookie", cookie.encode())])
            return await self._send(send, 401, _login_page("Codi incorrecte."), "text/html; charset=utf-8")
        return await self._send(send, 200, _login_page(), "text/html; charset=utf-8")


def install(app, settings) -> None:
    app.router.route_class = SafeInputRoute
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _server_error)
    app.add_middleware(SecurityMiddleware, settings=settings)


def protect_routes(router) -> None:
    # Included routers carry their original route class, so wrap before mounting.
    for route in router.routes:
        if isinstance(route, APIRoute) and not isinstance(route, SafeInputRoute):
            route.__class__ = SafeInputRoute
            route.app = request_response(route.get_route_handler())
