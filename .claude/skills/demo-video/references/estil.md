# The hand-drawn storybook look, in code

Goal: every frame looks like a page of a children's picture book that someone drew with ink, crayon and gouache,
and that happens to move. Vector clip-art (perfect geometry, flat even lines, pure black) is what we avoid.

Five ingredients, in order of impact:
1. **Boiling lines** (the outline is redrawn every few frames).
2. **Paper** under everything and a little texture over the colour.
3. **Imperfect shapes** (rough.js) and **pressure strokes** (perfect-freehand).
4. **A warm, limited palette** with watercolour edges.
5. **Animation on twos** for drawn things.

## Tokens (`src/conte/kit/theme.ts`)

| Token | Hex | Use |
| --- | --- | --- |
| `paper` | `#FBF4E4` | Background of every page |
| `paperShade` | `#F1E6CC` | Page edges, the fold, card backs |
| `ink` | `#2B2118` | Every outline and all text (never `#000`) |
| `inkSoft` | `#6B5A48` | Secondary text, hatching |
| `tomaquet` | `#E4572E` | The dragon, the hero object, the brand accent |
| `girasol` | `#F3B33D` | Sun, highlight of the **word being read** |
| `fulla` | `#6BAA4B` | Grass, trees, **recognised word** ✓ |
| `cel` | `#7FB7D9` | Sky, water, the translation-hint bubble |
| `pruna` | `#8E5BA8` | Night, magic, the teacher's view |
| `rosa` | `#F2A7B5` | Cheeks, flowers, hearts |
| `ambre` | `#E9A23B` | **Try again** underline (soft, never red) |

Each fill has a darker edge: the same hue mixed 25 % with `ink` (`mix(hex, ink, .25)`). Skin tones: a varied,
respectful range (`#F6D2B5`, `#E3A97E`, `#B97A52`, `#7A4B2E`), chosen per character, never as a joke.

Reading-feedback colours always come with a mark, so they read without colour: recognised = green + a little star,
current = yellow highlighter swoosh, try again = amber wavy underline.

## Paper

A static texture, generated once and committed: `scripts/textures.py` (numpy + Pillow, both installed) writes
`public/textures/paper.jpg` (1920 × 1080): the paper colour plus low-frequency blotches (±3 % lightness) and
high-frequency fibre noise (±2 %), plus a faint vignette towards the corners. Never generate grain per frame (the old
teaser found SVG noise at 1920 × 1080 too slow).

```tsx
// Paper.tsx: the bottom layer of every scene
<AbsoluteFill style={{background: T.paper}}>
  <Img src={staticFile('textures/paper.jpg')} style={{width: '100%', height: '100%'}} />
</AbsoluteFill>
// and over the coloured layers, so the colour soaks into the paper:
<Img src={staticFile('textures/grain.jpg')} style={{position: 'absolute', inset: 0, mixBlendMode: 'multiply', opacity: .55}} />
```

Same script: `grain.jpg` (the fibres on white, for the multiply overlay) and `wash.png` (a 1024² watercolour blot
whose **alpha** is the pigment; CSS masks read alpha). `WashReveal` in `kit/Paper.tsx` grows it from a point so colour
soaks into a pencil layer: the cave page and the dragon «vermell» in `Conte`.

## Boiling lines

The signature of hand-drawn animation: each drawing differs a little from the last, so the line "boils".
Two ways, use whichever is cheaper for the element:

**A. Displacement filter** (any SVG group, including puppets):

