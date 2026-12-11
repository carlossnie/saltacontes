# Natural motion: the maths and the tuning

What makes a cartoon feel alive is not more keyframes but **physics-like reactions on top of a few deliberate
moves**. Every snippet below is in `frontend/comu/motor/motor.js`.

## 1. The loop

```js
const STEP = 1 / 240;                       // fixed simulation step
acc += Math.min(0.05, (now - prev) / 1000); // clamp: a hidden tab resumes without a jump
while (acc >= STEP) { escena.pas(STEP); acc -= STEP; }
escena.pinta();                             // one render per animation frame
```
- Simulation and rendering are separate: the motion is identical at 30, 60 or 120 Hz, and stop-motion styles can
  quantise the *drawing* (`passos`) without making the physics jerky.
- Tweens run on simulation time (`escena.t`), not `Date.now()`, so a review tool can step them deterministically.
- Stop the loop (`atura`) when the stage is gone; pause it when everything is at rest and no tween runs.

## 2. Springs, tuned like an animator

```js
class Molla {                     // damped spring, semi-implicit Euler (stable at 240 Hz)
  ajusta(f, z) { const w = 2 * Math.PI * f; this.k = w * w; this.c = 2 * z * w; }
  pas(dt) { this.v += (-this.k * (this.x - this.t) - this.c * this.v) * dt; this.x += this.v * dt; }
}
```
Tune with **f** (how fast it reacts, Hz) and **ζ** (how much it bounces). Set a *target* (`t`) for a pose, or kick the
*velocity* (`v`) for an impulse.

| Use | f (Hz) | ζ | Feel |
| --- | --- | --- | --- |
| Body squash/stretch (default) | 3 | 0.35–0.4 | Lands with one clear bounce |
| Body squash, clay/jelly | 2.3 | 0.22–0.25 | Wobbles 2–3 times |
| Head | 2.6–2.8 | 0.5 | Follows the body a beat later |
| Tail, ears, scarf | 2–2.4 | 0.3–0.45 | Trails and swishes |
| Wings (between flaps) | 3 | 0.45 | Settles fast |
| Shadow-puppet limbs | 1.5–2 | 0.2–0.28 | Pendulum swing |
| Lean / tilt | 1.6 | 0.7 | Smooth, no wobble |
| Gaze | 2.5 | 0.8 | Quick, no overshoot |
| UI pops (star, bubble) | 4 | 0.55 | Snappy |

Rules of thumb: ζ < 0.2 never settles (looks broken); ζ ≥ 1 looks robotic; children's cartoons live at 0.3–0.5.
Lower f for big/heavy characters (the dragon), higher for small ones (bird, rabbit).

## 3. Tweens for intention, springs for reaction

Travel is a decision, so it is a tween with an in-out ease (`ease.inOut`, cubic). Everything the body *does in
response* (lean, trailing tail, squash at the stop) is springs. Never ease the springs' targets: just set them.

```js
async caminaFins(x, vel = 170) {
  this.camina = true;
  await escena.anima(Math.abs(x - x0) / vel + 0.3, (e) => (this.x = lerp(x0, x, e)));
  this.camina = false;
  this.sy.v -= 1.2;                     // a tiny settle when it stops
}
```

## 4. Arcs

Nothing alive travels in a straight line. Flights and jumps follow a quadratic Bézier (`bez(p0, control, p1, t)`);
jumps are a parabola (`alt = -h·4k(1-k)`, linear time: gravity already eases it). The relation planner picks the
control point (above the target for `sobre`, etc.) and **clamps it so the whole actor stays inside the stage**: apex
y − actor height ≥ 0. Tilt along the path: `rot.t = atan2(vy, |vx|) × 0.45`, clamped to ±40°.

## 5. Cycles driven by distance

```js
if (this.camina) this.fase += (Math.abs(dx) / 95) * Math.PI; // a step every ~95 px
legL = 28 * sin(fase); legR = -legL; bob = -|sin(fase)| * 9;
```
Feet never slide, and slowing the tween slows the steps. Run: stride 140 px, bob 14, lean 10°, arms ±35°. Flight
flaps are time-driven (3–3.5 Hz) with the body bob in counter-phase (`sin(... + 1.2)`); swim is a travelling sine
along the body/tail.

## 6. Secondary motion from velocity

Measure the actor's velocity each step (smoothed), then:
- tail angle ← `-vx·0.05 + vy·0.03` (trails behind, swings up when falling);
- head ← `vy·0.015` (looks where it goes);
- lean ← acceleration (into a start, back on a stop);
- ears/hair/scarf: like the tail, with their own spring.
This one idea removes most of the "puppet on a stick" look.

## 7. Anticipation, squash and stretch

- **Anticipation**: crouch for 0.12–0.18 s (`sy.t = 0.78; sx.t = 1.18`) before any jump, take-off or dash.
- **Stretch** on take-off: velocity kick `sy.v += 5`.
- **Squash** on landing: `sy.v -= 7; sx.v += 5` and let the spring wobble back. Keep the volume: when you set targets
  by hand, `sx ≈ 1/sy`.
- Pivot squash at the **feet** (the rig's origin), lean at the **body centre** (`centre`).

## 8. The idle layer (always on)

| Layer | Recipe |
| --- | --- |
| Breathing | `sy × (1 + 0.022·sin(2π·0.32·t + seed))` |
| Blink | every 2–5 s at random, 0.16 s, 20 % chance of a double blink; never two characters together (seeded) |
| Sway | 1D value noise on tail/wings/ears, ±5–7°, 0.35–0.45 Hz |
| Gaze | pupils/head toward the actor who is acting, or toward the reader after a happy action |
| Weight shift | very slow lean noise ±1.5° for standing characters |

## 9. Timing for young readers

- An action reads in 0.6–1.2 s; a flight across the stage 2–2.8 s; a whole sentence 1.8–3 s.
- Hold 0.3–0.5 s after an action before the next one starts (the eye needs to land).
- One star at a time: the next actor starts after the previous has settled.
- Big poses, few of them. Exaggerate: jumps twice as high as "real", emotions on the whole body.

## 10. Stop-motion styles

Paper (12 drawings/s) and clay (15/s) quantise the **render**, not the simulation:
```js
const q = Math.floor(escena.t * estil.passos); if (q === this.q) return; this.q = q; /* draw */
```
Add the "moved by hand" jitter only on a new drawing (clay: ±0.9 px). Smooth styles (drawn, shadows) render every frame.

## 11. Reduced motion

`matchMedia("(prefers-reduced-motion: reduce)")` → tweens capped to ~0.15 s (a quick move, read as a fade), no
squash impulses, no idle sway beyond blinking, no sparkle bursts. The meaning stays in the text and the final pose.
Allow forcing full motion only in review tools (`?moviment=ple`), never as a default.
