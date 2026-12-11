// Storybook effects. Each one has one meaning, the same everywhere (references/animacio.md, "Catalogue").
import {AbsoluteFill, interpolate, random} from 'remotion';
import {CLAMP, bounce, easeInOut, easeOut, onTwos, prog, uiPop} from './anim';
import {Rough, samplePath} from './Ink';
import {BAND, FONT, READ, T, alpha, edge, mix} from './theme';

// ── reading: karaoke ─────────────────────────────────────────────────────────────────────────────
export type WordTime = {w: string; at: number; dur: number; retry?: number};

const letters = (w: string) => w.replace(/[^\p{L}·']/gu, '').length;
/** Lowercase word without punctuation, to match the scene script's `paraula`. */
export const bare = (w: string) => w.toLowerCase().replace(/[^\p{L}·']/gu, '');

/**
 * Word times for a sentence read at a child's pace. A placeholder until the voice exists: once make_vo.py writes
 * vo.json, read the times from there instead (references/sound.md, "Word timing for the karaoke").
 */
export const paceWords = (text: string, start: number, {perWord = 8, perChar = 1.8, gap = 3} = {}): WordTime[] => {
  let at = start;
  return text.split(' ').map((w) => {
    const dur = Math.round(perWord + perChar * letters(w));
    const wt = {w, at, dur};
    at += dur + gap;
    return wt;
  });
};

/** Frame a word is recognised (end of its highlight). Throws if the word is not in the sentence: a script bug. */
export const wordDone = (words: WordTime[], paraula: string) => {
  const hit = words.find((x) => bare(x.w) === bare(paraula));
  if (!hit) throw new Error(`"${paraula}" is not in the sentence`);
  return hit.at + hit.dur;
};

const Star = ({size = 26, fill = T.girasol, rot = 0}: {size?: number; fill?: string; rot?: number}) => (
  <svg width={size} height={size} viewBox="-12 -12 24 24" style={{overflow: 'visible'}}>
    <path d="M 0 -11 L 3 -3 L 11 -2 L 5 3 L 7 11 L 0 6 L -7 11 L -5 3 L -11 -2 L -3 -3 Z" fill={fill} stroke={T.ink} strokeWidth={1.8} strokeLinejoin="round" transform={`rotate(${rot})`} />
  </svg>
);

/**
 * The sentence the child reads, in the reading band. The current word gets a yellow highlighter swoosh;
 * a recognised word turns green, hops and gets a little star; a stumble gets an amber wavy underline.
 * Text is on ones and never boils; only the swoosh does.
 */
export const Karaoke = ({words, f, appear, size = 76, out}: {words: WordTime[]; f: number; appear: number; size?: number; out?: number}) => {
  const vis = prog(f, appear, 12) * (out === undefined ? 1 : interpolate(f, [out - 8, out], [1, 0], CLAMP));
  if (vis <= 0) return null;
  const tw = onTwos(f);
  return (
    <div style={{position: 'absolute', left: BAND.x, top: BAND.y, width: BAND.w, height: BAND.h, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: vis, transform: `translateY(${(1 - prog(f, appear, 14)) * 24}px)`}}>
      <div style={{fontFamily: FONT.read, fontSize: size, fontWeight: 700, color: T.ink, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: size * 0.3, lineHeight: 1.25}}>
        {words.map((wt, i) => {
          const done = wt.at + wt.dur;
          const active = f >= wt.at && f < done;
          const ok = f >= done;
          const sw = prog(f, wt.at, Math.max(4, wt.dur * 0.75), easeInOut);
          const hopT = f - done;
          const dy = hopT >= 0 && hopT < 10 ? -16 * Math.sin((Math.PI * hopT) / 10) : 0;
          const wob = (Math.floor(tw / 3) % 3) - 1;
          const stumbling = wt.retry !== undefined && f >= wt.retry && f < wt.at;
          return (
            <span key={i} style={{position: 'relative', display: 'inline-block', transform: `translateY(${dy}px)`}}>
              {(active || ok) && (
                <svg viewBox="0 0 100 40" preserveAspectRatio="none" style={{position: 'absolute', left: -10, right: -10, top: '18%', width: 'calc(100% + 20px)', height: '72%', overflow: 'visible', opacity: ok ? interpolate(f, [done, done + 10], [0.9, 0.0], CLAMP) : 0.9}}>
                  <path d={`M 2 ${24 + wob} Q 50 ${16 - wob} 98 ${22 + wob}`} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - sw} stroke={READ.current} strokeWidth={30} strokeLinecap="round" fill="none" />
                </svg>
              )}
              {stumbling && (
                <svg viewBox="0 0 100 10" preserveAspectRatio="none" style={{position: 'absolute', left: 0, bottom: -6, width: '100%', height: 14, overflow: 'visible'}}>
                  <path d="M 0 5 Q 6 0 12 5 T 24 5 T 36 5 T 48 5 T 60 5 T 72 5 T 84 5 T 96 5" stroke={READ.retry} strokeWidth={3} fill="none" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
                </svg>
              )}
              <span style={{position: 'relative', color: ok ? edge(READ.ok) : T.ink}}>{wt.w}</span>
              {ok && (
                <span style={{position: 'absolute', display: 'block', lineHeight: 0, left: '50%', top: -size * 0.12, transform: `translate(-50%, 0) scale(${uiPop(f, done)})`}}>
                  <Star size={size * 0.34} rot={(i * 37) % 30} />
                </span>
              )}
            </span>
          );
        })}
      </div>
    </div>
  );
};

/** The reading band: a rough paper strip at the bottom of the page, like a picture book's text block. */
export const ReadingBand = ({f, appear = 0, fill = T.card}: {f: number; appear?: number; fill?: string}) => {
  const p = bounce(f, appear, {damping: 12});
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      <g transform={`translate(0 ${(1 - p) * 260})`}>
        <rect x={BAND.x + 8} y={BAND.y + 10} width={BAND.w} height={BAND.h} rx={18} fill={T.ink} opacity={0.12} />
        <Rough seed={90} shape={{type: 'rect', x: BAND.x, y: BAND.y, w: BAND.w, h: BAND.h}} fill={fill} fillStyle="solid" strokeWidth={4.5} roughness={1.1} />
      </g>
    </svg>
  );
};

// ── writing: typewriter ──────────────────────────────────────────────────────────────────────────
export type Phrase = {text: string; color?: string; /** Frames the child stops to think before typing it. */ wait?: number};
export type TypeTimes = {chars: number[]; phraseDone: number[]; end: number};

/** Times for each character typed at a child's pace (≈ 11 chars/s, seeded pauses between words). */
export const typeTimes = (phrases: Phrase[], start: number, {perChar = 2.7, pause = 9} = {}): TypeTimes => {
  const chars: number[] = [];
  const phraseDone: number[] = [];
  let t = start;
  let k = 0;
  phrases.forEach((ph, pi) => {
    t += ph.wait ?? 0;
    for (const ch of ph.text) {
      t += perChar + (ch === ' ' ? pause * random(`tw-${k}`) + 3 : 0);
      chars.push(Math.round(t));
      k++;
    }
    phraseDone[pi] = Math.round(t);
  });
  return {chars, phraseDone, end: Math.round(t)};
};

const Pencil = ({f}: {f: number}) => (
  <svg width={70} height={70} viewBox="0 0 70 70" style={{position: 'absolute', left: -6, top: -40, overflow: 'visible', transform: `rotate(${8 * Math.sin(f / 3)}deg)`, transformOrigin: '0 70px'}}>
    <g transform="rotate(-40 10 60)">
      <rect x={10} y={52} width={58} height={16} rx={3} fill={T.girasol} stroke={T.ink} strokeWidth={3} />
      <path d="M 10 52 L -6 60 L 10 68 Z" fill={mix('#E7C9A0', T.paper, 0.1)} stroke={T.ink} strokeWidth={3} strokeLinejoin="round" />
      <path d="M -1 57.5 L -6 60 L -1 62.5 Z" fill={T.ink} />
      <rect x={62} y={52} width={10} height={16} rx={2} fill={T.rosa} stroke={T.ink} strokeWidth={3} />
    </g>
  </svg>
);

/**
 * The child's own text being typed. Hidden characters keep their space, so lines never reflow. When a phrase is
 * complete it gets an underline in its colour: the same colour marks the part of the picture it made.
 */
export const Typewriter = ({phrases, times, f, size = 72, appear = 0}: {phrases: Phrase[]; times: TypeTimes; f: number; size?: number; appear?: number}) => {
  let k = 0;
  let lastVisible = -1;
  times.chars.forEach((c, i) => {
    if (c <= f) lastVisible = i;
  });
  const typing = f < times.end + 20;
  const vis = prog(f, appear, 10);
  return (
    <div style={{position: 'absolute', left: BAND.x + 70, top: BAND.y, width: BAND.w - 140, height: BAND.h, display: 'flex', alignItems: 'center', opacity: vis}}>
      <div style={{fontFamily: FONT.read, fontSize: size, fontWeight: 700, color: T.ink, lineHeight: 1.3, whiteSpace: 'pre-wrap'}}>
        {phrases.map((ph, pi) => {
          const done = times.phraseDone[pi];
          const ul = ph.color ? prog(f, done + 2, 10, easeOut) : 0;
          const chars = [...ph.text];
          const startK = k;
          k += chars.length;
          const lead = chars.length - chars.join('').trimStart().length;
          return (
            <span key={pi} style={{position: 'relative'}}>
              {chars.map((ch, ci) => {
                const idx = startK + ci;
                return (
                  <span key={ci} style={{opacity: times.chars[idx] <= f ? 1 : 0}}>
                    {ch}
                    {idx === lastVisible && typing && (
                      <span style={{display: 'inline-block', width: 0, position: 'relative'}}>
                        <Pencil f={onTwos(f)} />
                      </span>
                    )}
                  </span>
                );
              })}
              {ul > 0 && (
                <span style={{position: 'absolute', left: `${(lead / chars.length) * 100}%`, bottom: -2, height: 8, width: `${ul * (100 - (lead / chars.length) * 100)}%`, background: ph.color, borderRadius: 6, transform: `rotate(${pi % 2 ? 0.6 : -0.6}deg)`}} />
              )}
            </span>
          );
        })}
      </div>
    </div>
  );
};

/** Frame the phrase containing `paraula` is fully written (the scene script's trigger for writing). */
export const phraseDone = (phrases: Phrase[], times: TypeTimes, paraula: string) => {
  const i = phrases.findIndex((ph) => ph.text.split(' ').some((w) => bare(w) === bare(paraula)));
  if (i < 0) throw new Error(`"${paraula}" is not in the text`);
  return times.phraseDone[i];
};

// ── reactions ────────────────────────────────────────────────────────────────────────────────────
/** "Well done / magic": 4-point stars that grow, spin and vanish around a point. SVG, place inside an <svg>. */
export const Sparkle = ({x, y, at, f, n = 6, r = 90, dur = 18, color = T.girasol, seed = 's'}: {x: number; y: number; at: number; f: number; n?: number; r?: number; dur?: number; color?: string; seed?: string}) => {
  const t = onTwos(f) - at;
  if (t < 0 || t > dur + 8) return null;
  return (
    <g>
      {Array.from({length: n}, (_, i) => {
        const a = (i / n) * Math.PI * 2 + random(`${seed}a${i}`) * 0.8;
        const d = r * (0.55 + 0.6 * random(`${seed}d${i}`));
        const delay = Math.floor(random(`${seed}t${i}`) * 6);
        const u = (t - delay) / dur;
        if (u < 0 || u > 1) return null;
        const s = Math.sin(Math.PI * u) * (14 + 12 * random(`${seed}s${i}`));
        const px = x + Math.cos(a) * d * (0.6 + 0.4 * u);
        const py = y + Math.sin(a) * d * (0.6 + 0.4 * u);
        return (
          <path key={i} transform={`translate(${px} ${py}) rotate(${u * 90}) scale(${s / 10})`} d="M 0 -10 Q 1.5 -1.5 10 0 Q 1.5 1.5 0 10 Q -1.5 1.5 -10 0 Q -1.5 -1.5 0 -10 Z" fill={color} stroke={T.ink} strokeWidth={1.2} strokeLinejoin="round" />
        );
      })}
    </g>
  );
};

/** "It landed": rough puffs spreading sideways from the feet and fading. */
export const Dust = ({x, y, at, f, size = 1}: {x: number; y: number; at: number; f: number; size?: number}) => {
  const t = onTwos(f) - at;
  if (t < 0 || t > 16) return null;
  const u = t / 16;
  return (
    <g opacity={1 - u}>
      {[-1, 1].flatMap((side) =>
        [0, 1, 2].map((i) => {
          const dx = side * (40 + i * 34) * (0.3 + u) * size;
          const r = (16 + i * 6) * (0.5 + u) * size;
          return <Rough key={`${side}${i}`} seed={300 + i + (side > 0 ? 10 : 0)} shape={{type: 'ellipse', x: x + dx, y: y - r * 0.6 - i * 4, w: r * 2, h: r * 1.6}} fill={T.card} fillStyle="solid" stroke={T.inkSoft} strokeWidth={3} boil={false} />;
        }),
      )}
    </g>
  );
};

/** "Fast": short ink strokes trailing behind a mover. `angle` is the direction of motion in degrees. */
export const SpeedLines = ({x, y, angle, f, len = 110, spread = 120, n = 4}: {x: number; y: number; angle: number; f: number; len?: number; spread?: number; n?: number}) => {
  const tw = onTwos(f);
  const r = (angle * Math.PI) / 180;
  const bx = -Math.cos(r);
  const by = -Math.sin(r);
  const px = -by;
  const py = bx;
  return (
    <g>
      {Array.from({length: n}, (_, i) => {
        const off = (i / (n - 1) - 0.5) * spread;
        const jitter = 20 * random(`sl${i}-${Math.floor(tw / 2)}`);
        const sx = x + px * off + bx * (60 + jitter);
        const sy = y + py * off + by * (60 + jitter);
        const l = len * (0.6 + 0.5 * random(`sll${i}-${Math.floor(tw / 2)}`));
        return <line key={i} x1={sx} y1={sy} x2={sx + bx * l} y2={sy + by * l} stroke={T.ink} strokeWidth={5} strokeLinecap="round" opacity={0.7} />;
      })}
    </g>
  );
};

/** A dotted path drawn on from its start: "this is the way it goes". */
export const DottedPath = ({d, p, color = T.pruna, gap = 22, r = 6}: {d: string; p: number; color?: string; gap?: number; r?: number}) => {
  const pts = samplePath(d, gap);
  const n = Math.floor(pts.length * Math.min(1, p));
  return (
    <g>
      {pts.slice(0, n).map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={r * (i === n - 1 && p < 1 ? 1.4 : 1)} fill={color} stroke={edge(color)} strokeWidth={2} />
      ))}
    </g>
  );
};

