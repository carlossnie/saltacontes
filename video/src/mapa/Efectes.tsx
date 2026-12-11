// Effects showcase on the real map: the story of the map video in 35 s, built only from the fx library.
// One map stays mounted the whole time and a camera flies over it; scenes are overlays timed in frames
// (absolute, from timeline.json) because they share that camera.
import {AbsoluteFill, Html5Audio, interpolateColors, staticFile, useCurrentFrame} from 'remotion';
import '../aina/fonts';
import {A, ROBOTO} from '../aina/theme';
import {cameraAt, CamKey, toScreen} from '../fx/camera';
import {ArcFly, Bars, DotDrop, Highlight, LeaderLabel, LiftCard, Odometer, Pulse, ripple, Waveform, Words} from '../fx/effects';
import {prog} from '../teaser/anim';
import {COPY} from './copy';
import dades from './dades.json';
import {COMARQUES, Mapa, muni, Muni, MUNIS, WORLD} from './Mapa';
import raw from './timeline.json';
import vo from './vo.json';

export const TLM = raw;
const END = Object.fromEntries(Object.entries(raw.scenes).map(([k, v]) => [k, v.from + v.dur])) as Record<keyof typeof raw.scenes, number>;
type Clip = {id: string; from: number; frames: number; caption: string | null};
const CLIPS = (vo.clips ?? []) as Clip[];
const ASK = vo.audio ? CLIPS.find((c) => c.id === 'pregunta') : undefined;
const M = Object.fromEntries(Object.entries(raw.scenes).map(([k, v]) => [k, v.marks])) as {[K in keyof typeof raw.scenes]: (typeof raw.scenes)[K]['marks']};
const fmt = (v: number, dec = 0) => new Intl.NumberFormat('ca', {minimumFractionDigits: dec, maximumFractionDigits: dec}).format(v);

const TREMP = muni('Tremp');
const TOWNS = [muni('Vic'), muni('Olot'), muni('Balaguer')];
const D = dades as unknown as Record<string, {nom: string; indicadors: Record<string, {valor: number; any: number; comarca: number; catalunya: number}>}>;
const LLOGUER = D[TREMP.id].indicadors.lloguer;

const FULL = {...WORLD, vx: 1260, vy: 556};
const KEYS: CamKey[] = [
  {f: 0, ...FULL},
  {f: M.vol.fly[0], ...FULL},
  {f: M.vol.fly[1], x: TREMP.c[0] + 20, y: TREMP.c[1] + 10, z: 2.6, vx: 640, vy: 560},
  {f: M.accent.fly[0], x: TREMP.c[0] + 20, y: TREMP.c[1] + 10, z: 2.6, vx: 640, vy: 560},
  {f: M.accent.fly[1], ...FULL, vx: 1240},
  {f: M.verifica.fly[0], ...FULL, vx: 1240},
  {f: M.verifica.fly[1], ...FULL, vx: 1290, z: 1.0},
  {f: M.final.fly[0], ...FULL, vx: 1290, z: 1.0},
  {f: M.final.fly[1], ...FULL, vx: 1400, z: 0.86},
];

const ZONE: Record<string, string> = {central: '#C6C6C6', 'nord-occidental': '#EF6F71', valencia: '#F7B9BC'};
const VERDICT = [
  {color: '#2E7D32', icon: '✓'},
  {color: A.red, icon: '✗'},
  {color: '#F9A825', icon: '?'},
];
const CLAIMS = [
  {town: TOWNS[0], detail: `${fmt(D[TOWNS[0].id].indicadors.poblacio.valor)} habitants (${D[TOWNS[0].id].indicadors.poblacio.any})`, chip: [30, 26]},
  {town: TOWNS[1], detail: `${fmt(D[TOWNS[1].id].indicadors.lloguer.valor, 1)} €/mes (${D[TOWNS[1].id].indicadors.lloguer.any})`, chip: [34, -96]},
  {town: TOWNS[2], detail: 'És una promesa', chip: [24, 24]},
];

const VEU = new Map(COMARQUES.map((c) => [c.id, c.veu]));
const zoneOf = (m: Muni) => VEU.get(m.comarca) ?? 'central';
const distTo = (m: Muni, p: number[]) => Math.hypot(m.c[0] - p[0], m.c[1] - p[1]);

