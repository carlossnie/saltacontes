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
| `transicio(escena, canvia)` | optional, async | Owns the change of set (an iris, a wipe, a page turn). Call `canvia()` once, while the old place is hidden, to draw the new one; resolve when the new place is fully shown. Never a blank frame. Skipped with reduced motion (the engine cross-fades) |
| `pausa` | number, optional | Seconds held after each action group, so each action reads on its own (0.2–0.3 s) |
| `remat(escena, actors)` | optional | The sentence's payoff, called once after the last action with the named actors (a ring of light, a few motes). Cheap, non-blocking, nothing with reduced motion |

## Optional rig extras the engine animates

A pack may draw these; the engine drives them when present and ignores them otherwise, so other packs need nothing.
Legs follow a stance/swing step cycle whose stride is measured from the hip height, so planted feet never slide (bipeds alternate, quadrupeds need `pota-e2`/`pota-d2`). Give each new part a spring in the pack's `molles`.

| Part / class | Where | What the engine does |
| --- | --- | --- |
| `pota-e2`, `pota-d2` | Far legs of a quadruped or dragon, own `data-pivot` at the hip/shoulder | A four-beat walk (hind, fore, other hind, other fore) and a diagonal trot when running; trailing in flight |
| `<leg>-baix` (`pota-e-baix`, `pota-d-baix`, `pota-e2-baix`, `pota-d2-baix`) | A child group of its leg, `data-pivot` at the knee | Folds the knee in the swing and gives a little as the weight lands, folded in flight and in a hop. Paint the shin before the thigh inside the leg so the knee shows no seam |
| `braç-e-baix`, `braç-d-baix` | A child group of its arm, `data-pivot` at the elbow | Elbow bends as the arm swings forward, held high when running |
| `testa` | A child group of `cap` (a long neck's head), `data-pivot` where the head meets the neck | Counters the neck's swing, so the head stays steady and level |
| `cua-punta` | A child group of `cua`, `data-pivot` at the joint | Lags the tail's own motion: a whip instead of a stiff stick |
| `cabell`, `cabell2` | Children of `cap` (pigtails, ponytail, ears that flop) | Swing with the head's motion and bounce with the body |
| `.nina` | Inside a `data-ull` group, around the pupil and glint | Slides with the gaze (`mira`), so eyes look where the character looks |
| `.heroi` | One group around the place's hero object inside `fons(lloc)` | Scaled about its base to the shared building size (castle ×1.35, house ×1.35, school ×1.2), so buildings dwarf people in every style; relations (`cim`, `amplada`) follow the scaled size. Keep drawing at the usual coordinates |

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
