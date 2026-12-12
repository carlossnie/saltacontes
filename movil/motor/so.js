// Sound for the scenes (#132): small sounds synthesised with WebAudio (no files, nothing to download) and the Matxa
// narration, all through one master volume so the video export (comu/gravacio.js) records exactly what is heard.
// The child (or the teacher) can turn it all off; the choice is kept in this browser only. The voice and the effects
// have their own volume (settings: volumVeu, volumEfectes), each a gain under the master one.
// #283: every voice (scenes, «Escolta el conte», word samples, hints) goes through the voice gain; the effects sit
// below the voice and dip while it speaks; a limiter after the master keeps the sum from clipping; no effect plays
// while the microphone records. Device volume is never touched.
import { ajust, escolta } from "../nucli/ajustos.js";
import { NOMS_SONS, SO_ACCIO, escenaSona, soAccio } from "./so_accions.js";

export { NOMS_SONS, SO_ACCIO, escenaSona, soAccio };

const CLAU = "saltacontes.movil.so"; // the app's own key (never the web's)
let ctx = null;
let mestre = null;
let veuG = null;
let efectesG = null;
let efectesDuck = null;
let limitador = null;
let sonda = null;
let parlant = 0;     // voices playing now (the effects dip under them)
let micro = false;   // the microphone is recording: no effects
let sonats = 0;      // effects played so far (tests and the scene cue)
const EFECTES = 0.7; // effects sit under the voice at the same slider value
const DUCK = 0.45;   // and dip further while a voice speaks
const volum = (k) => { const v = Number(ajust(k)); return Number.isFinite(v) ? Math.max(0, Math.min(1, v)) : 1; };
let actiu = (() => {
  try { return localStorage.getItem(CLAU) !== "0"; } catch { return true; }
})();

function audio() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    ctx = new AC();
    mestre = ctx.createGain();
    mestre.gain.value = actiu ? 1 : 0;
    // a brick-wall limiter at -1 dBFS: voice + effects together never clip (the voice WAV is already levelled)
    limitador = ctx.createDynamicsCompressor();
    limitador.threshold.value = -1;
    limitador.knee.value = 0;
    limitador.ratio.value = 20;
    limitador.attack.value = 0.002;
    limitador.release.value = 0.12;
    mestre.connect(limitador).connect(ctx.destination);
    veuG = ctx.createGain();
    veuG.gain.value = volum("volumVeu");
    veuG.connect(mestre);
    efectesDuck = ctx.createGain();
    efectesDuck.gain.value = EFECTES;
    efectesDuck.connect(mestre);
    efectesG = ctx.createGain();
    efectesG.gain.value = volum("volumEfectes");
    efectesG.connect(efectesDuck);
  }
  if (ctx.state === "suspended") ctx.resume().catch(() => {});
  return ctx;
}

// Browsers start audio only after a gesture: every key or tap tries until it runs (iOS wants touchend/click).
const GESTOS = ["keydown", "pointerdown", "touchend", "click"];
function desperta() {
  const c = audio();
  if (!c || c.state === "running") GESTOS.forEach((ev) => removeEventListener(ev, desperta, true));
}
GESTOS.forEach((ev) => addEventListener(ev, desperta, true));

// comu/micro.js says when it records: effects wait (they would be heard by the microphone)
addEventListener("saltacontes:micro", (e) => { micro = !!e.detail; });

function duck() {
  if (efectesDuck) efectesDuck.gain.setTargetAtTime(parlant > 0 ? EFECTES * DUCK : EFECTES, ctx.currentTime, 0.08);
}

export const soActiu = () => actiu;
export function posaSo(on) {
  actiu = !!on;
  try { localStorage.setItem(CLAU, actiu ? "1" : "0"); } catch { /* private mode */ }
  if (mestre) mestre.gain.setTargetAtTime(actiu ? 1 : 0, ctx.currentTime, 0.05);
}

// the settings page changes them live (this tab or another)
escolta((a) => {
  if (a.so !== actiu) posaSo(a.so);
  if (!ctx) return;
  veuG.gain.setTargetAtTime(volum("volumVeu"), ctx.currentTime, 0.05);
  efectesG.gain.setTargetAtTime(volum("volumEfectes"), ctx.currentTime, 0.05);
});

/** A stream of everything that sounds (for MediaRecorder), or null without WebAudio. */
export function flux() {
  const c = audio();
  if (!c) return null;
  const d = c.createMediaStreamDestination();
  limitador.connect(d);
  return d.stream;
}

