// Composition "Demo": the plan-B demo video. The real app (mock models, invented child "Nur") recorded by
// scripts/capture_app.py, framed on a paper background with Catalan captions that say what to look at.
// Captions follow marks.json (seconds into the recording), so re-recording the app re-times everything.
import {AbsoluteFill, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import '../conte/kit/fonts';
import {FONT, FPS, T} from '../conte/kit/theme';
import marks from './marks.json';

const M = marks as Record<string, number>;
const INTRO = 3 * FPS;
const OUTRO = 4 * FPS;
export const DEMO_FRAMES = INTRO + Math.round(M.fi * FPS) + OUTRO;

const STEPS: {mark: string; pas: string; text: string}[] = [
  {mark: 'entrar', pas: '1', text: 'Nur entra amb un sobrenom i el codi de classe 3A. Sense compte, correu ni contrasenya.'},
  {mark: 'inici', pas: '2', text: 'A l’inici tria l’ucraïnès al menú superior i veu les dues portes: Llegir i Escriure.'},
  {mark: 'armari', pas: '3', text: 'A l’Armari vesteix el seu Saltacontes amb monedes guanyades llegint i conjunts dels contes.'},
  {mark: 'so', pas: '4', text: 'A Veu i so ajusta els volums anivellats de veu, música i efectes, tot guardat al dispositiu.'},
  {mark: 'biblioteca', pas: '5', text: 'La nova biblioteca: un carrusel d’una sola pantalla on el personatge salta de conte en conte.'},
  {mark: 'llegir', pas: '6', text: 'Toca el micròfon i llegeix en veu alta: les paraules a repassar es marquen en ambre, mai en vermell.'},
  {mark: 'escena', pas: '7', text: 'Quan s’ha llegit la pàgina, l’escena a la pàgina esquerra es mou exactament com diu el text.'},
  {mark: 'pista', pas: '8', text: 'Toca qualsevol paraula: la pista en ucraïnès, a l’instant.'},
  {mark: 'escolta', pas: '9', text: 'Mode escolta: la veu de Matxa llegeix la pàgina i il·lumina cada paraula.'},
  {mark: 'escena2', pas: '10', text: 'Passa la pàgina del llibre: el conte i l’escena continuen.'},
  {mark: 'escriure', pas: '11', text: 'Al quadern d’Escriure: «El drac vola per sobre del castell.» I ho veus moure’s al moment.'},
  {mark: 'unicorn', pas: '12', text: 'Escriu «Hi havia un unicorn.» i apareix el seu adhesiu revisat al llibre.'},
  {mark: 'mestre', pas: '13', text: 'L’informe de la mestra (3A): lectura, paraules per minut, pistes demanades i on s’encalla cada alumne.'},
];

const Chip = ({children, color}: {children: React.ReactNode; color: string}) => (
  <div style={{width: 64, height: 64, borderRadius: 32, background: color, color: '#fff', fontFamily: FONT.title, fontWeight: 700, fontSize: String(children).length > 1 ? 32 : 38, display: 'grid', placeItems: 'center', flex: 'none'}}>{children}</div>
);

const Title = ({big, small, from, dur}: {big: string; small: string; from: number; dur: number}) => (
  <Sequence from={from} durationInFrames={dur}>
    <TitleCard big={big} small={small} dur={dur} />
  </Sequence>
);
const TitleCard = ({big, small, dur}: {big: string; small: string; dur: number}) => {
  const f = useCurrentFrame();
  const o = Math.min(interpolate(f, [0, 10], [0, 1], {extrapolateRight: 'clamp'}), interpolate(f, [dur - 10, dur], [1, 0], {extrapolateLeft: 'clamp'}));
  const y = interpolate(f, [0, 14], [24, 0], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: T.paper, alignItems: 'center', justifyContent: 'center', opacity: o}}>
      <div style={{transform: `translateY(${y}px)`, textAlign: 'center'}}>
        <div style={{fontFamily: FONT.title, fontWeight: 700, fontSize: big.length > 14 ? 110 : 150, color: T.tomaquet}}>{big}</div>
        <div style={{fontFamily: FONT.read, fontSize: 52, color: T.ink, marginTop: 20, maxWidth: 1400}}>{small}</div>
      </div>
    </AbsoluteFill>
  );
};

export const Demo = () => {
  const f = useCurrentFrame();
  const t = (f - INTRO) / FPS; // seconds into the recording
  const idx = STEPS.reduce((acc, s, i) => (t >= M[s.mark] ? i : acc), 0);
  const step = STEPS[idx];
  const local = t * FPS - M[step.mark] * FPS;
  const pop = interpolate(local, [0, 8], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: T.paper}}>
      <Sequence from={INTRO} durationInFrames={DEMO_FRAMES - INTRO - OUTRO}>
        <AbsoluteFill>
          <div style={{position: 'absolute', left: 240, top: 40, width: 1440, height: 810, borderRadius: 28, overflow: 'hidden', border: `6px solid ${T.ink}`, boxShadow: '0 14px 0 rgba(43,33,24,.18)', background: '#fff'}}>
            <OffthreadVideo src={staticFile('demo/app.mp4')} style={{width: 1440, height: 810}} muted />
          </div>
          <div style={{position: 'absolute', left: 240, top: 890, width: 1440, display: 'flex', alignItems: 'center', gap: 28, opacity: pop, transform: `translateY(${(1 - pop) * 14}px)`}}>
            <Chip color={T.tomaquet}>{step.pas}</Chip>
            <div style={{fontFamily: FONT.read, fontSize: 40, lineHeight: 1.25, color: T.ink}}>{step.text}</div>
          </div>
          <div style={{position: 'absolute', left: 240, right: 240, bottom: 28, display: 'flex', justifyContent: 'space-between', fontFamily: FONT.hand, fontSize: 28, color: T.inkSoft}}>
            <span>Dades inventades per a la demo</span>
            <span>Saltacontes · MondongoTV</span>
          </div>
        </AbsoluteFill>
      </Sequence>
      <Title from={0} dur={INTRO} big="Saltacontes" small="Contes que es mouen amb la teva veu" />
      <Title from={DEMO_FRAMES - OUTRO} dur={OUTRO} big="Llegeix. Escriu. Mira com es mou." small="Models AINA: Whisper, ALIA, SalamandraTA i Matxa · MondongoTV" />
    </AbsoluteFill>
  );
};
