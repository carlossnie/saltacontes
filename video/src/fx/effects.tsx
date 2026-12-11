// Effects library: motion that carries meaning, in the AinaHack style (white, one red, Roboto).
// Everything derives from the frame number; all timings are frames. See the demo-video skill,
// references/effects.md, for when to use each one.
import {interpolate, random, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, easeInOut, easeOut, pop, prog} from '../teaser/anim';
import {A, ROBOTO} from '../aina/theme';

const fmt = (v: number, dec: number) => new Intl.NumberFormat('ca', {minimumFractionDigits: dec, maximumFractionDigits: dec}).format(v);

/** Concentric rings that grow and fade from a screen point: "here". `n` rings, `every` frames apart. */
export const Pulse = ({x, y, at, color = A.red, n = 3, every = 12, size = 90}: {x: number; y: number; at: number; color?: string; n?: number; every?: number; size?: number}) => {
  const f = useCurrentFrame();
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}} width={1} height={1}>
      {new Array(n).fill(0).map((_, i) => {
        const p = prog(f, at + i * every, 30);
        if (p <= 0 || p >= 1) return null;
        return <circle key={i} cx={x} cy={y} r={8 + size * p} fill="none" stroke={color} strokeWidth={3 * (1 - p) + 0.5} opacity={1 - p} />;
      })}
    </svg>
  );
};

/** A dot that drops onto the map: falls with its shadow, lands with a small bounce and one ring. */
export const DotDrop = ({x, y, at, color = A.red, r = 13, icon}: {x: number; y: number; at: number; color?: string; r?: number; icon?: string}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (f < at) return null;
  const fall = prog(f, at, 10, easeInOut);
  const land = pop(f, fps, at + 10, {damping: 9, stiffness: 260});
  const dy = (1 - fall) * -70;
  const s = fall < 1 ? 0.8 : 0.85 + 0.15 * land;
  return (
    <>
      <div style={{position: 'absolute', left: x - r, top: y - r * 0.4 + 6, width: r * 2, height: r * 0.8, borderRadius: '50%', background: 'rgba(0,0,0,0.18)', transform: `scale(${0.4 + 0.6 * fall})`, filter: 'blur(2px)'}} />
      <div style={{position: 'absolute', left: x - r, top: y - r + dy, width: r * 2, height: r * 2, borderRadius: r, background: color, border: `3px solid ${A.white}`, boxShadow: '0 4px 10px rgba(0,0,0,0.18)', boxSizing: 'border-box', transform: `scale(${s})`, display: 'flex', alignItems: 'center', justifyContent: 'center', color: A.white, fontFamily: ROBOTO, fontWeight: 900, fontSize: r * 1.1}}>
        {icon}
      </div>
      <Pulse x={x} y={y} at={at + 10} n={1} color={color} size={50} />
    </>
  );
};

/** Quadratic arc from one screen point to another (control point lifted by `lift`), sampled at t. */
const arcPoint = (a: number[], b: number[], lift: number, t: number) => {
  const cx = (a[0] + b[0]) / 2;
  const cy = Math.min(a[1], b[1]) - lift;
  const u = 1 - t;
  return [u * u * a[0] + 2 * u * t * cx + t * t * b[0], u * u * a[1] + 2 * u * t * cy + t * t * b[1]];
};

/** A dot that travels along an arc from a source (a phrase, a card) to its place on the map, leaving a thin
 * trail that fades. Links two things on screen: "this sentence is about that town". */
export const ArcFly = ({from, to, at, dur = 22, color = A.red, lift = 160}: {from: number[]; to: number[]; at: number; dur?: number; color?: string; lift?: number}) => {
  const f = useCurrentFrame();
  const t = prog(f, at, dur, easeInOut);
  if (t <= 0) return null;
  const fade = 1 - prog(f, at + dur + 6, 14);
  if (fade <= 0) return null;
  const steps = 40;
  const pts = new Array(Math.ceil(steps * t) + 1).fill(0).map((_, i) => arcPoint(from, to, lift, Math.min(t, i / steps)));
  const [hx, hy] = arcPoint(from, to, lift, t);
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}} width={1} height={1}>
      <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke={color} strokeWidth={2.5} strokeDasharray="2 7" strokeLinecap="round" opacity={0.75 * fade} />
      {t < 1 && <circle cx={hx} cy={hy} r={8} fill={color} />}
    </svg>
  );
};

