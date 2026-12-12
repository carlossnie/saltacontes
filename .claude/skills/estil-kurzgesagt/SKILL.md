---
name: estil-kurzgesagt
description: Visual and motion style pack inspired by Kurzgesagt-like flat vector animation — lineless rounded shapes with real volume (gradient bodies, crescent shadows from one light, two-face faceted forms, cylinder shading), a deep saturated blue-shifted palette, bloom, god rays, aerial depth (far planes mixed toward the horizon), vignette and dark foreground framing, richly detailed layered environments with parallax, and very fluid, dynamic 60 fps motion full of vector effects (speed lines, trails, shockwave rings, particle bursts, light shafts, ambient particles). Works for any tale and situation (day, night, indoors, underwater, weather, calm or adventurous) while never changing WHAT is drawn: a dragon stays a dragon a small child recognises at once. Use when creating or styling Saltacontes 2D scenes, tales or videos in a "Kurzgesagt", "flat vector", "infographic", "cosmic" or "modern motion graphics" look. Load animacio-principis-disney and animacio-escenes alongside this skill (and demo-video for Remotion work).
---

# Estil «Món vectorial» (Kurzgesagt-like flat vector)

A saturated, lineless vector world: every shape is a rounded solid lit from the scene's one light, with a crescent
shadow and a soft glow where light lives. Places are deep, layered and full of small details; motion is continuous,
springy and confident, with many vector effects that **amplify** the action the child just read.

Pack `id`: `vectorial`; `nom` (Catalan, picker): **«Món vectorial»**; SVG id prefix: `vec-`.

**Unified from three ideas**, rewritten for Saltacontes (never copy third-party files: licences, `docs/skills.md`):
design tokens + a mandatory layered composition, an entrance rhythm with overshoot and a payoff pulse, and a
storyboard written before code. **Never copy the channel's birds, characters or artworks.**

## Rule 0 — the style changes HOW, never WHAT (read before drawing anything)

Other style skills drifted: they "stylised" a dragon into a blob, a bird or a planet. This one must not. The asset
is defined by the **sentence and the catalogue id**; the style only decides line, colour, light, texture and motion.

1. **Identity first, style second.** Draw each subject from its identity sheet in
   [references/subjectes.md](references/subjectes.md) (must-have traits, canonical colours, silhouette), *then* apply
   the vector rendering. If a stylisation removes a must-have trait, drop the stylisation, not the trait.
2. **Silhouette test.** Fill the character black: a 4-year-old must still name it in one second («un drac!»). Every
   character shows its key traits in profile (the drac: snout with nostrils, horns, spiky back, bat wings, long tail
   with a spade tip, four legs with claws, belly plates).
3. **No metaphors, no substitutions.** Never turn a subject into a symbol, an icon, a planet, a comet, an
   abstract shape, another species or a mascot of the style. A `castell` is a castle with towers, battlements,
   a gate and flags, not a diagram of one.
4. **Canonical colours where children have one** (a green or red dragon, a grey wolf, an orange fish, a green
   tree, a blue sea). Accents decorate details (belly, scarf, flag), they never recolour the identity.
5. **Same rig, same proportions.** Use the archetypes and pivots of `animacio-escenes/references/accions.md`. Big
   head and friendly eyes are fine; changing the body plan is not (a quadruped stays on four legs).
6. **The setting comes from the text.** Stars, moon, rain, snow, sunset and night only appear when the sentence or
   the tale says so (see *Situations*). The default is day. Style effects never add a character, object, time of
   day or weather the text did not give.
7. **Effects are paint, not content.** A speed line, a sparkle or a halo may never be readable as a new object
   (no sparkle shaped like a creature, no trail that looks like a second dragon).

8. **Build from anatomy, never from circles.** A version built from stacked ellipses (ball body, ball head,
   capsule legs) was judged "too circular, they don't look like what they represent". Draw each body part as a
   smooth outline through **anatomical landmarks** (`forma(points)`: chest, shoulder, back, hip, rump, haunch,
   belly; a point `[x, y, 0]` is a sharp corner for ears, claws, fins and beak tips) and necks, tails and limbs as
   **tapered tubes** along a curved centre line (`tub(points, w0, w1)`). Quadrupeds get a torso longer than tall,
   a thigh/haunch mass, jointed legs and paws; heads get the species' snout length and ear shape (pointed cat and
   wolf ears, floppy dog ears, long rabbit ears). Circles are only for eyes, noses, cheeks and fluffy tails.
   Review all characters side by side, mouths hidden, at stage size: each must be nameable at a glance.

