# Effects library — vector FX recipes

All effects: lineless rounded shapes in the palette, pooled (created once in `prepara(escena)`, reused), only
`transform` and `opacity` change per frame, deterministic (seed = hash of actor id + action index), self-ending.
Budget: ≤ 120 live particles; ambient ≤ 40 of them. Ambient effects are low-contrast and slow; action effects are
bright and fast. An effect never reads as a new object.

## Primitives

| Primitive | Shape | Motion | Typical use |
| --- | --- | --- | --- |
| Speed line | White capsule 2–4 × 18–40 px, 60 % opacity | Spawn behind the body along −velocity, shrink and fade in 180–250 ms | Any travel above ~250 px/s |
| Ghost trail | 3 copies of a simplified body capsule in the actor's base colour at 35/20/10 % | Positions sampled 40/80/120 ms back | Fast flight, run, jump |
| Puff | Cluster of 3–5 circles (r 4–10) in a light neutral | Scale 0.4 → 1.2, drift up 10–20 px, fade 400 ms | Footfalls, take-off, landing, steam, chimney |
| Ring | Circle stroke-free: two concentric circles (outer accent, inner background) = a ring without strokes | Scale 0.2 → 1.6, fade 350–500 ms, `easeOutCubic` | Landing shockwave, beat, surprise, heart pop |
| Spark | Four-point star (rounded) or circle in sun/white | Burst with initial speed 120–260 px/s, drag 3/s, spin, fade 500–800 ms | Apex, celebration, eyes, happy |
| Drop | Rounded teardrop | Gravity 600 px/s², small ring on contact | Tears, splash, rain |
| Bubble | Circle with a small highlight dot | Rise 30–60 px/s with sine wobble ±6 px, pop to a tiny ring | `nedar`, underwater ambient |
| Streak | Long thin capsule, 30 % opacity | Slide across at 600–900 px/s | Wind, rain (slanted) |
| Glyph | Rounded «z», «!», «?», ♪, heart built from circles and capsules | Rise and sway, scale in with `easeOutBack` | Sleep, surprise, sing, hug |
| Shaft | Low-opacity trapezoid (8–14 %) | Slow opacity breathe 0.1 Hz | Sun through trees, underwater light |
| Halo | Radial gradient behind a light or the star | Breathe scale 1 ↔ 1.05 at 0.3 Hz, pulse on payoff | Light sources, action star |

## Per action (catalogue ids)

| Action | Recipe |
| --- | --- |
| `volar` | Take-off: 2 puffs + swirl of 4 speed lines; flight: speed lines + ghost trail + air puff per wing down-beat; landing: ring + 2 puffs |
| `caminar` | Small puff per footfall (every step), none on `cel` |
| `correr` | Puff per step, speed lines, ghost trail; skid stop: 3 streak capsules along the ground + puff |
| `saltar` | Crouch puff; take-off 3 speed lines; apex 4 sparks; landing ring + dust crown (5 puffs in a fan) |
| `nedar` | Ripples (rings flattened 1:0.3) at the water line every 300 ms, bubbles from the mouth, 6 splash drops on entering |
| `dormir` | «z» glyph every 0.9 s, rising and swaying; ambient particles slow to 50 % |
| `menjar` | 3–4 crumb circles per chomp popping out, cheek squash |
| `parlar` | Speech bubble (rounded) with «…» scaling in with overshoot; tiny sound arcs near the mouth |
| `cantar` | ♪ glyphs every 0.5 s on sine arcs with a soft glow, beat ring under the feet at 2 Hz |
| `ballar` | Beat rings at 2 Hz on the floor, sparks on each turn, halo colour cycling through 2 accents |
| `riure` | Small sparks from the head, short bounce lines around the body |
| `plorar` | Drops from both eyes every 250 ms with splash rings; cool tint on the halo |
| `amagar` | Rustle lines (3 short capsules) on the hiding piece; a single sparkle at the peek |
| `mirar` | Eye sparkle; a line of 3 fading dots from the eyes toward the target (never an arrow) |
| `abracar` | Heart glyph pops above with a ring, 6 small sparks |
| `arribar` | Footfall puffs (or wing puffs), a hello spark at the stop |
| `caure` | «!» glyph, 3 speed lines upward while falling, landing ring + dust crown + 3 small dizzy stars circling 1 s (gentle, funny) |

## Ambient (per place and situation)

| Where | Effect |
| --- | --- |
| Outdoors (day) | Clouds drifting at layer parallax, 6–10 pollen/dust motes |
| `bosc` | Leaves falling with sway (6–8), light shafts through the canopy |
| `mar`, `platja` | Sparkles on water (twinkle), foam lines sliding, far gulls as tiny ticks |
| `riu` | Flow capsules along the river path, a leaf floating by |
| `castell` | Flags waving (spring), birds far away |
| `casa`, `ciutat`, `escola` | Chimney smoke puffs, a window light flicker at night |
| `cova` | Crystal glow breathing, dust motes in the light |
| `cel` | Clouds in 3 depths passing at different speeds |
| Night | Star twinkle (20 %), moon halo breathe, fireflies only in `bosc`/`riu` |
| Rain / snow / wind | Slanted streaks / round flakes with sway / streaks + foliage bend; only with trigger words |

## Celebration (`espurna(i)`)

`i` selects shape and colour deterministically: four-point star, circle, ring, small rounded diamond in the scene's
accents. 12–18 per burst from the star's centre, radial with drag, spin ±180°/s, fade over 700 ms.

## Reduced motion

Disable trails, speed lines, particles and camera; keep glyphs (static, fade in) and faces, so the meaning still reads.