/** A label joined to a point by a line that draws itself, then the text slides out of a mask. */
export const LeaderLabel = ({x, y, dx = 140, dy = -70, at, title, sub, color = A.red}: {x: number; y: number; dx?: number; dy?: number; at: number; title: string; sub?: string; color?: string}) => {
  const f = useCurrentFrame();
  const p = prog(f, at, 12);
  const q = prog(f, at + 8, 14);
  const ex = x + dx * p;
  const ey = y + dy * p;
  const left = dx >= 0;
  return (
    <>
      <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
        <line x1={x} y1={y} x2={ex} y2={ey} stroke={color} strokeWidth={2.5} />
        <circle cx={x} cy={y} r={5 * p} fill={color} />
      </svg>
      <div style={{position: 'absolute', left: left ? x + dx + 12 : undefined, right: left ? undefined : 1920 - (x + dx - 12), top: y + dy - 30, overflow: 'hidden', textAlign: left ? 'left' : 'right'}}>
        <div style={{transform: `translateY(${(1 - q) * 105}%)`}}>
          <div style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 44, color: A.text, lineHeight: 1}}>{title}</div>
          {sub && <div style={{fontFamily: ROBOTO, fontWeight: 400, fontSize: 24, color: A.mute, marginTop: 6}}>{sub}</div>}
        </div>
      </div>
    </>
  );
};

/** Odometer: each digit rolls into place, right-hand digits spin more, staggered left to right.
 * Reads as "counted", not "typed". `text` is the already formatted figure (e.g. "411,7"). */
export const Odometer = ({text, at, dur = 34, style}: {text: string; at: number; dur?: number; style?: React.CSSProperties}) => {
  const f = useCurrentFrame();
  const chars = text.split('');
  const digits = chars.filter((c) => /\d/.test(c)).length;
  let k = 0;
  return (
    <span style={{display: 'inline-flex', fontVariantNumeric: 'tabular-nums', lineHeight: 1, ...style, opacity: prog(f, at, 6)}}>
      {chars.map((c, i) => {
        if (!/\d/.test(c)) return <span key={i} style={{opacity: prog(f, at + 4, 10)}}>{c}</span>;
        const order = k++;
        const laps = 1 + Math.floor((order / Math.max(1, digits - 1)) * 2);
        const p = prog(f, at + order * 3, dur - order * 2);
        const pos = p * (Number(c) + 10 * laps);
        return (
          <span key={i} style={{display: 'inline-block', height: '1em', overflow: 'hidden'}}>
            <span style={{display: 'block', transform: `translateY(${-(pos % 10)}em)`}}>
              {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0].map((d, j) => (
                <span key={j} style={{display: 'block', height: '1em'}}>{d}</span>
              ))}
            </span>
          </span>
        );
      })}
    </span>
  );
};

/** Horizontal bars on one scale; the first is the subject (red), the rest context (grey). Each bar springs
 * out from the baseline and its value counts with it. */
