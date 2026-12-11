import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, easeInOut, easeOut, pop, prog} from '../teaser/anim';
import {A, ROBOTO} from './theme';

/** Text that slides up out of a mask: the crisp, flat entrance of a slide deck. */
export const Reveal = ({at, children, dur = 14, style, block = true}: {at: number; children: React.ReactNode; dur?: number; style?: React.CSSProperties; block?: boolean}) => {
  const f = useCurrentFrame();
  const p = prog(f, at, dur);
  return (
    <div style={{overflow: 'hidden', display: block ? 'block' : 'inline-block', paddingBottom: '0.12em', ...style}}>
      <div style={{transform: `translateY(${(1 - p) * 110}%)`}}>{children}</div>
    </div>
  );
};

/** Slide header of the AinaHack deck: a red bar from the left edge and a red title. */
export const SectionHeader = ({title, at = 0, enter = true}: {title: string; at?: number; enter?: boolean}) => {
  const f = useCurrentFrame();
  const bar = enter ? prog(f, at, 16) : 1;
  return (
    <>
      <div style={{position: 'absolute', left: 0, top: 128, width: 112 * bar, height: 20, background: A.red}} />
      <Reveal at={enter ? at + 6 : -100} style={{position: 'absolute', left: 156, top: 108}}>
        <span style={{fontFamily: ROBOTO, fontWeight: 500, fontSize: 48, color: A.red}}>{title}</span>
      </Reveal>
    </>
  );
};

/** The grey challenge panel: red numbered circle, red capitals, one black sentence. */
/** `enter=false` keeps the panel in place (steps 2 and 3): only the number and the words change. */
export const NumberPanel = ({n, title, body, at = 0, enter = true}: {n: number; title: string; body: string; at?: number; enter?: boolean}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const slide = enter ? prog(f, at, 18) : 1;
  const d = enter ? [8, 12, 20] : [0, 2, 6]; // delays: circle, title, body
  const circle = pop(f, fps, at + d[0], {damping: 12, stiffness: 200});
  return (
    <div style={{position: 'absolute', left: 0, top: 250, width: 520, height: 650, background: A.grey, transform: `translateX(${(slide - 1) * 520}px)`}}>
      <div style={{position: 'absolute', left: 260 - 58, top: -58, width: 116, height: 116, borderRadius: 58, background: A.red, color: A.white, fontFamily: ROBOTO, fontWeight: 500, fontSize: 52, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${circle})`}}>
        {n}
      </div>
      <Reveal at={at + d[1]} style={{position: 'absolute', left: 22, right: 30, top: 96}}>
        <div style={{fontFamily: ROBOTO, fontWeight: 500, fontSize: 44, lineHeight: 1.12, color: A.red, textTransform: 'uppercase'}}>{title}</div>
      </Reveal>
      <div style={{position: 'absolute', left: 22, right: 34, top: 330, fontFamily: ROBOTO, fontSize: 36, lineHeight: 1.3, color: A.text, opacity: prog(f, at + d[2], 14)}}>{body}</div>
    </div>
  );
};

/** Black rounded box with white text, as in "MODELS RECOMANATS". */
export const BlackBox = ({children, style}: {children: React.ReactNode; style?: React.CSSProperties}) => (
  <div style={{position: 'absolute', background: A.black, color: A.white, borderRadius: 34, fontFamily: ROBOTO, ...style}}>{children}</div>
);

/** One pale bar with a slanted bottom: the vertical-bar motif of the event material. */
const barPath = (w: number, h: number, slant: number) => `M0 0 H${w} V${h - slant} L0 ${h} Z`;

export const PinkBars = ({x, y, at, heights = [500, 640, 520, 470], color = A.pink, w = 150, gap = 104}: {x: number; y: number; at: number; heights?: number[]; color?: string; w?: number; gap?: number}) => {
  const f = useCurrentFrame();
  return (
    <svg style={{position: 'absolute', left: x, top: y, overflow: 'visible'}} width={heights.length * (w + gap)} height={Math.max(...heights)}>
      {heights.map((h, i) => {
        const p = interpolate(f, [at + i * 4, at + i * 4 + 22], [0, 1], {...CLAMP, easing: easeOut});
        return <path key={i} d={barPath(w, h * p, Math.min(70, h * p))} transform={`translate(${i * (w + gap)} 0)`} fill={color} />;
      })}
    </svg>
  );
};

/** Act transition: red and pink bars fall over the frame and keep falling to reveal the next shot. */
export const Wipe = ({at}: {at: number}) => {
  const f = useCurrentFrame();
  if (f < at - 16 || f > at + 20) return null;
  const n = 6;
  const w = 1920 / n;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <svg width={1920} height={1080}>
        {new Array(n).fill(0).map((_, i) => {
          const y = interpolate(f, [at - 14 + i * 1.5, at + 16 + i * 1.5], [-1500, 1300], {...CLAMP, easing: easeInOut});
          return <path key={i} d={`M0 0 L${w + 1} 120 V1420 L0 1300 Z`} transform={`translate(${i * w} ${y})`} fill={i % 2 ? A.pink : A.red} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

/** Mouse pointer: the person's, never the assistant's. */
export const Pointer = ({size = 46}: {size?: number}) => (
  <svg width={size} height={size} viewBox="0 0 24 24">
    <path d="M4 2.5l15 9.2-6.6 1.4 3.9 7.3-2.6 1.4-3.9-7.3L5 19z" fill={A.black} stroke={A.white} strokeWidth={1.2} strokeLinejoin="round" />
  </svg>
);
