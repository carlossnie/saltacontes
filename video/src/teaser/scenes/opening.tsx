import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, easeInOut, exit, pop, prog, rise} from '../anim';
import {COPY} from '../copy';
import {DotGrid, hexA} from '../ui/dots';
import {radarPingFrame, TL} from '../timeline';
import {C, F, M} from '../theme';

/** Frame (scene-local) at which household i flips to "did not apply". Mirrored in make_audio.py. */
export const lostFrame = (i: number) => {
  const m = TL.scenes.hook.marks;
  const t = 1 - Math.cbrt(1 - (i + 0.5) / m.countTo); // inverse of ease-out cubic
  return m.countStart + (m.countEnd - m.countStart) * t;
};

// ─── 1. Hook: the real figure, as a unit chart ───────────────────────────────
export const Hook = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = TL.scenes.hook.marks;
  const dur = TL.scenes.hook.dur;
  const t = interpolate(f, [m.countStart, m.countEnd], [0, 1], CLAMP);
  const value = Math.round(m.countTo * (1 - Math.pow(1 - t, 3)));
  const push = interpolate(f, [0, dur], [1, 1.035]);
  const numIn = prog(f, m.countStart - 8, 14);
  return (
    <AbsoluteFill style={{opacity: exit(f, dur), transform: `scale(${push})`}}>
      <div style={{position: 'absolute', left: M + 20, top: 190, width: 900}}>
        <div style={{fontFamily: F.sans, fontSize: 40, color: C.mute, ...rise(f, m.countStart - 14, 16)}}>{COPY.hook.pre}</div>
        <div style={{fontFamily: F.serif, fontSize: 330, lineHeight: 0.95, color: C.amber, letterSpacing: '-0.03em', opacity: numIn, fontVariantNumeric: 'tabular-nums'}}>
          {value}
          <span style={{fontSize: 200, marginLeft: 18}}>%</span>
        </div>
        <div style={{marginTop: 12, fontFamily: F.sans, fontSize: 44, lineHeight: 1.3, color: C.paper, width: 900, ...rise(f, m.text, 16)}}>{COPY.hook.line1}</div>
        <div style={{marginTop: 6, fontFamily: F.serif, fontStyle: 'italic', fontSize: 76, color: C.amber, ...rise(f, m.text + 8, 16)}}>{COPY.hook.line2}</div>
      </div>
      <DotGrid
        cx={1390}
        cy={500}
        state={(i, r, c) => {
          const show = pop(f, fps, m.grid + (r + c) * 1.6, {damping: 12, stiffness: 200});
          if (i >= m.countTo) return {show, lost: 0, found: 0, flash: 0};
          const lf = lostFrame(i);
          const lost = interpolate(f, [lf, lf + 5], [0, 1], CLAMP);
          const flash = interpolate(f, [lf, lf + 14], [0, 1], CLAMP);
          return {show, lost, found: 0, flash: lost > 0 ? flash : 0};
        }}
      />
      <div style={{position: 'absolute', left: 1390 - 222, top: 500 + 222 + 44, display: 'flex', gap: 40, fontFamily: F.sans, fontSize: 26, color: C.mute, ...rise(f, m.legend, 14)}}>
        <span style={{display: 'flex', alignItems: 'center', gap: 12}}>
          <span style={{width: 18, height: 18, borderRadius: 9, background: C.paper}} />
          {COPY.hook.legendIn}
        </span>
        <span style={{display: 'flex', alignItems: 'center', gap: 12}}>
          <span style={{width: 18, height: 18, borderRadius: 9, border: `3px solid ${C.amber}`, boxSizing: 'border-box'}} />
          {COPY.hook.legendOut}
        </span>
      </div>
      <div style={{position: 'absolute', left: M + 20, bottom: 84, fontFamily: F.mono, fontSize: 21, color: C.mute, ...rise(f, m.source, 14, 10)}}>{COPY.hook.source}</div>
    </AbsoluteFill>
  );
};