export const Bars = ({rows, at, width = 520, dec = 1, unit = ''}: {rows: {label: string; value: number}[]; at: number; width?: number; dec?: number; unit?: string}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const max = Math.max(...rows.map((r) => r.value));
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 18}}>
      {rows.map((r, i) => {
        const s = pop(f, fps, at + i * 5, {damping: 16, stiffness: 140});
        const w = (r.value / max) * width * s;
        return (
          <div key={r.label} style={{opacity: prog(f, at + i * 5, 8)}}>
            <div style={{fontFamily: ROBOTO, fontSize: 22, fontWeight: 500, color: i === 0 ? A.red : A.mute, marginBottom: 6}}>{r.label}</div>
            <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
              <div style={{width: w, height: 26, background: i === 0 ? A.red : A.grey, borderRadius: '0 4px 4px 0'}} />
              <span style={{fontFamily: ROBOTO, fontSize: 24, fontWeight: i === 0 ? 900 : 500, color: A.text, fontVariantNumeric: 'tabular-nums'}}>
                {fmt(r.value * Math.min(1, s), dec)} {unit}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
};

/** A highlighter pen sweeping left to right behind a phrase: "this is the part that matters". */
export const Highlight = ({children, at, dur = 12, color = A.pink}: {children: React.ReactNode; at: number; dur?: number; color?: string}) => {
  const f = useCurrentFrame();
  const p = prog(f, at, dur, easeInOut);
  return (
    <span style={{backgroundImage: `linear-gradient(${color}, ${color})`, backgroundRepeat: 'no-repeat', backgroundSize: `${p * 100}% 100%`, padding: '0 4px', borderRadius: 3, boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone'}}>
      {children}
    </span>
  );
};

/** Live voice: bars that move only while someone speaks, with soft attack and release. */
export const Waveform = ({from, to, n = 28, h = 56, color = A.red, gap = 5, w = 6}: {from: number; to: number; n?: number; h?: number; color?: string; gap?: number; w?: number}) => {
  const f = useCurrentFrame();
  const env = interpolate(f, [from, from + 8, to - 8, to], [0, 1, 1, 0], CLAMP);
  return (
    <div style={{display: 'flex', alignItems: 'center', gap, height: h}}>
      {new Array(n).fill(0).map((_, i) => {
        const wobble = Math.abs(Math.sin(i * 0.9 + f * 0.42) * 0.6 + Math.sin(i * 0.37 - f * 0.23) * 0.4);
        const syll = 0.55 + 0.45 * Math.abs(Math.sin(f * 0.31 + random(`s${Math.floor(f / 5)}`) * 2));
        const v = 0.12 + 0.88 * env * wobble * syll;
        return <div key={i} style={{width: w, height: h * v, borderRadius: w / 2, background: color}} />;
      })}
    </div>
  );
};

/** Words that rise out of their own masks one after another. */
/** `tight`: no space after the last word (when something follows it, as the red 'm of the name). */
export const Words = ({text, at, stagger = 3, style, color, tight}: {text: string; at: number; stagger?: number; style?: React.CSSProperties; color?: (i: number) => string | undefined; tight?: boolean}) => {
  const f = useCurrentFrame();
  return (
    <span style={style}>
      {text.split(' ').map((w, i, all) => {
        const p = prog(f, at + i * stagger, 14);
        return (
          <span key={i} style={{display: 'inline-block', overflow: 'hidden', verticalAlign: 'top', paddingBottom: '0.1em', marginRight: tight && i === all.length - 1 ? 0 : '0.26em'}}>
            <span style={{display: 'inline-block', transform: `translateY(${(1 - p) * 105}%)`, color: color?.(i)}}>{w}</span>
          </span>
        );
      })}
    </span>
  );
};

/** A floating card that lifts into place: rises, un-tilts in 3D and its shadow grows as it "lands". */
export const LiftCard = ({at, out, children, style}: {at: number; out?: number; children: React.ReactNode; style?: React.CSSProperties}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = pop(f, fps, at, {damping: 18, stiffness: 150});
  const o = out === undefined ? 1 : 1 - prog(f, out, 10, easeOut);
  if (p <= 0.001 || o <= 0) return null;
  return (
    <div style={{position: 'absolute', perspective: 1400, ...style}}>
      <div style={{background: A.white, borderRadius: 12, padding: '30px 36px', boxSizing: 'border-box', height: '100%', boxShadow: `0 ${8 + 10 * p}px ${20 + 24 * p}px rgba(0,0,0,${0.06 + 0.06 * p})`, border: '1px solid #E5E5E5', opacity: Math.min(1, p * 1.4) * o, transform: `translateY(${(1 - p) * 60 + (1 - o) * 30}px) rotateX(${(1 - p) * 14}deg)`, transformOrigin: '50% 100%'}}>
        {children}
      </div>
    </div>
  );
};

/** Ripple: 0 → 1 for an item at distance `d` from the origin of a wave starting at `at` that travels
 * `speed` units per frame. Use it to fill a map outward from a point. */
export const ripple = (f: number, at: number, d: number, speed: number, dur = 10) => prog(f, at + d / speed, dur);