/** Pop-up from the page fold: grows up from its base with a bouncy spring. SVG group, pivot at (x, y). */
export const PopUp = ({x, y, at, f, children}: {x: number; y: number; at: number; f: number; children: React.ReactNode}) => {
  if (f < at) return null;
  const p = bounce(onTwos(f), at, {damping: 8, stiffness: 150});
  return (
    <g transform={`translate(${x} ${y}) scale(${0.6 + 0.4 * Math.min(p, 1.2)} ${p}) translate(${-x} ${-y})`}>
      {children}
    </g>
  );
};

// ── page furniture ───────────────────────────────────────────────────────────────────────────────
/** A handwritten note at the top of the page. */
export const Note = ({text, f, at, out, x = 1810, y = 64, align = 'right', size = 50, color = T.inkSoft}: {text: string; f: number; at: number; out?: number; x?: number; y?: number; align?: 'left' | 'right'; size?: number; color?: string}) => {
  const p = prog(f, at, 14);
  const o = out === undefined ? 1 : interpolate(f, [out - 8, out], [1, 0], CLAMP);
  if (p * o <= 0) return null;
  return (
    <div style={{position: 'absolute', top: y, ...(align === 'right' ? {right: 1920 - x} : {left: x}), fontFamily: FONT.hand, fontSize: size, color, textShadow: `0 0 6px ${T.paper}, 0 0 12px ${T.paper}, 0 0 3px ${T.paper}`, opacity: p * o, transform: `translateY(${(1 - p) * 18}px) rotate(${align === 'right' ? -1.5 : 1.5}deg)`, whiteSpace: 'nowrap'}}>
      {text}
    </div>
  );
};

