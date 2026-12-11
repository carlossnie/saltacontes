import {AbsoluteFill, interpolate, interpolateColors, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, pop, prog, rise} from '../anim';
import {COPY} from '../copy';
import {TL} from '../timeline';
import {C, F, M} from '../theme';

const S = TL.scenes;

/** Ink background with a soft glow whose colour tells the story arc: amber (problem) → mint (solution). */
export const Background = () => {
  const f = useCurrentFrame();
  const glow = interpolateColors(f, [0, S.title.from - 6, S.title.from, TL.durationInFrames], ['#3a1d0c', '#3a1d0c', '#0c3a2e', '#0c3a2e']);
  const x = interpolate(f, [0, TL.durationInFrames], [68, 32]);
  return (
    <AbsoluteFill
      style={{
        backgroundColor: C.ink,
        backgroundImage: `radial-gradient(ellipse 70% 60% at ${x}% 38%, ${glow} 0%, rgba(11,12,15,0) 70%)`,
      }}
    />
  );
};

/** Film grain (re-seeded every 2 frames) + vignette. Rendered at half size and scaled: cheaper and more filmic. */
export const Finish = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <AbsoluteFill style={{opacity: 0.09, mixBlendMode: 'overlay'}}>
        <svg width={960} height={540} style={{transform: 'scale(2)', transformOrigin: '0 0'}}>
          <filter id="grain">
            <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={Math.floor(f / 2)} stitchTiles="stitch" />
            <feColorMatrix type="saturate" values="0" />
          </filter>
          <rect width="100%" height="100%" filter="url(#grain)" />
        </svg>
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse 85% 80% at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)'}} />
    </AbsoluteFill>
  );
};

/** Persistent map of the 4-step cycle: tells the viewer where they are (signposting). */
export const CycleHud = () => {
  const f = useCurrentFrame();
  const starts = [S.troba.from, S.explica.from, S.arriba.from, S.acompanya.from];
  const end = S.acompanya.from + S.acompanya.dur;
  const appear = prog(f, starts[0], 16);
  const leave = interpolate(f, [end - 10, end], [1, 0], CLAMP);
  const active = starts.filter((s) => f >= s).length - 1;
  return (
    <div style={{position: 'absolute', left: M, top: 84, display: 'flex', alignItems: 'center', gap: 18, opacity: appear * leave, transform: `translateY(${(1 - appear) * -16}px)`}}>
      {COPY.steps.map((label, i) => {
        const on = prog(f, starts[i], 12);
        const done = i < active;
        const isActive = i === active;
        return (
          <div key={label} style={{display: 'flex', alignItems: 'center', gap: 18}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
              <div
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: 7,
                  background: done || isActive ? C.mint : 'transparent',
                  border: `2px solid ${done || isActive ? C.mint : C.faint}`,
                  boxShadow: isActive ? `0 0 ${12 + 8 * on}px ${C.mint}` : 'none',
                  transform: `scale(${isActive ? 1 + 0.25 * on : 1})`,
                }}
              />
              <span style={{fontFamily: F.sans, fontSize: 24, fontWeight: isActive ? 600 : 450, letterSpacing: '0.01em', color: isActive ? C.paper : done ? C.mute : C.faint}}>
                <span style={{fontFamily: F.mono, fontSize: 18, marginRight: 8, color: isActive ? C.mint : 'inherit'}}>{i + 1}</span>
                {label}
              </span>
            </div>
            {i < 3 ? <div style={{width: 46, height: 2, background: done ? C.mint : C.line}} /> : null}
          </div>
        );
      })}
    </div>
  );
};

/** Left column: headline + one supporting line. One idea per scene. */
export const Headline = ({head, body, at = 2, extra}: {head: string; body: string; at?: number; extra?: React.ReactNode}) => {
  const f = useCurrentFrame();
  return (
    <div style={{position: 'absolute', left: M, top: 250, width: 660}}>
      <div style={{fontFamily: F.serif, fontSize: 92, lineHeight: 1.0, letterSpacing: '-0.015em', color: C.paper, textWrap: 'balance', ...rise(f, at, 18, 36)}}>{head}</div>
      <div style={{marginTop: 34, fontFamily: F.sans, fontSize: 32, lineHeight: 1.4, color: C.mute, fontWeight: 400, ...rise(f, at + 10, 18)}}>{body}</div>
      {extra}
    </div>
  );
};

/** Bottom-left strip naming the Aina models doing the work in this scene. Same place every time. */
export const ModelChips = ({models, at = 20}: {models: string[]; at?: number}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <div style={{position: 'absolute', left: M, bottom: 96, display: 'flex', alignItems: 'center', gap: 14}}>
      <span style={{fontFamily: F.sans, fontSize: 18, fontWeight: 600, letterSpacing: '0.18em', color: C.faint, marginRight: 6, opacity: prog(f, at, 10)}}>AINA</span>
      {models.map((m, i) => {
        const p = pop(f, fps, at + 4 + i * 5);
        return (
          <span
            key={m}
            style={{
              fontFamily: F.mono,
              fontSize: 20,
              color: C.sky,
              padding: '8px 14px',
              borderRadius: 10,
              border: `1.5px solid rgba(143,179,255,0.35)`,
              background: 'rgba(143,179,255,0.08)',
              opacity: Math.min(1, p),
              transform: `translateY(${(1 - p) * 14}px) scale(${0.9 + 0.1 * p})`,
            }}
          >
            {m}
          </span>
        );
      })}
    </div>
  );
};

/** Rounded panel for the right-hand side. */
export const Card = ({children, style, light}: {children: React.ReactNode; style?: React.CSSProperties; light?: boolean}) => (
  <div
    style={{
      position: 'absolute',
      borderRadius: 28,
      background: light ? C.paper : 'linear-gradient(180deg, rgba(28,31,38,0.92), rgba(20,22,27,0.92))',
      border: light ? 'none' : `1.5px solid ${C.line}`,
      boxShadow: '0 40px 80px rgba(0,0,0,0.45), 0 2px 0 rgba(255,255,255,0.04) inset',
      color: light ? C.ink : C.paper,
      ...style,
    }}
  >
    {children}
  </div>
);

export const Tag = ({children, color = C.amber, style}: {children: React.ReactNode; color?: string; style?: React.CSSProperties}) => (
  <span
    style={{
      fontFamily: F.sans,
      fontSize: 17,
      fontWeight: 600,
      letterSpacing: '0.08em',
      textTransform: 'uppercase',
      color,
      border: `1.5px solid ${color}`,
      borderRadius: 999,
      padding: '5px 12px',
      opacity: 0.85,
      ...style,
    }}
  >
    {children}
  </span>
);
