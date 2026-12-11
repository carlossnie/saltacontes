# The map video: storyboard, visual system and map recipe

Written for the team's previous idea (a map of Catalonia that answered in the accent of the area, plus a verifier of claims). Keep it as the recipe for any video that uses the map; its storyboard is an example of the method, not the current story (`docs/idea.md`).

## Storyboard (60 s, 100 BPM, 25 bars of 72 frames)

Each scene names the one picture that carries it. Text on screen is in Catalan, in `copy.ts`.

| Bars | Scene | Picture | Words on screen |
| --- | --- | --- | --- |
| 0–2 | **Hook** | The 947 municipalities appear one after another, staggered outward from the centre, until Catalonia is whole. A counter runs to 947 | «947 municipis. Totes les xifres oficials hi són.» then, in red, «Però ningú no les troba quan les necessita.» |
| 3–5 | **The question** | A voice bubble with a live waveform over the map: «Quant costa el lloguer a Tremp?» — `lloguer` is an average (€/mes), so it compares fairly; `atur` is a count and does not (Tremp 211,5 vs Catalunya 325.084) | The question only |
| 5–7 | **The flight** | The camera flies from all of Catalonia to Tremp: ease-in-out over about 45 frames, a slight zoom-out first. The comarca fills pink and the municipality fills red, with its name beside it | «Tremp» · «Pallars Jussà» |
| 7–10 | **The answer** | A card docks on the right: the big figure counts up, then three bars grow (municipality · comarca · Catalunya, same indicator, same scale: in the 2025 snapshot Tremp 411,7 · Pallars Jussà 403,5 · Catalunya 860,7 €/mes), then the source line | The figure, three short labels, `Font: Idescat, EMEX · <any>` |
| 10–12 | **The accent** | Zoom out: the comarques fill by Matxa voice zone (`backend/app/data/accents.json`), four soft tones. A waveform plays the answer with Lleida's accent | «Respon amb l'accent de la zona.» · «Veu nord-occidental» |
| 12–18 | **The verifier** | A short transcript card (invented, labelled) on the left. Each claim with a figure is highlighted in turn and a dot flies from it to its municipality, opening into a verdict card: ✓ `Coincideix`, ✗ `Difereix` (with the official figure and year), ? `No verificable` (a promise) | «Text inventat per a la demo» · the three verdicts |
| 18–21 | **The real product** | The real `frontend/mapa/` screen, captured and framed in a plain browser frame, doing the same thing in a few seconds | None beyond the product's own UI |
| 21–23 | **Made with Aina** | A clean horizontal flow: Veu/Text → Whisper (escolta) → Salamandra (entén) → codi + dades oficials (calcula) → Matxa (parla) | «La IA entén i parla. Les xifres surten de les dades.» |
| 23–25 | **Close** | The camera pulls back to the opening view, now with the verdict dots; the name, the motto, and the black team block bottom-right | Name, motto (e.g. «Cada xifra, amb la seva font.»), «EQUIP 15 · AinaHack 2026» |

Two text-only moments at most: the second hook line and the name. Every other scene has the map or the product in frame.

## Visual system

**Grid.**
- 1920 × 1080 with 120 px outer margins and a 12-column grid (gutter 24 px).
- The map lives in columns 1–8 when a card is open, and full width otherwise.
- Cards dock in columns 9–12, always at the same top (240 px).
- The section header (red bar + red title) stays at the top left, as in `TeaserAina`.

**Type scale** (Roboto, px at 1080p):

| Use | Size | Weight |
| --- | --- | --- |
| Statement | 120 | 900 |
| Big figure | 140 | 900, red |
| Headline | 64 | 900 |
| Card title | 40 | 500 |
| Body | 32 | 400 |
| Label | 24 | 500 |
| Source | 18 | 400, grey `#6B6B6B` |

Numbers use `fontVariantNumeric: 'tabular-nums'` so counters do not jitter.

**Map style.**

| Element | Fill | Stroke |
| --- | --- | --- |
| Municipalities | `#EDEDED` | white, 0.6 px |
| Comarca borders | — | `#CFCFCF`, 1.2 px |
| Selected comarca | pink `#FBDEE0` | — |
| Selected municipality | red `#E62927` | — |
| Data fills (choropleth) | one sequential ramp from pink to red, 5 steps, with its legend | — |

A municipality's name sits beside it in 24/500, joined by a 2 px leader line when it would cover the shape.

**Cards.**
- White, 12 px corners, one shadow (`0 16px 40px rgba(0,0,0,.10)`), and a 6 px coloured left edge only when it carries a verdict.
- One card on screen at a time.

**Bars.** Same scale for the three; the municipality's bar is red and the others grey; value at the end of each bar; they grow from the baseline in 18 frames with a 4-frame stagger.

**Camera.**
- One curve for every move: ease-in-out `bezier(0.65, 0, 0.35, 1)`, 36–48 frames.
- The zoom is interpolated in log space, so it does not rush at the end.
- Hold at least one beat (18 frames) after landing before anything new appears.

**Verdicts.** Green `#2E7D32` ✓ `Coincideix`, red ✗ `Difereix`, amber `#F9A825` ? `No verificable`: the product's colours (`frontend/mapa/mapa.css`), always with the icon.

## Map recipe (Remotion)

Implemented: `video/scripts/geo.py`, `video/src/mapa/Mapa.tsx` and `video/src/fx/camera.ts`. What follows explains how they work.

**Data.**
- `frontend/mapa/data/municipis.geojson`: 947 municipalities, with `codi_ine`, `nom` and `codi_comarca` in WGS84 lon/lat.
- `frontend/mapa/data/comarques.geojson`: 43 comarques.
- Figures: `backend/app/data/emex/<codi_ine>.json`. Each indicator has `valor`, `any`, `comarca`, `catalunya`, `url` and `unitat_emex`.

**Projection.** Precompute the projection once with a small script, for example `video/scripts/geo.py`, and do not do it in every frame:
1. Project with an equirectangular projection corrected for latitude. At the scale of Catalonia it looks right:
   `x = (lon − 1.5) · cos(41.7°) · k`, `y = −(lat − 41.7) · k`.
2. Round to 1 decimal.
3. Write `video/src/mapa/geo.json` with, for each municipality, its SVG path `d`, its centroid and its comarca code; and for each comarca, its outline path.

Copy the figures the video uses into `video/src/mapa/dades.json` with the same script, so the numbers come from the snapshot and the video does not import from `backend/`.

**Drawing.**
- One `<svg>` holds all 947 `<path>`s, plus the comarca outlines on top.
- A single `<g transform>` is the camera: `translate(W/2, H/2) scale(z) translate(−cx, −cy)`.
- Interpolate `cx`, `cy` between keyframes with the camera curve. Interpolate `log(z)`, not `z`.
- Divide stroke widths by `z` (or use `vector-effect: non-scaling-stroke`) so the borders keep the same weight at any zoom.

**Draw-on hook.** Give each municipality a delay proportional to its centroid's distance from the centre (with a little random jitter from a fixed seed), and fade and scale each from 0.9 over 8 frames. The whole map completes in about 2 s.

**Performance.**
- 947 paths per frame is fine.
- Memoise the path list (`useMemo`) and change only `fill` and `opacity` per frame.
- Render with `--concurrency=1` on this laptop.

**Captured product.**
- Record `frontend/mapa/` with Playwright `recordVideo` at 1920 × 1080, scripted so it can be re-shot after a UI change.
- Place it with `<OffthreadVideo>` inside a plain, neutral browser frame with no real browser brand or address bar.
- Mark it `Demo` if the page could be taken for an official site.
