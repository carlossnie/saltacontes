import {Composition} from 'remotion';
import {TeaserAina} from './aina/TeaserAina';
import {TL as TLA} from './aina/timeline';
import {Efectes, TLM} from './mapa/Efectes';
import {Teaser} from './teaser/Teaser';
import {TL} from './teaser/timeline';

export const RemotionRoot = () => (
  <>
    <Composition id="TeaserAina" component={TeaserAina} durationInFrames={TLA.durationInFrames} fps={TLA.fps} width={1920} height={1080} />
    <Composition id="Efectes" component={Efectes} durationInFrames={TLM.durationInFrames} fps={TLM.fps} width={1920} height={1080} />
    <Composition id="Teaser" component={Teaser} durationInFrames={TL.durationInFrames} fps={TL.fps} width={1920} height={1080} />
  </>
);
