# frontend/ — web pages (HTML/CSS/JS, no build)

Served by the backend: `/` → `inici/index.html` (the home with two doors); `/static/*` → this folder. Plain ES modules, no npm, no bundler;
vendor any library into the folder that uses it (the demo must work without CDNs). Reply shapes: `docs/API.md`.

## Files
| Path | What |
| --- | --- |
| `inici/` | Home at `/` (`docs/disseny-app.md` §4): greeting (`salutacions.js`, by date/visits/hour, `saltacontes.visita`) and two paper doors, Llegir → `llegir/biblioteca.html`, Escriure → `escriure/index.html`; the boy runs between them (← → A D, focus, swipe) and goes in (↑ Enter Space, click, tap) with the iris |
| `index.html` + `inici.js` | Old home at `/static/index.html`: nickname, class code, home language, accent and drawing style form + menu (Jocs, Parlar, Mestres, Famílies); kept until `configuracio/` takes the form |
| `comu/classroom.js` | Google Classroom share links (no OAuth): `enllacClassroom`, `botoClassroom(opts or () => opts, label)`, `botoLliura`, `enllacSaltacontes(path, params)`, `demanaNom()` (nickname prompt for `?classe=` arrivals); `api.js` stores a `?classe=` from any shared link |
| `comu/api.js` | `$`, `api(path, {json|form})` → `{ok, status, data, error}`, `perfil()`, `estat(el)`, `veu(text, accent?)` (Matxa `<audio>` or null), `digues(text, accent?)`, `mantenPerGravar(button, onAudio(blob, ms), onError, onProgres, { alterna: true })` (Space/tap toggles, hold to release, Escape cancels, 120 s limit) |
| `comu/so.js` | Sound (#132): `so(nom)` synthesised effects, `SO_ACCIO` (action → sound), `reprodueix(audio)` (Matxa), `posaSo/soActiu` (on/off in localStorage), `flux()` (for recording). Voice and effects each have a gain under the master one, set live from the settings (`volumVeu`, `volumEfectes`, `so`) |
| `comu/gravacio.js` | `gravaConte(pagines, {escenari, veu, dibuixa, progres})`: replays a tale and records it as a video in the browser |
| `comu/escena.js` | 2D engine entry: `await pinta(stage, escena)` (`contracts/escena.md`). Keeps the stage between sentences, plans relations, picks the style (`?estil=`) |
| `comu/motor/motor.js`, `comu/motor/estils/*.js` | The engine (springs, rigs, one method per action) and the style packs (`drac_pintat` default, `dibuixat`, `paper`, `plastilina`, `ombres`). Skills: `animacio-escenes` + `animacio-principis-disney` + `estil-*` |
| `comu/dibuixos.js` | `dibuix(paraula)` → `<svg>` of a vocabulary word (`backend/app/data/vocabulari.json`): characters and castle/school from the active style pack (else `drac_pintat`), sea/beach as a framed piece of its landscape, emotions, things and the rest drawn there in the default palette. Used by the Jocs memory cards; `tests/test_dibuixos.py` checks every word has one |
| `comu/sprites.json` | Emoji of every catalogue id: last-resort puppet/prop (`dibuixat` draws every id and other styles borrow it); must cover `backend/app/data/cataleg.json` (tested) |
| `comu/comu.css` | Storybook palette, buttons, reading text, stage and emotion faces |
| `comu/marca.css`, `comu/fonts/` | Redesign brand: vendored Andika (text) + Bagel Fat One (titles), golden-angle palette tokens and φ type scale (how it is built: comment at the top) |
| `comu/paper.css`, `comu/tema.js` | Paper redesign (`docs/disseny-app.md`): light/dark tokens, fibre texture, cut-out shadows, header, menus, bubbles, iris, reduced-motion rules. `tema.js` is a classic `<head>` script that applies the settings to `<html data-*>` before the first paint and adds the reading ruler (`.regla`) to every paper page |
| `comu/ajustos.js` | Settings store (localStorage only): `llegeix`, `ajust(k)`, `desa(k, v)`, `restableix(seccio)`, `escolta(fn)`, `esFosc`, `movimentReduit`, `ambPersonatge`, `ambCelebracions`, `esborraTot` |
| `comu/personatge.js` | The Saltacontes boy (SVG rig, springs, one rAF loop): `crearPersonatge(el, {mida, mirant, x, y})` → `camina/corre/gira/empeny/celebra/reacciona/parla/salta/entra/surt/sosté/mira/miraEndavant/repos/posa/mesura/estat/destrueix`; `capSVG(avatar)` (head for the avatar); `rellotgeDeProves` (review only). Review page `galeria/personatge.html` |
| `comu/transicio.js` | Iris between pages: `surt(url, {x, y | element, personatge})`, `arriba(origen)` (focus h1 + announce), `enllacos()` for `a[data-iris]` |
| `comu/llibre.js`, `comu/llibre.css` | The open book shared by the reader and the writer: `muntaLlibre(el, {portada, etiqueta, onPassa, onMida})` → `{paginaEsquerra, paginaDreta, centre, creixDes(rect), obre(), passa(dir, canvia), permet({enrere, endavant}), progres(0..1), geometria(), unaPagina(), obert(), alObrir(fn)}`. Closed cover, 3D cover opening and curled page turns (fade with reduced motion), ribbon, corners, arrows, ←/→ and swipe; one page on phones in portrait. API documented at the top of `llibre.js` |
| `comu/capcalera.js`, `comu/anuncia.js` | Shared header (back arrow, logo, centre slot, home-language menu with endonyms, avatar + profile menu, `desplegable()` keyboard menus); `anuncia(text)` screen-reader live region |
| `configuracio/` | Settings (paper): divider tabs (chips on a phone), accent-insensitive search (`/`), every setting of `comu/ajustos.js` as a real control built from the `AJUSTOS` table, live preview, «Restableix» per section, privacy texts + erase dialog, help (`#ajuda`) and credits. Values each key takes: `docs/disseny-app.md` §5 |
| `benvinguda/` | Landing: tilted wall of tale covers (`mur.json`: covers with a real illustrated source) under the indigo night, class code → login |
| `entrar/` | Login: night side with fanned covers, paper side with the student sign-in (nickname + class code); «Entra com a docent» (`#docent`) swaps to the teacher sign-in (e-mail/user + password, forgotten password, Google: no server accounts yet, opens `mestre/`, never stores the password), MGTV footer |
| `galeria/` | Review pages (not a feature): `index.html` plays the demo tale and every action in any style; `cataleg.html` shows every character and place still |
| `llegir/` `escriure/` `jocs/` `mestre/` `parlar/` `familia/` | One page per feature: `index.html` + `<feature>.js` |
| `llegir/seguiment.js`, `llegir/guia.js` | Live reading: confirmed state (colours, cursor, from ASR only) and the provisional blue guide (fill + next-word hint, never a classification) |
| `llegir/index.html`, `llegir.js`, `llegir.css` | Reader (`docs/disseny-app.md` §4): the tale in `comu/llibre.js`, scene on the left page, text + round mic on the right, live tracking through `comu/seguiment.js`, word hint bubble, practice slip, Al meu aire, bookmark in `localStorage["saltacontes.marcador"]`, back cover |
| `escriure/index.html`, `escriure.js`, `escriure.css` | Writer (`docs/disseny-app.md` §4): the same book; scene on the left page, ruled sheet (textarea + mirror layer for `no_entes` words with a suggestion bubble) and the round «Fes-ho moure» on the right; pages (`?pagina=` links), «He acabat» slip with video, Classroom hand-in and sound |
| `llegir/biblioteca.*` | Library (paper page, `docs/disseny-app.md` §4): mode toggle 🎤 En veu alta / 📖 Al meu aire (`ajustos.mode`), «De la mestra» carousel (assigned tales open in the teacher's `mode_assignat`), shelves of 12 per page (`?pagina=`), filter `<dialog>`, unfolding search, the boy on a ledge who jumps into the chosen cover; stores `sessionStorage["saltacontes.portada"]` `{id, rect, src}` for the reader and opens `llegir/index.html?conte=<id>[&lliure=1]` |
| `mestre/` | Espai del mestre (brand of `entrar/`): classes in `localStorage.mestre_classes`, tabs Resum / Tasques (homework: tale + group + due date, done child by child, published to Classroom with its due date or shared) / Alumnes (roster, groups with a by-level suggestion, alerts, sortable table, CSV) / Contes assignats (with the reading mode per tale: En veu alta / Al meu aire) / Classroom, and a child's file (evolution chart, tales, words, next step, NA/AS/AN/AE assessment). Cards stack under 900 px; print CSS prints the open panel |

## Rules
- **No inline scripts** (CSP in `backend/app/core/security.py`): JS in `.js` files; inline `style` is fine. A page that
  needs an external host adds it to `CSP` in the same PR.
- All UI text in Catalan, for children: short, warm, never a red ✗ or a score shown to the child. Missed words are amber.
- Usable without sound and without microphone (typed mode in Llegir). Set text with `textContent`, never `innerHTML`
  with data.
- The AINA key never reaches the browser: pages only call our `/api/*`. No analytics, no third-party requests.
