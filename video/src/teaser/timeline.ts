import raw from './timeline.json';

export const TL = raw;
export type SceneId = keyof typeof raw.scenes;
export const BEAT = Math.round((60 / raw.bpm) * raw.fps); // 18 frames
export const BAR = BEAT * 4; // 72 frames

/** Frame (relative to the title scene) at which the radar beam crosses a dot. Mirrored in make_audio.py. */
export const radarPingFrame = (angleDeg: number) =>
  raw.scenes.title.marks.hit + Math.round((angleDeg / 360) * raw.scenes.title.marks.radarPeriod);
