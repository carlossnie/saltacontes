---
name: demo-video
description: Make or edit animated videos with code for Saltacontes (AinaHack 2026), the Catalan storybook platform where a child's voice and writing bring tales to life — teasers, the plan-B demo video, pitch intros, animated story scenes, characters that move, read-along karaoke, "you write it, it moves" sequences, captions, narration with the AINA voice and a playful soundtrack — in a dynamic, child-friendly, hand-drawn storybook style, using the Remotion project in video/. Use whenever someone asks for a video, teaser, trailer, animation, cartoon, animated tale, character animation, motion graphics, explainer, screen-recording edit, demo recording or "something that moves" for Saltacontes, even if they do not name Remotion. Covers the story for the idea (docs/idea.md and the idea PDF), the hand-drawn look (paper, boiling lines, crayon and watercolour), lively animation principles (squash and stretch, anticipation, overshoot, on twos), puppet characters, the reading and writing mechanics on screen, scripting in Catalan, beat-grid timing, synthesised sound, review stills, rendering and the event rules a video must respect.
---

# Animated tales with code

Videos are code in `video/` (Remotion 4, React + TypeScript), rendered to MP4 with no editor. For Saltacontes they
are **animated tales**: hand-drawn, warm, bouncy, made for children and convincing for a jury.

**The idea** (read first; `docs/idea.md` once it is filled, until then the team's PDF «Idea herramienta lectura
catala»): *«Contes que es mouen amb la teva veu».* A Catalan storybook platform where what a child **reads aloud** and
**writes** has visible consequences:
- **Llegir:** the child reads a sentence aloud; when the system recognises it (Whisper compares what it hears with the
  expected sentence: forced alignment, tolerant), the scene animates. The animation is the reward for reading.
- **Escriure:** the child writes a story and watches it animated, *exactly* as written: «el drac vola» → it flies;
  «per sobre del castell» → it flies over the castle. Precision, vocabulary and connectors have a visible effect.
- **Minijocs**, **translation hints** for newcomers (tap a word, only after trying in Catalan, a limited number per
  tale), **speaking** (retell the tale to a character, dub your own characters), and a **teacher report** (words
  correct per minute, comprehension, words looked up, where the child gets stuck).
- Inside: an LLM turns text into a **structured script** (characters, action, place, emotion) over our own library of
  characters and sets, and a 2D engine plays it at once. Matxa reads the tales and voices the characters.
- First users: **aules d'acollida** (newcomer classes), then primary school.

## The one rule that makes these videos good

**The text drives the picture, on screen, every time.** Our whole product is «what you read or write is what moves».
So in every scene the words come first (read aloud, highlighted, or typed) and *then* the drawing reacts to exactly
those words. Never animate something the visible sentence does not say. This is both the story and the proof.

## What exists in `video/`

**The storybook kit, built and working** (`src/conte/kit/`), and **composition `Conte`** (`src/conte/mostra/`, 42 s,
silent): the pencil page that wakes up as two sentences are read (karaoke → the cave colours in, the dragon turns
red, wakes, yawns), then Nur writes «El drac vola per sobre del castell.» and the dragon flies exactly that path,
then the title. **Start every new video by copying `mostra/`**: it shows every kit piece in use and the pattern for
triggers (`escenes.json` → `when()` / `phraseDone()`). What the kit has:
- `theme.ts` (tokens, `mix`, `edge`, `pale`, layout `PAGE`/`BAND`), `fonts.ts` (Fredoka, Andika, Patrick Hand,
  Noto Sans Arabic, offline), `anim.ts` (`onTwos`, `bounce`, `uiPop`, `hop`, `wobble`, `qbez`, `inOut`).
- `Paper.tsx` (`Paper`, `Grain`, `WashReveal` watercolour reveal, `pencil` grey style), `Ink.tsx` (`Boil`, `BoilCtx`,
  `Rough`, `PenStroke`, `samplePath`).
- `personatges/` `Drac` and `Nur` puppets (poses, emotions, blink, breathing, marks z ! ? heart);
  `decorats/` `Cova`, `Castell` and `elements` (Sun, Clouds, Tree, Grass, Flag, Hill).
