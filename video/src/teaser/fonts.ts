import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

// Fontsource unicode ranges: latin covers Catalan (à ç l·l ï ü), latin-ext covers Romanian (ș ț).
const LATIN =
  'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD';
const LATIN_EXT =
  'U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF';

const f = (family: string, file: string, unicodeRange: string, extra: {weight?: string; style?: string} = {}) =>
  loadFont({family, url: staticFile(`fonts/${file}`), unicodeRange, ...extra});

// Called once at module load; loadFont holds the render (delayRender) until each face is ready.
export const fontsReady = Promise.all([
  f('Instrument Serif', 'instrument-serif-latin-400-normal.woff2', LATIN),
  f('Instrument Serif', 'instrument-serif-latin-ext-400-normal.woff2', LATIN_EXT),
  f('Instrument Serif', 'instrument-serif-latin-400-italic.woff2', LATIN, {style: 'italic'}),
  f('Instrument Serif', 'instrument-serif-latin-ext-400-italic.woff2', LATIN_EXT, {style: 'italic'}),
  f('Inter', 'inter-latin-wght-normal.woff2', LATIN, {weight: '100 900'}),
  f('Inter', 'inter-latin-ext-wght-normal.woff2', LATIN_EXT, {weight: '100 900'}),
  f('JetBrains Mono', 'jetbrains-mono-latin-400-normal.woff2', LATIN, {weight: '400'}),
  f('JetBrains Mono', 'jetbrains-mono-latin-500-normal.woff2', LATIN, {weight: '500'}),
]);
