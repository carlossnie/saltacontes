---
name: estil-conte-dibuixat
description: The «Conte dibuixat» visual style for Saltacontes' in-app scene animations — an ink-and-watercolour picture book on warm paper, with brown-black ink lines slightly off-register from translucent watercolour fills and lines that "boil" like hand-drawn animation. Use when drawing or animating characters, places or effects in this style inside the web app (frontend scene engine), when someone asks for a hand-drawn, storybook, illustrated, watercolour or "like the video" look for the lessons, or when changing frontend/comu style packs for it. Load animacio-escenes too: it owns the engine, the motion and the style-pack contract.
---

# Estil «Conte dibuixat»: ink and watercolour

The default style: a children's picture book that moves. It matches the demo video's look, so the product and the
pitch feel like one thing. The pack: `frontend/comu/motor/estils/dibuixat.js` (review it at
`/static/galeria/index.html?estil=dibuixat&moviment=ple`).

## The look

- **Paper**: cream `#FBF4E4` with a static fibre noise (CSS background, an SVG `feTurbulence` data-URI drawn once).
- **Ink**: warm brown-black `#2B2118`, 4–4.5 px at scale 1, round joins and caps. Never pure black.
- **Watercolour**: translucent fills (`fill-opacity .9`) in a limited gouache palette — tomàquet `#E4572E`, gira-sol
  `#F3B33D`, fulla `#6BAA4B`, cel `#BFDDEE`, rosa `#F2A7B5`, pedra `#E9DCC3` — plus darker versions for the far side
  (back wing, back leg).
- **Off-register**: the ink line is drawn 2.5 px up-left of its fill (`transform="translate(-2.5 -1.5)"`). This one
  trick sells "painted by hand" more than anything else.
- **Boiling line**: three displacement filters (`feTurbulence` + `feDisplacementMap`, scale ≈ 3) swapped 8 times a
  second on the actors and effects layers. The background gets one fixed displacement (hand-drawn, but still).

```js
const forma = (d, fill, sw = 4.5) =>
  `<path d="${d}" fill="${fill}" fill-opacity=".9"/>` +
  `<path d="${d}" fill="none" stroke="#2B2118" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round" transform="translate(-2.5 -1.5)"/>`;
// boil: tick() → e.capa("actors").setAttribute("filter", `url(#dib-boil-${Math.floor(e.t * 8) % 3})`)
```

## Shape language

Round, soft, slightly lumpy shapes (ellipses and smooth Bézier curves); details in thin ink (belly stripes, wing
ribs, brows); cheeks as a pink wash with no outline. Characters: big head, big eye with a glint, small body. Places
are simple and airy so the characters read: a pale sky wash, two hill bands, one or two trees, the place's hero
object (castle, house, boat) in the middle ground.

## Motion flavour

Smooth (no stop-motion stepping, `passos: 0`): the hand-made feel comes from the boil, so the motion can be fully
fluid and springy. Springs: body f 3 ζ 0.38, head 2.8/0.5, tail 2.2/0.4, wings 3.2/0.45. Effects: watercolour stars
(gira-sol/rosa) with ink outline, ink «z», ink ♪, tear drops in cel wash.

## Places

Each place = sky wash + far hills (pale fulla) + middle (place object) + ground band (`#8FBF6A`) with an ink edge.
Keep the horizon at ~80 % of the stage height so the sky has room for flights. Hills must end *into* the ground (no
vertical edges): the prototype's first hills showed a seam where their sides stopped above the ground line.

## Performance

The boil is the cost: a displacement filter on the actors layer is re-rasterised whenever an actor moves (every
frame) and when the filter swaps (8/s). On a slow device: lower the filter region, swap boil 6/s, or boil only the
actor currently acting. Never animate `seed`/`baseFrequency` per frame (reads as jitter and costs more). Keep the
paper texture in CSS, not in the SVG.

## Pitfalls

- Fill and ink exactly aligned looks like vector clip-art; offset them.
- Boil on the reading text or the UI: never (text must be steady).
- Too strong a displacement (scale > 4) looks like a glitch; too fast a swap (every frame) looks like noise.
- Pure white highlights: use `#FFFDF6`.