- `fx.tsx`: `Karaoke` + `paceWords`/`wordDone`, `ReadingBand`, `Typewriter` + `typeTimes`/`phraseDone`, `Sparkle`,
  `Dust`, `SpeedLines`, `DottedPath`, `PopUp`, `Note`, `Tag`, `ScriptCard`, `BounceTitle`, `PageTurnOut`, `Iris`.
- Not built yet: the hint bubble (needs real SalamandraTA output pinned first), lip flap, the mussol and mestra
  puppets, the other sets, the soundtrack (`make_audio_conte.py` + the storybook palette in `synth.py`), voice.

From the previous ideas (reuse systems, never scripts, copy or look):
- `src/teaser/anim.ts` (`prog`, `pop`, `rise`, `exit`, easings) and `src/fx/effects.tsx` (`Words`, `Waveform`,
  `Odometer`, `Highlight`, `LiftCard`): useful mechanics; **restyle** them with the storybook tokens.
- `scripts/stills.mjs` (review stills + contact sheet), `scripts/synth.py` (instruments + `Mixer` with buses and
  ducking), `scripts/make_vo.py` (narration with Matxa via the backend's `/api/tts`; retimes the video to the voice).
  `stills.mjs` knows `Conte`; `make_vo.py` still reads `src/mapa/` (see [references/remotion.md](references/remotion.md)).
- `src/aina/`, `src/mapa/`, `src/teaser/`: the old teasers (AinaHack slide look, map of Catalonia). **Do not reuse
  their style** (white page, Roboto, red bars, keynote sound): Saltacontes looks and sounds like a picture book.

New work goes in **`src/conte/<video>/`** over the shared kit; grow the kit (new puppets, sets, effects) rather than
drawing inside a video folder.

```bash
cd video && npm install          # once (Node 22, ffmpeg; Remotion downloads its own headless Chrome)
npm run studio                   # live preview with a timeline scrubber
COMP=Conte npm run stills        # 2 stills per scene + contact sheet → out/stills/<comp>/
COMP=Conte node scripts/stills.mjs 250 590 905    # specific frames
npm run render:conte             # MP4 of the sample (silent for now), --concurrency=1
npm run textures                 # regenerate public/textures (paper.jpg, grain.jpg, wash.png)
npm run vo                       # narration with Matxa (backend running with a real TTS); --dry / --reset
```

## Rules a video must respect (check every one before rendering)

1. **No public posting before the closing** (rule 5.9): upload the demo video **unlisted** for the closing sheet
   (Sat 12 Dec 12:00–14:00); no social posts. Share files privately.
2. **No third-party logos or brands** (15.5): no school, Departament, Google Classroom, AINA or BSC logos; names as
   plain text are fine. **No existing characters or tales' artwork** (no Disney, no published picture-book
   illustrations, no famous cartoon look-alikes): every character and set is ours. Public-domain tales (la Caputxeta,
   Sant Jordi i el drac…) are fine as plots, drawn our way.
3. **No real children** (15.6, and they are minors): every child on screen is **drawn and invented**, with an invented
   name; no photos, no faces, **no recorded children's voices**. Child voices are Matxa voices, or adult team members
   with consent. Newcomer children are shown with respect: no flags, no costume stereotypes; their language shows up
   as the script of the hint bubble (العربية, Українська, Română…), not as how they look.
4. **Honest about the product** (`AGENTS.md` product rules): show what Saltacontes really does with the AINA models.
   A scene the real product cannot do yet is labelled `Simulació` or `Prototip`; invented data is labelled
   `Dades inventades per a la demo`. Translations on screen are real SalamandraTA output, pinned in the repo.
   Teacher-report figures are invented unless they come from a real pilot: label them.
5. **Kind to the child, on screen too.** A misread word is never a red ✗, a buzzer or a sad face: it is a gentle amber
   underline and the narrator modelling the word (the product is tolerant "so as not to frustrate").
