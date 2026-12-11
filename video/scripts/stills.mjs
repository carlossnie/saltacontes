// Render review stills (one bundle, many frames) and a contact sheet.
// Usage: [COMP=TeaserAina] node scripts/stills.mjs [frame ...]   (default: two frames per scene, read from the timeline)
// Output: out/stills/f0123.jpg and out/stills/sheet.jpg (needs ffmpeg for the sheet).
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import {mkdirSync, readFileSync} from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const comp = process.env.COMP ?? 'Teaser';
const tlFile = {TeaserAina: 'src/aina/timeline.json', Efectes: 'src/mapa/timeline.json', Conte: 'src/conte/mostra/timeline.json'}[comp] ?? 'src/teaser/timeline.json';
const tl = JSON.parse(readFileSync(path.join(root, tlFile), 'utf8'));
const args = process.argv.slice(2).map(Number);
const frames = args.length
  ? args
  : Object.values(tl.scenes).flatMap((s) => [s.from + Math.round(s.dur * 0.45), s.from + s.dur - 12]);

const outDir = path.join(root, 'out/stills', comp);
mkdirSync(outDir, {recursive: true});
const serveUrl = await bundle({entryPoint: path.join(root, 'src/index.ts')});
const composition = await selectComposition({serveUrl, id: comp});
for (const frame of frames) {
  const output = path.join(outDir, `f${String(frame).padStart(4, '0')}.jpg`);
  await renderStill({serveUrl, composition, frame, output, imageFormat: 'jpeg', jpegQuality: 85, scale: 0.5});
  console.log(output);
}
if (!args.length) {
  const cols = 4;
  const rows = Math.ceil(frames.length / cols);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-pattern_type', 'glob', '-i', path.join(outDir, 'f*.jpg'), '-vf', `scale=480:-1,tile=${cols}x${rows}:padding=6:color=white`, '-frames:v', '1', path.join(outDir, 'sheet.jpg')]);
  console.log(path.join(outDir, 'sheet.jpg'));
}
