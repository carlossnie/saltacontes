import {AbsoluteFill, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {onTwos} from '../kit/anim';
import '../kit/fonts';
import {Paper} from '../kit/Paper';
import {Drac} from '../kit/personatges/Drac';
import {FONT, FPS, T} from '../kit/theme';
import {copy} from './copy';
import timeline from './timeline.json';

const intro = 3 * FPS;
const writing = timeline.escriure;
const writingCut = Math.min(writing.enviat + FPS, writing.animacio);
const writingResume = Math.max(writingCut, writing.animacio - FPS / 2);
const writingSkip = writingResume - writingCut;
const writingDuration = writing.durada - writingSkip;
export const plaBDuration = intro + timeline.llegir.durada + writingDuration;

const Opening = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 152, top: 332, color: T.ink}}>
        <div style={{font: `700 141px/1 ${FONT.title}`}}>{copy.title}</div>
        <div style={{font: `48px/1.35 ${FONT.read}`, marginTop: 32}}>{copy.tagline}</div>
      </div>
      <svg viewBox="0 0 1920 1080" width={1920} height={1080} style={{position: 'absolute'}}>
        <ellipse cx={1450} cy={542} rx={319} ry={303} fill={T.girasol} opacity={0.25} />
        <Drac x={1440} y={773} s={1.35} t={onTwos(frame)} pose={{boca: 'smile'}} />
      </svg>
    </AbsoluteFill>
  );
};

const Footage = ({name, trimBefore}: {name: 'llegir' | 'escriure'; trimBefore?: number}) => (
  <div style={{
    position: 'absolute', left: 104, top: 77, width: 1160, aspectRatio: '4 / 3',
    overflow: 'hidden', borderRadius: 28, outline: `3px solid ${T.paperShade}`,
    boxShadow: '0 20px 48px #2b211822', background: T.paper,
  }}>
    <OffthreadVideo src={staticFile(`pla-b/${name}.mp4`)} trimBefore={trimBefore}
      style={{width: '100%', height: '100%'}} />
  </div>
);

const Caption = ({title, text, color, children}: {
  title: string; text: string; color: string; children?: React.ReactNode;
}) => (
  <aside style={{position: 'absolute', left: 1340, top: 276, width: 460, color: T.ink}}>
    <div style={{width: 84, height: 9, background: color, borderRadius: 10, marginBottom: 34}} />
    <div style={{font: `600 62px/1.04 ${FONT.title}`, marginBottom: 26}}>{title}</div>
    <div style={{font: `40px/1.32 ${FONT.read}`}}>{text}</div>
    {children}
  </aside>
);

const ReadingCaptions = () => {
  const frame = useCurrentFrame();
  const {veu, escena, pista, traduccio} = timeline.llegir;
  if (frame >= pista) {
    return (
      <Caption title={copy.hint} text={copy.tap} color={T.cel}>
        <div style={{
          display: 'inline-block', marginTop: 32, padding: '8px 26px', background: T.card,
          border: `3px solid ${T.cel}`, borderRadius: 28, font: `700 45px/1.4 ${FONT.read}`,
        }}>
          {copy.hintWord} → <span lang="uk">{traduccio}</span>
        </div>
      </Caption>
    );
  }
  if (frame >= escena + 2 * FPS) {
    return <Caption title={copy.reading} text={copy.scene} color={T.fulla} />;
  }
  if (frame >= escena) {
    return <Caption title={copy.reading} text={copy.follow} color={T.fulla} />;
  }
  return (
    <>
      <Caption title={copy.reading} text={copy.recording} color={T.girasol} />
      {frame >= veu && (
        <div style={{
          position: 'absolute', bottom: 42, left: 104, width: 1160, textAlign: 'center',
          color: T.ink, font: `700 39px/1.3 ${FONT.read}`,
        }}>{copy.speech}</div>
      )}
    </>
  );
};

const WritingCaption = () => (
  <Caption title={copy.writing} color={T.tomaquet}
    text={useCurrentFrame() < writing.animacio - writingSkip ? copy.type : copy.animate} />
);

export const PlaB = () => (
  <AbsoluteFill>
    <Paper />
    <Sequence name={copy.title} durationInFrames={intro}>
      <Opening />
    </Sequence>
    <Sequence name={copy.reading} from={intro} durationInFrames={timeline.llegir.durada}>
      <Footage name="llegir" />
      <ReadingCaptions />
    </Sequence>
    <Sequence name={copy.writing} from={intro + timeline.llegir.durada} durationInFrames={writingDuration}>
      <Sequence name={copy.type} durationInFrames={writingCut}>
        <Footage name="escriure" />
      </Sequence>
      <Sequence name={copy.animate} from={writingCut} durationInFrames={writing.durada - writingResume}>
        <Footage name="escriure" trimBefore={writingResume} />
      </Sequence>
      <WritingCaption />
    </Sequence>
  </AbsoluteFill>
);
