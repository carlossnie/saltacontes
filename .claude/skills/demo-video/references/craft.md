# Craft: what makes an animated tale explain well and stay fun

Two audiences watch the same video: a child (is it fun, is it kind?) and the jury (is it clear, is it true, is it
AINA?). These rules serve both.

## 1. Story

- **Hook in 3–5 s**: an image and a line together. Ours: a still, grey page and «Aquest conte no es mou… fins que algú
  el llegeix.» It states the mechanic before anything else.
- **One core message**: *what a child reads and writes in Catalan makes the story move, and the teacher finally sees
  how each child reads.* Everything that does not serve it goes.
- **One hero, one tale**: an invented child and a tale the audience learns in the first 20 s, so later scenes only add
  one new thing each (reading → stuck → writing → speaking → teacher).
- **Length**: 45–75 s for the teaser. The plan-B demo follows the 5-minute pitch.
- **Bookend**: the opening page comes back at the end, alive and in colour. Closure is felt even if nobody notices it.

## 2. Explaining (multimedia-learning principles, applied)

| Principle | Rule | In our videos |
| --- | --- | --- |
| Coherence | Cut everything that does not serve the idea | Set dressing idles quietly; only the star acts |
| Signalling | Highlight what matters when it matters | The karaoke swoosh on the word being read; the coloured underline on the phrase that drives the motion |
| Spatial contiguity | Label next to the thing | The underline colour equals the outline colour of the element it created |
| Temporal contiguity | Words and picture together | The action starts on the frame the word is recognised |
| Segmenting | One step per scene | One feature per scene, with a page turn between |
| Pre-training | Name the parts before using them | The dragon, the castle and the cave are introduced by the tale before the writing scene reuses them |
| Redundancy | Don't duplicate narration as on-screen text | Tale sentences are on screen *and* spoken on purpose (it is a reading tool); narrator lines are not captioned when on screen |
| Continuity | Transform the same object, don't cut to a new one | Same page, same dragon, from grey to alive |
| Honesty | Real or labelled | `Simulació`, `Dades inventades per a la demo`; real SalamandraTA hints |

## 3. What children's media gets right (and we borrow)

- **Big, simple, readable shapes**: a clear silhouette per character, few colours, round forms.
- **Cause and effect you can see**: every action has a visible trigger (here: a word). Children love it; it is also
  our product.
- **Repetition with variation**: the same theme tune, the same sparkle for "well done", the same page turn. Learning
  the pattern is part of the pleasure.
- **Warm feedback, no punishment**: mistakes get a gentle retry, never a fail sound or a red cross.
- **Rhythm**: quick bouncy beats alternating with calm holds; a held moment before a big reveal (the dragon's yawn).

## 4. Visual craft

- **Layout**: 1920 × 1080, 100 px safe margins, the page on top, the reading band at the bottom in every reading scene.
- **Type**: Fredoka for titles, Andika for reading (≥ 64 px), Patrick Hand for notes. Catalan typography: `l·l`,
  `’`, numbers with `Intl.NumberFormat('ca')`, a space before `%`.
- **Colour**: cream paper, warm ink, six gouache colours, reading-feedback colours always paired with a mark.
- **Motion**: springs with visible bounce for characters and pops, `easeInOut` for the camera, on twos for drawings.
  Full table in [animacio.md](animacio.md).
- **Readability**: hold UI text (words ÷ 3) + 1 s and a reading sentence (words ÷ 2) + 1 s. Check every scene at half
  size on the contact sheet: if it isn't readable there, it won't be on a projector.
- **Poster test**: any frame should look like a page of a picture book. If a frame is only text, or only UI, add the
  drawing back.

## 5. Sound

Playful and acoustic (marimba, glockenspiel, pizzicato, light hand percussion), foley synced to squash and pops, one
theme tune with variations, music ducked hard under the child's reading. Details in [sound.md](sound.md).

## 6. Tools landscape (December 2026)

- **Remotion** (this repo): React, deterministic frames; official agent skills (`npx remotion skills add`) with
  `/remotion-best-practices`, `/remotion-captions`, `/remotion-render`. Free for individuals and small companies.
- **Hand-drawn helpers**: `roughjs` (sketchy shapes, seedable, MIT), `perfect-freehand` (pressure strokes, MIT),
  `@remotion/paths` (draw-on, points along a path), `@remotion/noise` (wiggle), `@remotion/media-utils` (lip flap from
  audio).
- **HyperFrames** (HeyGen, Apache-2.0): HTML + GSAP rendered deterministically; an alternative if someone prefers GSAP.
- **Lottie / Rive**: good for app UI animations; if the product's 2D engine uses one, its files can be played in
  Remotion (`@remotion/lottie`) so video and product share the same assets.
- **Generative video**: not for our characters (they change between shots) and against the pitch ("fast, cheap,
  coherent and safe, unlike generative video").
