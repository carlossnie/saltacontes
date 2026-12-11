// El castell: a castle on a hill in the middle of the page, trees on both sides. Page area 1920 × 830.
import {Rough} from '../Ink';
import {T, edge, mix, pale} from '../theme';
import {Clouds, Flag, Grass, Hill, Sun, Tree} from './elements';

/** The castle's top (tips of the tower roofs) and the centre, for paths that go over it. */
export const CASTELL = {x: 1150, top: 250, base: 560};

const STONE = mix('#C9B99B', T.paper, 0.15);

export const Castell = ({f, t}: {f: number; t: number}) => (
  <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0}}>
    <Rough seed={4} shape={{type: 'rect', x: -20, y: -20, w: 1960, h: 600}} fill={pale(T.cel, 0.72)} fillStyle="hachure" hachureGap={14} hachureAngle={-60} fillWeight={3} strokeWidth={0} stroke="none" opacity={0.8} />
    <Sun x={800} y={140} r={56} t={t} />
    <Clouds f={f} items={[{x: 250, y: 120, s: 0.7, speed: 0.3}, {x: 1350, y: 205, s: 0.7, speed: 0.22}]} />
    <Hill seed={12} color={pale(T.fulla, 0.45)} d="M -40 830 C 200 600 500 600 700 700 L 700 830 Z" />
    <Hill seed={13} color={pale(T.fulla, 0.45)} d="M 1500 830 C 1650 620 1850 600 1980 640 L 1980 830 Z" />
    <Hill seed={22} color={T.fulla} d="M 560 830 C 780 640 960 545 1150 540 C 1340 545 1530 640 1760 830 Z" />
    {/* castle */}
    <g>
      <Rough seed={61} shape={{type: 'rect', x: 1040, y: 400, w: 220, h: 160}} fill={STONE} fillStyle="solid" strokeWidth={5} />
      {[0, 1, 2, 3, 4].map((i) => <Rough key={i} seed={62 + i} shape={{type: 'rect', x: 1046 + i * 44, y: 378, w: 28, h: 26}} fill={STONE} fillStyle="solid" strokeWidth={4.5} />)}
      <Rough seed={70} shape={{type: 'rect', x: 990, y: 330, w: 76, h: 230}} fill={STONE} fillStyle="solid" strokeWidth={5} />
      <Rough seed={71} shape={{type: 'rect', x: 1234, y: 330, w: 76, h: 230}} fill={STONE} fillStyle="solid" strokeWidth={5} />
      <Rough seed={72} shape={{type: 'poly', points: [[978, 334], [1028, 250], [1078, 334]]}} fill={T.tomaquet} fillStyle="solid" strokeWidth={5} />
      <Rough seed={73} shape={{type: 'poly', points: [[1222, 334], [1272, 250], [1322, 334]]}} fill={T.tomaquet} fillStyle="solid" strokeWidth={5} />
      <Rough seed={74} shape={{type: 'path', d: 'M 1118 560 L 1118 490 C 1118 455 1182 455 1182 490 L 1182 560 Z'}} fill={mix(T.pruna, T.ink, 0.6)} fillStyle="solid" strokeWidth={5} />
      <Rough seed={75} shape={{type: 'rect', x: 1014, y: 380, w: 26, h: 36}} fill={mix(T.girasol, T.paper, 0.2)} fillStyle="solid" strokeWidth={4} />
      <Rough seed={76} shape={{type: 'rect', x: 1258, y: 380, w: 26, h: 36}} fill={mix(T.girasol, T.paper, 0.2)} fillStyle="solid" strokeWidth={4} />
      {[[1080, 440], [1200, 440], [1010, 470], [1270, 500]].map(([x, y], i) => (
        <path key={i} d={`M ${x} ${y} l 24 0 M ${x + 8} ${y + 14} l 22 0`} stroke={edge(STONE)} strokeWidth={3} strokeLinecap="round" />
      ))}
      <Flag x={1028} y={252} t={t} color={T.pruna} seed={1} />
      <Flag x={1272} y={252} t={t} color={T.girasol} seed={2} />
    </g>
    <Tree x={300} y={806} s={1.1} t={t} seed={3} />
    <Tree x={1790} y={804} s={0.9} t={t} seed={4} color={mix(T.fulla, T.cel, 0.2)} />
    <Rough seed={52} shape={{type: 'path', d: 'M -20 792 C 400 776 900 800 1300 786 C 1600 778 1800 792 1960 786 L 1960 840 L -20 840 Z'}} fill={mix(T.fulla, T.girasol, 0.25)} fillStyle="solid" strokeWidth={4.5} stroke={edge(T.fulla)} roughness={0.8} />
    <Grass x0={40} x1={1900} y={794} t={t} seed={3} />
  </svg>
);
