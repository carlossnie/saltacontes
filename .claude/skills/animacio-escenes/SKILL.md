---
name: animacio-escenes
description: Build or change the in-app 2D animation engine of Saltacontes — the scenes that come alive inside the web app when a child reads a sentence aloud (Llegir) or writes a story (Escriure) — with fluid, natural, child-friendly motion. Covers frontend/comu/escena.js and its pinta(stage, escena) contract, character rigs with springs, walk/fly/swim cycles, the 17 catalogue actions, the 7 relations (per sobre, per sota, dins…), the 6 emotions, transitions between sentences, the style-pack interface shared by the estil-* skills, performance on school devices, reduced motion and testing. Use whenever someone asks for animations in the app, the scene engine, characters moving, a scene that does not look natural or smooth, a new action, emotion, relation, character or place, or a new visual style for the lessons, even if they only say "make the dragon move better". For the look of a specific style, also load its skill (estil-conte-dibuixat, estil-paper-retallat, estil-plastilina, estil-ombres-xineses). Not for the demo video (that is demo-video).
---

# Animated scenes inside the app

In Saltacontes the animation **is the reward for reading**: the child reads «El drac vola per sobre del castell»,
the backend recognises it and returns a scene script, and the stage plays exactly that. In Escriure the same engine
plays the child's own sentences. This skill is how to make that engine move like a good children's cartoon: fluid,
natural, warm, and always faithful to the sentence.

**Read first:** `contracts/escena.md` (the scene script and catalogue), `frontend/AGENTS.md` (no build, CSP, Catalan
UI), the product rules in `docs/idea.md` (the scene shows exactly what the text says; kind to the child).

## Where it lives

- `frontend/comu/escena.js`: what the pages import, `await pinta(stageEl, escena, {text})`. It keeps one engine per
  stage (a new one if the page empties the element: Llegir does it when a tale opens, Escriure for each story), runs
  the cast (enter, stay, leave on a change of place), the place, emotions, and the **relation planner** that turns
  each action + `relacio` + `desti` into calls on the engine. Exports `ESTILS`, `triaEstil(id)`, `escenaDe(el)`.
- `frontend/comu/motor/motor.js`: the engine (`Escena`: fixed-step loop, tweens, layers, sparkles, marks, drops;
  `Actor`: rig, springs, idle life and one method per catalogue verb).
- `frontend/comu/motor/estils/<id>.js`: the four style packs (`dibuixat` is the default; `?estil=<id>` on any page
  picks another). Each declares the ids it draws (`personatges`, `llocs`). `dibuixat` draws the **whole catalogue**
  (12 characters on four rigs: biped, quadruped, winged, swimmer; 11 places, each with a hero object `objecte(lloc)`);
  any id another style does not draw borrows the `dibuixat` rig (`.generic`) or hero object (`.prop`), moved by the
  same springs; the emoji in `comu/sprites.json` is only the last resort. Drawn in all four styles: `drac`, `nena`;
  places `castell`, `bosc`, `muntanya`. Drawing the rest in `paper`, `plastilina`, `ombres` is the open work.