## Other non-negotiables (on top of `animacio-escenes`)

- **Persistent, opaque background.** The `fons` layer is opaque in every frame; a place change brings the new place
  **over** the old one, never fading both: no transparent/white frame, ever.
- **Kind and calm.** Nothing scary: `espantat` is a cartoon shiver, the `llop` a round smiling picture-book wolf, no
  teeth, no explosions, no darkness that hides faces. No more than 3 flashes/s (photosensitivity).
- **Hierarchy.** Ambient life is rich but low-contrast and slow; the star's action and its effects are the brightest,
  fastest things on screen. One star at a time.
- **Pills** (labels) only with words of the sentence and only if the page asks (`opts.etiquetes`).

## Design tokens

Full object, canonical subject colours and skin tones in [references/tokens.md](references/tokens.md).

| Token | Values | Use |
| --- | --- | --- |
| Day sky | `#16307A` → `#2B63C6` → `#5CB5EE` → `#B8E6F5` → warm `#FFE6C2` horizon | Default for every outdoor place |
| Sunset | `#2B2A6B` → `#C2477A` → `#FF9F43` | Text says «vespre», «posta», «capvespre» |
| Night | `#080C2A` → `#1A1850` → `#3A2468` | Text says «nit», «lluna», «estrelles», or the tale is a bedtime night |
| Underwater | `#0B4F8A` → `#1676B8` → `#36B9F2` | Someone `nedar`s in `mar`/`riu` (camera under the water line) |
| Interior | warm wall `#F3E3C3` → `#E8C99A`, floor `#B9825A` | `casa`, `escola` seen from inside |
| Accents | coral `#FF5E6C`, tangerine `#FF9F43`, sun `#FFD166`, mint `#3DD6B0`, cyan `#36B9F2`, violet `#9B6BFF`, pink `#FF7EB6` | Details, FX, pills (≤ 3 per scene + canonical colours) |
| Shadow / highlight | same hue −18 % / +14 % lightness | Crescent shadow / lit gradient on every solid |
| Face ink | `#141A3A` | Pupils, mouths, brows, tiny creases. Never outlines |
| Type | `Poppins` 600 (OFL, vendored into `frontend/comu/fonts/` if added) or `system-ui` | Pills, captions |

## The look (what makes it Kurzgesagt, not "flat clip-art")

A first version with flat fills and pale colours was judged "simplistic, nothing like Kurzgesagt". These rules are
what closed the gap; implementation in `frontend/comu/motor/estils/vectorial.js`.

- **One light per scene.** The sun (`SOL`) sits top-left, exactly where every crescent shadow, mountain face and
  shaft says the light comes from; a shadow that contradicts the sun is the first thing that breaks the illusion.
  No sun in caves; shafts and rays fade out at night. Characters take the scene's light: a colour matrix on the
  actors layer (`#vec-ambient`) darkens and cools them at night, warms them at sunset; by day no filter at all.
  Every grounded character has a soft **contact shadow** that shrinks and fades as it rises.
- **Volume on every solid** (`sol`, `bol`): diagonal gradient body (light top-left → base), a hard **crescent
  shadow** on the far side, and on round forms a soft white **specular spot**. All clipped inside the shape; no
  outlines and **no stroked rim**: an offset stroke reads as an inner outline.
- **Faceted forms split into two faces** (`cares`): mountains, pines, roofs, cones, crystals, rocks, sails have a
  lit face (vertical gradient) and a shaded face with a hard edge between them. **Cylinders** (`cil`: towers,
  trunks, chimneys, masts, lamp posts) get a horizontal light → base → shadow gradient. **Blocks** (`bloc`:
  houses, school, buildings) show a darker side face for depth.
- **A palette per place** (`PAL`): its own sky (4 stops, top → horizon) and one dominant hue family for far, mid
  and near planes, plus one warm accent (gold sparkles, flowers, windows). Never a rainbow: effects and flowers keep
  to the accent; characters keep their canonical colours. Shadows shift toward blue, never grey.
- **Aerial depth, value plan:** far planes are their colour mixed toward the horizon colour (`mix`, 0.5 far → 0.1
  near), so the frame reads light far, mid in the middle, dark in the foreground corners. Never a haze rectangle
  laid over the landscape (it reads as a sheet).
- **A composition per place**, not one template with a different prop: forest = three jagged pine silhouettes
  (`boscLinia`); mountain = a range of snow peaks; castle = far peaks on the left, patchwork fields and a village
  (`camps`, `poble`), a hedge (`copesLinia`); river = a valley under one peak; school = town and fields; city =
  skyline blocks. Ground detail in clusters (a tuft family, a flower, a stone), never an even grid.
