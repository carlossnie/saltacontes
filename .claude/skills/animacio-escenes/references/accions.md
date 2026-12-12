# Actions, relations, emotions and places: motion recipes

One recipe per catalogue id (`backend/app/data/cataleg.json`). Each is style-agnostic: it moves rig parts and the
actor; the style only changes how it looks. "Done" = the promise resolves and the actor settles in a final pose that
still shows the action (a sleeping dragon stays asleep).

## Actions (`accions`)

| Id | Recipe | Duration | Final pose |
| --- | --- | --- | --- |
| `volar` | Crouch 0.14 s → take-off kick → flap 3.2 Hz ±38° with counter-phase bob → follow the planned arc, tilt along it → land: squash impulse, wings fold | 2–2.8 s | Standing, wings settling |
| `caminar` | Distance-driven cycle: legs ±28°, arms ±22° opposite, bob 9 px, lean 4° forward, 170 px/s | by distance | Standing, small settle |
| `correr` | Like walk: stride 140 px, legs ±40°, bob 14, lean 10°, 320 px/s, dust puffs every other step | by distance | Skid stop: lean back + squash |
| `saltar` | Crouch → parabola 100–130 px (0.55 s) with stretch → squash + wobble; twice if the sentence repeats it | ~0.9 s | Standing |
| `nedar` | Only in `mar`/`riu` (otherwise a splash-free paddle in place): body below the water line (a front wave layer masks it), travelling sine along body and tail, ripples | by distance | Floating, bobbing |
| `dormir` | Lie down (rotate 75–85° or tuck), eyes closed, breathing slower and deeper (0.2 Hz), floating «z» marks | 1 s to settle | Asleep (keeps breathing) |
| `menjar` | Head dips and chomps 3 Hz ×4, crumbs, cheeks puff | ~1.4 s | Happy, licking lips |
| `parlar` | Mouth flaps 6–7 Hz with jitter, small head bobs, a speech bubble with «…» (never invented words) | ~1.2 s | Mouth closed, smiling |
| `cantar` | Mouth open/close on a 2 Hz beat, sway, floating ♪ drawn by the style | ~1.6 s | Smiling |
| `ballar` | Bounce on a 2 Hz beat, alternating lean ±12°, arms up, a turn (flip `dir`) halfway | ~2 s | Pose with arms up |
| `riure` | Body shakes 8 Hz ±3 px with squash, eyes «happy», head back | ~1.2 s | Smiling |
| `plorar` | Head down, shoulders bob 1.5 Hz, tear drops fall from the eyes and splash | ~1.6 s | Sad pose (`trist` face) |
| `amagar` | Move behind the target (or the nearest place element), shrink 8 %, lower; peek out once | ~1.4 s | Partly hidden |
| `mirar` | Turn to face the target, head and pupils lead, body follows; a small «?» or sparkle in the eyes if happy | ~0.8 s | Looking at the target |
| `abracar` | Walk to the target (gap 0), both squash towards each other (sx 1.1), a heart pops above | ~1.6 s | Side by side, touching |
| `arribar` | Enter from the nearest stage edge walking (or flying for winged characters) to the planned spot | ~1.5 s | Standing in place |
| `caure` | From current height: small «!» → fall with ease-in, slight spin → big squash + dust + dizzy stars (gentle, funny, never hurt) | ~1.2 s | Sitting up, blinking |

## Relations (`relacio` + `desti`)

Anchors come from the place/character geometry (shared by all styles): `cim` (top y), `entrada` (door point),
`x`, `amplada`, and for characters their bounding box.

| Id | Plan |
| --- | --- |
| `sobre` | Arc whose apex is above the target's top by ≥ 30 px **and** keeps the actor inside the stage (clamp; reduce scale if needed). Fliers fly; walkers jump onto it if it is low, otherwise climb-hop |
| `sota` | Pass below: for a flier or a high target, a dip arc under it; for ground targets, crouch and go along its base (z-order in front) |
| `dins` | Go to `entrada`, scale down 15 % while fading behind the `davant` layer (door frame, cave mouth, water line), then a peek or a light in the window |
| `cap_a` | Travel toward the target and stop at ~60 % of the distance, facing it |
| `al_costat` | Stand beside it, gap 20–40 px, same baseline, both look at each other |
| `davant` | In front: z-order above, baseline 10 px lower, scale +5 % |
| `darrere` | Behind: z-order below, baseline 10 px higher, scale −8 %, partly occluded |

No `desti` → the action happens where the actor stands (or toward the stage centre for travel verbs).

## Emotions (`emocio`)

Set on the actor (`data-emocio`) so every style can show its face; the body language is the engine's.

| Id | Face | Body | Extra (style draws it) |
| --- | --- | --- | --- |
| `content` | Smile, happy eyes | One or two small hops, tail wag, look at the reader | Sparkles; warm light (shadows) |
| `trist` | Frown, brows up in the middle | Head down 12°, slower breathing, wings/ears droop | A tear; blue light (shadows) |
| `enfadat` | Brows down, flat mouth | Stiff, stomp once, puffs | Small steam puffs |
| `espantat` | Wide eyes, small mouth | Shrink 6 %, tremble 12 Hz ±1.5 px, step back | Sweat drop |
| `sorpres` | Wide eyes, «O» mouth | Small jump-up impulse, lean back | «!» mark |
| `cansat` | Half-closed lids | Slow breathing, a yawn, slight slump | — |

## Places (`llocs`)

Each place is a background (far, middle, ground layers) plus anchors and, if needed, a `davant` layer that can hide
actors (door frame, cave mouth, waves). Places: `castell`, `bosc`, `mar`, `platja`, `muntanya`, `casa`, `escola`,
`ciutat`, `riu`, `cova`, `cel` (no ground: everyone flies or floats). When `lloc` is `null`, keep the previous one.
Changing place = a transition (the current engine cross-fades; a planned `transicio` pack hook in
[estils.md](estils.md) is reserved for custom pack transitions such as a page-turn or curtain once implemented).

## Characters (`personatges`): rig archetypes

Share rigs so every action works for every character; styles draw them differently.

| Archetype | Characters | Parts |
| --- | --- | --- |
| Biped child/adult | `nena`, `nen`, `princesa`, `cavaller`, `bruixa` | cos, cap, braç-e, braç-d, cama-e, cama-d (+ cabell, capa, barret with trailing springs) |
| Quadruped | `gat`, `gos`, `llop`, `conill` | cos, cap, cua, pota-e, pota-d (front/back pairs), orelles *(planned, not yet in engine: far legs `pota-e2`, `pota-d2` and knees `*-baix`; see [estils.md](estils.md))* |
| Winged | `drac`, `ocell` | cos, cap, cua, ala, pota-e, pota-d (as in the prototype) *(planned, not yet in engine: far legs and knees as quadrupeds; see [estils.md](estils.md))* |
| Swimmer | `peix` | cos, cap, cua, aleta (no legs; `caminar` becomes swimming in air or a hop) |

Pivots, eye centres (`data-ull`) and the body centre (`centre`) are fixed per archetype so the same action code
works everywhere. A character that cannot do an action (a fish walking) does the nearest kind equivalent, never
nothing and never an error.
