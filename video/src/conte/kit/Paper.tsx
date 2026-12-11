// Paper under everything and grain over the colour, so the pigment soaks into the page (references/estil.md).
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {T} from './theme';

export const Paper = () => (
  <AbsoluteFill style={{background: T.paper}}>
    <Img src={staticFile('textures/paper.jpg')} style={{width: '100%', height: '100%'}} />
  </AbsoluteFill>
);

/** Lay over the coloured layers (not over the captured product UI). */
export const Grain = ({opacity = 0.55}: {opacity?: number}) => (
  <AbsoluteFill style={{pointerEvents: 'none'}}>
    <Img src={staticFile('textures/grain.jpg')} style={{width: '100%', height: '100%', mixBlendMode: 'multiply', opacity}} />
  </AbsoluteFill>
);

/**
 * Watercolour reveal: the children appear through a wash blot that grows from (x, y).
 * p = 0 hidden, p = 1 fully shown (the mask is dropped at the end so nothing is left uncovered).
 */
export const WashReveal = ({x, y, p, reach = 2400, children}: {x: number; y: number; p: number; reach?: number; children: React.ReactNode}) => {
  if (p <= 0) return null;
  if (p >= 1) return <AbsoluteFill>{children}</AbsoluteFill>;
  const s = p * reach * 2.4; // the blot's radius is ~0.42 of the texture
  const mask = `url(${staticFile('textures/wash.png')})`;
  const style: React.CSSProperties = {
    maskImage: mask,
    WebkitMaskImage: mask,
    maskRepeat: 'no-repeat',
    WebkitMaskRepeat: 'no-repeat',
    maskSize: `${s}px ${s}px`,
    WebkitMaskSize: `${s}px ${s}px`,
    maskPosition: `${x - s / 2}px ${y - s / 2}px`,
    WebkitMaskPosition: `${x - s / 2}px ${y - s / 2}px`,
  };
  return <AbsoluteFill style={style}>{children}</AbsoluteFill>;
};

/** Pencil version of a layer: grey, a little lighter. For the still, uncoloured page before anyone reads. */
export const pencil: React.CSSProperties = {filter: 'grayscale(1) contrast(0.85) brightness(1.06)'};
