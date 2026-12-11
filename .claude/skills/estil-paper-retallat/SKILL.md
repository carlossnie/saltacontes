---
name: estil-paper-retallat
description: The «Paper retallat» visual style for Saltacontes' in-app scene animations — cut construction paper and collage like a pop-up book, with flat saturated colours, white torn edges, soft drop shadows between paper layers, brass split pins at the joints and stop-motion timing. Use when drawing or animating characters, places or effects in this style inside the web app (frontend scene engine), or when someone asks for a paper, collage, cut-out, craft, pop-up or stop-motion look for the lessons. Load animacio-escenes too: it owns the engine, the motion and the style-pack contract.
---

# Estil «Paper retallat»: cut paper and pop-up

Characters and sets look cut from coloured card and pinned together, moved by hand between photos. Bright, bold,
very readable on a classroom projector. The pack: `frontend/comu/motor/estils/paper.js` (review it at
`/static/galeria/index.html?estil=paper&moviment=ple`).

## The look

- **Flat saturated card**, no outlines: teal `#2A9D8F`/`#1F7A70`, mostassa `#E9C46A`, coral `#E76F51`, marina
  `#264653`, rosa `#F4A6B8`, sky `#CDE7EE`, greens `#8AB17D`/`#5E8C55`, wall `#F2DDBB`.
- **Torn white core**: under every coloured piece, a slightly bigger off-white piece (`#FFF8EA`) peeks out, like the
  white inside of torn card. For ellipses, cut both as jittered polygons (seeded, so every render cuts the same);
  for any path, a wide off-white stroke under the fill.
- **Layer shadows**: one soft drop shadow per paper group (`feDropShadow dx 3 dy 5 σ 2.2, opacity .28`) gives the
  depth between layers.
- **Split pins** at the joints (`#C9A227` with a light dot): they tell the eye "this part rotates here".
- **Paper texture**: a static fibre noise over the whole stage (`::after`, `mix-blend-mode: multiply`): free, it
  never moves.

```js
const tros = (cx, cy, rx, ry, fill, seed) => /* white jittered polygon (+3 px) + coloured jittered polygon */;
const retall = (d, fill, edge = 5) => `<path d="${d}" fill="#FFF8EA" stroke="#FFF8EA" stroke-width="${edge}"/><path d="${d}" fill="${fill}"/>`;
```

## Shape language

Simple geometric cuts: circles, ovals, leaf shapes, zigzags (the sun's rays are a star polygon), straight-edged
buildings. Faces are pieces glued on: white eye disc + dark pupil disc, a pink oval cheek, a dark paper mouth. Fewer
details than the drawn style; bigger, bolder shapes.

## Motion flavour

- **Stop-motion at 12 drawings per second** (`passos: 12`): the simulation stays smooth, the drawing updates on a
  12 Hz grid. That stepping is the style; do not "fix" it.
- Joints rotate around the pins; squash is subtle (card does not stretch much): body springs f 2.8 ζ 0.42.
- **Pop-up entrances**: new characters and the place's hero object rise from the fold (scale Y 0 → 1 with a bouncy
  spring, from the baseline) like a pop-up book page. Place changes slide in like a new layer of card.
- Effects: paper confetti (`espurna`: small coloured paper ovals), paper «z» and ♪ cut-outs, a paper speech bubble.

## Places

Layered card: sky colour, a paper sun with zigzag rays, paper clouds (three white ovals), two hill layers, trees as
a trunk strip + two green circles, the hero object, a dark green ground strip. Each layer group gets the shadow
filter, so depth comes for free.

## Performance

Drop shadows on moving groups re-rasterise each drawn frame; with 12 drawings/s the cost is lower than in smooth
styles. Keep the filter per part group (6–7 per character), not per shape. The texture overlay is pure CSS.

## Pitfalls

- Outlines: none; the white core and the shadow do that job.
- Random jitter at draw time (non-seeded) makes the paper "re-cut" every frame: always seed.
- Too many tiny pieces look busy on a projector; keep pieces ≥ 12 px at the stage's display size.