6. **Catalan** for every word on screen and in the voice (except the hint bubble's other language). All copy in one
   file per video (`copy.ts`) so a native speaker reviews it without reading code. Catalan typography: `l·l`, `’`,
   numbers with `Intl.NumberFormat('ca')`.
7. **List the AI tools used** to make the video in the closing sheet's "AI tools used for development".

## Style: a picture book that moves

The full recipe, with code, is in [references/estil.md](references/estil.md). In short:

- **Paper and ink.** A warm cream paper `#FBF4E4` with a static texture, warm brown-black ink `#2B2118` (never pure
  black), and gouache colours: tomàquet `#E4572E`, gira-sol `#F3B33D`, fulla `#6BAA4B`, cel `#7FB7D9`, pruna
  `#8E5BA8`, rosa `#F2A7B5`. Flat fills with a slightly offset, darker watercolour edge; shapes not quite closed.
- **The line is alive.** Outlines **boil** (redrawn every 3 frames with a new seed, 3 states looping), strokes have
  pressure (perfect-freehand), boxes and frames are rough (rough.js). This single trick is what makes it read as
  hand-drawn instead of vector clip-art.
- **On twos.** Characters and props move at 15 drawings per second (`Math.floor(f / 2) * 2`); the camera and text
  stay on ones so pans never judder.
- **Type.** **Fredoka** (rounded, chunky) for titles; **Andika** (designed for beginning readers) for every sentence
  a child reads; **Patrick Hand** for little handwritten notes. Reading text is big (≥ 64 px) on a clean paper band.
- **Frames like a book.** Scenes sit on a page; transitions are page turns, pop-ups rising from the fold, iris wipes
  and things drawn on with a pencil, not cross-fades.

## Animation: dynamic and childlike, still readable

The principles, curves and effect catalogue are in [references/animacio.md](references/animacio.md). The core:

- **Squash and stretch, anticipation, overshoot, follow-through.** Every jump crouches first, stretches in the air,
  squashes on landing and puffs dust. Springs are bouncy (damping 8–11), not the corporate damping 18.
- **Always alive.** Characters breathe, blink every 2–4 s, sway; trees and flags wiggle with noise. A frozen frame looks
  broken in this style.
- **One star at a time.** Lots moves, but the eye has one focus: the thing the sentence names. Everything else idles
  quietly. The next action starts once the previous has landed.
- **Motion lines, dust, sparkles, hearts** are allowed here (they were banned in the old keynote look), always as a
  reaction to a word: a sparkle means "you read it", dust means "it landed", speed lines mean "fast".

Characters are cut-out puppets (SVG parts with pivots), each with poses per **emotion** and clips per **action**,
mirroring the product's script `{personatges, acció, lloc, emoció}`: see
[references/personatges.md](references/personatges.md).

## Story, not a feature list

Follow one invented child and one tale, so the features become steps of a journey. The default story and a
beat-by-beat storyboard are in [references/storyboard.md](references/storyboard.md):

> **La Nur** (invented, 8, arrived in September, speaks Arabic) can't follow the class yet. In Saltacontes she reads
> a sentence aloud in Catalan — the dragon wakes up. She stumbles on «castell», taps it, hears it, tries again, and
> only then sees «قلعة». Later she *writes* her own story, and the dragon does exactly what she wrote. Her teacher
> sees, without listening to each child one by one, that Nur reads more words per minute every week.

The arc: **hook** (a tale that is frozen until someone reads it) → **the child and the need** → **read → it moves**
→ **stuck → hint after trying** → **write → it moves exactly as written** → **speak / show the class** → **the
teacher's view** → **Fet amb Aina** (one drawn flow) → **close** on the opening page, now alive.

## Workflow

1. **Brief in one sentence.** Who watches, what they must remember, how long. A teaser is 45–75 s with one idea. The
   plan-B demo video follows the 5-minute pitch with the real product recorded.
2. **Script before pixels.** One idea per scene, one sentence per idea, in `copy.ts`. Write the tale's sentences
   first: they are both the copy and the animation script (see "The one rule").
3. **Scene script as data.** Write each story beat as the product would: `{personatges, acció, lloc, emoció}` in
   `escenes.json`, and let the puppet layer play it. If the real backend can produce it, generate it with the real
   feature and pin the output.
4. **Beat grid.** At 120 BPM and 30 fps a beat is 15 frames and a bar 60 frames (playful tempo; the old videos used
   100 BPM). Scene lengths are whole bars; cuts and landings fall on beats. Every scene start, in-scene mark and
   camera key goes in `timeline.json`: picture and sound both read it.
5. **Design tokens first** (`kit/theme.ts`): paper, ink, the six gouache colours, the reading-feedback colours
   (recognised = fulla green + sparkle, current word = gira-sol highlighter, try again = amber underline), fonts and
   the boil settings.
6. **Build scenes** from `kit/` pieces. Remotion patterns and the gotchas already hit:
   [references/remotion.md](references/remotion.md).
7. **Review stills.** `COMP=<name> npm run stills`, then read the contact sheet and single frames. Check: text over
   characters, empty frames at scene starts, the reading sentence legible at half size, one clear focus per frame,
   a frozen character (nothing breathing), and that every frame would work as a page of a picture book.
8. **Sound and narration.** A picture-book soundtrack: marimba, glockenspiel, pizzicato, light hand percussion, and
   cartoon foley that *follows the animation* (a boing on the squash, a sparkle on a recognised word). Guide:
   [references/sound.md](references/sound.md). Generate the narration first (`make_vo.py`, it retimes the video), then
   effects and music from the retimed timeline.
9. **Render and watch it whole, with sound, twice**: once as a child would (is it fun?), once as the jury would (is
   every claim true and clear?).

## Voice with Aina

Matxa is the product's own voice, so the video uses it: the **narrador** reading the tale, the **characters** (one
Matxa voice each, `"0"`–`"7"`), and the **child** reading aloud (a lighter voice, or an adult team member with
consent; never a real child). Called through the backend's `/api/tts`, so the key never enters `video/`. The event's
Matxa is central Catalan only. Lines live in `src/conte/<video>/narracio.json`. The voice sets the timing. Details:
[references/sound.md](references/sound.md).