```tsx
export const Boil = ({id, children, scale = 2.2, every = 3, freq = 0.03}: {id: string; children: React.ReactNode; scale?: number; every?: number; freq?: number}) => {
  const f = useCurrentFrame();
  const seed = Math.floor(f / every) % 3;            // 3 drawings looping, like a real boil
  return (
    <g filter={`url(#boil-${id}-${seed})`}>
      <defs>{[0, 1, 2].map((s) => (
        <filter key={s} id={`boil-${id}-${s}`} x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency={freq} numOctaves={2} seed={s + 1} />
          <feDisplacementMap in="SourceGraphic" scale={scale} xChannelSelector="R" yChannelSelector="G" />
        </filter>))}
      </defs>
      {children}
    </g>
  );
};
```

- Filter ids must be unique per instance (`id` prop): two `<Boil>` with the same id share a filter.
- Scale 1.5–3 for outlines, 4–6 for a "nervous" or magic moment. Too much looks like a glitch.
- Apply it to the ink layer of characters and props, not to the whole frame and not to reading text (text must be
  steady to be read; let only the highlighter swoosh boil).

**B. Re-seeded rough shapes** (frames, boxes, ground lines, speech bubbles): regenerate the rough.js drawable with
seed `base + Math.floor(f / 3) % 3`, memoised per seed.

## Imperfect shapes: rough.js

```tsx
import rough from 'roughjs';   // kit/Ink.tsx has the real version: <Rough shape={…} seed fill …/>
const gen = rough.generator();
export const RoughRect = ({x, y, w, h, seed, fill, stroke = T.ink, fillStyle = 'solid'}: …) => {
  const paths = useMemo(() => gen.toPaths(gen.rectangle(x, y, w, h,
    {seed, roughness: 1.4, bowing: 1.1, stroke, strokeWidth: 3, fill, fillStyle, fillWeight: 2, hachureGap: 9})),
    [x, y, w, h, seed, fill, stroke, fillStyle]);
  return <>{paths.map((p, i) => <path key={i} d={p.d} stroke={p.stroke} strokeWidth={p.strokeWidth} fill={p.fill ?? 'none'} strokeLinecap="round" />)}</>;
};
```

- Always pass `seed`: without it rough.js uses `Math.random()` and every frame changes (and breaks determinism).
- `fillStyle: 'hachure'` or `'zigzag'` for crayon fills on small things (a book, a roof); `'solid'` + wash mask for big
  areas. `roughness` 1–1.6: above 2 it looks scribbled.
- Also `gen.circle`, `gen.ellipse`, `gen.path(d)` (roughen any SVG path), `gen.linearPath(points)`.

## Pressure strokes: perfect-freehand

For ink lines that thicken and thin like a brush, and for **drawing a line on** as if a pen were moving:

```tsx
import {getStroke} from 'perfect-freehand';
const toD = (pts: number[][]) => pts.length ? 'M' + pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join('L') + 'Z' : '';
export const PenStroke = ({points, progress = 1, size = 9, color = T.ink}: {points: number[][]; progress?: number; size?: number; color?: string}) => {
  const n = Math.max(2, Math.round(points.length * progress));
  const outline = getStroke(points.slice(0, n), {size, thinning: .6, smoothing: .5, streamline: .4, simulatePressure: true,
    end: {taper: progress < 1 ? 0 : size * 3}, start: {taper: size * 2}});
  return <path d={toD(outline)} fill={color} />;
};
```

`points` come from a sampled path (`@remotion/paths` `getPointAtLength` every ~6 px), so any SVG path can be "drawn
on" by a pen. For a plain stroke draw-on without pressure, `evolvePath(progress, d)` from `@remotion/paths` gives
`strokeDasharray`/`strokeDashoffset`.

## Watercolour fills

Cheap and convincing:
1. The fill shape in its colour at 90 % opacity, masked by `wash.png` (`mask-image` or an SVG `<mask>`), so the
   pigment is uneven.
2. The same shape's outline as a 3–5 px stroke in the darker edge colour at 50 % opacity, offset 2–3 px from the ink
   line (pigment pools at the edge and never quite matches the drawing).
3. The ink line on top, boiling.

## Type

| Use | Font | Size at 1080p | Notes |
| --- | --- | --- | --- |
| Title, tale name, big words | **Fredoka** 600–700 | 96–160 | Rounded and friendly; letters can bounce in one by one |
| A sentence the child reads | **Andika** 400/700 | 64–84 | Made for beginning readers (single-storey a and g, clear l/I/1); steady, never boils |
| Little notes, labels, "the teacher wrote" | **Patrick Hand** | 32–44 | Handwritten look |
| UI captured from the product | whatever the product uses | — | Do not restyle a real screen |
| Hint bubble in other scripts | **Noto Sans Arabic** (`@fontsource/noto-sans-arabic`), Andika covers Cyrillic | as the sentence | Check every script you show renders (no tofu boxes) |

Load fonts offline with `@remotion/fonts` `loadFont` from `public/fonts/` (copy the `.woff2` from `@fontsource/*`),
with `unicodeRange` per subset as in `src/aina/fonts.ts`. Catalan needs only the latin subset (`·` is U+00B7); add
latin-ext for Romanian ș ț. Right-to-left text: set `direction: 'rtl'` on the bubble.

Text sits on a **paper band** (paperShade, rough edges) when it overlaps a busy drawing. Ink colour, never white on
colour for reading text.

## Layout

- 1920 × 1080, 100 px safe margin. The **page** (the illustrated scene) takes the top ~70 %; the **reading band**
  with the sentence takes the bottom ~25 %, like a picture book's text block. Same place in every reading scene.
- The product's real screen appears inside a **drawn device**: a hand-drawn tablet or the classroom digital board,
  with the capture inside a clean rectangle (do not boil the capture).
- Characters are big: a hero at least 30 % of the frame height. Children's media favours big, clear silhouettes.

## Things that break the look

- Pure black, pure white, saturated neon, gradients, glows, drop shadows with blur > 6 px (use a flat offset
  "cut-paper" shadow: the shape in `ink` at 15 % offset 6 px down-right).
- Perfect circles and straight lines with no roughness.
- Boil on the reading text, on the captured UI, or at different rates on neighbouring parts of one character.
- Everything on ones: a drawn character moving at 30 fps looks like vector tweening.