- Catalogue ids: `backend/app/data/cataleg.json` (12 personatges, 11 llocs, 17 accions, 6 emocions, 7 relacions).
- **Review page:** `/static/galeria/index.html?moviment=ple` (`frontend/galeria/`) plays «El drac petit» and one
  scene per action in any style; `/static/galeria/cataleg.html` shows every character (with its faces) and place still. `&moviment=ple` forces full motion when the browser asks for reduced motion (the
  app's Browser pane does).

For review stills (the Browser pane is hidden-throttled, so step by hand), in the page's console:
```js
const m = await import("/static/comu/escena.js"); const e = m.escenaDe(document.getElementById("escenari"));
e.atura(); for (let n = 0; n < 240 * 2; n++) { e.pas(1 / 240); if (n % 8 === 0) await null; } e.q = undefined; e.pinta();
```
(`await null` between steps lets the action chain advance.) Then screenshot. That is how every style was checked.

## Non-negotiables

1. **Faithful to the sentence** (product rule 1). Play only the characters, actions, relations, emotions and place in
   the script. No extra character, no "fun" action the text did not say, no improvised target. Idle life (breathing,
   blinking, a wagging tail) is not an action and is always allowed.
2. **Kind.** No falling over as a punishment, no sad music for a misread, nothing scary: `espantat` is a cartoon
   shiver, the `llop` is a picture-book wolf. The reward is a big, happy, readable move.
3. **Continuity between sentences.** The stage persists across `pinta` calls: same place, same characters where
   they stood, new ones enter, the camera never jump-cuts. A tale reads as one animated story, not slides.
4. **Readable.** One star at a time: the actor doing the current action moves big; the others idle and look at it.
5. **Fast and light.** 60 fps on a school Chromebook or an old interactive whiteboard PC. Only transforms change per
   frame; no layout reads in the loop; heavy filters are static or switched a few times a second.
6. **Accessible.** `prefers-reduced-motion` → no travel or bouncing, short fades; the sentence is always shown as text
   (the motion never carries meaning alone); the stage has an `aria-label` with the sentence.
7. **Under the app's rules.** Plain ES modules, no CDN (vendor any library), no inline `<script>` (CSP); inline
   `<style>` and `style=""` are allowed. Never inject the child's text with `innerHTML`: use `textContent`. The SVG
   strings the style packs return are our own constants, not user data.

## Architecture

| Piece | Job |
| --- | --- |
| `Escena` | One per stage element, **kept across sentences** (a `WeakMap` keyed by the element in `escena.js`; rebuilt when the page empties the element). Owns the SVG (layers `fons`, `actors`, `davant`, `fx`), the fixed-step loop, the tweens and the active style pack |
| `Actor` | A rig: the style's SVG parts (`data-part`, `data-pivot`), one spring per joint, body squash/stretch springs, lean, gaze, blink, walk phase. `pas(dt)` simulates, `pinta()` writes transforms |
| Actions | `async` methods, one per catalogue verb; they set targets and run tweens, the springs add the life. Table: [references/accions.md](references/accions.md) |
| Relation planner | Turns `relacio` + `desti` into a path or a placement using place/character anchors (top, entrance, sides) shared by all styles |
| Style pack | Draws (characters, places, effects), tunes the springs, may quantise drawing (`passos`) or add a `tick` (boil, jitter, rods, flicker). Contract: [references/estils.md](references/estils.md) |

`pinta(el, escena)` flow: get or create the `Escena` → set the place if `lloc` is not null (cross-fade or page-turn
the background) → diff characters (keep, enter from the nearest edge with `arribar`-like walk or a pop, exit) → apply
emotions → play `accions` in order (each awaited) → resolve. Aim for 1.8–3 s per sentence: long enough to enjoy,
short enough that the child wants the next sentence.

## Natural motion in one screen (details: [references/moviment.md](references/moviment.md))

- **Springs for everything that reacts** (joints, squash, lean, gaze), tuned by frequency and damping ratio, not by
  stiffness numbers: body 2.4–3 Hz ζ 0.35–0.45, head 2.6 Hz ζ 0.5, tails/ears/wings 2–2.4 Hz ζ 0.3–0.45.
- **Tweens only for deliberate travel** (walk to, fly along an arc), eased in-out; the springs ride on top, so stops
  overshoot and settle by themselves.
- **Cycles driven by distance, not time**: the walk phase advances with the distance covered, so feet never slide
  and a slower walk takes slower steps.
- **Secondary motion from velocity**: tail and head trail the body; lean into acceleration; flying tilts along the
  path.
- **Anticipation and impulses**: crouch before a jump (target squash), kick the spring velocity on take-off and
  landing (`sy.v += 5`, `sy.v -= 7`). Impulses look far more natural than keyframed squash.
- **Always alive**: breathing ~0.3 Hz, blinks every 2–5 s (sometimes double), noise sway on tails and wings, gaze.
- **Fixed-step simulation (240 Hz) and one render per frame**, delta clamped after a hidden tab, so the motion is the
  same on a 30 Hz whiteboard and a 120 Hz tablet.

## The four styles (one skill each)

| Skill | Look | Motion flavour | Choose it for |
| --- | --- | --- | --- |
| `estil-conte-dibuixat` | Ink and watercolour picture book, boiling line | Smooth, springy, line boils at 8 fps | The default: matches the demo video and the brand |
| `estil-paper-retallat` | Cut construction paper, torn white edges, drop shadows, split pins | Stop-motion at 12 fps, pop-up entrances | Strong colours, very readable on a projector |
| `estil-plastilina` | Soft clay, baked light, wet highlights | Jelly springs, stop-motion at 15 fps with hand jitter | Youngest readers; the most "toy-like" |
| `estil-ombres-xineses` | Shadow-puppet theatre: silhouettes, lace holes, glowing screen, rods | Pendulum limbs, candle flicker, light colour = emotion | Inclusive by design (no skin tones), dramatic tales, whiteboard in a dim class |
| `estil-kurzgesagt` | «Món vectorial»: lineless flat vector, gradient volume from one light, aerial depth, hand-drawn SVG assets | Very fluid; trails, bursts, light shafts, ambient life (birds, butterflies, fireflies, fish) | Rich, cinematic scenes on the digital whiteboard |

All four run on the same engine, rig and scenes (`galeria/`): switching style is a configuration, not a
rewrite. Keep that true: an action or relation must never be written for one style only.

## Performance budget (measured on the first prototype)

Engine + style script cost is ~0.13 ms per frame (four 240 Hz steps + transform writes + forced layout), 100–190 SVG
nodes per scene. The real cost is **paint**: SVG filters (displacement boil, drop shadows, blur) re-rasterise when the
filtered group moves. So: filter small groups, switch boil filters 8×/s instead of animating them, keep static
filters on static layers, prefer pre-baked gradients to lighting filters, and **measure on the target device** (fps
needs the page visible; the Browser pane is hidden-throttled). The loop stops when the stage is emptied and the
browser pauses it in a hidden tab.

## Workflow for a change

1. Say which sentence(s) it serves; check the ids exist in the catalogue (or add them to `cataleg.json`, every style's
   drawings and the tests in one PR, `contracts/escena.md` rules).
2. Build it in `frontend/comu/motor/` (verbs in `motor.js`, planning in `escena.js`) and check it in **all four
   styles**; add a scene that shows it to `frontend/galeria/galeria.js`.
3. Review stills at the key moments (anticipation, apex, landing, final pose) and watch it live at real speed.
4. Check: faithful to the sentence, one star at a time, no clipping out of the stage (clamp arcs so the whole actor
   stays in frame: an early arc cut the dragon's head off), reduced motion, 60 fps on a slow device.
5. Test: `tests/test_domain.py` checks `sprites.json` covers the catalogue (the fallback for every id); a drawn id
   is added to a style's `personatges`/`llocs`. Run the gallery to the end with no console errors.