- **Light:** a large **bloom** around the sun or moon, a few soft-gradient **god rays** (`#vec-raig`, they breathe,
  not spin), a warm horizon glow, glowing windows and crystals at night (radial gradients, never blur filters on
  moving groups).
- **Framing:** dark foreground leaves and bushes in the bottom corners (`davant`), a screen-space **vignette**,
  and a subtle grain overlay. They give the "frame of a film" look; keep them out of the action slots.
- **Clouds:** white bumps with a flat lavender underside (hard edge), plus a couple of highlight puffs.
- **Faces: minimal.** Dark oval eyes with one glint (pupils `.nina` follow the gaze), no white sclera, no blush,
  no tongue; the far eye smaller (3/4 view). Feelings read from brows (inside the emotion mouth groups) and posture.

```js
// The core of the volume model (see vectorial.js for cares, cil, bloc, boira, serra, pic):
const sol = (d, c, o = 6) => `<clipPath id="vec-c${hash(d)}"><path d="${d}"/></clipPath><g clip-path="url(#vec-c${hash(d)})">
  <path d="${d}" fill="${K[c][2]}"/>                                                   <!-- shadow colour -->
  <path d="${d}" fill="url(#vec-g-${c})" transform="translate(${-o} ${-o * 0.8})"/></g>`; // lit body leaves a crescent
```

## Rig extras and style hooks (engine support)

The engine animates these when a style draws them; other styles are unaffected.

- **Far legs** `pota-e2`, `pota-d2` swing opposite to their near pair: quadrupeds trot on diagonal pairs instead of
  rocking like a toy horse. **Knees** `<part>-baix` (a child group of the leg, pivot at the knee) bend while that
  leg swings forward. Paint the shin *before* the thigh inside the part, so the knee never shows a seam.
- **Pupils** `.nina` inside `data-ull` slide with the gaze (`mira`).
- Pack hooks: `transicio(e, canvia)` owns the change of set (here an iris that closes, swaps the place, opens);
  `pausa` holds a beat after each action group; `remat(e, actors)` is the sentence's payoff (a ring of light and
  rising motes). Background life in `tick`: tree crowns and grass sway from their base, wave bands drift on
  separate phases.

## Detail standard (high detail, still readable)

Detail goes to **places and secondary surfaces**; silhouettes and faces stay clean.

- **Places: 6 depth planes** (sky, far, mid-far, mid with the hero object, ground, foreground `davant`), each in
  its own value band (far = lighter and less saturated, near = darker and richer). 40–90 static elements per place:
  windows with frames and sills, brick or stone rows as rounded rects, roof tiles, flags, chimneys with smoke,
  layered foliage clusters (3 greens), grass tufts, flowers, pebbles, mushrooms, fences, waves with foam caps,
  shells, reeds, crystals, distant birds as tiny ticks only if the place is outdoors and the text allows life.
- **Characters: 3-value shading** (lit gradient, base, crescent shadow) on every part, plus a second-order detail
  layer: belly plates, scale or fur patches, spots, toes/claws as rounded nubs, hair locks, cloth folds, buttons,
  a crown jewel, armour rivets. 30–60 nodes per character; every detail sits inside its part so the rig moves it.
- **Hero object** of each place (`objecte(lloc)`) is the most detailed element; it anchors relations (`sobre`,
  `dins`, `darrere`).
- **Readability guard:** detail density falls towards the action path and the faces; nothing busy behind a face;
  the star keeps the strongest value contrast in the frame.

Place-by-place and subject-by-subject identity and detail lists: [references/subjectes.md](references/subjectes.md).

## Composition: layers and camera

| Layer | Engine layer | Contents | Parallax |
| --- | --- | --- | --- |
| Sky | `fons` | Opaque gradient + sun/moon/stars/clouds per situation | 0.1× |
| Far + mid-far | `fons` | Silhouettes (hills, skyline, reef) in 2 light values | 0.25× / 0.4× |
| Mid | `fons` (top group) | Hero object and ground plane | 0.7× |
| Actors | `actors` | Characters | 1× |
| Foreground | `davant` | Pieces that hide actors (rocks, grass, waves, door frame, cave mouth) | 1.3× |
| FX + UI | `fx` + DOM | Action effects, celebration, pills, caption (text, `textContent`) | 1× / fixed |

