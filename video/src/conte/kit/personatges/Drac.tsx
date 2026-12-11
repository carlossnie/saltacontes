// El drac: friendly, clumsy, sleepy. A cut-out puppet facing right, origin at the feet, ~380 px tall at scale 1.
// Parts pivot like paper cut-outs; the whole puppet boils as one (references/personatges.md).
import {random} from 'remotion';
import {Boil} from '../Ink';
import {T, edge, mix} from '../theme';

export type Ulls = 'closed' | 'open' | 'wide';
export type Boca = 'closed' | 'smile' | 'open' | 'yawn';
export type Marca = 'z' | '!' | 'heart' | '?' | null;

export type DracPose = {
  /** Body squash and stretch (pivot at the feet). */
  sx?: number;
  sy?: number;
  /** Lean of the whole body, degrees. */
  rot?: number;
  head?: number;
  tail?: number;
  /** Wing angle; `flap` > 0 adds a flapping cycle of that amplitude. */
  wing?: number;
  flap?: number;
  ulls?: Ulls;
  boca?: Boca;
  /** 0 → 1, how wide the mouth opens for `open` and `yawn`. */
  obert?: number;
  /** Pupils offset towards a target, -1 → 1. */
  mira?: [number, number];
  marca?: Marca;
  /** 0 → 1 for the mark's pop-in. */
  marcaP?: number;
  /** Grey, uncoloured version (the pencil page). */
  gris?: boolean;
};

const STROKE = 6;

export const Drac = ({x, y, s = 1, t, pose = {}, flip = false, shadow = true, lift = 0}: {
  x: number;
  y: number;
  s?: number;
  /** Frame on twos, for idle motion. */
  t: number;
  pose?: DracPose;
  flip?: boolean;
  shadow?: boolean;
  /** Height above the ground, for the shadow when flying. */
  lift?: number;
}) => {
  const p = pose;
  const body = p.gris ? '#B9B2A6' : T.tomaquet;
  const accent = p.gris ? '#D6D0C4' : T.girasol;
  const belly = p.gris ? '#E6E1D6' : mix(T.girasol, T.paper, 0.45);
  const dark = edge(body);
  // idle: breathing, tail sway, blink every ~3 s (seeded, so two dragons never blink together)
  const breath = 1 + 0.018 * Math.sin((2 * Math.PI * t) / 64);
  const tail = (p.tail ?? 0) + 7 * Math.sin((2 * Math.PI * t) / 80);
  const flapA = p.flap ?? 0;
  const wing = (p.wing ?? 0) + (flapA ? flapA * Math.sin((2 * Math.PI * t) / 12) : 3 * Math.sin((2 * Math.PI * t) / 90));
  const blinkEvery = 84 + Math.floor(random('drac-blink') * 30);
  const bt = t % blinkEvery;
  const blink = bt < 6 ? Math.abs(bt - 3) / 3 : 1;
  const ulls = p.ulls ?? 'open';
  const sy = (p.sy ?? 1) * breath;
  const sx = (p.sx ?? 1) / breath;
  const [mx, my] = p.mira ?? [0.4, 0];
  const ob = p.obert ?? 0;

  const line = {stroke: T.ink, strokeWidth: STROKE, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};
  const spikes = [200, 222, 244, 266].map((a) => {
    const r = (a * Math.PI) / 180;
    const bx = 118 * Math.cos(r);
    const by = -135 + 110 * Math.sin(r);
    const nx = Math.cos(r);
    const ny = Math.sin(r);
    const tx = -ny;
    const ty = nx;
    const w = 20;
    return `M ${bx + tx * w} ${by + ty * w} L ${bx + nx * 38} ${by + ny * 38} L ${bx - tx * w} ${by - ty * w} Z`;
  });

  return (
    <g transform={`translate(${x} ${y}) scale(${s * (flip ? -1 : 1)} ${s})`}>
      {shadow && (
        <ellipse cx={0} cy={4} rx={125 * Math.max(0.35, 1 - lift / 500)} ry={16 * Math.max(0.35, 1 - lift / 500)} fill={T.ink} opacity={0.13 * Math.max(0.3, 1 - lift / 400)} transform={`translate(0 ${lift / s})`} />
      )}
      <Boil>
        <g transform={`rotate(${p.rot ?? 0} 0 -130) scale(${sx} ${sy})`}>
          {/* back wing */}
          <g transform={`rotate(${-wing - 8} -10 -215)`}>
            <path d="M -10 -215 C -60 -300 -120 -330 -170 -322 C -150 -292 -150 -272 -160 -250 C -130 -255 -110 -245 -100 -230 C -80 -235 -50 -225 -10 -200 Z" fill={dark} {...line} />
          </g>
          {/* tail */}
          <g transform={`rotate(${tail} -95 -75)`}>
            <path d="M -96 -105 C -165 -100 -218 -72 -236 -22 C -242 0 -214 10 -202 -6 C -190 -42 -150 -62 -96 -50 Z" fill={body} {...line} />
            <path d="M -226 -16 L -268 -34 L -244 8 Z" fill={accent} {...line} />
          </g>
          <ellipse cx={-48} cy={-16} rx={40} ry={22} fill={dark} {...line} />
          {spikes.map((d, i) => <path key={i} d={d} fill={accent} {...line} />)}
          <ellipse cx={0} cy={-135} rx={118} ry={110} fill={body} {...line} />
          <ellipse cx={32} cy={-116} rx={66} ry={76} fill={belly} stroke="none" />
          <path d="M 0 -150 Q 30 -146 60 -150 M -4 -115 Q 30 -110 66 -116 M 4 -80 Q 32 -75 60 -80" fill="none" stroke={mix(belly, T.ink, 0.25)} strokeWidth={3} strokeLinecap="round" />
          <ellipse cx={46} cy={-14} rx={42} ry={22} fill={body} {...line} />
          <ellipse cx={74} cy={-150} rx={18} ry={30} transform="rotate(-35 74 -150)" fill={body} {...line} />
          {/* head */}
          <g transform={`rotate(${p.head ?? 0} 60 -205)`}>
            <path d="M 52 -312 L 40 -362 L 80 -322 Z" fill={accent} {...line} />
            <path d="M 98 -322 L 104 -370 L 126 -316 Z" fill={accent} {...line} />
            <ellipse cx={95} cy={-255} rx={82} ry={70} fill={body} {...line} />
            {(p.boca === 'yawn' || p.boca === 'open') && ob > 0.02 && (
              <g>
                <ellipse cx={168} cy={-198 + 8 * ob} rx={22 + 12 * ob} ry={6 + (p.boca === 'yawn' ? 34 : 16) * ob} fill="#5A2A1F" {...line} />
                <ellipse cx={168} cy={-190 + 22 * ob} rx={(14 + 6 * ob) * Math.min(1, ob * 1.5)} ry={8 * ob} fill={T.rosa} />
              </g>
            )}
            <ellipse cx={165} cy={-234 - (p.boca === 'yawn' ? 12 * ob : 0)} rx={55} ry={40} fill={body} {...line} />
            <ellipse cx={201} cy={-250 - (p.boca === 'yawn' ? 12 * ob : 0)} rx={6} ry={4} fill={T.ink} />
            <ellipse cx={122} cy={-220} rx={16} ry={9} fill={T.rosa} opacity={p.gris ? 0 : 0.85} />
            {(p.boca ?? 'smile') !== 'yawn' && p.boca !== 'open' && (
              <path d={p.boca === 'closed' ? 'M 150 -206 Q 176 -204 200 -210' : 'M 148 -210 Q 176 -192 204 -212'} fill="none" {...line} strokeWidth={5} />
            )}
            {/* eyes */}
            {ulls === 'closed' ? (
              <path d="M 76 -272 Q 100 -258 124 -272" fill="none" {...line} strokeWidth={5} />
            ) : (
              <g transform={`translate(100 -276) scale(1 ${blink})`}>
                <ellipse cx={0} cy={0} rx={ulls === 'wide' ? 29 : 24} ry={ulls === 'wide' ? 33 : 26} fill={T.card} {...line} strokeWidth={5} />
                <circle cx={6 * mx} cy={7 * my} r={ulls === 'wide' ? 8 : 11} fill={T.ink} />
                <circle cx={6 * mx + 4} cy={7 * my - 4} r={3.5} fill={T.card} />
              </g>
            )}
            <path d={ulls === 'wide' ? 'M 74 -322 Q 100 -336 126 -320' : ulls === 'closed' ? 'M 78 -300 Q 100 -306 122 -298' : 'M 76 -312 Q 100 -322 124 -310'} fill="none" {...line} strokeWidth={5} />
          </g>
          {/* front wing */}
          <g transform={`rotate(${-wing} -20 -205)`}>
            <path d="M -20 -205 C -70 -292 -132 -322 -188 -306 C -162 -281 -160 -259 -170 -238 C -140 -242 -116 -232 -106 -214 C -80 -222 -50 -210 -20 -190 Z" fill={body} {...line} />
            <path d="M -40 -212 L -150 -292 M -60 -206 L -120 -240" fill="none" stroke={dark} strokeWidth={4} strokeLinecap="round" />
          </g>
        </g>
      </Boil>
      {/* marks stay readable when the puppet is flipped */}
      <g transform={flip ? 'scale(-1 1)' : undefined}>
        <Marca kind={p.marca ?? null} p={p.marcaP ?? 1} x={flip ? -150 : 150} y={-390} t={t} />
      </g>
    </g>
  );
};

