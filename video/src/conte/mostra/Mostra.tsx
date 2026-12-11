// Composition "Conte": a ~42 s sample of the storybook kit. The frozen pencil page wakes up when the sentences are
// read; then a written sentence makes the dragon fly exactly as written. The rule throughout: the words come first,
// then the picture reacts to exactly those words (escenes.json says which word triggers which action).
import {AbsoluteFill, Sequence, interpolate, useCurrentFrame} from 'remotion';
import {CLAMP, bounce, easeInOut, hop, inOut, lerp, onTwos, prog, qbez, qbezD, wobble} from '../kit/anim';
import {Castell} from '../kit/decorats/Castell';
import {COVA, Cova} from '../kit/decorats/Cova';
import {Clouds} from '../kit/decorats/elements';
import '../kit/fonts';
import {
  BounceTitle, DottedPath, Dust, Iris, Karaoke, Note, PageTurnOut, PopUp, ReadingBand, ScriptCard, Sparkle,
  SpeedLines, Tag, Typewriter, paceWords, phraseDone, typeTimes, wordDone, type WordTime,
} from '../kit/fx';
import {BoilCtx} from '../kit/Ink';
import {Grain, Paper, WashReveal, pencil} from '../kit/Paper';
import {Drac, type DracPose} from '../kit/personatges/Drac';
import {Nur} from '../kit/personatges/Nur';
import {BAND, FONT, T} from '../kit/theme';
import {C, ESCRIU} from './copy';
import escenes from './escenes.json';
import tl from './timeline.json';

export const TLC = tl;
const M = tl.marks;

type Escena = {frase: string; accions: {accio: string; paraula: string}[]};
const E = escenes as Record<string, Escena>;
/** Frame an action starts: 2 frames after its trigger word is recognised. */
const when = (scene: string, words: WordTime[], accio: string, nth = 0) => {
  const a = E[scene].accions.filter((x) => x.accio === accio)[nth];
  if (!a) throw new Error(`no action ${accio} in ${scene}`);
  return wordDone(words, a.paraula) + 2;
};

const Svg = ({children}: {children: React.ReactNode}) => (
  <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
    {children}
  </svg>
);

// ── scene 1: la cova (hook + reading) ──────────────────────────────────────────────────────────────
const W1 = paceWords(E['cova-1'].frase, M.cova.llegir1);
const W2 = paceWords(E['cova-2'].frase, M.cova.llegir2);
const A = {
  pagina: when('cova-1', W1, 'acolorir', 0),
  dorm: when('cova-1', W1, 'dormir'),
  drac: when('cova-1', W1, 'aparèixer'),
  vermell: when('cova-1', W1, 'acolorir', 1),
  obre: when('cova-2', W2, 'despertar'),
  ulls: when('cova-2', W2, 'mirar'),
  badall: when('cova-2', W2, 'badallar'),
};

const dracCova = (f: number): {pose: DracPose; dy: number} => {
  const t = onTwos(f);
  const pose: DracPose = {ulls: 'closed', boca: 'closed', gris: true};
  let dy = 0;
  if (t >= A.dorm) Object.assign(pose, {marca: 'z', marcaP: prog(t, A.dorm, 10)});
  if (t >= A.drac) {
    const h = hop(t, A.drac, {air: 10, height: 26, crouch: 4}); // a little bounce in its sleep
    Object.assign(pose, {sx: h.sx, sy: h.sy});
    dy = h.dy;
  }
  if (t >= A.obre) {
    const h = hop(t, A.obre + 2, {air: 14, height: 70, crouch: 5});
    Object.assign(pose, {ulls: t < A.obre + 26 ? 'wide' : 'open', boca: 'closed', marca: t < A.obre + 34 ? '!' : null, marcaP: bounce(t, A.obre), sx: h.sx, sy: h.sy, mira: [-0.5, -0.2]});
    dy = h.dy;
  }
  if (t >= A.ulls) {
    const u = prog(t, A.ulls, 30, easeInOut);
    pose.mira = [lerp(-0.9, 0.9, Math.sin(u * Math.PI * 1.5) * 0.5 + 0.5), 0.1];
  }
  if (t >= A.badall) {
    // anticipation (dip), big stretch with the mouth wide open, hold, then release with a wobble
    const k = t - A.badall;
    const open = prog(t, A.badall + 6, 12, easeInOut) * (1 - prog(t, A.badall + 40, 10, easeInOut));
    const dip = k < 6 ? Math.sin((k / 6) * Math.PI * 0.5) : 1 - prog(t, A.badall + 6, 8);
    const settle = wobble(t, A.badall + 46, 0.12);
    Object.assign(pose, {
      ulls: open > 0.3 ? 'closed' : 'open',
      boca: open > 0.02 ? 'yawn' : 'smile',
      obert: open,
      sy: 1 - 0.06 * dip + 0.14 * open - settle,
      sx: 1 + 0.05 * dip - 0.08 * open + settle * 0.9,
      head: -16 * open + 6 * dip,
      wing: 30 * open,
      mira: [0.3, 0],
      marca: k > 52 ? 'heart' : null,
      marcaP: bounce(t, A.badall + 52),
    });
  }
  return {pose, dy};
};