- **Living camera** (a transform on the layer stack, never a jump cut): drift a few px per second, follow the star
  with a lagged spring (`f 0.8 Hz, ζ 0.9`), push in 3–5 % on the payoff, ease back after. Parallax comes from the
  camera offset × the layer factor. Clamp so no edge of the background ever shows.
- **Safe area:** no action path or pill in the bottom 14 % (reading controls, caption) or within 6 % of the edges;
  arcs are clamped so the whole actor stays in frame.

## Motion: very fluid and dynamic (with `animacio-principis-disney`)

- **60 fps continuous** (`passos: 0`). Nothing teleports; everything eases or springs. Every travel has
  anticipation → launch with stretch → arc → contact with squash → overshoot → settle.
- **Springs:** body `f 2.8 Hz ζ 0.45`, head `2.6 Hz ζ 0.5`, wings/tail/fins/hair/cape `2.2 Hz ζ 0.32` (generous
  follow-through), ears `2.4 Hz ζ 0.3`. Lean into acceleration, bank along the path, secondary parts trail velocity.
- **Staggered entrances** 80–120 ms apart: place layers slide in by depth (far first), hero object pops with
  `easeOutBack` (1.4–1.6), characters arrive by their archetype (walk in, fly in, swim in, a bouncy drop for
  `arribar` from the sky only when the text says so).
