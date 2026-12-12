// Review stills of the Demo composition: one per step (2 s into each), at out/stills/Demo/. Needs ffmpeg for the sheet.
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import {mkdirSync, readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const marks = JSON.parse(readFileSync(path.join(root, 'src/demo/marks.json'), 'utf8'));
const frames = [30, ...Object.entries(marks).filter(([k]) => k !== 'fi').map(([, s]) => 90 + Math.round((s + 2) * 30)),
  90 + Math.round(marks.fi * 30) + 60];
const outDir = path.join(root, 'out/stills/Demo');
mkdirSync(outDir, {recursive: true});
const serveUrl = await bundle({entryPoint: path.join(root, 'src/index.ts')});
const composition = await selectComposition({serveUrl, id: 'Demo'});
const files = [];
for (const frame of frames) {
  const output = path.join(outDir, `f${String(frame).padStart(5, '0')}.jpg`);
  await renderStill({serveUrl, composition, frame, output, imageFormat: 'jpeg', jpegQuality: 85, scale: 0.5});
  files.push(output);
}
const cols = 3;
const rows = Math.ceil(files.length / cols);
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...files.flatMap((f) => ['-i', f]), '-filter_complex',
  `${files.map((_, i) => `[${i}:v]scale=640:-1[s${i}]`).join(';')};${files.map((_, i) => `[s${i}]`).join('')}xstack=inputs=${files.length}:layout=${files.map((_, i) => `${(i % cols) * 640}_${Math.floor(i / cols) * 360}`).join('|')}:fill=0xFBF4E4`,
  '-frames:v', '1', path.join(outDir, 'sheet.jpg')]);
console.log(path.join(outDir, 'sheet.jpg'));