const CovaScene = () => {
  const f = useCurrentFrame();
  const t = onTwos(f);
  const {pose, dy} = dracCova(f);
  const pageWash = prog(f, A.pagina, 42, easeInOut);
  const dragonWash = prog(f, A.vermell, 30, easeInOut);
  const drac = (gris: boolean) => (
    <Svg>
      <Drac x={COVA.x} y={COVA.y + dy} s={0.85} t={t} flip pose={{...pose, gris}} lift={-dy} />
    </Svg>
  );
  return (
    <BoilCtx.Provider value={{on: f >= M.cova.llegir1}}>
      <AbsoluteFill>
        <Paper />
        <AbsoluteFill style={pencil}>
          <Cova f={f >= M.cova.llegir1 ? f : 0} t={f >= M.cova.llegir1 ? t : 0} />
        </AbsoluteFill>
        <WashReveal x={COVA.mouth.x} y={COVA.mouth.y} p={pageWash}>
          <Cova f={f} t={t} />
        </WashReveal>
        <AbsoluteFill style={pencil}>{drac(true)}</AbsoluteFill>
        <WashReveal x={COVA.x - 60} y={COVA.y - 160} p={dragonWash} reach={420}>
          {drac(false)}
        </WashReveal>
        <Svg>
          <Sparkle x={COVA.x - 60} y={COVA.y - 160} at={A.vermell} f={f} r={180} n={8} seed="vermell" />
          <Sparkle x={COVA.x - 110} y={COVA.y - 300} at={A.badall + 50} f={f} r={150} n={7} seed="badall" />
        </Svg>
        <ReadingBand f={f} appear={-30} />
        <HookLines f={f} />
        <Karaoke words={W1} f={f} appear={M.cova.frase1} out={M.cova.frase1Out} />
        <Karaoke words={W2} f={f} appear={M.cova.frase2} />
        <Note text={C.notaLlegir} f={f} at={M.cova.frase1 + 6} />
        <Tag text={C.simulacio} f={f} at={M.cova.frase1} />
      </AbsoluteFill>
    </BoilCtx.Provider>
  );
};

