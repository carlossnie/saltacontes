import {useMemo} from 'react';
import {random, useCurrentFrame} from 'remotion';
import {Cam} from '../fx/camera';
import {prog} from '../teaser/anim';
import geo from './geo.json';

export type Muni = (typeof geo.municipis)[number];
export type Comarca = (typeof geo.comarques)[number];
export const MUNIS = geo.municipis;
export const COMARQUES = geo.comarques;
export const muni = (nom: string) => MUNIS.find((m) => m.nom === nom)!;

/** Centre of the whole map and the zoom that fits it in 1080 px with air around it. */
export const WORLD = {x: 85, y: -4, z: 0.95};

/** Map style from the skill: light grey municipalities, white hairlines, comarca borders a step darker. */
const BASE = '#E3E3E3';

type Style = {fill?: string; opacity?: number};

/**
 * The real map of Catalonia (947 municipalities, ICGC boundaries), seen through a camera.
 * `drawAt`: frame at which the municipalities start to appear, outward from the centre (≈ 2 s).
 * `muniStyle`: per-frame fill of each municipality (colour a comarca through `m.comarca`).
 */
export const Mapa = ({cam, drawAt, muniStyle, borders = 1}: {cam: Cam; drawAt?: number; muniStyle?: (m: Muni, f: number) => Style; borders?: number}) => {
  const f = useCurrentFrame();
  const delays = useMemo(() => {
    const max = Math.max(...MUNIS.map((m) => Math.hypot(m.c[0] - WORLD.x, m.c[1] - WORLD.y)));
    return MUNIS.map((m) => (Math.hypot(m.c[0] - WORLD.x, m.c[1] - WORLD.y) / max) * 44 + random(`d${m.id}`) * 10);
  }, []);
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>
      <g transform={`translate(${cam.vx} ${cam.vy}) scale(${cam.z}) translate(${-cam.x} ${-cam.y})`}>
        {MUNIS.map((m, i) => {
          const p = drawAt === undefined ? 1 : prog(f, drawAt + delays[i], 10);
          if (p <= 0) return null;
          const s = muniStyle?.(m, f) ?? {};
          const k = 0.86 + 0.14 * p;
          return (
            <path
              key={m.id}
              d={m.d}
              fill={s.fill ?? BASE}
              fillOpacity={s.opacity ?? 1}
              opacity={p}
              stroke="#FFFFFF"
              strokeWidth={0.6}
              vectorEffect="non-scaling-stroke"
              transform={p < 1 ? `translate(${m.c[0]} ${m.c[1]}) scale(${k}) translate(${-m.c[0]} ${-m.c[1]})` : undefined}
            />
          );
        })}
        {COMARQUES.map((c) => (
          <path key={`b${c.id}`} d={c.d} fill="none" stroke="#BDBDBD" strokeWidth={1.3} vectorEffect="non-scaling-stroke" opacity={borders * (drawAt === undefined ? 1 : prog(f, drawAt + 50, 16))} />
        ))}
      </g>
    </svg>
  );
};
