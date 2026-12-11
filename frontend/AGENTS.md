# frontend/ — web pages (HTML/CSS/JS, no build)

Served by the backend: `/` → `index.html` (menu); `/static/*` → this folder. Plain ES modules, no npm, no bundler;
vendor any library into the folder that uses it (the demo must work without CDNs). Reply shapes: `docs/API.md`.

## Files
| Path | What |
| --- | --- |
| `index.html` + `inici.js` | Home: nickname, class code, home language (localStorage), menu |
| `comu/api.js` | `$`, `api(path, {json|form})` → `{ok, status, data, error}`, `perfil()`, `estat(el)`, `digues(text)` (Matxa), `mantenPerGravar(button, onAudio(blob, ms))` |
| `comu/escena.js` | 2D engine entry: `await pinta(stage, escena)` (`contracts/escena.md`). Keeps the stage between sentences, plans relations, picks the style (`?estil=`) |
| `comu/motor/motor.js`, `comu/motor/estils/*.js` | The engine (springs, rigs, one method per action) and the four style packs (`dibuixat` default, `paper`, `plastilina`, `ombres`). Skills: `animacio-escenes` + `estil-*` |
| `comu/sprites.json` | Emoji of every catalogue id: the fallback puppet/prop for ids a style does not draw yet; must cover `backend/app/data/cataleg.json` (tested) |
| `comu/comu.css` | Storybook palette, buttons, reading text, stage and emotion faces |
| `galeria/` | Review page (not a feature): plays the demo tale and every action in any style |
| `llegir/` `escriure/` `jocs/` `mestre/` | One page per feature: `index.html` + `<feature>.js` |
| `llegir/biblioteca.*` | Library (home's 📖 Llegir): tales with level and pages read, assigned first; opens `llegir/index.html?conte=<id>` |

## Rules
- **No inline scripts** (CSP in `backend/app/core/security.py`): JS in `.js` files; inline `style` is fine. A page that
  needs an external host adds it to `CSP` in the same PR.
- All UI text in Catalan, for children: short, warm, never a red ✗ or a score shown to the child. Missed words are amber.
- Usable without sound and without microphone (typed mode in Llegir). Set text with `textContent`, never `innerHTML`
  with data.
- The AINA key never reaches the browser: pages only call our `/api/*`. No analytics, no third-party requests.
