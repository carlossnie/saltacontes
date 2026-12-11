import {C} from '../theme';

export type DotState = {
  /** 0 → 1 appearance (spring). */
  show: number;
  /** 0 = person who applied (solid paper), 1 = did not apply (amber ring). */
  lost: number;
  /** 0 → 1 recovered (mint) after the product reaches them. */
  found: number;
  /** 0 → 1 ring flash when the state flips. */
  flash: number;
};

/** 10 × 10 unit chart: one dot = one household in a hundred. */
export const DotGrid = ({cx, cy, size = 30, gap = 16, state}: {cx: number; cy: number; size?: number; gap?: number; state: (i: number, r: number, c: number) => DotState}) => {
  const n = 10;
  const total = n * size + (n - 1) * gap;
  const x0 = cx - total / 2;
  const y0 = cy - total / 2;
  const dots: React.ReactNode[] = [];
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      const i = r * n + c;
      const s = state(i, r, c);
      const solid = s.found > 0 ? s.found : 1 - s.lost;
      const fill = s.found > 0 ? mix(C.amber, C.mint, s.found) : C.paper;
      const bg = s.found > 0 ? mixA(C.amber, C.mint, s.found, solid) : hexA(C.paper, solid);
      dots.push(
        <div
          key={i}
          style={{
            position: 'absolute',
            left: x0 + c * (size + gap),
            top: y0 + r * (size + gap),
            width: size,
            height: size,
            transform: `scale(${s.show})`,
            opacity: Math.min(1, s.show),
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: 0,
              borderRadius: '50%',
              border: `3px solid ${s.found > 0 ? fill : s.lost > 0 ? mix(C.paper, C.amber, s.lost) : C.paper}`,
              background: bg,
              boxShadow: s.found > 0.5 ? `0 0 ${14 * s.found}px ${hexA(C.mint, 0.6)}` : 'none',
            }}
          />
          {s.flash > 0 && s.flash < 1 ? (
            <div
              style={{
                position: 'absolute',
                inset: -s.flash * 18,
                borderRadius: '50%',
                border: `2px solid ${s.found > 0 ? C.mint : C.amber}`,
                opacity: 1 - s.flash,
              }}
            />
          ) : null}
        </div>,
      );
    }
  }
  return <>{dots}</>;
};

const hex = (h: string) => [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16));
export const hexA = (h: string, a: number) => {
  const [r, g, b] = hex(h);
  return `rgba(${r},${g},${b},${Math.max(0, Math.min(1, a))})`;
};
const mixRGB = (a: string, b: string, t: number) => {
  const A = hex(a);
  const B = hex(b);
  const k = Math.max(0, Math.min(1, t));
  return A.map((v, i) => Math.round(v + (B[i] - v) * k));
};
export const mix = (a: string, b: string, t: number) => `rgb(${mixRGB(a, b, t).join(',')})`;
export const mixA = (a: string, b: string, t: number, alpha: number) => `rgba(${mixRGB(a, b, t).join(',')},${Math.max(0, Math.min(1, alpha))})`;