- **Sentence rhythm** (fits the engine's 1.8–3 s): *setting* 0–0.3 s (new pieces enter, caption appears) →
  *action* 0.3–1.6 s (the verb, big) → *payoff* 1.6–2.6 s (settle, one pulse 1 → 1.06 → 1 in 350 ms, glow breath,
  celebration burst, camera push-in).
- **Place changes:** the new place wipes in over the old with a parallax slide (far layers slower) or a circular
  iris from the star; 500–700 ms; characters that stay keep moving through it.
- **Reduced motion:** no travel, camera, parallax or particles; 200 ms fades in place, faces still change.

## Effects library (lots of them, all vector, all serving the action)

Full recipes (shapes, counts, timings, pooling) in [references/efectes.md](references/efectes.md). Summary:

| Trigger | Effects |
| --- | --- |
| Any travel | Speed lines (capsules along velocity, 3–6), soft trail of 3 fading ghost capsules behind the body, stretch on velocity |
| `volar` | Wing-beat air puffs, swirl lines at take-off, wind streaks, cloud wisps parting, landing shockwave ring |
| `correr`, `caminar` | Dust puffs (circle clusters) on footfalls, small ground-crack-free scuffs, skid streaks on stop |
| `saltar`, `caure` | Anticipation squash dust, apex sparkle, landing shockwave ring + dust crown + 3 dizzy stars for `caure` (gentle) |
| `nedar` | Ripples, bubbles rising with wobble, splash droplets in arcs, light caustics on the ground |
| `dormir` | Rounded «z» rising and swaying, slow halo breath, dim of ambient particles |
| `menjar`, `parlar`, `cantar` | Crumb pops; speech bubble with «…»; notes on arcs with a soft glow |
| `ballar`, `riure` | Beat rings on the floor at 2 Hz, confetti-free sparkle bursts, colour-shift halo |
| `plorar` | Tear drops with tiny splash rings, a soft blue tint on the halo |
| `amagar`, `mirar` | Rustle lines on the hiding piece; a sparkle in the eyes; gaze line of fading dots (never an arrow) |
| `abracar`, `arribar` | Heart pop with ring; arrival dust and a hello sparkle |
| Emotions (`onEmocio`) | `content` warm halo + sparkles; `trist` cooler light + drizzle cloud only over the actor; `enfadat` steam puffs; `espantat` shiver lines + sweat drop; `sorpres` «!» with burst ring; `cansat` slow yawn bubble + dim |
| Ambient per place | Drifting clouds, leaves and pollen (`bosc`), seagulls far away and sparkles on water (`platja`, `mar`), river flow capsules (`riu`), glowing crystals and dust motes (`cova`), smoke from chimneys (`casa`, `ciutat`), flags waving (`castell`), snow/rain/fireflies/stars only when the situation says so |
| Celebration (`espurna(i)`) | Four-point stars, circles and rings in accents, radiate with drag, spin, fade |

Rules: pooled nodes (create at `prepara`, reuse), only `transform` and `opacity` per frame, ≤ 120 live particles,
deterministic (seeded hash, no `Math.random()` at draw time), every effect ends by itself.

## Situations: generalise to any tale

The pack must look right for **any** combination the script allows (≤ 4 characters × 17 actions × 7 relations ×
6 emotions × 11 places) and for any tale of the library. Decide the situation only from the script and the sentence
text (`opts.text`) and the tale so far; never invent it.

| Situation | Trigger | Visual answer |
| --- | --- | --- |
| Day (default) | Nothing else said | Day sky, sun with halo, drifting clouds |
| Sunset / night | «vespre», «posta» / «nit», «lluna», «estrelles», «fosc» | Sunset or night tokens; night: seeded starfield (40–70, 20 % twinkle), moon with crescent shadow and halo; windows glow; characters cooled and darkened by the ambient matrix, never black |
| Weather | «pluja», «plou», «neu», «neva», «vent», «tempesta» | Rain streak capsules / round snowflakes with sway / wind streaks and bending foliage; a storm is a grey sky with soft rain, never lightning flashes |
| Indoors | `casa`, `escola` + «dins», or the tale is inside | Interior tokens: wall, floor, window with the outside sky, furniture as rounded blocks |
| Underwater | `nedar` in `mar`/`riu` | Camera under the water line, caustics, bubbles, seaweed sway |
| `cel` | Place is the sky | Clouds in 3 depths, no ground: everyone flies or floats |
| Mood of the tale | Emotions in the script | Calm/bedtime → slower ambient, fewer particles; adventure → more speed lines and camera follow; sad → cooler light, never dark faces |
| Unknown id from a new tale | Not in this pack yet | Build it from its archetype + an identity sheet (add one to `subjectes.md` first) — or use the engine's fallback; never draw a random lookalike |

## Remotion (videos) with the same tokens

For `video/` (skill `demo-video`): same tokens and identity sheets; animate only from `useCurrentFrame()`, seeded
randomness, `spring({frame, fps, config: {damping: 14, stiffness: 120}})` for entrances, `Easing.out(Easing.back(1.4))`
for pops. One persistent `<AbsoluteFill>` background under every `<Sequence>`; transitions only move or fade the
foreground. Storyboard first: one row per beat (frames, on-screen, spoken line, effects, easing); sync the payoff
pulse to the stressed word.

## Workflow

1. **Storyboard** each sentence: the three beats, the situation row, which layer holds each element, entries,
   effects, timing.
2. **Identity sheet before drawing** a subject (`subjectes.md`); draw it, run the silhouette test, then shade and
   detail.
3. Draw `drac`, `nena` and `castell` first, register the pack in `ESTILS` (`frontend/comu/escena.js`), open
   `/static/galeria/index.html?estil=vectorial&moviment=ple` and `/static/galeria/cataleg.html?estil=vectorial`.
4. Step to anticipation, apex, contact and payoff with the stepping snippet of `animacio-escenes` and screenshot;
   then the remaining ids, every action and every situation row.
5. Add the style to the table in `animacio-escenes/SKILL.md` and to the profile style picker.

## Check

- [ ] **Fidelity:** every catalogue character passes the silhouette test and shows all its must-have traits; every
      place shows its identity elements; nothing on screen that the script or sentence did not give.
- [ ] Day by default; night, sunset, weather only with their trigger words.
- [ ] Lineless and rounded; volume model on every solid (gradient, crescent, two faces, cylinders) lit from the sun's side; a palette per place; aerial depth; contact shadows; bloom, soft rays, vignette, foreground framing.
- [ ] 6 depth planes per place, detail standard met, faces and the action path stay clean.
- [ ] Fluid: no teleports, springs on every part, camera never cuts; `fons` opaque through every place change.
- [ ] Each action shows its effects; ambient life on every place; ≤ 120 particles; 60 fps on a school Chromebook.
- [ ] Reduced motion: fades only. White pill text contrast ≥ 4.5:1.
- [ ] `python -m pytest -q tests` green; gallery runs to the end with no console errors.

## Pitfalls

- Flat fills, pale pastel colours and heavy haze: reads as generic clip-art, not Kurzgesagt. Volume model,
  deep palette, haze only as a separator.

- "Stylising" the subject away (blob dragon, abstract tree): fix the identity, keep the style.
- Night and stars as a default look: only with trigger words.
- Effects louder than the action, or effects that read as objects.
- More than 3 accents: a sticker sheet. Glossy multi-stop "button" gradients: keep gradients inside the volume model. `#000` black: always navy-violet.
- Blur filters on moving groups, unpooled particles, `Math.random()` per frame: jank and non-determinism.
- Fonts from a CDN break the no-live-dependency rule and the CSP.
