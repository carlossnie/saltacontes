import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, exit, pop, prog, rise} from '../anim';
import {COPY} from '../copy';
import {DotGrid, hexA} from '../ui/dots';
import {TL} from '../timeline';
import {C, F} from '../theme';

// ─── 8. Aina: six models, one job each ───────────────────────────────────────
export const Aina = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.aina;
  const m = s.marks;
  const A = COPY.aina;
  const cw = 500;
  const chh = 130;
  const gx = 30;
  const gy = 28;
  const x0 = 960 - (3 * cw + 2 * gx) / 2;
  return (
    <AbsoluteFill style={{opacity: exit(f, s.dur)}}>
      <div style={{position: 'absolute', top: 150, width: '100%', textAlign: 'center', fontFamily: F.serif, fontSize: 84, color: C.paper, letterSpacing: '-0.01em', ...rise(f, 0, 16, 24)}}>{A.head}</div>
      {A.chips.map(([id, role], i) => {
        const at = m.chips[i];
        const p = pop(f, fps, at);
        const lit = interpolate(f, [at, at + 6, at + 30], [0, 1, 0.6], CLAMP);
        const x = x0 + (i % 3) * (cw + gx);
        const y = 330 + Math.floor(i / 3) * (chh + gy);
        return (
          <div
            key={id}
            style={{
              position: 'absolute',
              left: x,
              top: y,
              width: cw,
              height: chh,
              boxSizing: 'border-box',
              borderRadius: 22,
              padding: '24px 30px',
              border: `2px solid ${hexA(C.sky, 0.25 + 0.6 * lit)}`,
              background: `linear-gradient(180deg, ${hexA(C.sky, 0.06 + 0.1 * lit)}, rgba(20,22,27,0.9))`,
              boxShadow: `0 0 ${40 * lit}px ${hexA(C.sky, 0.25 * lit)}`,
              opacity: Math.min(1, p),
              transform: `translateY(${(1 - p) * 24}px)`,
            }}
          >
            <div style={{fontFamily: F.mono, fontSize: 27, color: C.sky}}>{id}</div>
            <div style={{fontFamily: F.sans, fontSize: 32, fontWeight: 600, color: C.paper, marginTop: 10}}>{role}</div>
          </div>
        );
      })}
      <div style={{position: 'absolute', top: 700, width: '100%', textAlign: 'center', fontFamily: F.serif, fontStyle: 'italic', fontSize: 72, color: C.mint, ...rise(f, m.line, 18, 22)}}>{A.line}</div>
    </AbsoluteFill>
  );
};

/** Frame (scene-local) at which lost household i is reached again: a wave from the grid centre. Mirrored in make_audio.py. */
export const foundFrame = (r: number, c: number) => {
  const m = TL.scenes.close.marks;
  const d = Math.hypot(r - 4.5, c - 4.5) / Math.hypot(4.5, 4.5);
  return m.wave + d * m.waveDur;
};

// ─── 9. Close: the same hundred homes, reached ───────────────────────────────
export const Close = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.close;
  const m = s.marks;
  const K = COPY.close;
  const gridOut = interpolate(f, [m.logo - 18, m.logo + 2], [1, 0], CLAMP);
  const gridScale = interpolate(f, [0, m.logo + 14], [1, 0.9], CLAMP);
  const logo = prog(f, m.logo, 26);
  const fade = interpolate(f, [m.fadeOut, s.dur], [1, 0], CLAMP);
  return (
    <AbsoluteFill style={{opacity: fade}}>
      <div style={{position: 'absolute', inset: 0, opacity: gridOut, transform: `scale(${gridScale})`}}>
        <DotGrid
          cx={960}
          cy={500}
          size={34}
          gap={18}
          state={(i, r, c) => {
            const show = pop(f, fps, m.grid + (r + c) * 0.8, {damping: 16});
            const lost = i < TL.scenes.hook.marks.countTo ? 1 : 0;
            const ff = foundFrame(r, c);
            const found = lost ? interpolate(f, [ff, ff + 8], [0, 1], CLAMP) : 0;
            const flash = lost ? interpolate(f, [ff, ff + 16], [0, 1], CLAMP) : 0;
            return {show, lost, found, flash: found > 0 ? flash : 0};
          }}
        />
      </div>
      <div
        style={{
          position: 'absolute',
          top: 300,
          width: '100%',
          textAlign: 'center',
          fontFamily: F.serif,
          fontSize: 200,
          color: C.paper,
          letterSpacing: `${0.1 - 0.115 * logo}em`,
          opacity: logo,
          filter: logo < 1 ? `blur(${(1 - logo) * 12}px)` : undefined,
        }}
      >
        {K.name}
      </div>
      <div style={{position: 'absolute', top: 540, width: '100%', textAlign: 'center', fontFamily: F.sans, fontWeight: 600, fontSize: 30, letterSpacing: '0.42em', color: C.mint, textTransform: 'uppercase', ...rise(f, m.logo + 12, 16, 14)}}>
        {K.sub}
      </div>
      <div style={{position: 'absolute', top: 640, width: '100%', textAlign: 'center', fontFamily: F.serif, fontStyle: 'italic', fontSize: 80, color: C.paper, ...rise(f, m.motto, 18, 18)}}>{K.motto}</div>
      <div style={{position: 'absolute', bottom: 90, width: '100%', textAlign: 'center', fontFamily: F.mono, fontSize: 22, letterSpacing: '0.06em', color: C.faint, ...rise(f, m.footer, 14, 8)}}>{K.footer}</div>
    </AbsoluteFill>
  );
};

