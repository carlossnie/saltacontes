import {AbsoluteFill, Html5Audio, Sequence, staticFile} from 'remotion';
import './fonts';
import {Acompanya, Arriba, Explica, Troba} from './scenes/cycle';
import {Aina, Close} from './scenes/ending';
import {Gap, Hook, Title} from './scenes/opening';
import {TL} from './timeline';
import {Background, CycleHud, Finish} from './ui/layers';

const S = TL.scenes;
const scenes = [
  ['hook', Hook],
  ['gap', Gap],
  ['title', Title],
  ['troba', Troba],
  ['explica', Explica],
  ['arriba', Arriba],
  ['acompanya', Acompanya],
  ['aina', Aina],
  ['close', Close],
] as const;

export const Teaser = () => (
  <AbsoluteFill>
    <Background />
    {scenes.map(([id, Scene]) => (
      <Sequence key={id} name={id} from={S[id].from} durationInFrames={S[id].dur}>
        <Scene />
      </Sequence>
    ))}
    <CycleHud />
    <Finish />
    <Html5Audio src={staticFile('audio/teaser.wav')} />
  </AbsoluteFill>
);
