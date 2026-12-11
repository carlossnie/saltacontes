# Animation: dynamic, childlike, readable

Saltacontes videos should feel like a lively cartoon a child wants to watch again, while every motion still *means*
something a jury can follow. The classic principles of character animation do most of the work.

## The principles we use, as code

| Principle | What it looks like | How in Remotion |
| --- | --- | --- |
| **Squash and stretch** | A ball or a dragon squashes on landing, stretches when fast | `scaleY = 1 + k·v`, `scaleX = 1 / scaleY` (keep the volume), pivot at the feet for landings |
| **Anticipation** | Crouch before a jump, wind up before a throw, a blink before a surprise | A 4–8 frame move in the opposite direction before the main action |
| **Overshoot and settle** | Things land a bit too far and come back | Springs with damping 8–11, stiffness 120–200 (`spring({frame, fps, config})`) |
| **Follow-through / overlap** | Tail, ears, scarf, wings keep moving after the body stops | The part's rotation = body's motion delayed 3–5 frames, through its own spring |
| **Arcs** | Nothing living moves in a straight line | Interpolate along a quadratic Bézier, or add `sin(π·t)·lift` to y |
| **Slow in / slow out** | Calm moves ease; impacts don't | `easeInOut` for walks and the camera; `easeIn` *into* an impact, then the spring |
| **Secondary action** | While she reads, her finger follows the line; while it flies, the dragon's cheeks puff | Small loops on parts, driven by noise or sine |
| **Exaggeration** | Big eyes, big reactions, a jump twice as high as real | Poses pushed further than feels "right" in a still |
| **Timing on twos** | 15 drawings a second, hand-made feel | `const t = Math.floor(f / 2) * 2` for puppets; text and camera on ones |
| **Staging** | One clear silhouette, one focus | Dim/blur nothing: instead keep the others in an idle and put the hero centre-third |

## Motion tokens

| Use | Setting |
| --- | --- |
| Character landing, prop popping in | `spring` damping 9, stiffness 160, mass .8 (visible bounce, settles in ~20 frames) |
| UI pop (bubble, star, chip) | `spring` damping 11, stiffness 220, from scale 0 with a 6° tilt that settles to 0 |
| A letter-by-letter title | each letter `spring` damping 8, 2-frame stagger, rising 40 px with a little rotation |
| Walk / fly between places | `easeInOut` over 24–45 frames along an arc, bob `sin` at the step rate |
| Camera (page pan, push in) | `Easing.bezier(0.65, 0, 0.35, 1)`, 30–60 frames, **on ones**; push-in at most ×1.15 |
| Exit | anticipation 4 frames, then out fast (`easeIn`, 8–10 frames), or a pop to scale 0 |
| Idle breathing | `scaleY = 1 + .015·sin(2π·f / 60)` pivot at the feet |
| Blink | eyes `scaleY` 1 → .1 → 1 over 5 frames, every 60–110 frames (seeded `random`) |
| Wiggle (grass, flags, hair) | `noise2D(seed, x·.01, f·.02)` from `@remotion/noise` × 3–6° |

Keep two clocks: `f` (frame, for camera and text) and `t = onTwos(f)` (for drawn things). A spring evaluated at `t`
bounces on twos, which is what we want.

## Focus

Lots moves, but one thing is the **star** at any moment: the thing the current word names. A rule of thumb:
- the star does a full action (with anticipation, squash, effect);
- everything else only idles (breath, blink, wiggle at small amplitude);
- the next star starts when the previous has settled (about half a beat, 7–8 frames, later).

## Catalogue of storybook effects (`src/conte/kit/fx.tsx`)

Every effect has one meaning, the same everywhere. If you cannot say what it means, cut it.

| Effect | Means | Recipe | Timing |
| --- | --- | --- | --- |
| **Karaoke** (reading) | "This is the word being read; this one was read" | The sentence in Andika. The current word gets a `girasol` highlighter swoosh (a rough, boiling stroke drawn on left→right behind it). When recognised: ink turns `fulla`, the word hops 8 px with a spring, a tiny star pops above. A stumble: amber wavy underline, word stays, a speaker icon appears | swoosh 6 frames per word, synced to the reading voice's word times |
| **Word → life** | "Because you read it, it happens" | The recognised word sends a little dotted arc of sparkles to the thing it names, which then does its action | arc 12–16 frames, action starts on arrival |
| **Typewriter** (writing) | "She is writing it" | Letters appear at a child's pace (8–12 chars/s with small random pauses, seeded), a pencil cursor bobs. Layout reserves the full text so lines never reflow | |
| **Underline → element** (writing) | "This phrase is that part of the picture" | Once a phrase is written, it gets a coloured rough underline; the same colour outlines the element it created. «el drac» red → the dragon; «vola» → the flight path; «per sobre del castell» → the path rises over the castle | underline 8 frames, element 4 frames after |
| **Script card** | "The AI turned the text into this plan" | A small paper card with `personatges: drac · acció: volar · lloc: castell · emoció: content`, each field popping in with its colour, then the card flips and the scene plays it | 4-frame stagger per field |
| **Pop-up** | "A new thing in the story" | The drawing rises from the page fold: `rotateX(90° → 0)` with perspective 900 px, pivot bottom, spring damping 9; a paper-shadow grows under it | 14–20 frames |
| **Draw-on** | "It is being imagined / created" | Ink lines appear with `PenStroke progress`, then the colour washes in (mask grows from the centre) | lines 15–30 frames, colour 10 |
| **Page turn** | "Next part of the story" (scene change) | The page bends: a clip-path polygon from the right edge with a darker gradient strip at the fold and the back of the page in `paperShade`; the next page is underneath | 18–24 frames, `easeInOut` |
| **Iris** | "Here we focus / the end" | A rough circle mask closing on the star (or opening from it) | 15–20 frames |
| **Sparkle** | "Well done / magic" | 4–7 drawn 4-point stars scaling 0 → 1 → 0 with rotation, seeded positions around the target | 12–18 frames |
| **Dust puff** | "It landed" | 3–5 rough circles spreading sideways from the feet, scaling up and fading | 10–14 frames |
| **Speed lines** | "Fast" | 3–6 short ink strokes behind the mover, along its direction, drawn on and off | live while speed > threshold |
| **Smear** | A very fast move in one frame | For one or two frames, stretch the mover ×1.6 along its path | 1–2 frames |
| **Emotion marks** | Joy, surprise, doubt | Hearts / `!` / `?` / sweat drop above the head, popping with a spring | 10 frames in, held, 6 out |
| **Hint bubble** | "Translation, only after trying" | A `cel` speech bubble from the tapped word: first the speaker icon (listen), then after the try the other-language word, with a hint counter of drawn lanterns that goes out one by one | bubble pop 10, counter −1 on show |
| **Star counter / progress path** | "You are getting better" | A drawn path of stones; the child's token hops to the next stone with squash and dust | 1 hop per beat |
| **Odometer** (restyled from `src/fx`) | "Counted" (e.g. words per minute) | Fredoka digits rolling; with a `Dades inventades` tag unless real | 30 frames |

## Gotchas to avoid

- Squash without stretch-back looks like a dent: always return through the spring.
- Springs at damping < 7 keep wobbling into the next action and steal the focus.
- A character's parts boiling with different seeds/rates looks like it is falling apart: one `<Boil>` per character.
- Text that bounces letter by letter is fine for titles, **never** for a sentence the child reads.
- Do not animate the captured product UI with cartoon effects; frame it, point at it with a drawn arrow or a hand.
