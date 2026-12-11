---
name: estil-drac-pintat
description: Visual style pack inspired by Nicola Smith's Aventura con el dragón (StoryWeaver) — crisp pure white storybook paper with one loose organic pistachio watercolour splash behind the actors, energetic wobbly double-sketched black dip-pen ink lines that slightly overshoot corners, and rough hand-shaded coloured-pencil and watercolour fills. Use when creating or styling Saltacontes 2D scenes in a lively Quentin-Blake-like sketchy illustrated book style. Load animacio-principis-disney and animacio-escenes alongside this skill.
---

# Estil «Drac pintat»: Loose Dip-Pen Ink & Single Wash Splash

An energetic, unmistakably hand-drawn modern picture-book look inspired by *Aventura con el dragón*: a sparkling clean white paper page anchored by ONE big organic pale-pistachio watercolour splash behind the action, lively sketchy black dip-pen outlines that wobble and playfully overshoot joints, and loose coloured-pencil / light watercolour shading inside the shapes. Build original Saltacontes characters and places using these visual mechanics; never copy existing book illustrations.

## Palette (Extracted from Reference)

- **Page background:** crisp pure white `#FFFFFF` (at least 40 % open white border around the scene — like an editorial picture-book spot illustration!).
- **Signature background wash:** one soft irregular organic splash in pale pistachio-sage `#E4EFD6` / `#DDECC8` (no outline, slightly uneven watercolour edge).
- **Ink line:** lively dark graphite-black `#231F1E` (`stroke-width: 1.8–2.4 px`, slightly variable feel via subtle displacement).
- **Loose hand-shaded fills:** cool silver-sky blue `#C5DAE4`, bright storybook red `#E2434B`, warm ginger-orange `#D97838`, earthy warm umber `#8F7771`, leaf-teal `#6FB3A3`, soft warm skin/sand tones `#F3C4A4` / `#A87552` — always leaving tiny specks of white paper peeking through!

## The Look (Signature Visual Rules)

- **Wobbly, energetic dip-pen line (with slight corner overshoot):** strokes look swiftly sketched with a fine fountain pen — add a subtle boiling displacement filter (`feDisplacementMap scale="2.2"`, swapped 6–8×/s on actors) AND draw select interior contour lines (armour ribs, wings, castle stones, hair wisps) as quick loose hatch marks.
- **Imperfect fill registration (pencil/wash inside ink):** tint fills with subtle diagonal pencil-hatch `<pattern>` or slightly offset translucent washes (`fill-opacity: 0.85`) so colour stops just shy of or slightly bleeds past the ink line — never tight digital paint-bucket fills!
- **Spot-illustration staging:** instead of filling the stage edge-to-edge with sky and grass boxes, frame the whole scene inside **one big expressive pale-green watercolour blotch** (`#E4EFD6`) floating on clean white `#FFFFFF`, with just a loose sketchy ground line under the characters' feet.

```js
// Loose sketchy ink + slightly offset watercolour wash fill + pale pencil hatch
const dpForma = (d, fill, sw = 2.0) =>
  `<path d="${d}" fill="${fill}" fill-opacity="0.86" transform="translate(1.8 1.2)"/>` +
  `<path d="${d}" fill="none" stroke="#231F1E" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"/>`;
```

## Shape Language, Subject Fidelity & Detail Standard

- **Style defines HOW, never WHAT:** draw every character with rich, unmistakable hand-inked storybook anatomy (for `drac`: expressive snout & nostrils, curved sketchy horns, serrated dorsal spines, veined scalloped dragon wings, cross-hatched belly plates, clawed feet, and a curling spade-tip tail). Adapt the organic background watercolour splash hue to the story's place (`bosc` pistachio `#E4EFD6`, `mar` pale aqua `#D3EEF5`, `castell` warm sand `#F4E7CE`, `nit` soft lavender `#E0DAF2`).
- **Lively hand-inked faces:** dot eyes with sketchy angled eyebrows, tiny nostrils, freckles/scales, and expressive open smiles or drooping sad mouths with quick ink sigh curls.
- **4-layer living environment & FX:** crisp white margin + loose organic watercolour splash + sketchy far treeline + detailed dip-pen tree trunks with branches, loose leafy washes, ferns, spotted toadstools, mossy rocks, and wildflowers + animated fluttering sketched leaves, quick comic motion ticks on jumps, nostril smoke curls, and soft sketchy rain/mist strokes when `trist`.

## Motion Flavour (with `animacio-principis-disney`)

- **Snappy hand-drawn cartoon vitality (`passos: 12` or smooth 60 fps + 8 fps line boil):** brisk, enthusiastic timing that matches the energetic pen strokes!
- **Exaggerated anticipation & joyful poses:** big expressive wind-ups (`sy 0.76`) before leaps, jaunty tilted flight arcs, waving arms/wings held high in celebration, and lively overlapping action on hair tufts, tails, and flags.
- **Sketchy motion accents:** draw quick 2–3-stroke black ink action lines (motion arcs, impact stars, speed ticks) that flash on for 120–200 ms on launch and landing — pure storybook comic joy!

## Performance & Pitfalls

- Keep the pale pistachio background splash static with a fixed gentle rough filter; apply the 3-seed boil filter only to the moving actors layer (`6–8 swaps/s`) so Chromebooks stay smoothly at 60 fps.
- **Never** fill the whole canvas with a heavy saturated sky rectangle — the crisp white paper margin + organic pistachio wash splash IS the unmistakable visual signature.
- **Never** make the ink lines too thick (`> 3 px`) or mathematically rigid; thin, slightly uneven energetic pen lines make the characters sparkle.
