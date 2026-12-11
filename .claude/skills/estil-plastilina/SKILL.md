---
name: estil-plastilina
description: The «Plastilina» visual style for Saltacontes' in-app scene animations — soft modelling clay like a claymation for small children, with chunky rounded forms, light baked into radial gradients, wet highlights, no outlines, jelly springs and stop-motion with a hand-moved jitter. Use when drawing or animating characters, places or effects in this style inside the web app (frontend scene engine), or when someone asks for a clay, claymation, plasticine, toy-like, squishy or 3D-ish soft look for the lessons, especially for the youngest readers. Load animacio-escenes too: it owns the engine, the motion and the style-pack contract.
---

# Estil «Plastilina»: soft clay

Everything looks modelled from coloured clay and photographed frame by frame: round, squishy, toy-like. The most
appealing style for the youngest readers. The pack: `frontend/comu/motor/estils/plastilina.js` (review it at
`/static/galeria/index.html?estil=plastilina&moviment=ple`).

## The look

- **Light from the top-left, baked in**: every colour is a radial gradient (light `stop 0` → base at 55 % → dark rim
  at 100 %, centre at 36 %/30 %). One gradient per colour in `defs` (`pl-verd`, `pl-groc`, …). No lighting filters.
- **No outlines**: a 2.5 px rim in the colour's dark shade, so lumps stay separate.
- **Wet highlight**: a white ellipse at 42 % opacity, blurred (`feGaussianBlur σ 2.2`), up-left on each big lump.
  Not on large flat areas (hills): there it reads as a stray white blob.
- **Chunky proportions**: thicker forms than the other styles, huge eyes (white ball + big pupil + glint), belly as a
  separate yellow lump, spikes and horns as little balls.
- **Clay palette** (light, base, dark): lime `#B6E27A/#7CC242/#4E8A22`, yellow, orange, pink, lilac, sky blue,
  brown, and a warm white for clouds. Sky is a soft vertical gradient; a fine noise overlay (`multiply`, CSS) gives
  the fingerprint texture.
- **Soft contact shadow**: one `feDropShadow dy 8 σ 6` on the actors layer and on the hero object.

```js
const fang = (d, c) => `<path d="${d}" fill="url(#pl-${c})" stroke="${dark[c]}" stroke-width="2.5"/>` + highlight;
const bola = (cx, cy, rx, ry, c) => fang(ellipse(cx, cy, rx, ry), c, {highlight up-left});
```

## Motion flavour

- **Jelly**: body springs f 2.3 ζ 0.24 (wobbles 2–3 times), parts ζ 0.32–0.38. Landings and stops jiggle the whole
  lump; this is the style's joy.
- **Stop-motion at 15 drawings per second** (`passos: 15`) plus a **hand-moved jitter**: on each new drawing the
  actors layer shifts by up to ±0.9 px (seeded by the drawing index). Without the jitter it looks like vector art
  stepping; with too much (> 1.5 px) it looks shaky.
- Squash more than the other styles (clay deforms): jump crouch 0.75, landing impulse −8.
- Effects: little clay balls as confetti, a clay «z», tears as blue clay drops.

## Places

Soft clay landscape: gradient sky, a clay sun ball, clouds made of three white balls, hills as big green lumps
(no highlight), round trees, pastel buildings (pink walls, lilac towers, orange cone roofs, yellow window balls),
small flower balls on the ground.

## Performance

Gradients are cheap; the blurred highlights are static inside parts (re-rasterised with the part, small). The drop
shadow on the moving actors layer is the main cost; at 15 drawings/s it is paid 15 times a second, not 60.

## Pitfalls

- Highlights on large flat areas, or highlights not consistent with the top-left light.
- Pure black pupils are fine; pure black rims are not (use the colour's dark shade).
- Jelly ζ below 0.2: the character never stops wobbling and the next action starts on a wobble.