/** What is heard right now: an AnalyserNode after the limiter (browser checks measure real output with it). */
export function sondaSortida() {
  const c = audio();
  if (!c) return null;
  if (!sonda) { sonda = c.createAnalyser(); sonda.fftSize = 2048; limitador.connect(sonda); }
  return sonda;
}
/** How many effects have played (tests). */
export const sonsFets = () => sonats;

const encaminats = new WeakSet();
/**
 * Route an <audio> (the Matxa voice) through the voice gain, the mute and the limiter, without playing it; returns it.
 * Before the audio is unlocked (or without WebAudio) it plays on its own at the voice volume and the mute instead,
 * so the voice is never lost to a suspended context.
 */
export function encamina(a) {
  if (!a || encaminats.has(a)) return a;
  const c = audio();
  if (c && c.state === "running") {
    try {
      c.createMediaElementSource(a).connect(veuG);
      encaminats.add(a);
      const ara = () => { if (!a._parla) { a._parla = true; parlant++; duck(); } };
      const prou = () => { if (a._parla) { a._parla = false; parlant--; duck(); } };
      a.addEventListener("playing", ara);
      for (const ev of ["pause", "ended", "error", "emptied"]) a.addEventListener(ev, prou);
      return a;
    } catch { /* already a source elsewhere: keep the element path */ }
  }
  a.muted = !actiu;
  a.volume = volum("volumVeu");
  return a;
}

/** Play an <audio> (the Matxa voice) through the master volume; resolves when it ends (at most `max` seconds). */
export function reprodueix(a, max = 14) {
  if (!a) return Promise.resolve();
  encamina(a);
  return new Promise((ok) => {
    const fi = setTimeout(ok, max * 1000);
    a.onended = a.onerror = () => { clearTimeout(fi); ok(); };
    a.play().catch(() => { clearTimeout(fi); ok(); });
  });
}

/**
 * Play a voice WAV (bytes) through WebAudio: the voice gain, the mute and the limiter. On an iPhone a late
 * `<audio>.play()` (after the voice was fetched) is refused, but a context unlocked by the first tap keeps playing.
 * Returns `{ fi, atura() }`, or null when WebAudio is not running yet (the caller falls back to an `<audio>`).
 */
export async function sonaVeu(dades, max = 30) {
  const c = audio();
  if (!c || c.state !== "running" || !dades) return null;
  let buf;
  try { buf = await c.decodeAudioData(dades.slice(0)); } catch { return null; }
  const s = c.createBufferSource();
  s.buffer = buf;
  s.connect(veuG);
  parlant++; duck();
  let fet = false;
  const fi = new Promise((ok) => {
    const t = setTimeout(ok, max * 1000);
    s.onended = () => { clearTimeout(t); ok(); };
  }).then(() => { if (!fet) { fet = true; parlant--; duck(); } });
  s.start();
  return { fi, atura: () => { try { s.stop(); } catch { /* already */ } } };
}

// ── the synthesiser: a few voices make every sound ──
function to(c, { tipus = "sine", f0, f1 = f0, t = 0, dur = 0.2, vol = 0.25, corba = "exp" }) {
  const o = c.createOscillator();
  const g = c.createGain();
  const ara = c.currentTime + t;
  o.type = tipus;
  o.frequency.setValueAtTime(f0, ara);
  if (f1 !== f0) o.frequency[corba === "exp" ? "exponentialRampToValueAtTime" : "linearRampToValueAtTime"](f1, ara + dur);
  g.gain.setValueAtTime(0.0001, ara);
  g.gain.exponentialRampToValueAtTime(vol, ara + 0.015);
  g.gain.exponentialRampToValueAtTime(0.0001, ara + dur);
  o.connect(g).connect(efectesG);
  o.start(ara);
  o.stop(ara + dur + 0.05);
}

