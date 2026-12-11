# Style packs: the contract between the engine and a look

A style pack is one ES module exporting an object. The engine never draws; the pack never moves things (except its
own `tick` decorations). The four packs in `frontend/comu/motor/estils/*.js` implement it; `/static/galeria/` plays them.

## Fields

| Field | Type | Meaning |
| --- | --- | --- |
| `id`, `nom` | string | `id` for code and CSS (`.estil-<id>` on the stage); `nom` in Catalan for a picker |
| `css` | string | Injected once as a `<style>` (allowed by the CSP): stage background, paper/clay/fabric overlay via `::after`, overlay divs |
| `defs` | SVG string | Gradients, patterns, filters (ids prefixed with the style id: `pap-ombra`, `pl-verd`, `omb-tela`) |
| `fons(lloc)` | → SVG string | Background of a place: sky, far, middle, ground. Static: draw once per place change |
| `davant(lloc)` | → SVG string, optional | Foreground pieces that can hide actors (door frame, cave mouth, waves) |
| `personatges`, `llocs` | object of drawing functions, array of ids | What the style draws; the engine uses a fallback puppet/prop for the rest |
| `personatge(id)` | → SVG string | The rig: parts as `<g data-part="…" data-pivot="x y">`, eyes as `<g data-ull="cx cy">`, mouths as `<g class="boca boca-<emocio>">` for neutre and the six emotions (the prototype packs draw neutre, content, trist and sorpres so far; enfadat, espantat and cansat are still to draw, plus their rules in `estil-base.css`). Origin at the feet, facing right |
| `espurna(i)` | → SVG string | One particle of a celebration burst (star, paper confetti, clay ball, spark of light) |
| `molles` | `{part: {f, z}}` | Spring tuning per part and for `cos` (squash) |
| `passos` | number | 0 = draw every frame; 12 or 15 = stop-motion drawing rate |
| `centre` | number | Body-centre height for the lean pivot (default 85 at scale 1) |
| `prepara(escena)` | optional | Once per stage: layer filters, extra overlay divs, rod layer |
| `tick(escena)` | optional | Every drawn frame: switch boil filters, hand jitter, rods, flicker. Must be cheap: attribute writes, opacity, no layout reads |
| `onEmocio(escena, nom)` | optional | Style-specific emotion feedback (light colour in the shadow theatre) |

## Rules

- **Same rig, same pivots, every style.** Parts, pivots and eye centres follow the archetype tables in
  [accions.md](accions.md) so one action works in every style. A style may add decorative children inside a part,
  never new animated parts the engine does not know.
- **Every catalogue id is drawable in every style** (12 characters, 11 places). Add a test like the one for
  `sprites.json` that loads each pack and checks `personatge(id)` and `fons(lloc)` return something for every id.
- **Faces through CSS**: the engine sets `data-emocio`; the pack draws all mouth variants; one shared rule shows the
  right one (`.actor[data-emocio="content"] .boca-content { display: inline }`).
- **No randomness at draw time** that changes between renders: jitter shapes with a seeded hash, so every render cuts
  the same paper.
- **Paint cost**: a filter on a moving group is re-rasterised every frame it moves. Prefer: one filter on the actor
  layer over one per part; static filters on static layers; filter *switching* (boil) a few times a second;
  gradients instead of lighting filters; textures as CSS overlays (`mix-blend-mode: multiply`) that never move.
- **Kid appeal checklist** for any new drawing: big head (≈ ⅓–½ of the height), big eyes low on the face with a
  glint, round shapes, one clear silhouette per pose, a limited palette with strong value contrast between character
  and background, warm cheeks, no sharp teeth, inclusive skin tones and hair across `nena`, `nen`, `princesa`,
  `cavaller`, `bruixa`.
- **Catalan** for `nom` and any visible text. No third-party characters or look-alikes.

## Adding a fifth style

1. Copy the closest `estil-*` skill folder; rename `id`, prefixes and `nom`.
2. Draw the drac, the nena and the castell first, register the pack in `ESTILS` (`frontend/comu/escena.js`), run
   `/static/galeria/index.html?estil=<id>&moviment=ple`, step to the key moments and look; then the other ids.
3. Write its `SKILL.md` like the others: look, construction, motion flavour, places, effects, performance, pitfalls.
4. Add it to the table in `animacio-escenes/SKILL.md` and to the style list of the app.