/** Fill of each municipality over the whole video: spotlight on Tremp and its comarca, then the voice zones
 * rippling out from Tremp, then back to grey for the verifier. */
const muniStyle = (m: Muni, f: number) => {
  const base = '#E3E3E3';
  const dim = prog(f, M.vol.dim, 16) * (1 - prog(f, M.accent.fly[0], 20));
  const inComarca = m.comarca === TREMP.comarca;
  const zones = ripple(f, M.accent.ripple, distTo(m, TREMP.c), 9) * (1 - prog(f, M.verifica.fly[0], 30));
  if (m.id === TREMP.id) {
    const t = prog(f, M.vol.town, 10) * (1 - zones) * (1 - prog(f, M.accent.fly[0], 20));
    return {fill: interpolateColors(Math.max(t, 0), [0, 1], [base, A.red]), opacity: 1};
  }
  if (inComarca && dim > 0) {
    const t = ripple(f, M.vol.comarca, distTo(m, TREMP.c), 4, 8) * (1 - prog(f, M.accent.fly[0], 20));
    return {fill: interpolateColors(t, [0, 1], [base, A.pink]), opacity: 1};
  }
  if (zones > 0) return {fill: interpolateColors(zones, [0, 1], [base, ZONE[zoneOf(m)]]), opacity: 0.95};
  return {fill: base, opacity: 1 - 0.55 * dim};
};

const vis = (f: number, a: number, b: number) => f >= a && f < b;
const T = {fontFamily: ROBOTO, color: A.text};

