// Sound for the scenes (#132): small sounds synthesised with WebAudio (no files, nothing to download) and the Matxa
// narration, all through one master volume so the video export (comu/gravacio.js) records exactly what is heard.
// The child (or the teacher) can turn it all off; the choice is kept in this browser only. The voice and the effects
// have their own volume (settings: volumVeu, volumEfectes), each a gain under the master one.
import { ajust, escolta } from "./ajustos.js";

const CLAU = "saltacontes.so";
let ctx = null;
let mestre = null;
let veuG = null;
let efectesG = null;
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
    mestre.connect(ctx.destination);
    veuG = ctx.createGain();
    veuG.gain.value = volum("volumVeu");
    veuG.connect(mestre);
    efectesG = ctx.createGain();
    efectesG.gain.value = volum("volumEfectes");
    efectesG.connect(mestre);
  }
  if (ctx.state === "suspended") ctx.resume().catch(() => {});
  return ctx;
}

// Browsers start audio only after a gesture: the first key or tap wakes it.
for (const ev of ["keydown", "pointerdown"]) addEventListener(ev, () => audio(), { once: true, capture: true });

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
  mestre.connect(d);
  return d.stream;
}

/** Play an <audio> (the Matxa voice) through the master volume; resolves when it ends (at most `max` seconds). */
export function reprodueix(a, max = 14) {
  const c = audio();
  if (!a) return Promise.resolve();
  try {
    if (c) c.createMediaElementSource(a).connect(veuG);
    else { a.muted = !actiu; a.volume = volum("volumVeu"); }
  } catch { /* already connected */ }
  return new Promise((ok) => {
    const fi = setTimeout(ok, max * 1000);
    a.onended = a.onerror = () => { clearTimeout(fi); ok(); };
    a.play().catch(() => { clearTimeout(fi); ok(); });
  });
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
};

/** Play a named sound (silently ignored when off or unknown). */
export function so(nom) {
  if (!actiu) return;
  const c = audio();
  if (!c || !SONS[nom] || c.state !== "running") return;
  try { SONS[nom](c); } catch { /* a sound never breaks a scene */ }
}

/** The sound an action makes (comu/escena.js). */
export const SO_ACCIO = {
  volar: "vola", saltar: "salta", pujar: "salta", jugar: "salta", baixar: "pop", caure: "cau", menjar: "menja",
  nedar: "esquitx", rentar: "esquitx", pescar: "esquitx", ballar: "musica", cantar: "musica", musica: "musica",
  celebrar: "musica", abracar: "cor", donar: "cor", saludar: "pop", dormir: "dorm", arribar: "passos",
  caminar: "passos", correr: "passos", entrar: "passos", sortir: "passos", riure: "riu", plorar: "plora",
  empenyer: "cop", agafar: "pop", pensar: "espurna", buscar: "passos",
};