/** Honesty label (`Simulació`, `Dades inventades per a la demo`): small, steady, always readable. */
export const Tag = ({text, f, at = 0, x = 1790, y = 1036}: {text: string; f: number; at?: number; x?: number; y?: number}) => (
  <div style={{position: 'absolute', right: 1920 - x, top: y - 24, fontFamily: FONT.hand, fontSize: 26, color: T.inkSoft, background: alpha(T.paperShade, 0.95), border: `2px solid ${T.inkSoft}`, borderRadius: 10, padding: '0 12px', opacity: prog(f, at, 10)}}>
    {text}
  </div>
);

/** The structured script the AI made from the sentence: one field per row, each popping in with its colour. */
export const ScriptCard = ({rows, f, at, out, x = 70, y = 56, title}: {rows: {k: string; v: string; color: string}[]; f: number; at: number; out?: number; x?: number; y?: number; title: string}) => {
  if (f < at) return null;
  const p = uiPop(f, at);
  const o = out === undefined ? 1 : interpolate(f, [out - 8, out], [1, 0], CLAMP);
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `scale(${p}) rotate(${(1 - p) * -8 - 1.5}deg)`, transformOrigin: '10% 10%', opacity: o}}>
      <div style={{position: 'relative', padding: '22px 30px 24px', background: T.card, borderRadius: 14, border: `4px solid ${T.ink}`, boxShadow: `8px 8px 0 ${alpha(T.ink, 0.13)}`, minWidth: 420}}>
        <div style={{fontFamily: FONT.hand, fontSize: 32, color: T.inkSoft, marginBottom: 8}}>{title}</div>
        {rows.map((r, i) => {
          const q = uiPop(f, at + 6 + i * 5);
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 14, margin: '8px 0', opacity: Math.min(1, q), transform: `translateX(${(1 - q) * -20}px)`}}>
              <span style={{fontFamily: FONT.hand, fontSize: 30, color: T.inkSoft, width: 128}}>{r.k}</span>
              <span style={{fontFamily: FONT.title, fontWeight: 600, fontSize: 32, color: T.ink, background: alpha(r.color, 0.35), border: `3px solid ${r.color}`, borderRadius: 999, padding: '2px 16px'}}>{r.v}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** A title whose letters bounce in one by one (titles only, never a sentence the child reads). */
export const BounceTitle = ({text, f, at, size = 170, color = T.tomaquet, stagger = 2}: {text: string; f: number; at: number; size?: number; color?: string; stagger?: number}) => (
  <div style={{fontFamily: FONT.title, fontWeight: 700, fontSize: size, color, display: 'flex', justifyContent: 'center', letterSpacing: 2, WebkitTextStroke: `${size * 0.035}px ${T.ink}`, paintOrder: 'stroke fill', textShadow: `${size * 0.04}px ${size * 0.05}px 0 ${alpha(T.ink, 0.15)}`}}>
    {[...text].map((ch, i) => {
      const t = onTwos(f);
      const p = bounce(t, at + i * stagger, {damping: 8, stiffness: 170});
      const wig = 3 * Math.sin((t + i * 9) / 9);
      return (
        <span key={i} style={{display: 'inline-block', transform: `translateY(${(1 - p) * 90}px) scale(${Math.max(0, p)}) rotate(${(1 - p) * 20 + wig}deg)`, opacity: Math.min(1, p * 2)}}>
          {ch === ' ' ? ' ' : ch}
        </span>
      );
    })}
  </div>
);

// ── transitions ──────────────────────────────────────────────────────────────────────────────────
/**
 * Page turn: the outgoing page is lifted from its bottom-right corner and turned to the left, showing the
 * page underneath. Wrap the OUTGOING scene and give p 0 → 1 (18–24 frames, ease-in-out).
 */
export const PageTurnOut = ({p, children}: {p: number; children: React.ReactNode}) => {
  if (p <= 0) return <AbsoluteFill>{children}</AbsoluteFill>;
  if (p >= 1) return null;
  const e = easeInOut(p);
  const foldB = interpolate(e, [0, 1], [2000, -700]);
  const foldT = foldB + 320 * Math.sin(Math.PI * Math.min(1, e * 1.2)) + 120;
  const fw = Math.min(2000 - foldB, 260 + 240 * Math.sin(Math.PI * e));
  const keep = `polygon(0 0, ${foldT}px 0, ${foldB}px 1080px, 0 1080px)`;
  const flap = `polygon(${foldT}px 0, ${foldT - fw}px 0, ${foldB - fw * 0.85}px 1080px, ${foldB}px 1080px)`;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{background: `linear-gradient(90deg, transparent ${foldB - 10}px, ${alpha(T.ink, 0.22)} ${foldB + 10}px, transparent ${foldB + 120}px)`}} />
      <AbsoluteFill style={{clipPath: keep}}>{children}</AbsoluteFill>
      <AbsoluteFill style={{clipPath: flap, background: `linear-gradient(90deg, ${T.paperShade} 0%, ${mix(T.paperShade, T.ink, 0.08)} 100%)`}} />
      <AbsoluteFill style={{clipPath: flap, background: `linear-gradient(${90 - 8}deg, transparent ${foldB - fw}px, ${alpha(T.ink, 0.14)} ${foldB}px)`}} />
    </AbsoluteFill>
  );
};

/** Iris: a rough-edged circle closing on (x, y). p 0 = open, 1 = closed. */
export const Iris = ({x, y, p}: {x: number; y: number; p: number}) => {
  if (p <= 0) return null;
  const r = interpolate(easeInOut(Math.min(1, p)), [0, 1], [2300, 0]);
  const n = 48;
  const pts = Array.from({length: n}, (_, i) => {
    const a = (i / n) * Math.PI * 2;
    const rr = r * (1 + 0.03 * Math.sin(i * 2.7));
    return `${(x + Math.cos(a) * rr).toFixed(1)} ${(y + Math.sin(a) * rr).toFixed(1)}`;
  });
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
      <path d={`M -10 -10 H 1930 V 1090 H -10 Z M ${pts.join(' L ')} Z`} fill={T.ink} fillRule="evenodd" />
    </svg>
  );
};
