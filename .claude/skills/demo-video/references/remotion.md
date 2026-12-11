# Remotion patterns used in video/

Remotion 4.0.549, React 19, 30 fps, 1920 × 1080. Read the teaser files for full examples.

## One timeline for picture and sound

`src/teaser/timeline.json` holds scene starts, durations and in-scene marks (frames, scene-relative). TS imports it (`timeline.ts`), `scripts/make_audio.py` reads it. Change a mark once and both the animation and its sound move.

When a sound must follow a computed animation (a counter, a radar sweep, a wave), write the formula in both places and say so in a comment ("Mirrored in make_audio.py"): `lostFrame` (inverse of ease-out cubic), `radarPingFrame`, `foundFrame`.

## Scenes

```tsx
// Teaser.tsx
<Sequence name="troba" from={S.troba.from} durationInFrames={S.troba.dur}><Troba /></Sequence>
```

Inside a scene `useCurrentFrame()` is scene-local. Wrap the scene in `<AbsoluteFill style={{opacity: exit(f, dur)}}>` for a short exit; hard-cut to the next scene on the downbeat. Layers that span scenes (the map and its camera, wipes) sit outside the sequences and read the global frame.

## Animation helpers (`anim.ts`)

```ts
prog(f, start, dur, easing)   // 0 → 1, clamped, ease-out by default
pop(f, fps, start, cfg)       // spring 0 → ~1 with slight overshoot
rise(f, start, dur, dist)     // style: opacity + translateY + blur, spread into style={{...}}
exit(f, end, dur)             // 1 → 0 before `end`
```

Typewriter: reveal `text.slice(0, n)` and render the rest with `opacity: 0` so lines never reflow while typing (`Typed` in `ui/bits.tsx`). Slots that code fills: an inline-block with the final value inside, dashed and empty until its frame, then filled with a spring.

## Fonts, offline

Font files live in `public/fonts/` (copied from `@fontsource*`, OFL) and load with `@remotion/fonts` `loadFont`, which holds the render until they are ready. Load latin and latin-ext faces with their `unicodeRange` (in `fonts.ts`): latin covers Catalan, latin-ext is needed for Romanian ș ț and most Central-European letters. Characters outside both (→, ✓) fall back to another font: draw them as SVG (`ui/bits.tsx`).

## Audio

`<Html5Audio src={staticFile('audio/teaser.wav')} />` at the top level. The WAV is generated (`npm run audio`) and git-ignored; `npm run render` regenerates it first.

## Review loop

`scripts/stills.mjs` bundles once and calls `renderStill` per frame at half scale (≈ 3 s each), then tiles a contact sheet with ffmpeg. Read the sheet image, then single frames for detail. Always look at: the hook, every scene's busiest moment, every scene's last frame, the final frame.

## Render

```bash
npm run render   # = audio + remotion render Teaser out/teaser.mp4 --codec=h264 --crf=16 --pixel-format=yuv420p --audio-codec=aac --audio-bitrate=256k
```

`remotion.config.ts` sets JPEG frames, concurrency 2 (4 cores and little free RAM on the dev laptop; raise it on a bigger machine). yuv420p keeps the MP4 playable everywhere. For a smaller share file: `ffmpeg -i out/teaser.mp4 -c:v libx264 -crf 22 -preset slow -c:a copy -movflags +faststart out/teaser-web.mp4`.

## Gotchas already hit

- `interpolate` throws on non-finite input ranges: never pass `Infinity` as a "never" frame; return early instead.
- Colour helpers: `hexA('#rrggbb', a)` only parses hex. Mixing two colours returns `rgb(...)`; use `mixA` for a mixed colour with alpha, or the fill silently becomes transparent.
- Overlapping cards: later siblings paint on top. Put the card whose text would be covered underneath, or space them so nothing overlaps.
- Everything must be a function of the frame: no `Math.random()` (use `random('seed')`), no CSS transitions, no `Date.now()`.
- Big serif titles: descenders (p, y) reach far below the line box; leave ~130 px before a subtitle under a 200 px title.
- SVG grain at full 1920 × 1080 is slow; render it at 960 × 540 and scale ×2.
