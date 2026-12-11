// Set dressing that idles: sun, clouds, trees, grass, flags. Rough shapes, boiling, wiggling with noise.
import {noise2D} from '@remotion/noise';
import {Rough} from '../Ink';
import {T, edge, mix, pale} from '../theme';

export const Sun = ({x, y, r = 64, t}: {x: number; y: number; r?: number; t: number}) => {
  const spin = t * 0.25;
  return (
    <g>
      <g transform={`rotate(${spin} ${x} ${y})`}>
        {Array.from({length: 10}, (_, i) => {
          const a = (i / 10) * Math.PI * 2;
          const r0 = r + 16;
          const r1 = r + 40 + 8 * Math.sin(t / 8 + i);
          return <Rough key={i} seed={70 + i} shape={{type: 'line', x1: x + Math.cos(a) * r0, y1: y + Math.sin(a) * r0, x2: x + Math.cos(a) * r1, y2: y + Math.sin(a) * r1}} stroke={edge(T.girasol)} strokeWidth={5} />;
        })}
      </g>
      <Rough seed={60} shape={{type: 'ellipse', x, y, w: r * 2, h: r * 2}} fill={T.girasol} fillStyle="solid" strokeWidth={4} stroke={edge(T.girasol)} />
    </g>
  );
};

export const Cloud = ({x, y, s = 1, seed = 1}: {x: number; y: number; s?: number; seed?: number}) => {
  const fill = T.card;
  const parts: [number, number, number, number][] = [
    [-70, 10, 120, 80],
    [0, -12, 150, 110],
    [72, 8, 120, 84],
  ];
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      {parts.map(([cx, cy, w, h], i) => (
        <Rough key={i} seed={seed * 10 + i} shape={{type: 'ellipse', x: cx, y: cy, w, h}} fill={fill} fillStyle="solid" stroke={mix(T.cel, T.ink, 0.2)} strokeWidth={3.5} />
      ))}
      <ellipse cx={0} cy={18} rx={120} ry={30} fill={fill} />
    </g>
  );
};

/** Clouds drifting slowly (linear is fine here: it is constant motion), wrapping around the page. */
export const Clouds = ({f, items}: {f: number; items: {x: number; y: number; s: number; speed: number}[]}) => (
  <g>
    {items.map((c, i) => {
      const span = 2400;
      const x = ((((c.x + f * c.speed + 240) % span) + span) % span) - 240;
      return <Cloud key={i} x={x} y={c.y} s={c.s} seed={i + 1} />;
    })}
  </g>
);

export const Tree = ({x, y, s = 1, t, seed = 1, color = T.fulla}: {x: number; y: number; s?: number; t: number; seed?: number; color?: string}) => {
  const sway = 3 * noise2D('tree' + seed, t * 0.01, 0);
  return (
    <g transform={`translate(${x} ${y}) scale(${s}) rotate(${sway} 0 0)`}>
      <Rough seed={seed * 7} shape={{type: 'path', d: 'M -16 0 C -12 -60 -14 -110 -8 -150 L 10 -150 C 14 -110 12 -60 18 0 Z'}} fill={mix('#8A5A3B', T.paper, 0.1)} fillStyle="solid" strokeWidth={4} />
      <Rough seed={seed * 7 + 1} shape={{type: 'ellipse', x: 0, y: -210, w: 200, h: 170}} fill={color} fillStyle="solid" strokeWidth={4} stroke={edge(color)} />
      <Rough seed={seed * 7 + 2} shape={{type: 'ellipse', x: -50, y: -180, w: 110, h: 100}} fill={color} fillStyle="solid" strokeWidth={4} stroke={edge(color)} />
      <Rough seed={seed * 7 + 3} shape={{type: 'ellipse', x: 30, y: -250, w: 70, h: 50}} fill={mix(color, T.girasol, 0.35)} fillStyle="hachure" hachureGap={7} strokeWidth={0} stroke="none" fillWeight={3} />
    </g>
  );
};

/** Tufts of grass along the ground line, each wiggling with its own noise. */
export const Grass = ({x0, x1, y, t, every = 70, seed = 1, color = edge(T.fulla)}: {x0: number; x1: number; y: number; t: number; every?: number; seed?: number; color?: string}) => {
  const n = Math.floor((x1 - x0) / every);
  return (
    <g>
      {Array.from({length: n}, (_, i) => {
        const x = x0 + i * every + 20 * noise2D('gx' + seed, i, 0);
        const sway = 10 * noise2D('g' + seed, i * 0.7, t * 0.02);
        return (
          <g key={i} transform={`rotate(${sway} ${x} ${y})`}>
            <path d={`M ${x - 10} ${y} Q ${x - 14} ${y - 18} ${x - 18} ${y - 28} M ${x} ${y} Q ${x} ${y - 22} ${x + 2} ${y - 36} M ${x + 8} ${y} Q ${x + 14} ${y - 16} ${x + 20} ${y - 24}`} fill="none" stroke={color} strokeWidth={4} strokeLinecap="round" />
          </g>
        );
      })}
    </g>
  );
};

export const Flag = ({x, y, t, color = T.pruna, seed = 1}: {x: number; y: number; t: number; color?: string; seed?: number}) => {
  const w1 = 8 * Math.sin(t / 5 + seed);
  const w2 = 8 * Math.sin(t / 5 + seed + 1.6);
  return (
    <g>
      <line x1={x} y1={y} x2={x} y2={y - 70} stroke={T.ink} strokeWidth={4} strokeLinecap="round" />
      <path d={`M ${x} ${y - 70} Q ${x + 25} ${y - 74 + w1} ${x + 52} ${y - 62 + w2} Q ${x + 26} ${y - 52 + w1} ${x} ${y - 46} Z`} fill={color} stroke={T.ink} strokeWidth={3.5} strokeLinejoin="round" />
    </g>
  );
};

/** A big rough hill: a closed path with a solid wash and a few hatch marks for texture. */
export const Hill = ({d, color, seed}: {d: string; color: string; seed: number}) => (
  <g>
    <Rough seed={seed} shape={{type: 'path', d}} fill={color} fillStyle="solid" strokeWidth={4.5} stroke={edge(color)} roughness={0.9} />
    <Rough seed={seed + 1} shape={{type: 'path', d}} fill={pale(color, -0.15)} fillStyle="hachure" hachureGap={26} hachureAngle={-30} fillWeight={2} strokeWidth={0} stroke="none" opacity={0.25} />
  </g>
);
