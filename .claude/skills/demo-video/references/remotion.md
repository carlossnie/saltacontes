# Remotion patterns used in video/

Remotion 4.0.549, React 19, 30 fps, 1920 × 1080. Pin every `@remotion/*` package to the same version as `remotion`
(`npm i @remotion/paths@4.0.549 …`): mixed versions break the bundle.

## One timeline for picture and sound

`src/conte/<video>/timeline.base.json` holds scene starts, durations and in-scene marks (frames, scene-relative):
the sentence appearing, each action's trigger word, each landing. `make_vo.py` retimes it to the voice and writes
`timeline.json` (+ `vo.json` with clip and word times). TS imports `timeline.json`; `make_audio_<video>.py` reads it.
Change a mark once and both the animation and its sound move.

When a sound must follow a computed animation (the squash frame of a spring, the arrival of an arc), write the
formula in both places and say so in a comment ("Mirrored in make_audio_conte.py").

## Scenes

```tsx
<Sequence name="llegir" from={S.llegir.from} durationInFrames={S.llegir.dur}><Llegir /></Sequence>
```

Inside a scene `useCurrentFrame()` is scene-local. Page turns overlap two scenes: either `@remotion/transitions`
`<TransitionSeries>` with a custom page-turn presentation, or render both pages in one component during the turn.
Layers that span scenes (the paper, a persistent character, the music) sit outside the sequences and read the global
frame.

## Two clocks

```ts
export const onTwos = (f: number) => Math.floor(f / 2) * 2;
const f = useCurrentFrame();          // camera, text, karaoke
const t = onTwos(f);                  // puppets, props, boil, effects that are "drawn"
const s = spring({frame: t - at, fps, config: {damping: 9, stiffness: 160, mass: .8}});
```

## Driving actions from words

The karaoke component exposes, for each word, the frame it is recognised (from `vo.json`). An action listed in
`escenes.json` with `"paraula": "badall"` starts at that word's frame + 2. Write a helper `wordAt(sceneId, word)` and
use it everywhere instead of hard-coded frames, so re-recording the voice re-times every action.

## Animation helpers to reuse

`src/teaser/anim.ts`: `prog(f, start, dur, easing)`, `pop(f, fps, start, cfg)`, `rise(f, start, dur, dist)`,
`exit(f, end, dur)`, `easeOut`, `easeInOut`, `easeIn`. `src/fx/effects.tsx`: `Words`, `Highlight`, `Odometer`,
`Waveform`, `LiftCard` (restyle colours and fonts with the storybook tokens; they import the old `A` palette).

Typewriter: reveal `text.slice(0, n)` and render the rest with `opacity: 0` so lines never reflow while typing.

## Fonts, offline

Copy the `.woff2` files from `node_modules/@fontsource/<font>/files/` into `public/fonts/` and load them with
`@remotion/fonts` `loadFont` (holds the render until ready), one call per subset with its `unicodeRange`, as in
`src/aina/fonts.ts`. Characters outside the loaded fonts (✓, ★, arrows) fall back to a system font: draw them as SVG.

## Audio

`<Html5Audio src={staticFile('audio/conte.wav')} />` at the top level (the mixed soundtrack), generated and
git-ignored. For lip flap, also load each character's own clip with `useAudioData(staticFile(...))` and read its
volume per frame with `visualizeAudio` (`@remotion/media-utils`); these clips are not played, only analysed.

## Scripts

- `scripts/stills.mjs`: each composition's timeline is in its `tlFile` map (`Conte: 'src/conte/mostra/timeline.json'`);
  add new videos there, or it falls back to the old teaser's timeline.
- `scripts/make_vo.py`: still `SRC = ROOT / 'src/mapa'` with figure placeholders from `dades.json`; make the folder an
  argument and drop the figure placeholders before voicing a tale.
- `package.json`: `render:conte` renders the silent sample; once a soundtrack exists, prepend its audio script like
  `render:efectes` does. `textures` regenerates the paper.

## Gotchas hit while building the kit

- `vector-effect: non-scaling-stroke` breaks `pathLength` + `strokeDasharray` (the line comes out dashed): draw-on
  underlines are plain HTML bars that grow; the karaoke swoosh uses a normal stroke.
- An absolutely positioned `<span>` holding an inline `<svg>` sits on the text baseline: give it `display: block;
  line-height: 0` or the karaoke star lands on the letters.
- Text inside a flipped puppet (`scale(-1 1)`) comes out mirrored: the emotion marks are counter-flipped in `Drac`.
- Composition overlap for page turns: each scene's `<Sequence>` runs `turn` frames longer, with a higher `zIndex`
  than the next, and `PageTurnOut` clips it away (`Mostra.tsx`).

## Review loop

`scripts/stills.mjs` bundles once and calls `renderStill` per frame at half scale (≈ 3 s each), then tiles a contact
sheet with ffmpeg. Read the sheet, then single frames. Always look at: the hook, each scene's star moment (the squash,
the pop), each scene's last frame, the final frame. For motion (bounce, boil, on twos) stills are not enough: render a
short range (`npx remotion render Conte out/test.mp4 --frames=300-420`) and watch it.

## Render

```bash
npm run render:conte   # soundtrack + MP4: --codec=h264 --crf=16 --pixel-format=yuv420p --audio-codec=aac --concurrency=1
```

`remotion.config.ts` sets JPEG frames and concurrency 2; SVG filters (boil) are heavy, so render with
`--concurrency=1` on the dev laptop (15 GB RAM). Smaller share file:
`ffmpeg -i out/conte.mp4 -c:v libx264 -crf 22 -preset slow -c:a copy -movflags +faststart out/conte-web.mp4`.

## Gotchas already hit (and new ones to expect)

- Everything must be a function of the frame: no `Math.random()` (use `random('seed')`), no CSS transitions, no
  `Date.now()`. **rough.js without `seed` uses `Math.random()`**: always pass a seed.
- `interpolate` throws on non-finite input ranges: never pass `Infinity` as a "never" frame; return early instead.
- SVG filter ids are global in the page: two `<Boil>` with the same id share (and fight over) one filter.
- SVG `feTurbulence` over the full 1920 × 1080 is slow: filter only the ink layers, and use a static paper PNG.
- Memoise rough.js and perfect-freehand outputs (`useMemo` keyed by seed/progress step); regenerating every frame for
  dozens of shapes makes the studio crawl.
- Colour helpers in the old code only parse hex: `hexA('#rrggbb', a)`; a mixed colour returns `rgb(...)`.
- Overlapping elements: later siblings paint on top. Put speech bubbles and the reading band last.
- Big rounded titles: descenders reach far below the line box; leave room before a subtitle.
