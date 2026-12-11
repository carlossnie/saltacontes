import {Easing, interpolate, spring} from 'remotion';

export const CLAMP = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
/** Expo-like ease-out: fast start, soft landing. The default for anything entering. */
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);
export const easeIn = Easing.bezier(0.7, 0, 0.84, 0);

/** 0 → 1 between start and start + dur. */
export const prog = (f: number, start: number, dur = 14, easing = easeOut) =>
  interpolate(f, [start, start + dur], [0, 1], {...CLAMP, easing});

/** Spring 0 → ~1 (with gentle overshoot) from `start`. */
export const pop = (f: number, fps: number, start: number, cfg: {damping?: number; stiffness?: number; mass?: number} = {}) =>
  spring({frame: f - start, fps, config: {damping: 14, stiffness: 170, mass: 0.7, ...cfg}});

/** Enter: fade + rise + de-blur. Spread into a style prop. */
export const rise = (f: number, start: number, dur = 16, dist = 28): React.CSSProperties => {
  const p = prog(f, start, dur);
  return {opacity: p, transform: `translateY(${(1 - p) * dist}px)`, filter: p < 1 ? `blur(${(1 - p) * 8}px)` : undefined};
};

/** Scene exit: 1 → 0 over the last `dur` frames before `end`. */
export const exit = (f: number, end: number, dur = 8) =>
  interpolate(f, [end - dur, end], [1, 0], {...CLAMP, easing: easeIn});
