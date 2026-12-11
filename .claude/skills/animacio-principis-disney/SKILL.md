---
name: animacio-principis-disney
description: Base 2D character and scene animation discipline for Saltacontes built on Disney's 12 Principles of Animation and deterministic phase-blocked procedural motion. Use alongside animacio-escenes and any estil-* skill whenever creating, improving, or auditing 2D character movement, jumps, flights, walks, emotions, or micro-interactions so motion feels alive, readable, weighty, and expressive for children aged 3-12 rather than stiff or linear.
---

# Base 2D Animation: Disney's 12 Principles & Phase-Blocked Motion

This skill is Saltacontes's motion foundation. It pairs with `animacio-escenes` (engine architecture and `pinta(stage, escena)` contract) and any `estil-*` skill (visual look). Every visual style pack runs on top of this motion discipline so characters move with cartoon life while staying 100 % faithful to the Catalan sentence the child reads or writes.

## Core Workflow

1. **State the action in one sentence:** subject, intention, force, destination, and child-friendly feeling (e.g. *«El drac petit salta i vola content per sobre del castell»*).
2. **Block semantic phases before writing curves:** never drive a whole action with a single linear progress `t`. Split every verb into explicit phases with durations, pivots, contact anchors, and silhouette goals.
3. **Establish the motion hierarchy:** make the **primary path** readable as a bare silhouette first; only then layer deformation, overlapping extremities, secondary accents, and ambient life.
4. **Compute deterministically:** derive velocity, banking, squash, and overlap from a pure time/phase state or fixed-step 240 Hz spring solver (`motor.js`). Seed any procedural jitter; never call unseeded `Math.random()` inside a render step.
5. **Review by spacing and still frames:** inspect anticipation, apex, contact, and settle poses as stills and in slow motion (`0.35×`). Remove any effect that masks weak posing or broken ground contacts.

## The 8 Semantic Phases (Block Every Action)

Use a phase table for every verb (`saltar`, `volar`, `correr`, `arribar`, `caure`, etc.):

| Phase | Purpose | Typical ratio | Key rules |
| --- | --- | --- | --- |
| 1. **Rest / Setup** | Clear starting silhouette | 5–10 % | Subtle idle breath (`0.3 Hz`) and gaze toward target |
| 2. **Anticipation** | Telegraph direction and load energy | 12–18 % | Counter-move before travel: crouch `sy 0.74–0.82`, pull wings/arms back, lean opposite |
| 3. **Launch / Commitment** | Explosive departure | 8–12 % | Stretch along velocity (`sy 1.18–1.26`), kick spring velocity (`sy.v += 5`), optional dust puff |
| 4. **Passing** | Mid-travel clarity | 20–30 % | Clean open silhouette, limbs/wings cycle at full arc, body banks into velocity vector |
| 5. **Apex / Hold** | Emphasis & readability | 15–20 % | Tight spacing (hang-time) over landmarks (`per sobre del castell`) so young readers register the relation |
| 6. **Contact / Impact** | Sell weight on arrival | 8–12 % | Anchor feet/base strictly on ground; compress `sy 0.72–0.82` (`sy.v -= 7`), preserve volume `sx = 1 / sqrt(sy)` |
| 7. **Overshoot** | Organic elasticity | 10–15 % | Rebound slightly past rest (`sy 1.05–1.10`); trailing parts (tail, ears, scarf) whip past stop |
| 8. **Settle / Recovery** | Warm final pose | 10–15 % | Damp smoothly into expressive idle (smile, blink, soft wag); never freeze dead |

## How Each of the 12 Principles Maps to Saltacontes