let soroll = null;
function brunzit(c, { t = 0, dur = 0.3, vol = 0.2, filtre = "bandpass", f0 = 800, f1 = f0, q = 1 }) {
  if (!soroll) {
    soroll = c.createBuffer(1, c.sampleRate, c.sampleRate);
    const d = soroll.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  const s = c.createBufferSource();
  s.buffer = soroll;
  const f = c.createBiquadFilter();
  const g = c.createGain();
  const ara = c.currentTime + t;
  f.type = filtre;
  f.Q.value = q;
  f.frequency.setValueAtTime(f0, ara);
  if (f1 !== f0) f.frequency.exponentialRampToValueAtTime(f1, ara + dur);
  g.gain.setValueAtTime(0.0001, ara);
  g.gain.exponentialRampToValueAtTime(vol, ara + Math.min(0.08, dur / 3));
  g.gain.exponentialRampToValueAtTime(0.0001, ara + dur);
  s.connect(f).connect(g).connect(efectesG);
  s.start(ara);
  s.stop(ara + dur + 0.05);
}

const SONS = {
  pop: (c) => to(c, { f0: 520, f1: 980, dur: 0.12, vol: 0.18 }),
  salta: (c) => { to(c, { f0: 200, f1: 620, dur: 0.28, vol: 0.22 }); to(c, { tipus: "triangle", f0: 400, f1: 1240, dur: 0.2, vol: 0.06 }); },
  vola: (c) => { brunzit(c, { dur: 0.9, vol: 0.22, f0: 350, f1: 1900, q: 1.4 }); brunzit(c, { t: 0.45, dur: 0.6, vol: 0.12, f0: 1500, f1: 500 }); },
  cau: (c) => { to(c, { tipus: "triangle", f0: 760, f1: 160, dur: 0.55, vol: 0.18 }); brunzit(c, { t: 0.5, dur: 0.18, vol: 0.25, filtre: "lowpass", f0: 300 }); },
  menja: (c) => { for (const t of [0, 0.2, 0.4]) brunzit(c, { t, dur: 0.1, vol: 0.28, filtre: "lowpass", f0: 1100 }); },
  esquitx: (c) => brunzit(c, { dur: 0.45, vol: 0.25, filtre: "highpass", f0: 1400, f1: 3000 }),
  musica: (c) => [523, 659, 784, 1047].forEach((f, i) => to(c, { tipus: "triangle", f0: f, t: i * 0.13, dur: 0.3, vol: 0.12 })),
  cor: (c) => { to(c, { f0: 660, dur: 0.25, vol: 0.12 }); to(c, { f0: 880, t: 0.14, dur: 0.35, vol: 0.12 }); },
  dorm: (c) => to(c, { f0: 190, f1: 150, dur: 1.1, vol: 0.08, corba: "lin" }),
  passos: (c) => { for (const t of [0, 0.18, 0.36, 0.54]) brunzit(c, { t, dur: 0.06, vol: 0.12, filtre: "lowpass", f0: 600 }); },
  espurna: (c) => { to(c, { f0: 1320, dur: 0.5, vol: 0.07 }); to(c, { f0: 1760, t: 0.08, dur: 0.5, vol: 0.06 }); },
  nega: (c) => { to(c, { tipus: "triangle", f0: 440, dur: 0.16, vol: 0.12 }); to(c, { tipus: "triangle", f0: 330, t: 0.18, dur: 0.22, vol: 0.12 }); },
  riu: (c) => [0, 0.12, 0.24].forEach((t, i) => to(c, { tipus: "triangle", f0: 700 - i * 60, f1: 560 - i * 60, t, dur: 0.1, vol: 0.1 })),
  plora: (c) => to(c, { tipus: "triangle", f0: 520, f1: 340, dur: 0.7, vol: 0.08, corba: "lin" }),
  cop: (c) => brunzit(c, { dur: 0.2, vol: 0.3, filtre: "lowpass", f0: 250 }),
  // #283: the quiet actions and the page cue (soft: they must never cover the voice)
  parla: (c) => [0, 0.11, 0.24].forEach((t, i) => to(c, { tipus: "triangle", f0: [330, 392, 349][i], t, dur: 0.09, vol: 0.07 })),
  amaga: (c) => brunzit(c, { dur: 0.35, vol: 0.14, filtre: "bandpass", f0: 2400, f1: 500, q: 0.8 }),
  seu: (c) => { brunzit(c, { dur: 0.16, vol: 0.18, filtre: "lowpass", f0: 400 }); to(c, { f0: 140, f1: 110, dur: 0.14, vol: 0.08 }); },
  mira: (c) => to(c, { f0: 880, f1: 1175, dur: 0.22, vol: 0.06 }),
  espera: (c) => [0, 0.35, 0.7].forEach((t) => to(c, { tipus: "square", f0: 1800, t, dur: 0.025, vol: 0.025 })),
  moneda: (c) => { to(c, { f0: 1568, dur: 0.12, vol: 0.08 }); to(c, { f0: 2093, t: 0.09, dur: 0.35, vol: 0.08 }); },
  pagina: (c) => brunzit(c, { dur: 0.32, vol: 0.09, filtre: "bandpass", f0: 1800, f1: 4200, q: 0.7 }),
};

/** Play a named sound (silently ignored when off or unknown). */
export function so(nom) {
  if (!actiu || micro) return;
  const c = audio();
  if (!c || !SONS[nom] || c.state !== "running") return;
  try { SONS[nom](c); sonats++; } catch { /* a sound never breaks a scene */ }
}
