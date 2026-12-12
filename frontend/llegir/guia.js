// Provisional visual guidance for live reading (#202). Pure, DOM-free and clock-injected so it can be benchmarked.
// It never touches recognition state: confirmed position, colours, credit and reports stay in `seguiment.js` and
// the backend. It only says how far a blue underline may progress inside the current target word, and whether a
// faint hint may sit on the very next word, from local voice activity and the reader's observed pace.

const TE_LLETRA = /[\p{L}\p{N}]/u;
const RITME_INICIAL = 90; // ms of speech per weight unit before any evidence (~630 ms for a 5-letter word: slow child)
const RITME_MIN = 25; // fast reader: ~175 ms per 5-letter word
const RITME_MAX = 400; // syllable-by-syllable reader: ~2.8 s per 5-letter word
const EMA = 0.4; // weight of a new pace sample
const CAP = 0.9; // the underline never completes the word on its own: only ASR evidence moves the target

// Weight of a word ~ its spoken length: letters (a cheap syllable proxy) + onset cost + a pause after punctuation.
export function pesParaula(text) {
  const t = String(text || "");
  if (!TE_LLETRA.test(t)) return 0;
  return t.replace(/[«»"()\-—.,;:!?…]/g, "").length + 2 + (/[.,;:!?…]["»)]*$/.test(t) ? 3 : 0);
}

export function creaGuia() {
  return {
    ritme: null, // EMA of speech ms per weight unit, from confirmed advances only
    parlant: false,
    veuDes: 0,
    veuMs: 0, // closed speech time
    idx: -1, // target word the underline belongs to
    veuInici: 0, // speech time when `idx` became the target
    flueix: false, // the last ASR response advanced the target (not struggling)
    avancos: 0,
  };
}

export function veuTotal(g, t) {
  return g.veuMs + (g.parlant ? Math.max(0, t - g.veuDes) : 0);
}

// Local VAD edge. Only speech time feeds the guide: silence never moves it.
export function notaVeu(g, on, t) {
  if (!g) return;
  if (on && !g.parlant) {
    g.parlant = true;
    g.veuDes = t;
  } else if (!on && g.parlant) {
    g.veuMs += Math.max(0, t - g.veuDes);
    g.parlant = false;
  }
}

// A confirmed ASR response arrived. `veuEnviada` is the speech time when that audio was sent, so latency does not
// inflate the pace. The pace sample is cumulative (all speech / all confirmed weight), which damps batchy responses,
// and each step is clamped to [x0.5, x2] of the current estimate so one odd response cannot swing it.
export function notaResposta(g, { abans, actual, paraules, veuEnviada }) {
  if (!g) return;
  if (actual <= abans) {
    g.flueix = false;
    return;
  }
  g.flueix = true;
  g.avancos++;
  let pes = 0;
  for (let k = 0; k < Math.min(actual, paraules.length); k++) pes += pesParaula(paraules[k]);
  if (pes > 0 && veuEnviada > 0) {
    const mostra = Math.min(RITME_MAX, Math.max(RITME_MIN, veuEnviada / pes));
    g.ritme = g.ritme == null
      ? mostra
      : g.ritme * (1 - EMA) + Math.min(g.ritme * 2, Math.max(g.ritme / 2, mostra)) * EMA;
  }
}

// What the page may draw at time t: underline fraction in the target word and an optional next-word hint.
export function estatGuia(g, t, paraules, actual) {
  if (!g || actual < 0 || actual >= paraules.length) return { idx: -1, fraccio: 0, propera: -1 };
  const ara = veuTotal(g, t);
  if (actual !== g.idx) {
    g.idx = actual;
    g.veuInici = ara;
  }
  const ritme = g.ritme ?? RITME_INICIAL;
  const durada = ritme * Math.max(1, pesParaula(paraules[actual]));
  const parlat = ara - g.veuInici;
  const fraccio = Math.min(CAP, parlat / durada);
  // One word ahead at most, only while speaking, only when the last response showed flow (never while stuck on a
  // word), only with a measured pace, and only once a full estimated word of speech has passed on this target.
  let propera = -1;
  if (g.parlant && g.flueix && g.ritme != null && parlat >= durada) {
    for (let k = actual + 1; k < paraules.length; k++) {
      if (TE_LLETRA.test(paraules[k] || "")) { propera = k; break; }
    }
  }
  return { idx: actual, fraccio, propera };
}

// Evaluated and NOT used by the page (#202): reveal several words confirmed by one response in reading order.
// Returns frames [{ms, vista}] ending exactly on `despres`; 40-80 ms per word, total capped at 200 ms. The offline
// benchmark (`BENCH_STAGGER=1 node scripts/bench_live_reading.mjs`) showed it delays reaching each word by ~70-80 ms
// on average without a measurable continuity gain over the within-word guide, so the page renders batches at once.
export const PAS_MAX_MS = 80;
export const TOTAL_MAX_MS = 200;
export function fotogramesRevelat(abans, despres) {
  if (!Array.isArray(abans) || abans.length !== despres.length) return [{ ms: 0, vista: despres }];
  const nous = [];
  for (let k = 0; k < despres.length; k++) {
    if (despres[k].estat && despres[k].estat !== abans[k].estat && !abans[k].estat) nous.push(k);
  }
  if (nous.length < 2) return [{ ms: 0, vista: despres }];
  const pas = Math.min(PAS_MAX_MS, TOTAL_MAX_MS / (nous.length - 1));
  const frames = [];
  for (let j = 0; j < nous.length - 1; j++) {
    const pendents = new Set(nous.slice(j + 1));
    const cursor = nous[j + 1];
    frames.push({
      ms: Math.round(j * pas),
      vista: despres.map((w, k) => (pendents.has(k)
        ? { ...w, estat: abans[k].estat, actual: k === cursor }
        : { ...w, actual: false })),
    });
  }
  frames.push({ ms: Math.round((nous.length - 1) * pas), vista: despres });
  return frames;
}
