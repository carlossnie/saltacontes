import {random, useCurrentFrame} from 'remotion';
import {C, F} from '../theme';

/** Live voice bars while `active`, settling to a calm line afterwards. Deterministic (seeded). */
export const Waveform = ({bars = 28, height = 56, active, color = C.mint, seed = 'w'}: {bars?: number; height?: number; active: number; color?: string; seed?: string}) => {
  const f = useCurrentFrame();
  return (
    <div style={{display: 'flex', alignItems: 'center', gap: 5, height}}>
      {new Array(bars).fill(0).map((_, i) => {
        const base = 0.25 + 0.75 * random(`${seed}-${i}`);
        const wob = 0.5 + 0.5 * Math.sin(f * 0.55 + i * 1.7 + random(`${seed}p${i}`) * 6);
        const h = 6 + (height - 6) * base * wob * active;
        return <div key={i} style={{width: 5, height: h, borderRadius: 3, background: color, opacity: 0.55 + 0.45 * active}} />;
      })}
    </div>
  );
};

/** Text revealed character by character, with a caret while typing. */
export const Typed = ({text, p, caret = true, style}: {text: string; p: number; caret?: boolean; style?: React.CSSProperties}) => {
  const f = useCurrentFrame();
  const n = Math.round(text.length * Math.max(0, Math.min(1, p)));
  const typing = p > 0 && p < 1;
  return (
    <span style={style}>
      {text.slice(0, n)}
      {caret && typing ? <span style={{opacity: Math.floor(f / 8) % 2 ? 0.2 : 1, color: C.mint}}>▍</span> : null}
      <span style={{opacity: 0}}>{text.slice(n)}</span>
    </span>
  );
};

export const Mic = ({size = 34, color = C.paper}: {size?: number; color?: string}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
    <rect x="9" y="2" width="6" height="12" rx="3" />
    <path d="M5 10v1a7 7 0 0 0 14 0v-1M12 18v4M8 22h8" />
  </svg>
);

export const Check = ({size = 22, color = C.mint}: {size?: number; color?: string}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round">
    <path d="M4 12.5l5 5L20 6.5" />
  </svg>
);

export const Arrow = ({size = 22, color = C.paper, rotate = 0}: {size?: number; color?: string; rotate?: number}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" style={{transform: `rotate(${rotate}deg)`}}>
    <path d="M5 12h14M13 6l6 6-6 6" />
  </svg>
);

export const Play = ({size = 18, color = C.ink}: {size?: number; color?: string}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill={color}>
    <path d="M7 4.5v15l13-7.5z" />
  </svg>
);

/** Mouse pointer (the person's, never the assistant's). */
export const Cursor = ({size = 44}: {size?: number}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={{filter: 'drop-shadow(0 4px 8px rgba(0,0,0,0.5))'}}>
    <path d="M4 2.5l15 9.2-6.6 1.4 3.9 7.3-2.6 1.4-3.9-7.3L5 19z" fill="#fff" stroke="#111" strokeWidth={1.2} strokeLinejoin="round" />
  </svg>
);

/** Decorative QR-like pattern (not scannable, links nowhere). */
export const FakeQR = ({size = 120, seed = 'qr', color = C.ink}: {size?: number; seed?: string; color?: string}) => {
  const n = 21;
  const cell = size / n;
  const finder = (r: number, c: number) => {
    const inBox = (r0: number, c0: number) => r >= r0 && r < r0 + 7 && c >= c0 && c < c0 + 7;
    for (const [r0, c0] of [[0, 0], [0, n - 7], [n - 7, 0]]) {
      if (inBox(r0, c0)) {
        const rr = r - r0;
        const cc = c - c0;
        return rr === 0 || rr === 6 || cc === 0 || cc === 6 || (rr >= 2 && rr <= 4 && cc >= 2 && cc <= 4) ? 1 : 0;
      }
    }
    return -1;
  };
  const rects: React.ReactNode[] = [];
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      const fv = finder(r, c);
      const on = fv === -1 ? random(`${seed}-${r}-${c}`) > 0.52 : fv === 1;
      if (on) rects.push(<rect key={`${r}-${c}`} x={c * cell} y={r * cell} width={cell + 0.3} height={cell + 0.3} fill={color} />);
    }
  }
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {rects}
    </svg>
  );
};

/** Small mono "source" chip with a link glyph. */
export const SourceChip = ({children, color = C.sky, style}: {children: React.ReactNode; color?: string; style?: React.CSSProperties}) => (
  <span style={{display: 'inline-flex', alignItems: 'center', gap: 8, fontFamily: F.mono, fontSize: 19, color, ...style}}>
    <svg width={18} height={18} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2.4} strokeLinecap="round">
      <path d="M10 14a4 4 0 0 0 5.7 0l3.6-3.6a4 4 0 0 0-5.7-5.7L12 6.3M14 10a4 4 0 0 0-5.7 0l-3.6 3.6a4 4 0 0 0 5.7 5.7l1.6-1.6" />
    </svg>
    {children}
  </span>
);