// ─── 2. The gap: help exists, it does not arrive ─────────────────────────────
export const Gap = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = TL.scenes.gap.marks;
  const dur = TL.scenes.gap.dur;
  const words = COPY.gap.line1.split(' ');
  const hit = pop(f, fps, m.line2, {damping: 11, stiffness: 220});
  const draw = interpolate(f, [m.line1 + 10, m.line2 - 6], [0, 1], {...CLAMP, easing: easeInOut});
  const broken = prog(f, m.line2, 10);
  const x0 = 640;
  const x1 = 1280;
  const reach = x0 + (x1 - x0) * draw * (1 - 0.42 * broken);
  return (
    <AbsoluteFill style={{opacity: exit(f, m.out + 10, 12)}}>
      <div style={{position: 'absolute', top: 250, width: '100%', textAlign: 'center', fontFamily: F.serif, fontSize: 120, color: C.paper, letterSpacing: '-0.015em', opacity: 1 - 0.55 * broken}}>
        {words.map((w, i) => (
          <span key={i} style={{display: 'inline-block', marginRight: 28, ...rise(f, m.line1 + i * 5, 16, 30)}}>
            {w}
          </span>
        ))}
      </div>
      <div
        style={{
          position: 'absolute',
          top: 400,
          width: '100%',
          textAlign: 'center',
          fontFamily: F.serif,
          fontStyle: 'italic',
          fontSize: 150,
          color: C.amber,
          opacity: Math.min(1, hit * 1.4),
          transform: `scale(${1.18 - 0.18 * hit})`,
          filter: hit < 0.9 ? `blur(${(1 - hit) * 10}px)` : undefined,
        }}
      >
        {COPY.gap.line2}
      </div>
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <line x1={x0} y1={780} x2={reach} y2={780} stroke={C.sky} strokeWidth={4} strokeDasharray="14 12" strokeLinecap="round" />
        <rect x={x0 - 90} y={742} width={76} height={76} rx={18} fill="none" stroke={C.sky} strokeWidth={4} opacity={prog(f, m.line1, 12)} />
        <circle cx={x1 + 52} cy={780} r={38} fill="none" stroke={C.paper} strokeWidth={4} opacity={prog(f, m.line1 + 6, 12) * (1 - 0.6 * broken)} />
      </svg>
      <div style={{position: 'absolute', left: x0 - 140, top: 840, width: 176, textAlign: 'center', fontFamily: F.sans, fontSize: 28, color: C.sky, opacity: prog(f, m.line1 + 4, 12)}}>{COPY.gap.left}</div>
      <div style={{position: 'absolute', left: x1 - 36, top: 840, width: 176, textAlign: 'center', fontFamily: F.sans, fontSize: 28, color: C.paper, opacity: prog(f, m.line1 + 10, 12) * (1 - 0.6 * broken)}}>{COPY.gap.right}</div>
    </AbsoluteFill>
  );
};

// ─── 3. Title: the radar finds the dots that were lost ───────────────────────
export const Title = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.title;
  const m = s.marks;
  const cx = 960;
  const cy = 520;
  const R = 430;
  const angle = ((f - m.hit) / m.radarPeriod) * 360;
  const open = pop(f, fps, m.hit, {damping: 18, stiffness: 120});
  const title = prog(f, m.title, 26);
  return (
    <AbsoluteFill style={{opacity: exit(f, s.dur)}}>
      <div style={{position: 'absolute', left: cx - R, top: cy - R, width: 2 * R, height: 2 * R, transform: `scale(${0.6 + 0.4 * open})`, opacity: Math.min(1, open)}}>
        {[1, 0.66, 0.33].map((k) => (
          <div key={k} style={{position: 'absolute', left: R * (1 - k), top: R * (1 - k), width: 2 * R * k, height: 2 * R * k, borderRadius: '50%', border: `1.5px solid ${C.line}`}} />
        ))}
        <div style={{position: 'absolute', left: R, top: 0, width: 1.5, height: 2 * R, background: C.line}} />
        <div style={{position: 'absolute', top: R, left: 0, height: 1.5, width: 2 * R, background: C.line}} />
        <div
          style={{
            position: 'absolute',
            inset: 0,
            borderRadius: '50%',
            background: `conic-gradient(from ${angle - 70}deg, rgba(63,224,176,0) 0deg, rgba(63,224,176,0.32) 69deg, rgba(63,224,176,0.0) 70deg)`,
          }}
        />
        {s.radarDots.map(([a, r], i) => {
          const pf = radarPingFrame(a);
          const found = interpolate(f, [pf, pf + 6], [0, 1], CLAMP);
          const ring = interpolate(f, [pf, pf + 26], [0, 1], CLAMP);
          const x = R + R * r * Math.sin((a * Math.PI) / 180);
          const y = R - R * r * Math.cos((a * Math.PI) / 180);
          return (
            <div key={i} style={{position: 'absolute', left: x - 12, top: y - 12, width: 24, height: 24}}>
              <div style={{position: 'absolute', inset: 0, borderRadius: '50%', border: `3px solid ${found > 0 ? C.mint : C.amber}`, background: hexA(C.mint, found), boxShadow: found ? `0 0 18px ${C.mint}` : 'none', opacity: 0.55 + 0.45 * found}} />
              {ring > 0 && ring < 1 ? <div style={{position: 'absolute', inset: -ring * 46, borderRadius: '50%', border: `2px solid ${C.mint}`, opacity: 1 - ring}} /> : null}
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: cx - 620, top: cy - 230, width: 1240, height: 460, background: 'radial-gradient(ellipse 50% 50% at 50% 50%, rgba(11,12,15,0.85), rgba(11,12,15,0))'}} />
      <div
        style={{
          position: 'absolute',
          top: cy - 150,
          width: '100%',
          textAlign: 'center',
          fontFamily: F.serif,
          fontSize: 210,
          color: C.paper,
          letterSpacing: `${0.12 - 0.135 * title}em`,
          opacity: title,
          filter: title < 1 ? `blur(${(1 - title) * 12}px)` : undefined,
        }}
      >
        {COPY.title.name}
      </div>
      <div style={{position: 'absolute', top: cy + 132, width: '100%', textAlign: 'center', fontFamily: F.sans, fontWeight: 600, fontSize: 30, letterSpacing: '0.42em', color: C.mint, textTransform: 'uppercase', ...rise(f, m.sub, 16, 16)}}>
        {COPY.title.sub}
      </div>
      <div style={{position: 'absolute', bottom: 120, width: '100%', textAlign: 'center', fontFamily: F.sans, fontSize: 36, color: C.paper, ...rise(f, m.tagline, 18, 20)}}>{COPY.title.tagline}</div>
    </AbsoluteFill>
  );
};