1. **Squash & Stretch:** Concentrate deformation strictly around acceleration and contact — never keep characters constantly squashing. Always preserve volume (`sx = 1 / Math.sqrt(sy)`), anchored at the contact pivot (`transform-origin` at feet/base). Scale intensity by style: bold for cartoon/crayon/clay (`0.72–1.26`), subtle for stiff cut-paper (`0.86–1.12`).
2. **Anticipation:** Before every jump, flight, dash, or joyful pop, add 80–220 ms of opposite counter-motion pointing clearly toward the coming action.
3. **Staging:** One star per sentence. The acting character gets the clearest silhouette and biggest move; background and non-acting characters idle softly and look toward the actor. Never clip an actor's head or wings outside the stage viewBox.
4. **Pose-to-Pose + Procedural Overlap:** Block key action targets pose-to-pose (phase table / eased travel), and let fixed-step springs (`motor.js`) generate straight-ahead secondary overlap on tails, wings, ears, and heads.
5. **Follow-Through & Overlapping Action:** Never stop every body part on the same frame. Chain extremities with decreasing frequency / phase lag: body `2.8 Hz ζ 0.42` → head `2.6 Hz ζ 0.50` → wings/ears/tail `2.0–2.4 Hz ζ 0.30–0.42`.
6. **Slow In & Slow Out:** Never use `linear` for discrete character movement. Use asymmetric spacing: snappy launch, generous deceleration into rest (`easeOutQuint` / `easeInOut`), tighter spacing at jump/flight apex.
7. **Arcs:** Organic subjects never slide in straight lines. Jumps, hops, flights, arm swings, and head turns travel along parabolic or curved Bézier arcs. Tilt/bank the body gently along the arc tangent (`clamp(atan2(vy, vx) * 0.45, -26°, +24°)`).
8. **Secondary Action:** Add small reinforcing details driven by primary events — ground shadow shrinking/fading with altitude, dust puffs on takeoff/landing, a castle flag rippling when a dragon flies overhead, sparkles on arrival. Secondary motion must start *after* and settle *after* primary motion, never compete with it.
9. **Timing:** Scale duration with travel distance and character size (`1.8–3.0 s` total per Catalan sentence so the child enjoys the reward and wants to read the next line). Short hops: `0.55–0.75 s`; full stage flights: `1.6–2.2 s`; micro-reactions (blink, tap feedback): `100–220 ms`.
10. **Exaggeration (Kind & Readable):** Push poses 20–30 % past realism so they read clearly on a classroom projector or tablet at 375 px. Keep all emotions kind for ages 3–12: `espantat` is a comical cartoon shiver, never frightening; `trist` is drooping shoulders and a slow blink.
11. **Solid Drawing / Silhouette Clarity:** Every key pose (anticipation, apex, contact) must read cleanly as a solid silhouette without overlapping limbs creating tangents.
12. **Appeal:** Give every actor constant gentle life — slow breathing (`0.3 Hz`), irregular blinks every `2–5 s`, curious gaze tracking, and warm expressive faces.

## Code Pattern (Deterministic Phase + Spring Impulse)

```js
// Volume-preserving squash anchored at bottom contact pivot (cx, groundY)
function applySquash(el, sy, anchorY = 26) {
  const sY = Math.max(0.7, Math.min(1.3, sy));
  const sX = 1 / Math.sqrt(sY);
  const dy = (1 - sY) * anchorY; // keeps feet locked on ground!
  el.setAttribute("transform", `translate(0 ${dy.toFixed(1)}) scale(${sX.toFixed(3)} ${sY.toFixed(3)})`);
}

// Asymmetric arc with hang-time at apex and tangent banking
function arcPoint(u, x0, y0, x1, y1, peakHeight) {
  const eu = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
  const x = x0 + (x1 - x0) * eu;
  const baseY = y0 + (y1 - y0) * eu;
  const y = baseY - 4 * eu * (1 - eu) * peakHeight;
  const vy = (y1 - y0) - 4 * (1 - 2 * eu) * peakHeight;
  const bankDeg = Math.max(-26, Math.min(24, (vy / Math.max(80, Math.abs(x1 - x0))) * 22));
  return { x, y, bankDeg };
}
```

## Non-Negotiables & Guardrails

- **Faithful to the Catalan sentence & subject anatomy:** never invent actions, characters, or targets absent from the scene script — AND never flatten a character into a generic blob or into a different animal from a style reference. A `drac` must always read unmistakably as a dragon (snout, nostrils, horns, dorsal spines, scalloped ribbed wings, plated belly, clawed feet, spiked tail); a `bosc` must always read as a layered forest (distant treeline, trunks & canopies, ferns, mushrooms, stones, grass).
- **Four depth layers in every place:** build every scene with (1) Sky & atmospheric lighting (sunbeams, clouds, subtle emotion tint), (2) Far parallax backdrop (misty hills/treeline/buildings), (3) Midground detailed hero scenery & actors, and (4) Foreground framing details (ferns, grass tufts, stones, flowers) that add depth without blocking the actor.
- **Living environment & character effects (never static clip-art):**
  - *Environment FX:* gentle wind sway on tree canopies, branches, flowers, and grass; drifting leaves, pollen, dust motes, or fireflies; dappled light beams; smooth ambient mood shifts when the emotion changes (warm sunlit glow for `content`/neutral → cool misty overcast, slower drifting leaves, or soft drizzle for `trist`).
  - *Character FX:* subtle nostril breath puffs or visible slow sigh clouds on `trist`/`cansat`; dust puffs and kicked leaves on footfalls/takeoff/landing; expressive blinks with real eyelids and angled eyebrows; multi-segment overlapping tail and front/back wing phase offset; gentle teardrops or comic reaction sparks tied to the sentence's emotion.
- **No linear slides, no simultaneous freezes:** avoid identical easing across every channel.
- **Performance & Accessibility:** animate only `transform` and `opacity` at 60 fps (or the style's intentional stepped frame rate like 12 fps). Under `prefers-reduced-motion: reduce`, disable travel/bouncing and use gentle `200 ms` cross-fades while keeping the full scene readable.
- **Check before shipping:** inspect still poses at anticipation, apex, impact, and settle; verify feet never float during squash; verify every character is unmistakably recognisable as its catalogue species; test at `0.35×` slow motion and on a 375 px screen.
