// La Nur: the reader (invented). 8 years old, yellow raincoat, curious. Front view, origin at the feet, ~430 px at scale 1.
import {random} from 'remotion';
import {Boil} from '../Ink';
import {SKIN, T, edge, mix} from '../theme';
import {Marca, type Marca as MarcaKind} from './Drac';

export type NurPose = {
  sx?: number;
  sy?: number;
  rot?: number;
  head?: number;
  /** Arm angles in degrees from hanging down (positive = raised outwards). */
  armL?: number;
  armR?: number;
  ulls?: 'open' | 'closed' | 'happy';
  boca?: 'smile' | 'open' | 'o';
  mira?: [number, number];
  marca?: MarcaKind;
  marcaP?: number;
};

const SKIN_NUR = SKIN[2];
const HAIR = '#3B2618';

export const Nur = ({x, y, s = 1, t, pose = {}}: {x: number; y: number; s?: number; t: number; pose?: NurPose}) => {
  const p = pose;
  const breath = 1 + 0.015 * Math.sin((2 * Math.PI * t) / 56);
  const sway = 1.5 * Math.sin((2 * Math.PI * t) / 110);
  const blinkEvery = 70 + Math.floor(random('nur-blink') * 40);
  const bt = (t + 31) % blinkEvery;
  const blink = bt < 6 ? Math.abs(bt - 3) / 3 : 1;
  const [mx, my] = p.mira ?? [0, 0];
  const line = {stroke: T.ink, strokeWidth: 6, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};
  const coat = T.girasol;
  const trousers = mix(T.cel, T.ink, 0.45);

  const arm = (side: -1 | 1, ang: number) => {
    const sx0 = side * 58;
    const sy0 = -228;
    const r = ((side * ang) * Math.PI) / 180;
    const len = 96;
    const ex = sx0 + Math.sin(r) * len * 0.55 + side * 14;
    const ey = sy0 + Math.cos(r) * len;
    const hx = sx0 + Math.sin(r) * len + side * 10;
    const hy = sy0 + Math.cos(r) * len * 1.05;
    const d = `M ${sx0} ${sy0} Q ${ex} ${ey} ${hx} ${hy}`;
    return (
      <g>
        <path d={d} fill="none" stroke={T.ink} strokeWidth={36} strokeLinecap="round" />
        <path d={d} fill="none" stroke={coat} strokeWidth={24} strokeLinecap="round" />
        <circle cx={hx} cy={hy} r={17} fill={SKIN_NUR} {...line} strokeWidth={5} />
      </g>
    );
  };

  return (
    <g transform={`translate(${x} ${y}) scale(${s} ${s})`}>
      <ellipse cx={0} cy={4} rx={95} ry={14} fill={T.ink} opacity={0.13} />
      <Boil>
        <g transform={`rotate(${(p.rot ?? 0) + sway} 0 -120) scale(${(p.sx ?? 1) / breath} ${(p.sy ?? 1) * breath})`}>
          <rect x={-40} y={-82} width={28} height={78} rx={8} fill={trousers} {...line} />
          <rect x={12} y={-82} width={28} height={78} rx={8} fill={trousers} {...line} />
          <ellipse cx={-30} cy={-8} rx={28} ry={14} fill={T.tomaquet} {...line} />
          <ellipse cx={30} cy={-8} rx={28} ry={14} fill={T.tomaquet} {...line} />
          {arm(-1, p.armL ?? 12)}
          {arm(1, p.armR ?? 12)}
          <path d="M -58 -238 C -80 -180 -96 -126 -102 -74 Q 0 -58 102 -74 C 96 -126 80 -180 58 -238 Q 0 -252 -58 -238 Z" fill={coat} {...line} />
          <path d="M 0 -236 L 0 -70" stroke={edge(coat)} strokeWidth={4} />
          {[-190, -150, -110].map((cy) => <circle key={cy} cx={14} cy={cy} r={6} fill={T.tomaquet} stroke={T.ink} strokeWidth={3} />)}
          <path d="M -40 -244 Q 0 -222 40 -244" fill="none" stroke={edge(coat)} strokeWidth={5} />
          {/* head */}
          <g transform={`rotate(${p.head ?? 0} 0 -240)`}>
            <circle cx={-92} cy={-372} r={32} fill={HAIR} {...line} />
            <circle cx={92} cy={-372} r={32} fill={HAIR} {...line} />
            <circle cx={0} cy={-326} r={90} fill={SKIN_NUR} {...line} />
            <path d="M -92 -330 C -98 -430 98 -430 92 -330 C 72 -368 24 -384 -6 -356 C -36 -380 -74 -364 -92 -330 Z" fill={HAIR} {...line} />
            <ellipse cx={-56} cy={-290} rx={16} ry={10} fill={T.rosa} opacity={0.9} />
            <ellipse cx={56} cy={-290} rx={16} ry={10} fill={T.rosa} opacity={0.9} />
            {(p.ulls ?? 'open') === 'open' ? (
              [-32, 32].map((ex) => (
                <g key={ex} transform={`translate(${ex + 5 * mx} ${-320 + 4 * my}) scale(1 ${blink})`}>
                  <ellipse cx={0} cy={0} rx={10} ry={13} fill={T.ink} />
                  <circle cx={3} cy={-4} r={3.5} fill={T.card} />
                </g>
              ))
            ) : (
              [-32, 32].map((ex) => (
                <path key={ex} d={p.ulls === 'happy' ? `M ${ex - 13} -314 Q ${ex} -330 ${ex + 13} -314` : `M ${ex - 13} -318 Q ${ex} -308 ${ex + 13} -318`} fill="none" {...line} strokeWidth={5} />
              ))
            )}
            {(p.boca ?? 'smile') === 'smile' && <path d="M -22 -282 Q 0 -262 22 -282" fill="none" {...line} strokeWidth={5} />}
            {p.boca === 'open' && <path d="M -24 -284 Q 0 -246 24 -284 Z" fill="#5A2A1F" {...line} strokeWidth={5} />}
            {p.boca === 'o' && <ellipse cx={0} cy={-276} rx={10} ry={13} fill="#5A2A1F" {...line} strokeWidth={5} />}
          </g>
        </g>
      </Boil>
      <Marca kind={p.marca ?? null} p={p.marcaP ?? 1} x={70} y={-450} t={t} />
    </g>
  );
};