/** Emotion marks above the head: z (asleep), ! (surprise), ? (doubt), heart (joy). Outside the boil, steady. */
export const Marca = ({kind, p, x, y, t}: {kind: Marca; p: number; x: number; y: number; t: number}) => {
  if (!kind || p <= 0) return null;
  const sc = Math.max(0, p);
  const ink = {fill: T.ink, fontFamily: 'Fredoka, sans-serif', fontWeight: 700};
  if (kind === 'z') {
    return (
      <g>
        {[0, 1, 2].map((i) => {
          const c = ((t + i * 22) % 66) / 66; // each z floats up and fades, looping
          return (
            <text key={i} x={0} y={0} fontSize={38 + 26 * c} opacity={sc * Math.sin(Math.PI * c)} {...ink} transform={`translate(${x + 40 * c + i * 8} ${y + 60 - 100 * c}) rotate(${-14 + 20 * c})`}>
              z
            </text>
          );
        })}
      </g>
    );
  }
  if (kind === 'heart') {
    return (
      <g transform={`translate(${x} ${y}) scale(${sc}) rotate(${-8 + 4 * Math.sin(t / 5)})`}>
        <path d="M 0 18 C -40 -8 -30 -42 -8 -36 C 0 -34 0 -26 0 -24 C 0 -26 0 -34 8 -36 C 30 -42 40 -8 0 18 Z" fill={T.rosa} stroke={T.ink} strokeWidth={5} strokeLinejoin="round" transform="scale(1.4)" />
      </g>
    );
  }
  return (
    <g transform={`translate(${x} ${y}) scale(${sc}) rotate(${kind === '!' ? 8 : -6})`}>
      <text x={0} y={0} fontSize={92} textAnchor="middle" {...ink} fill={kind === '!' ? T.tomaquet : T.pruna} stroke={T.ink} strokeWidth={4} paintOrder="stroke">
        {kind}
      </text>
    </g>
  );
};
