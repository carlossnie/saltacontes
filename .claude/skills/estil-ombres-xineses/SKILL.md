---
name: estil-ombres-xineses
description: The «Ombres xineses» visual style for Saltacontes' in-app scene animations — a shadow-puppet theatre with dark silhouettes on a glowing backlit screen, cut-out lace details the light shines through, visible control rods, pendulum-like limbs, a candle flicker and the light's colour carrying the emotion. Use when drawing or animating characters, places or effects in this style inside the web app (frontend scene engine), or when someone asks for shadow puppets, silhouettes, theatre, a magical or dramatic look, or a style that works in a dim classroom on the digital whiteboard. Load animacio-escenes too: it owns the engine, the motion and the style-pack contract.
---

# Estil «Ombres xineses»: shadow-puppet theatre

The scene is a backlit cloth screen; characters are flat puppets held on rods. Dramatic and magical, perfect for
reading together on the whiteboard, and inclusive by design: silhouettes have no skin tone. The pack: `frontend/comu/motor/estils/ombres.js`
(review it at `/static/galeria/index.html?estil=ombres&moviment=ple`).

## The look

- **The screen**: a radial gradient of light — warm white `#FFF1C9` at the centre, through amber `#FFC873` and orange
  `#F08A3C`, to a dark red-brown `#3B1810` at the corners — with a faint fabric weave overlay (two repeating linear
  gradients, `multiply`).
- **Silhouettes** in one near-black `#1A120D`, slightly soft (`feGaussianBlur σ 0.7` on the actors layer): puppets
  touch the screen, so they are almost sharp.
- **Holes**: details are cut out and the light shows through (`#FFD98E`): eyes, a lace pattern in the wings, belly
  decoration, mouth slits, windows and the castle door. This is where the craft shows: decorate with holes, never
  with colour.
- **Depth = distance from the screen**: far scenery blurred (`σ 5`) and faded (opacity .38), middle scenery slightly
  blurred (`σ 1.2`), actors sharp.
- **Rods**: thin dark lines from below the screen to two control points on each puppet (body and head), redrawn in
  `tick` from the actor's position. They are part of the charm; do not hide them.

```js
const s = (d) => `<path d="${d}" fill="#1A120D"/>`;          // silhouette
const forat = (d) => `<path d="${d}" fill="#FFD98E" opacity=".9"/>`; // a cut-out the light shines through
```

## Motion flavour

- **Fluid, no stepping** (`passos: 0`): a shadow play is smooth; the charm is the swing.
- **Pendulum limbs**: low damping on parts (tail f 1.5 ζ 0.2, legs 2/0.22, wings 2.2/0.25, head 1.8/0.28): they hang
  and swing after every move, as real rod puppets do. Body ζ 0.5.
- **Candle flicker**: an overlay with a soft radial glow whose *opacity* follows two slow sines plus a faster one
  (opacity is compositor-cheap; never animate a CSS `filter` on the stage).
- **Emotion = light colour**: an overlay tinted per emotion with a 1.2 s transition: content warm gold, trist blue,
  sorpres pink, espantat violet, enfadat red, cansat dim. Faces still change (slit mouths), but the light tells it
  from across the classroom.
- Effects: sparks of light (four-point stars in light colours) instead of confetti; «z» and ♪ as cut-out shapes.
- Place changes: the light dims to dark (0.4 s), the scenery swaps, the light comes back: like a stagehand changing
  the set.

## Places

Silhouette scenery: far hills (blurred), one tree with leaf holes, the hero object with holes for door and windows
(castle, house, boat), a ground strip. Keep scenery low on the screen (below ~45 % height) so the light has room
and the puppets stand out against the brightest part.

## Performance

Cheapest style: flat fills, one small blur on the actors layer, static blurs on static scenery, rods as a few `<line>`
writes per frame, flicker as one opacity write. Good for old whiteboard PCs.

## Pitfalls

- Colour on the silhouettes: breaks the theatre. Colour lives only in the light and in the holes.
- Too much blur on the actors (σ > 1.2): they look out of focus instead of "on the screen".
- Rods attached to points that do not move with the puppet (or not redrawn every frame): they detach and look broken.
- A full-black background: the screen must glow; dark only at the far corners.