const HookLines = ({f}: {f: number}) => {
  const o = inOut(f, M.cova.hook1, M.cova.hookOut, 14, 10);
  if (o <= 0) return null;
  const line = (text: string, at: number, color: string) => {
    const p = prog(f, at, 16);
    return <span style={{display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * 20}px)`, color}}>{text}</span>;
  };
  return (
    <div style={{position: 'absolute', left: BAND.x, top: BAND.y, width: BAND.w, height: BAND.h, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 22, fontFamily: FONT.title, fontWeight: 600, fontSize: 64, opacity: o}}>
      {line(C.hook1, M.cova.hook1, T.inkSoft)}
      {line(C.hook2, M.cova.hook2, T.tomaquet)}
    </div>
  );
};

// ── scene 2: el castell (writing) ──────────────────────────────────────────────────────────────────
const TT = typeTimes(ESCRIU, M.castell.escriure);
const B = {
  drac: phraseDone(ESCRIU, TT, E.castell.accions[0].paraula) + 4,
  vola: phraseDone(ESCRIU, TT, E.castell.accions[1].paraula) + 6,
  cami: phraseDone(ESCRIU, TT, E.castell.accions[2].paraula) + 4,
};
const START = [470, 792];
const HOVER = [470, 600];
const CTRL = [1300, -320];
const LAND = [1560, 792];
const PATH_AT = B.cami + 20;
const FLY_AT = B.cami + 50;
const FLY_DUR = 54;
const LANDED = FLY_AT + FLY_DUR;

const dracCastell = (f: number) => {
  const t = onTwos(f);
  let x = START[0];
  let y = START[1];
  const pose: DracPose = {ulls: 'open', boca: 'smile', mira: [0.6, -0.2]};
  if (t >= B.vola) {
    // crouch, then rise to the hover point flapping, unsure, bobbing
    const crouch = t < B.vola + 5 ? Math.sin(((t - B.vola) / 5) * Math.PI * 0.5) : 0;
    const up = prog(t, B.vola + 5, 22, easeInOut);
    y = lerp(START[1], HOVER[1], up) + 10 * Math.sin((t - B.vola) / 6) * up;
    Object.assign(pose, {flap: 30 * Math.min(1, up * 3), sy: 1 - 0.12 * crouch + 0.06 * up * (1 - up) * 4, sx: 1 + 0.1 * crouch, boca: 'open', obert: 0.35, mira: [0.2, -0.4]});
  }
  if (t >= B.cami) Object.assign(pose, {mira: [1, -0.3], boca: 'smile'});
  let speedAngle = 0;
  let fast = false;
  if (t >= FLY_AT) {
    const u = easeInOut(Math.min(1, (t - FLY_AT) / FLY_DUR));
    const q = qbez(HOVER, CTRL, LAND, u);
    x = q.x;
    y = q.y;
    speedAngle = q.angle;
    fast = t < LANDED - 4 && t > FLY_AT + 4;
    Object.assign(pose, {rot: Math.max(-28, Math.min(28, q.angle * 0.35)), flap: 34, sx: 1.08, sy: 0.94, boca: 'open', obert: 0.6, mira: [1, 0.2]});
  }
  if (t >= LANDED) {
    const w = wobble(t, LANDED, 0.22);
    Object.assign(pose, {rot: 0, flap: 0, sx: 1 + w * 0.9, sy: 1 - w, boca: 'smile', obert: 0, mira: [-0.8, 0], marca: t > LANDED + 8 ? 'heart' : null, marcaP: bounce(t, LANDED + 8)});
  }
  return {x, y, pose, lift: Math.max(0, START[1] - y), fast, speedAngle};
};

const CastellScene = () => {
  const f = useCurrentFrame();
  const t = onTwos(f);
  const d = dracCastell(f);
  const nurHop = hop(t, LANDED + 4, {air: 14, height: 60});
  const cheer = prog(t, LANDED + 4, 8);
  const pathD = qbezD(HOVER.map((v, i) => v + [60, -120][i]), CTRL.map((v, i) => v + [60, -120][i]), LAND.map((v, i) => v + [60, -120][i]));
  return (
    <AbsoluteFill>
      <Paper />
      <Castell f={f} t={t} />
      <Svg>
        <DottedPath d={pathD} p={prog(f, PATH_AT, 26, easeInOut) * (1 - prog(f, LANDED + 10, 20))} color={T.pruna} />
        <Nur x={180} y={800 + nurHop.dy} s={0.56} t={t} pose={{sx: nurHop.sx, sy: nurHop.sy, armL: lerp(14, 150, cheer), armR: lerp(14, 150, cheer), boca: cheer > 0.5 ? 'open' : 'smile', ulls: cheer > 0.5 ? 'happy' : 'open', mira: [1, t >= B.vola ? -0.6 : 0], marca: t > LANDED + 12 ? 'heart' : null, marcaP: bounce(t, LANDED + 12)}} />
        {d.fast && <SpeedLines x={d.x} y={d.y - 110} angle={d.speedAngle} f={f} />}
        <PopUp x={START[0]} y={START[1]} at={B.drac} f={f}>
          <Drac x={d.x} y={d.y} s={0.55} t={t} pose={d.pose} lift={d.lift} />
        </PopUp>
        <Sparkle x={START[0] + 20} y={START[1] - 120} at={B.drac} f={f} r={150} seed="pop" />
        <Dust x={LAND[0]} y={LAND[1]} at={LANDED} f={f} size={1.2} />
        <Sparkle x={LAND[0]} y={LAND[1] - 140} at={LANDED + 2} f={f} r={170} n={8} seed="land" />
      </Svg>
      <ReadingBand f={f} appear={M.castell.band} />
      <Typewriter phrases={ESCRIU} times={TT} f={f} appear={M.castell.band + 6} />
      <ScriptCard title={C.guio.titol} rows={C.guio.files} f={f} at={B.cami} out={FLY_AT + 4} />
      <Note text={C.notaEscriure} f={f} at={M.castell.nota} out={LANDED + 6} />
      <Note text={C.notaExacte} f={f} at={LANDED + 14} color={T.pruna} />
      <Tag text={C.simulacio} f={f} />
    </AbsoluteFill>
  );
};

// ── scene 3: closing ───────────────────────────────────────────────────────────────────────────────
const FinalScene = () => {
  const f = useCurrentFrame();
  const t = onTwos(f);
  const M3 = M.final;
  const fly = prog(t, 20, 40, easeInOut);
  const q = qbez([1990, 520], [1840, 260], [1700, 800], fly);
  const land = wobble(t, 60, 0.2);
  const nurIn = bounce(t, 26);
  const irisP = prog(f, M3.iris, 26, easeInOut);
  return (
    <AbsoluteFill>
      <Paper />
      <Svg>
        <Clouds f={f + 300} items={[{x: 200, y: 150, s: 0.7, speed: 0.3}, {x: 1300, y: 110, s: 0.6, speed: 0.25}]} />
        <Nur x={360} y={900} s={0.62 * nurIn} t={t} pose={{armL: 140, armR: 30 + 20 * Math.sin(t / 4), ulls: 'happy', boca: 'open', mira: [1, 0]}} />
        <Drac x={q.x} y={q.y} s={0.6} t={t} flip pose={{flap: fly < 1 ? 30 : 0, rot: fly < 1 ? -10 : 0, sx: 1 + land * 0.9, sy: 1 - land, boca: 'smile', mira: [1, 0], marca: t > 70 ? 'heart' : null, marcaP: bounce(t, 70)}} lift={Math.max(0, 800 - q.y)} />
        <Sparkle x={960} y={420} at={M3.titol + 18} f={f} r={520} n={10} seed="titol" />
      </Svg>
      <div style={{position: 'absolute', left: 0, right: 0, top: 300, textAlign: 'center'}}>
        <BounceTitle text={C.titol} f={f} at={M3.titol} />
        <div style={{fontFamily: FONT.title, fontWeight: 500, fontSize: 58, color: T.ink, marginTop: 14, opacity: prog(f, M3.lema, 14), transform: `translateY(${(1 - prog(f, M3.lema, 14)) * 20}px)`}}>{C.lema}</div>
        <div style={{fontFamily: FONT.hand, fontSize: 40, color: T.inkSoft, marginTop: 26, opacity: prog(f, M3.equip, 14)}}>{C.equip}</div>
      </div>
      <Iris x={q.x - 40} y={q.y - 160} p={irisP} />
    </AbsoluteFill>
  );
};

// ── the composition: scenes overlap by `turn` frames; the outgoing page turns away on top ──────────────
const SCENES: [keyof typeof tl.scenes, () => React.JSX.Element][] = [
  ['cova', CovaScene],
  ['castell', CastellScene],
  ['final', FinalScene],
];

export const Mostra = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: T.paper}}>
      {SCENES.map(([id, Scene], i) => {
        const s = tl.scenes[id];
        const last = i === SCENES.length - 1;
        const turnP = last ? 0 : interpolate(f, [s.from + s.dur, s.from + s.dur + tl.turn], [0, 1], CLAMP);
        return (
          <Sequence key={id} name={id} from={s.from} durationInFrames={s.dur + (last ? 0 : tl.turn)} style={{zIndex: SCENES.length - i}}>
            <PageTurnOut p={turnP}>
              <Scene />
            </PageTurnOut>
          </Sequence>
        );
      })}
      <Grain />
    </AbsoluteFill>
  );
};