export const Efectes = () => {
  const f = useCurrentFrame();
  const cam = cameraAt(f, KEYS);
  const tremp = toScreen(cam, TREMP.c);
  const fadeOut = (end: number, dur = 10) => 1 - prog(f, end - dur, dur);
  return (
    <AbsoluteFill style={{background: A.white}}>
      <Mapa cam={cam} drawAt={M.ganxo.draw} muniStyle={muniStyle} />

      {/* 1 · Hook: the map draws itself, the count rolls to 947 */}
      {vis(f, 0, END.ganxo + 6) && (
        <div style={{position: 'absolute', left: 120, top: 330, width: 760, opacity: fadeOut(END.ganxo + 6)}}>
          <div style={{...T, display: 'flex', alignItems: 'baseline', gap: 22}}>
            <Odometer text={fmt(MUNIS.length)} at={M.ganxo.count} style={{fontWeight: 900, fontSize: 200, color: A.red}} />
            <Words text={COPY.ganxo.count} at={M.ganxo.count + 18} style={{fontWeight: 300, fontSize: 64}} />
          </div>
          <div style={{...T, fontSize: 44, fontWeight: 400, marginTop: 34, lineHeight: 1.25}}>
            <Words text={COPY.ganxo.l1} at={M.ganxo.words + 24} />
          </div>
          <div style={{...T, fontSize: 44, fontWeight: 900, marginTop: 8, lineHeight: 1.25, color: A.red}}>
            <Words text={COPY.ganxo.l2} at={M.ganxo.line2} />
          </div>
        </div>
      )}

      {/* 2 · The question, spoken: a live waveform and the words as they are recognised */}
      {vis(f, M.pregunta.bubble, M.vol.fly[0] + 24) && (
        <div style={{position: 'absolute', left: 120, top: 380, opacity: prog(f, M.pregunta.bubble, 10) * fadeOut(M.vol.fly[0] + 24)}}>
          <div style={{...T, fontSize: 24, fontWeight: 500, color: A.mute, marginBottom: 14}}>{COPY.pregunta.who}</div>
          <div style={{background: A.black, borderRadius: 34, padding: '30px 40px', display: 'flex', alignItems: 'center', gap: 30, transform: `translateY(${(1 - prog(f, M.pregunta.bubble, 14)) * 30}px)`}}>
            <Waveform from={ASK ? ASK.from : M.pregunta.voice[0]} to={ASK ? ASK.from + ASK.frames : M.pregunta.voice[1]} n={12} h={52} color={A.red} />
            <Words text={`«${COPY.pregunta.q}»`} at={M.pregunta.words} stagger={6} style={{fontFamily: ROBOTO, fontSize: 46, fontWeight: 500, color: A.white}} />
          </div>
        </div>
      )}

      {/* 3 · The flight lands on Tremp: rings, then the name on a leader line */}
      {vis(f, M.vol.pulse, M.resposta.out + 10) && (
        <div style={{opacity: fadeOut(M.resposta.out + 10)}}>
          <Pulse x={tremp[0]} y={tremp[1]} at={M.vol.pulse} n={3} />
          <LeaderLabel x={tremp[0]} y={tremp[1]} dx={-150} dy={-120} at={M.vol.label} title={TREMP.nom} sub="Pallars Jussà" />
        </div>
      )}

      {/* 4 · The answer: a card lifts in, the figure rolls, three bars on one scale, then the source */}
      <LiftCard at={M.resposta.card} out={M.resposta.out} style={{left: 1180, top: 230, width: 620, height: 600}}>
        <div style={{...T, fontSize: 32, fontWeight: 500, color: A.red}}>{COPY.resposta.title}</div>
        <div style={{...T, display: 'flex', alignItems: 'baseline', gap: 14, marginTop: 16}}>
          <Odometer text={fmt(LLOGUER.valor, 1)} at={M.resposta.figure} style={{fontSize: 130, fontWeight: 900}} />
          <span style={{fontSize: 40, fontWeight: 300}}>{COPY.resposta.unit}</span>
        </div>
        <div style={{marginTop: 30}}>
          <Bars at={M.resposta.bars} width={380} unit="€" rows={[{label: TREMP.nom, value: LLOGUER.valor}, {label: 'Pallars Jussà', value: LLOGUER.comarca}, {label: 'Catalunya', value: LLOGUER.catalunya}]} />
        </div>
        <div style={{...T, fontSize: 18, color: A.mute, marginTop: 26, opacity: prog(f, M.resposta.source, 12)}}>{`${COPY.fontEmex} · ${LLOGUER.any}`}</div>
      </LiftCard>

      {/* 5 · The accent: voice zones ripple out from Tremp; the legend speaks */}
      {vis(f, M.accent.words, M.verifica.fly[0] + 10) && (
        <div style={{position: 'absolute', left: 120, top: 300, opacity: fadeOut(M.verifica.fly[0] + 10)}}>
          <div style={{...T, fontSize: 60, fontWeight: 900, width: 640, lineHeight: 1.12}}>
            <Words text={COPY.accent.line} at={M.accent.words} color={(i) => (i >= 3 ? A.red : undefined)} />
          </div>
          <div style={{marginTop: 46, display: 'flex', flexDirection: 'column', gap: 18}}>
            {(['nord-occidental', 'central', 'valencia'] as const).map((v, i) => (
              <div key={v} style={{display: 'flex', alignItems: 'center', gap: 18, opacity: prog(f, M.accent.legend + i * 5, 10), transform: `translateX(${(1 - prog(f, M.accent.legend + i * 5, 14)) * -24}px)`}}>
                <div style={{width: 28, height: 28, borderRadius: 6, background: ZONE[v]}} />
                <span style={{...T, fontSize: 30, fontWeight: i === 0 ? 900 : 400, width: 260}}>{COPY.accent.veus[v]}</span>
                {i === 0 && <Waveform from={M.accent.legend + 10} to={M.verifica.fly[0]} n={14} h={34} w={5} gap={4} />}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 6 · The verifier: each claim is highlighted, flies to its town and lands as a verdict */}
      <LiftCard at={M.verifica.card} out={M.verifica.out} style={{left: 120, top: 250, width: 700, height: 420}}>
        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
          <span style={{...T, fontSize: 32, fontWeight: 500, color: A.red}}>{COPY.verifica.header}</span>
          <span style={{...T, fontSize: 18, color: A.mute}}>{COPY.verifica.tag}</span>
        </div>
        <div style={{...T, fontSize: 36, lineHeight: 1.55, marginTop: 28}}>
          {COPY.verifica.parts.map(([pre, claim, post], i) => (
            <span key={i}>
              {pre}
              <Highlight at={M.verifica.claims[i]} color={i === 2 ? '#FDECC8' : A.pink}>{claim}</Highlight>
              {post}
            </span>
          ))}
        </div>
      </LiftCard>
      {f < M.final.fly[1] + 200 &&
        CLAIMS.map((c, i) => {
          const at = M.verifica.claims[i];
          const p = toScreen(cam, c.town.c);
          const chipOut = 1 - prog(f, M.verifica.out, 10);
          return (
            <div key={c.town.id}>
              <ArcFly from={[820, 395 + i * 56]} to={p} at={at + 14} dur={24} color={VERDICT[i].color} lift={120} />
              <DotDrop x={p[0]} y={p[1]} at={at + 34} color={VERDICT[i].color} icon={VERDICT[i].icon} r={16} />
              {f >= at + 44 && chipOut > 0 && (
                <div style={{position: 'absolute', left: p[0] + c.chip[0], top: p[1] + c.chip[1], background: A.white, borderLeft: `6px solid ${VERDICT[i].color}`, borderRadius: 8, padding: '12px 18px', boxShadow: '0 10px 28px rgba(0,0,0,0.12)', opacity: prog(f, at + 44, 10) * chipOut, transform: `translateX(${(1 - prog(f, at + 44, 14)) * 16}px)`, whiteSpace: 'nowrap'}}>
                  <div style={{...T, fontSize: 26, fontWeight: 900, color: VERDICT[i].color}}>{COPY.verifica.verdicts[i]}</div>
                  <div style={{...T, fontSize: 20, marginTop: 2}}>{c.town.nom} · {c.detail}</div>
                </div>
              )}
            </div>
          );
        })}
      {vis(f, M.verifica.claims[0] + 44, M.verifica.out) && (
        <div style={{position: 'absolute', left: 120, top: 800, ...T, fontSize: 18, color: A.mute, opacity: prog(f, M.verifica.claims[0] + 44, 10)}}>{`${COPY.fontEmex} · ${D[TOWNS[0].id].indicadors.poblacio.any} i ${D[TOWNS[1].id].indicadors.lloguer.any}`}</div>
      )}

      {/* 7 · Close: the map keeps its dots; the name and the promise */}
      {f >= M.final.title && (
        <>
          <div style={{position: 'absolute', left: 120, top: 360}}>
            <div style={{...T, fontSize: 130, fontWeight: 900, letterSpacing: -2}}>
              <Words text={COPY.final.name} at={M.final.title} tight />
              <span style={{color: A.red, opacity: prog(f, M.final.title + 10, 8)}}>{COPY.final.apos}</span>
            </div>
            <div style={{...T, fontSize: 48, fontWeight: 900, color: A.red, marginTop: 18}}>
              <Words text={COPY.final.motto} at={M.final.motto} />
            </div>
          </div>
          <div style={{position: 'absolute', right: 0, bottom: 0, background: A.black, color: A.white, fontFamily: ROBOTO, fontWeight: 500, fontSize: 26, padding: '28px 48px', transform: `translateX(${(1 - prog(f, M.final.motto + 10, 16)) * 100}%)`}}>{COPY.final.team}</div>
        </>
      )}
      <Captions />
      <Html5Audio src={staticFile('audio/efectes.wav')} />
    </AbsoluteFill>
  );
};

/** Narration captions (lines with `caption` in vo.json): black rounded box, white Roboto, bottom centre. */
const Captions = () => {
  const f = useCurrentFrame();
  const c = CLIPS.find((x) => x.caption && f >= x.from && f < x.from + x.frames + 10);
  if (!c) return null;
  const o = prog(f, c.from, 6) * (1 - prog(f, c.from + c.frames + 2, 8));
  return (
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 56, display: 'flex', justifyContent: 'center', opacity: o}}>
      <div style={{background: A.black, color: A.white, borderRadius: 22, padding: '14px 30px', fontFamily: ROBOTO, fontWeight: 500, fontSize: 32, maxWidth: 1300, textAlign: 'center'}}>{c.caption}</div>
    </div>
  );
};
