import {AbsoluteFill, Html5Audio, Sequence, staticFile} from 'remotion';
import './fonts';
import {Acompanyar, Aina, Arribar, Final, Gir, Perque, Trobar, Xifra} from './scenes';
import {TL} from './timeline';
import {Wipe} from './ui';

const S = TL.scenes;
const scenes = [
  ['xifra', Xifra],
  ['perque', Perque],
  ['gir', Gir],
  ['trobar', Trobar],
  ['arribar', Arribar],
  ['acompanyar', Acompanyar],
  ['aina', Aina],
  ['final', Final],
] as const;

/** AinaHack-style teaser: white page, red, Roboto, the vertical-bar motif. No logos. */
export const TeaserAina = () => (
  <AbsoluteFill style={{background: '#fff'}}>
    {scenes.map(([id, Scene]) => (
      <Sequence key={id} name={id} from={S[id].from} durationInFrames={S[id].dur}>
        <Scene />
      </Sequence>
    ))}
    {TL.wipes.map((w) => (
      <Wipe key={w} at={w} />
    ))}
    <Html5Audio src={staticFile('audio/teaser_aina.wav')} />
  </AbsoluteFill>
);
