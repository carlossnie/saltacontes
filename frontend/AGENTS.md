# frontend/ — web pages (HTML/CSS/JS, no build)

Served by the backend: `/` → `HOME_PAGE`, else the `PAGE` of the first feature in `FEATURES`, else `index.html`;
`/static/*` → this folder. No npm, no bundler; vendor any library into the folder that uses it (the demo must work
without CDNs).

## Files
- `index.html` + `app.js`: the `exemple` feature's page. Shows which models answer (`/api/estat`: «Models de proves»
  on mock), sends a typed question to `/api/exemple/pregunta`, hold-to-talk with `MediaRecorder` → `/api/transcriu`,
  and speaks the answer with `/api/tts` (Matxa). Copy it as the starting point of a new feature's page
  (`frontend/<feature>/index.html`).

## Rules
- **No inline scripts**: the CSP (`backend/app/core/security.py`) only allows script files from this origin (and
  `cdnjs.cloudflare.com`). Put JS in `.js` files; inline `style` is allowed. A page that needs an external host
  (tiles, fonts, an API) adds it to `CSP` in the same PR.
- All UI text in Catalan. Readable and usable without sound and without the microphone (text always first).
- The AINA key never reaches the browser: the page only calls our `/api/*`.
- Reply shapes: `docs/API.md`.
