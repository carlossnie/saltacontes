// The living line: boiling outlines, rough shapes (rough.js) and pressure strokes (perfect-freehand).
// Everything is seeded and a function of the frame (references/estil.md).
import {getLength, getPointAtLength} from '@remotion/paths';
import {getStroke} from 'perfect-freehand';
import {createContext, useContext, useId} from 'react';
import rough from 'roughjs';
import {useCurrentFrame} from 'remotion';
import {T} from './theme';

/** Turn boiling off (the frozen pencil page) for a subtree. */
export const BoilCtx = createContext({on: true});
const boilStep = (f: number, on: boolean, every = 3) => (on ? Math.floor(f / every) % 3 : 0);

const safeId = (id: string) => id.replace(/[^a-zA-Z0-9_-]/g, '');

/**
 * Boiling outline for an SVG group: a displacement filter whose noise seed changes every `every` frames
 * (3 drawings looping, like a hand-drawn boil). Use one per character; never on reading text or captured UI.
 */
export const Boil = ({children, scale = 2.4, every = 3, freq = 0.028}: {children: React.ReactNode; scale?: number; every?: number; freq?: number}) => {
  const f = useCurrentFrame();
  const {on} = useContext(BoilCtx);
  const id = 'boil' + safeId(useId());
  const s = boilStep(f, on, every);
  return (
    <g filter={`url(#${id}-${s})`}>
      <defs>
        {[0, 1, 2].map((k) => (
          <filter key={k} id={`${id}-${k}`} x="-10%" y="-10%" width="120%" height="120%">
            <feTurbulence type="fractalNoise" baseFrequency={freq} numOctaves={2} seed={k * 7 + 3} />
            <feDisplacementMap in="SourceGraphic" scale={scale} xChannelSelector="R" yChannelSelector="G" />
          </filter>
        ))}
      </defs>
      {children}
    </g>
  );
};

// ── rough.js ────────────────────────────────────────────────────────────────────────────────────
const gen = rough.generator();
type PathInfo = {d: string; stroke: string; strokeWidth: number; fill?: string};
const cache = new Map<string, PathInfo[]>();

export type RoughShape =
  | {type: 'rect'; x: number; y: number; w: number; h: number}
  | {type: 'ellipse'; x: number; y: number; w: number; h: number}
  | {type: 'path'; d: string}
  | {type: 'line'; x1: number; y1: number; x2: number; y2: number}
  | {type: 'poly'; points: [number, number][]};

export type RoughOpts = {
  stroke?: string;
  strokeWidth?: number;
  fill?: string;
  fillStyle?: 'solid' | 'hachure' | 'zigzag' | 'cross-hatch' | 'dots';
  roughness?: number;
  bowing?: number;
  hachureGap?: number;
  fillWeight?: number;
  hachureAngle?: number;
  disableMultiStroke?: boolean;
};

const draw = (s: RoughShape, o: object) => {
  switch (s.type) {
    case 'rect': return gen.rectangle(s.x, s.y, s.w, s.h, o);
    case 'ellipse': return gen.ellipse(s.x, s.y, s.w, s.h, o);
    case 'path': return gen.path(s.d, o);
    case 'line': return gen.line(s.x1, s.y1, s.x2, s.y2, o);
    case 'poly': return gen.polygon(s.points, o);
  }
};

/** Rough paths for a shape, cached per (shape, options, seed). */
export const roughPaths = (shape: RoughShape, opts: RoughOpts, seed: number): PathInfo[] => {
  const key = JSON.stringify([shape, opts, seed]);
  let hit = cache.get(key);
  if (!hit) {
    const o = {roughness: 1.2, bowing: 1, stroke: T.ink, strokeWidth: 3, fillWeight: 2.2, hachureGap: 9, preserveVertices: false, ...opts, seed};
    hit = gen.toPaths(draw(shape, o)) as PathInfo[];
    cache.set(key, hit);
  }
  return hit;
};

/** A hand-drawn shape. It boils (re-seeded every 3 frames) unless `boil` is false or a BoilCtx turns it off. */
export const Rough = ({shape, seed = 1, boil = true, opacity, ...opts}: {shape: RoughShape; seed?: number; boil?: boolean; opacity?: number} & RoughOpts) => {
  const f = useCurrentFrame();
  const {on} = useContext(BoilCtx);
  const s = seed * 13 + boilStep(f, boil && on) * 101;
  return (
    <g opacity={opacity}>
      {roughPaths(shape, opts, s).map((p, i) => (
        <path key={i} d={p.d} stroke={p.stroke} strokeWidth={p.strokeWidth} fill={p.fill ?? 'none'} strokeLinecap="round" strokeLinejoin="round" />
      ))}
    </g>
  );
};

// ── pressure strokes ────────────────────────────────────────────────────────────────────────────
const sampleCache = new Map<string, number[][]>();
/** Points every `step` px along an SVG path (cached). */
export const samplePath = (d: string, step = 6) => {
  const key = d + '|' + step;
  let pts = sampleCache.get(key);
  if (!pts) {
    const len = getLength(d);
    const n = Math.max(2, Math.ceil(len / step));
    pts = Array.from({length: n + 1}, (_, i) => {
      const p = getPointAtLength(d, (len * i) / n);
      return p ? [p.x, p.y] : [0, 0];
    });
    sampleCache.set(key, pts);
  }
  return pts;
};

const outlineD = (pts: number[][]) => (pts.length ? 'M' + pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join('L') + 'Z' : '');

/**
 * A brush line that thickens and thins, drawn on like a pen moving: `progress` 0 → 1.
 * Give it `d` (any SVG path) or raw `points`.
 */
export const PenStroke = ({d, points, progress = 1, size = 9, color = T.ink, opacity}: {d?: string; points?: number[][]; progress?: number; size?: number; color?: string; opacity?: number}) => {
  const all = points ?? (d ? samplePath(d) : []);
  const n = Math.round(all.length * Math.min(1, Math.max(0, progress)));
  if (n < 2) return null;
  const outline = getStroke(all.slice(0, n), {
    size,
    thinning: 0.55,
    smoothing: 0.5,
    streamline: 0.35,
    simulatePressure: true,
    start: {taper: size * 2},
    end: {taper: progress < 1 ? 0 : size * 3},
  });
  return <path d={outlineD(outline)} fill={color} opacity={opacity} />;
};
