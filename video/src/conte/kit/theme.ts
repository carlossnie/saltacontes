// Storybook design tokens: paper, warm ink, six gouache colours and the reading-feedback colours.
// The look is described in .claude/skills/demo-video/references/estil.md; change it there and here together.

export const W = 1920;
export const H = 1080;
export const FPS = 30;
/** 120 BPM at 30 fps: a beat is 15 frames, a bar 60. Scene lengths are whole bars. */
export const BEAT = 15;
export const BAR = 60;

export const T = {
  paper: '#FBF4E4',
  paperShade: '#F1E6CC',
  card: '#FFFBF1',
  ink: '#2B2118',
  inkSoft: '#6B5A48',
  tomaquet: '#E4572E',
  girasol: '#F3B33D',
  fulla: '#6BAA4B',
  cel: '#7FB7D9',
  pruna: '#8E5BA8',
  rosa: '#F2A7B5',
  ambre: '#E9A23B',
} as const;

/** Skin tones, chosen per character, never as a joke. */
export const SKIN = ['#F6D2B5', '#E3A97E', '#B97A52', '#7A4B2E'] as const;

/** Reading feedback: always paired with a mark (swoosh, star, wavy line), so it reads without colour. */
export const READ = {current: T.girasol, ok: T.fulla, retry: T.ambre} as const;

export const FONT = {
  title: 'Fredoka, sans-serif',
  read: 'Andika, sans-serif',
  hand: '"Patrick Hand", cursive',
  arabic: '"Noto Sans Arabic", sans-serif',
} as const;

/** Page layout: the illustrated page on top, the reading band at the bottom (like a picture book's text block). */
export const PAGE = {bottom: 830, ground: 790};
export const BAND = {x: 110, y: 852, w: 1700, h: 178};

const rgb = (hex: string) => {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const toHex = (c: number[]) => '#' + c.map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, '0')).join('');

/** Mix two hex colours; returns hex so it can be mixed again. */
export const mix = (a: string, b: string, t: number) => {
  const x = rgb(a);
  const y = rgb(b);
  return toHex(x.map((v, i) => v + (y[i] - v) * t));
};
export const alpha = (hex: string, a: number) => {
  const [r, g, b] = rgb(hex);
  return `rgba(${r},${g},${b},${a})`;
};
/** The darker edge pigment pools into: the colour mixed 25 % with ink. */
export const edge = (c: string) => mix(c, T.ink, 0.25);
/** Pale version for fills behind (far hills, bellies). */
export const pale = (c: string, t = 0.5) => mix(c, T.paper, t);
