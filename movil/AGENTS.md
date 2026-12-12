# movil/ — the phone app (PWA, ages 3-8)

A single-page app for phones, served by the backend at `/movil/` (`backend/app/main.py`) and installable as a PWA
("Add to home screen"). It is **independent from `frontend/`**: changing the web never changes the phone app. Only the
HTTP contract (`docs/API.md`) and the cover URLs the API returns (`/static/comu/portades/*`) are shared
(`tests/test_movil.py` enforces it). Plain ES modules, no build, no inline scripts (CSP), text set with `textContent`.

## Files
| Path | What |
| --- | --- |
| `index.html`, `app.js`, `app.css` | Shell, hash router (`#/`, `#/hola`, `#/biblioteca`, `#/llegir/<id>[/lliure]`, `#/escriure`, `#/jocs[/troba\|/parelles]`, `#/parlar[/<id>]`, `#/ajustos`); each screen module exports `munta(el, params)` → cleanup |
| `sw.js`, `manifest.webmanifest`, `icones/` | Versioned shell: `app.js` asks `/api/movil/versio` on every opening and registers `sw.js?v=<hash>`; each version caches every file of the app (cache-first, no round trips through the tunnel), a new hash reloads the page onto it. Covers stale-while-revalidate, `/api` never cached. Nothing to bump by hand; the version shows in Ajustos |
| `nucli/ajustos.js` | Settings in `localStorage` key `saltacontes.movil` (own key, not the web's), `aplica()` → `html[data-*]`, `magatzem(nom)` for small stores (written pages, bookmarks) |
| `nucli/api.js` | `api()`, `apiCau()`, TTS `digues()` (WebAudio first: iPhones refuse a late `<audio>.play()`), `grava()` (MediaRecorder + level), `transcriu()`, `serveis()` from `/api/estat`, `avisaMicro()`, `motiuOida()` |
| `nucli/avis.js` | `avisa(text)`: the visible notice at the top. Every failure is shown, never only spoken (with the voice down, speech is silence) |
| `nucli/ui.js` | `h()` element builder, icons, `barra()`, `full()` bottom sheet, spoken `guia()` |
| `nucli/lletra.js` | Photo of a written page → cleaned canvas (orientation, size, background, contrast). `llegeix()` posts it to `/api/escriure/foto` (Tesseract on the server, in memory; ALIA fixes reading errors) and the child checks the text |
| `motor/`, `fonts/` | **Frozen copy** of the web's engine, styles, character, sounds and fonts, paths rewritten to `/movil/`. Re-copy on purpose, never import from `frontend/` |
| `pantalles/*.js` | One file per screen: `inici` (two doors), `hola` (first run), `biblioteca`, `llegir`, `escriure` (+ photo), `jocs`, `parlar`, `ajustos` |

## Layout rules
Targets ≥ 44 px (main ones 56-90 px), no horizontal scroll, no text clamped or cut, portrait and landscape. Check with
`python scripts/movil_captures.py` (Chromium; 360/375/390/430 px, big text, dark, landscape): it exits 1 on any cut.
`python scripts/check_movil_botons.py --https` taps every button of every screen over TLS on a made-up public host
(like the cloudflared tunnel) and exits 1 on a dead button, a JS error or an HTTP error.
