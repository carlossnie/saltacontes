# Deployment (public demo)

Goal: a URL the jury can open, protected enough that nobody burns our AINA quota or knocks the server over.
The middleware is unit-tested; the Docker image and the tunnels were used with the previous project's code:
**run the checklist at the end the first time you deploy**.

## What the app does by itself (`PUBLIC=1`)
Implemented in `backend/app/core/security.py` (tests: `tests/test_seguretat.py`).

| Protection | Setting (default in public mode) |
| --- | --- |
| Per-IP rate limit, two tiers: *heavy* (ASR, TTS and every prefix a feature marks with `heavy()`: they spend model quota) and *general* | `RATE_HEAVY_PER_MIN=12`, `RATE_PER_MIN=240` → HTTP 429 + `Retry-After` |
| Shared access code, no accounts: `/acces` form → HttpOnly cookie holding an HMAC (never the code); API clients send `X-Access-Code`. `/api/salut` stays open | `ACCESS_CODE` (empty = open) |
| Upload caps: 12 MB audio/multipart, 2 MB JSON, `MAX_UPLOAD_MB` (50) for prefixes marked with `upload()`, enforced by `Content-Length` *and* while streaming | `MAX_UPLOAD_MB` |
| Security headers on every response (CSP, `nosniff`, no framing, no referrer, HSTS behind HTTPS), `Cache-Control: no-store` on the API | — |
| `/docs`, `/redoc`, `/openapi.json` and `Server-Timing` hidden; no `Server` banner | `PUBLIC=1` |
| CORS: same-origin only (plus localhost for development) | `CORS_ORIGINS` for extras |
| SSRF: no endpoint takes a URL from a user; operator-set service URLs are validated (http/https, no credentials) and redirects are not followed | — |

**Run one worker.** Rate limits and sessions live in memory (`--workers 1`, already set in the image).
`TRUST_PROXY=1` makes the limiter use the client IP forwarded by Caddy/Cloudflare: set it **only** behind one of them.

## Option A: demo laptop + Cloudflare Tunnel (recommended; no domain needed to start)
Works with any model served on the laptop (e.g. a local Matxa), no ports opened, HTTPS included.
```bash
cp .env.example .env     # set ACCESS_CODE=<something>, HELMCODE_API_KEY and *_PROVIDER=aina
docker compose --profile quicktunnel up -d --build
docker compose logs quicktunnel | grep trycloudflare      # the temporary https URL
```
Without Docker: `PUBLIC=1 TRUST_PROXY=1 ACCESS_CODE=... python scripts/serve.py` and, in another terminal,
`cloudflared tunnel --url http://127.0.0.1:8000`. The quick URL changes on every restart.

**Later, with the domain** (stable URL, still from the laptop): in Cloudflare Zero Trust create a tunnel, add the public
hostname `app.<domain>` → `http://app:8000`, copy its token to `TUNNEL_TOKEN` in `.env`, then
`docker compose --profile tunnel up -d`. The domain's DNS must be on Cloudflare (free plan is fine).

Teacher sign-in with Google needs that fixed domain as `PUBLIC_BASE_URL` (one redirect URI): `docs/classroom.md`.

Note: Cloudflare's free plan caps a request body at 100 MB through the tunnel.

## Option B: a VM with a public IP (Oracle free tier, any VPS) + Caddy
Point an `A` record of the domain at the VM, open ports 80/443, install Docker, then:
```bash
cp .env.example .env     # DOMAIN=app.<domain>, ACCESS_CODE, keys
docker compose --profile domain up -d --build            # Caddy fetches and renews the certificate
```
A VM cannot reach models that run on the laptop; use the AINA gateway (`*_PROVIDER=aina`) there.
Models served on the Docker host are reachable from the container as `http://host.docker.internal:<port>`.

## Choosing the access code
Anyone with the URL can use the app unless `ACCESS_CODE` is set. For the jury: set it, and put it in the submission
notes. Change it (restart) afterwards. It protects the AINA quota, it is not user authentication; do not upload personal
data to a shared instance.

## Operating it
- Logs: `docker compose logs -f app`. Rate-limit hits are logged as warnings with the IP.
- Health: `GET /api/salut` (the container healthcheck uses it).
- Update: `git pull && docker compose up -d --build`.

## First-deploy checklist
1. `docker compose build` succeeds.
2. Open the URL in a private window: the `/acces` form appears; after entering `ACCESS_CODE`, `/` redirects to
   **Benvinguda** (`/static/benvinguda/index.html`), `/api/estat` shows the AINA models, and the microphone prompt
   works (needs HTTPS).
3. Run the pre-demo smoke check against the deployed URL:
   `python scripts/check_demo_smoke.py --url https://<url> --access-code "$ACCESS_CODE" --http-only`.
4. Hammer a heavy model endpoint (`for i in $(seq 20); do curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<url>/api/tts -H "X-Access-Code: $ACCESS_CODE" -H 'Content-Type: application/json' -d '{"text":"Hola"}'; done`):
   the 13th call gets `429`.
