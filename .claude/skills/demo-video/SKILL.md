---
name: demo-video
description: Make or edit videos with code for the AinaHack demo — teasers, the plan-B demo video, pitch intros, animated maps and data, motion graphics of the product, captions or soundtrack — using the Remotion project in video/. Use whenever someone asks for a video, teaser, trailer, animation, motion graphics, explainer, screen-recording edit, demo recording or "something visual that moves" for Saltacontes, our AinaHack 2026 project, even if they do not name Remotion. Covers the story for the current idea (docs/idea.md), the AinaHack visual style, drawing and flying over the real map of Catalonia, showing sourced figures, scripting in Catalan, beat-grid timing, synthesised sound, review stills, rendering and the event rules a video must respect.
---

# Demo videos with code

Videos are code in `video/` (Remotion 4, React + TypeScript), rendered to MP4 with no editor.
**Read `docs/idea.md` first**: the video tells the current idea. If it is still a template, ask the team for the
one-sentence pitch before writing any script.

What already exists (all made for the team's **previous** ideas: reuse the systems, never the scripts or the copy):
- `video/src/aina/` (composition `TeaserAina`): the **style reference**. A 60 s teaser in the AinaHack look with clean components (`Reveal`, `SectionHeader`, `NumberPanel`, `BlackBox`, `PinkBars`, `Wipe`). Too much of it is text on white. Reuse its style system, not its script.
- `video/src/teaser/` (composition `Teaser`): an earlier dark version that the team found generic. Reuse only `anim.ts` and `ui/bits.tsx`.
- `video/src/mapa/` (composition `Efectes`, 35 s): **the map of Catalonia and the effects library at work**. It flies over the real map (947 municipalities) and uses every effect in `video/src/fx/`. Use it when the idea is about places. The catalogue of effects, what each one means and its timing are in [references/effects.md](references/effects.md); the map recipe is in [references/mapa.md](references/mapa.md) (its storyboard is the previous idea's: an example of the method).

```bash
cd video && npm install          # once (Node 22, ffmpeg; Remotion downloads its own headless Chrome)
npm run studio                   # live preview with a timeline scrubber
COMP=TeaserAina npm run stills   # 2 stills per scene + contact sheet → out/stills/<comp>/
node scripts/stills.mjs 500 812  # specific frames
npm run vo                       # narration with Matxa (backend running with a real TTS); --dry / --reset
npm run render:efectes           # soundtrack + MP4 of the map showcase (--concurrency=1: more crashes the browser on 15 GB RAM)
npm run render:aina              # the same for TeaserAina
```

## Rules a video must respect (check every one before rendering)

1. **No public posting before the closing** (rule 5.9): upload the demo video **unlisted** (YouTube/Vimeo) for the closing sheet on Sat 12 Dec 12:00–14:00; no social posts. Share files privately.
2. **No third-party logos or brands** (15.5): no Generalitat, Idescat, ICGC, AINA or BSC logos, no "Aina Hack" wordmark; no real website imitated without a "demo" mark. Names as plain text are fine ("Font: Idescat").
3. **No identifiable people** without written consent (15.6): invented examples, no real names or faces; real voices only with consent.
4. **Every figure is real and sourced, or labelled as invented.** Read figures from data pinned in the repo at build time, never type them by hand. Show the source and year under each one: `Font: Idescat · 2025`. If the map is used, its boundaries are ICGC data: credit them in the closing sheet ("Límits: ICGC").
5. **The product rules of `AGENTS.md` and `docs/idea.md` hold on screen too**: show what the product really does with the AINA models, label invented examples (`Exemple inventat per a la demo`), and never show a real person, party or organisation as an example.
6. **Catalan** for every word on screen and in the voice. Keep all copy in one file (`copy.ts`) so a native speaker can review it without reading code. Write numbers the Catalan way (`13.303`, `211,5`, `64 %`): format with `Intl.NumberFormat('ca')`.
7. **List the AI tools used** to make the video in the "AI tools used for development" list of the closing sheet.

## Style: the AinaHack look, made more visual

The look comes from the organisers' slides and agenda (`COSAS-DE-AINA/`, not in git). What stays from `TeaserAina`:
- A white page with one red `#E62927` for emphasis, pale pink `#FBDEE0`, black, and grey `#D9D9D9`.
- **Roboto** only: 900 for statements, 300 for the light second line, 500 for section titles.
- The slide grammar: a header made of a red bar from the left edge and a red title; the black rounded box for lists; the black block bottom-right on the closing card; pink bars with a slanted bottom for act transitions.

What changes to make it **visual and professional**:
- **The product is the hero.** Its real screen, or the thing it acts on (for an idea about places, the map of Catalonia drawn from the real 947 municipalities, with the camera flying over it), is on screen in most scenes. Text sits on top of the picture, not instead of it. At most **two text-only screens** per video (the hook line and the name).
- **Show the data, do not write it.** A figure enters as a shape:
  - a bar that grows, compared with a reference;
  - a shape filling with colour;
  - a dot that lands where it belongs.
  The number counts up in sync with its shape, and its source line fades in last.
- **One visual system, used everywhere.** One grid, one type scale, one card, one map style, one camera curve: see "Visual system" in [references/mapa.md](references/mapa.md). Same element, same place, every scene. A professional video is a consistent one more than a busy one.
- **Real product, real voice.** In the last third, show the real `frontend/` screen, captured and framed cleanly. Let the audience *hear* the AINA voice (Matxa): a Catalan voice answering is the most memorable thing we have.
- **Animated, with meaning.** Every effect says something: a pulse means "here", an odometer means "counted", bars mean "compared", an arc means "this is about that place", a highlight means "this is the part". At most two things move at once. The full catalogue is in [references/effects.md](references/effects.md).
- **Finish with restraint.** Thin hairlines (`#E5E5E5`), 12 px corners, one soft shadow for cards that float over the map. No grain, glows, gradients, HUDs or per-scene model chips.

## Story, not a feature list

Follow one person and one need, so the features become steps of a journey. Write the one-sentence story for the
current idea here once `docs/idea.md` is settled:

> _(e.g. «A [who] needs [what]; she asks in Catalan, by voice; the product [does X with AINA] and she [result].»)_

The arc:
1. **Hook:** one image and one line about the problem (a real, sourced figure if we have one).
2. **The person and the need.**
3. **The question or input**, by voice, in Catalan.
4. **What the product does** (the AINA models at work, shown, not listed).
5. **The answer / result**, with its source or proof.
6. **The wow detail** (the accent, the speed, the thing nobody else does).
7. **Made with Aina:** one flow diagram.
8. **Close:** the name and the promise.

Cut every step the story does not need. [references/mapa.md](references/mapa.md) shows how the previous idea's
storyboard was built beat by beat.

## Workflow

1. **Brief in one sentence.** Who watches, what they must remember, how long. A teaser is 45–75 s with one idea. The demo video (plan B) follows the 5-minute pitch, with the live demo recorded.
2. **Script before pixels.** One idea per scene, one sentence per idea, written into `copy.ts`. Pick the real examples and figures now, and check that every comparison is fair (rates and per-capita values, never an absolute count against a total).
3. **Beat grid.** At 100 BPM and 30 fps, a beat is 18 frames and a bar is 72 frames. Scene lengths are whole bars, and cuts land on downbeats. Every scene start, every in-scene event ("marks") and every camera keyframe go in `timeline.json`: the picture and the sound both read it.
4. **Design tokens first** (`theme.ts`): the palette above, plus the product's own state colours if it has any (e.g. ok green `#2E7D32` ✓, warning amber `#F9A825` ?). Always pair each colour with an icon or a word, so it reads without colour.
5. **Build scenes** from the effects in `src/fx/` and the `aina/ui.tsx` pieces. If the video uses the map, `src/mapa/Mapa.tsx` is one component that stays mounted the whole time, driven by `cameraAt`, so it never cuts; overlays are timed in absolute frames because they share the camera (see `Efectes.tsx`). `scripts/geo.py` regenerates `geo.json`/`dades.json` from ICGC boundaries and EMEX figures that live in the previous project's repo; the generated files are already here. Remotion patterns and the gotchas already hit are in [references/remotion.md](references/remotion.md).
6. **Review stills, not just the studio.** Run `COMP=<name> npm run stills`, then read the contact sheet and individual frames. Check:
   - text overlaps and clipped cards;
   - empty frames at scene starts;
   - legibility at half size;
   - figures that match their pinned source;
   - whether every frame would work as a poster. If one would not, it has too much text or too little picture.
7. **Sound and narration.** The style is a product keynote, not a cartoon: the music leads, and only a few quiet effects mark the moments that matter (no ticks, pings or bells). Effects, music and voice are three layers with one job each. The full guide is in [references/sound.md](references/sound.md). Generate the narration first (`make_vo.py`): it retimes the video to the voice. Then build effects and music from the retimed `timeline.json` (`make_audio_<video>.py`), with the music ducked under the voice.
8. **Render and watch it whole, with sound, twice**: once for the story, once for the details.

## Voice with Aina

The voice is the product's wow, so the narration uses the real thing: Matxa, called through the backend's own `/api/tts`, so the key never enters `video/`. Typical voices: the narrator, the person who asks, and the product answering. Lines live in `src/<video>/narracio.json`, and figures are written in words by code from the data. The event voice is central Catalan only; other accents need a local multi-accent Matxa (`TTS_PROVIDER=local`). The voice sets the timing. Details, commands and rules are in [references/sound.md](references/sound.md).

## Choosing the tool

| Need | Use | Why |
| --- | --- | --- |
| Teaser, pitch intro, animated map and data | **Remotion** (this repo) | React/TS and deterministic frames: exact text and numbers. Free for individuals and very small companies (remotion.dev/docs/license) |
| The real product working | Screen capture of `frontend/` (Playwright `recordVideo`, or OBS) composed in Remotion with `<OffthreadVideo>` | A scripted capture can be re-recorded with one command after a UI change |
| Same, in plain HTML + GSAP | HyperFrames (HeyGen, Apache-2.0) | Agent-first CLI |
| B-roll, mood shots | Generative video | Only curated, never for UI, maps or numbers |

For deeper Remotion API help, install the official skills inside `video/`: `npx remotion skills add`.

## What makes it explain well

The short version; the research and sources are in [references/craft.md](references/craft.md):
- **Hook in 3–5 s**, with an image and one line together.
- **One idea per scene**, with at most 12 words of new text. Keep it on screen long enough to read twice: words ÷ 3 + 1 s.
- **Show, then label.** The shape appears first, then its name and figure next to it, never in a distant legend.
- **Continuity.** The same stage stays and the camera moves, instead of cutting to a new picture. End by returning to the opening view, now changed by what the product did.
- **Motion with intent.** Ease-out to enter, ease-in to leave, ease-in-out for camera moves. Stagger items by 3–6 frames, never move anything linearly, and keep at most two things moving at once.
- **Sound carries the mood.** Music leads, and an effect marks only the moments that matter. Change chords on the cut and leave half a second of air before the name.

## Files

```
video/
  src/aina/          style reference: timeline.json, copy.ts, theme.ts (AinaHack palette), fonts.ts,
                     ui.tsx (Reveal, SectionHeader, NumberPanel, BlackBox, PinkBars, Wipe), scenes.tsx
  src/teaser/        first dark teaser; reuse anim.ts (prog, pop, rise, exit) and ui/bits.tsx
  src/fx/            effects library: camera.ts (cameraAt, toScreen), effects.tsx (Pulse, DotDrop, ArcFly,
                     LeaderLabel, Odometer, Bars, Highlight, Waveform, Words, LiftCard, ripple)
  src/mapa/          (previous idea) Mapa.tsx (the real map), Efectes.tsx (showcase), geo.json + dades.json (from scripts/geo.py),
                     narracio.json (voices + lines), timeline.base.json (edit this) → timeline.json + vo.json (make_vo.py)
  scripts/geo.py     projects the ICGC map to SVG paths and copies EMEX figures (needs the previous repo's frontend/mapa/data)
  scripts/synth.py   shared instruments + Mixer (buses fx / music / vo, ducking)
  scripts/make_vo.py narration with Matxa via the backend's /api/tts; retimes the video to the voice
  scripts/make_audio_efectes.py  effects + music + narration for Efectes (make_audio_aina.py: the old teaser)
  scripts/stills.mjs review stills + contact sheet → out/stills/<comp>/ (git-ignored)
  public/fonts/      Roboto and others (OFL), loaded offline; public/audio/ is generated, git-ignored
```

A new video means a new folder under `src/` and a new `<Composition>` in `src/Root.tsx`.
