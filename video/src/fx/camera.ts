import {interpolate} from 'remotion';
import {CLAMP, easeInOut} from '../teaser/anim';

/** Camera over a world (e.g. the projected map): `x, y` is the world point at the view centre, `z` the zoom,
 * and `vx, vy` where on screen that point sits (move it to make room for a card). */
export type Cam = {x: number; y: number; z: number; vx: number; vy: number};
export type CamKey = Cam & {f: number};

/**
 * Camera at frame `f` from keyframes. Between two keys: one ease-in-out curve for every move, the zoom
 * interpolated in log space (it does not rush at the end), and a gentle pull-back in the middle of long
 * moves, as a person flying over a map would do ("van Wijk" feel, much simplified).
 */
export const cameraAt = (f: number, keys: CamKey[]): Cam => {
  const i = keys.findIndex((k) => k.f > f);
  if (i === -1) return keys[keys.length - 1];
  if (i === 0) return keys[0];
  const a = keys[i - 1];
  const b = keys[i];
  const t = interpolate(f, [a.f, b.f], [0, 1], {...CLAMP, easing: easeInOut});
  const lerp = (p: number, q: number) => p + (q - p) * t;
  const dist = Math.hypot(b.x - a.x, b.y - a.y) * Math.min(a.z, b.z);
  const pull = Math.min(0.35, dist / 2400) * Math.sin(Math.PI * t);
  const z = Math.exp(lerp(Math.log(a.z), Math.log(b.z))) * (1 - pull);
  return {x: lerp(a.x, b.x), y: lerp(a.y, b.y), z, vx: lerp(a.vx, b.vx), vy: lerp(a.vy, b.vy)};
};

/** World point → screen pixels for a camera. */
export const toScreen = (c: Cam, [x, y]: number[]): [number, number] => [c.vx + (x - c.x) * c.z, c.vy + (y - c.y) * c.z];