## Choosing the tool

| Need | Use | Why |
| --- | --- | --- |
| Teaser, animated tale, story scenes, pitch intro | **Remotion** (this repo) + the storybook kit | Deterministic frames: exact words, exact sync with the voice, re-render after any change |
| The real product working (read, write, teacher view) | Screen capture of `frontend/` (Playwright `recordVideo`, or OBS) composed in Remotion with `<OffthreadVideo>`, on a drawn tablet or classroom board | A scripted capture can be re-recorded with one command after a UI change |
| Character drawings | Our own SVG puppets (code) or drawings a team member makes by hand and scans | Ours, licence-clean, consistent across scenes |
| Generative images or video | Not for characters, text or UI. At most a curated background texture | Inconsistent characters between shots; and the product's pitch is that it does *not* use generative video |

For deeper Remotion API help, install the official skills inside `video/`: `npx remotion skills add`.

## What makes it explain well (and stay fun)

More in [references/craft.md](references/craft.md):
- **Hook in 3–5 s:** a picture-book page that is grey and still, and one line: «Aquest conte no es mou… fins que
  algú el llegeix.»
- **Text, then motion.** The sentence appears, a word lights up, then the drawing reacts. Never the other way round.
- **One idea per scene,** at most 12 words of new text besides the tale's sentence; hold it (words ÷ 3) + 1 s.
- **Same stage, changing.** The same page and characters come back, now doing more. End on the opening page, alive.
- **Bounce with intent.** Big squash-and-stretch for characters, small and quick pops for UI, calm camera. Never
  linear except constant things (a spinning wheel, clouds drifting).
- **Sound follows the drawing,** and the music leaves room for the voice.

## Files

```
video/
  src/conte/kit/       storybook kit: theme.ts, fonts.ts, anim.ts, Paper.tsx, Ink.tsx, fx.tsx,
                       personatges/ (Drac, Nur), decorats/ (Cova, Castell, elements)
  src/conte/mostra/    composition Conte, the pattern to copy: copy.ts, escenes.json, timeline.json, Mostra.tsx
  src/conte/<video>/   the same files (+ timeline.base.json → timeline.json, vo.json, narracio.json once voiced)
  public/textures/     paper.jpg, grain.jpg, wash.png (generated by scripts/textures.py, committed)
  public/fonts/        Fredoka, Andika, Patrick Hand (+ the old Roboto…), OFL, loaded offline
  scripts/             stills.mjs, synth.py (add the storybook palette), make_vo.py, make_audio_<video>.py
  src/teaser/, src/fx/ helpers to reuse; src/aina/, src/mapa/: previous ideas, reference only
```

A new video = a new folder under `src/conte/` and a new `<Composition>` in `src/Root.tsx`.
