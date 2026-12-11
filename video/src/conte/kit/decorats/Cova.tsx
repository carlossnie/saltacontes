// La cova: a green hill with a cave on the right, a tree, the sun and drifting clouds. Page area 1920 × 830.
import {Rough} from '../Ink';
import {T, edge, mix, pale} from '../theme';
import {Clouds, Grass, Hill, Sun, Tree} from './elements';

/** Where the dragon sleeps, in front of the cave mouth. */
export const COVA = {x: 1450, y: 792, mouth: {x: 1450, y: 640}};

export const Cova = ({f, t}: {f: number; t: number}) => (
  <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0}}>
    <Rough seed={3} shape={{type: 'rect', x: -20, y: -20, w: 1960, h: 560}} fill={pale(T.cel, 0.72)} fillStyle="hachure" hachureGap={14} hachureAngle={-60} fillWeight={3} strokeWidth={0} stroke="none" opacity={0.8} />
    <Sun x={300} y={170} t={t} />
    <Clouds f={f} items={[{x: 640, y: 140, s: 0.8, speed: 0.35}, {x: 1150, y: 220, s: 0.6, speed: 0.25}, {x: 1700, y: 190, s: 0.7, speed: 0.3}]} />
    <Hill seed={11} color={pale(T.fulla, 0.45)} d="M -40 830 C 160 560 420 520 640 640 C 760 560 900 520 1060 600 L 1060 830 Z" />
    <Hill seed={21} color={T.fulla} d="M 860 830 C 980 560 1200 330 1450 320 C 1700 315 1860 420 1980 520 L 1980 830 Z" />
    {/* the cave mouth, with a darker rim of earth around it */}
    <Rough seed={30} shape={{type: 'path', d: 'M 1210 800 C 1200 520 1700 520 1690 800 Z'}} fill={edge(T.fulla)} fillStyle="solid" strokeWidth={5} />
    <Rough seed={31} shape={{type: 'path', d: 'M 1250 800 C 1250 560 1650 560 1650 800 Z'}} fill={mix(T.pruna, T.ink, 0.55)} fillStyle="solid" strokeWidth={6} />
    <Rough seed={32} shape={{type: 'path', d: 'M 1290 800 C 1300 610 1600 610 1610 800 Z'}} fill={mix(T.pruna, T.ink, 0.72)} fillStyle="solid" strokeWidth={0} stroke="none" />
    <Tree x={190} y={800} s={1.05} t={t} seed={2} />
    <Tree x={760} y={806} s={0.75} t={t} seed={5} color={mix(T.fulla, T.cel, 0.25)} />
    <Rough seed={51} shape={{type: 'path', d: 'M -20 790 C 400 770 900 800 1300 785 C 1600 776 1800 790 1960 784 L 1960 840 L -20 840 Z'}} fill={mix(T.fulla, T.girasol, 0.25)} fillStyle="solid" strokeWidth={4.5} stroke={edge(T.fulla)} roughness={0.8} />
    <Grass x0={40} x1={1220} y={792} t={t} seed={1} />
    <Grass x0={1680} x1={1900} y={790} t={t} seed={2} />
  </svg>
);
