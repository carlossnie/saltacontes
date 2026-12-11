// Motion helpers for lively, childlike animation (references/animacio.md). Everything is a function of the frame.
import {interpolate, spring} from 'remotion';
import {CLAMP, easeIn, easeInOut, easeOut, prog} from '../../teaser/anim';

export {CLAMP, easeIn, easeInOut, easeOut, prog};

/** Drawn things move on twos (15 drawings a second); camera and text stay on ones. */
export const onTwos = (f: number) => Math.floor(f / 2) * 2;

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/** Bouncy spring for characters and props landing: visible overshoot, settles in ~20 frames. */
export const bounce = (f: number, at: number, cfg: {damping?: number; stiffness?: number; mass?: number} = {}) =>
  spring({frame: f - at, fps: 30, config: {damping: 9, stiffness: 160, mass: 0.8, ...cfg}});

/** Quicker spring for UI pops (bubbles, stars, chips). */
export const uiPop = (f: number, at: number) => spring({frame: f - at, fps: 30, config: {damping: 11, stiffness: 220, mass: 0.6}});

/** Damped wobble after an impact: 0 at `at`, peaks at ±amp and dies out. Used for squash after landing. */
export const wobble = (f: number, at: number, amp = 0.18, decay = 0.16, speed = 0.55) =>
  f < at ? 0 : amp * Math.exp(-decay * (f - at)) * Math.cos(speed * (f - at));

/** Squash and stretch that keeps the volume: sy given, sx = 1 / sy. */
export const sq = (sy: number) => ({sx: 1 / sy, sy});

/**
 * A hop with anticipation, stretch in the air, squash on landing.
 * Returns the vertical offset (negative = up) and the squash scales, pivot at the feet.
 */
export const hop = (f: number, at: number, {air = 16, height = 60, crouch = 5} = {}) => {
  if (f < at) return {dy: 0, sx: 1, sy: 1};
  const t = f - at;
  if (t < crouch) {
    const c = Math.sin((t / crouch) * Math.PI * 0.5);
    return {dy: 0, sy: 1 - 0.14 * c, sx: 1 + 0.12 * c};
  }
  const u = (t - crouch) / air;
  if (u < 1) {
    const sy = 1 + 0.14 * Math.cos(u * Math.PI) ** 2;
    return {dy: -height * Math.sin(u * Math.PI), sy, sx: 1 / sy};
  }
  const w = wobble(f, at + crouch + air, 0.2);
  return {dy: 0, sy: 1 - w, sx: 1 + w * 0.9};
};

/** Point and tangent angle on a quadratic Bézier. */
export const qbez = (p0: number[], p1: number[], p2: number[], t: number) => {
  const m = 1 - t;
  const x = m * m * p0[0] + 2 * m * t * p1[0] + t * t * p2[0];
  const y = m * m * p0[1] + 2 * m * t * p1[1] + t * t * p2[1];
  const dx = 2 * m * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0]);
  const dy = 2 * m * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1]);
  return {x, y, angle: (Math.atan2(dy, dx) * 180) / Math.PI, speed: Math.hypot(dx, dy)};
};
export const qbezD = (p0: number[], p1: number[], p2: number[]) => `M ${p0[0]} ${p0[1]} Q ${p1[0]} ${p1[1]} ${p2[0]} ${p2[1]}`;

/** Fade in over `dur`, out over `out` before `end`. */
export const inOut = (f: number, at: number, end: number, dur = 10, out = 8) =>
  Math.min(prog(f, at, dur), interpolate(f, [end - out, end], [1, 0], {...CLAMP, easing: easeIn}));
