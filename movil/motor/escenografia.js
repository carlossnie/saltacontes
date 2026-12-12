// Staging (blocking) on the ground line: how much room each character takes and where it can stand without
// covering another one. Pure functions (no DOM), shared by every style and tested in tests/escenografia.test.mjs.
// A side-view stage is one dimension that matters: the ground. Every placement (entering, walking up to someone,
// standing beside a place) asks `lliure()` for the nearest spot whose footprint does not cover anyone else's.

/** Drawing width of each character at scale 1 (stage units), measured from the drawings of every style pack
 * (they agree within ~10 %: the rigs share proportions). Wings, tails and hats included. */
export const AMPLADA = {
  drac: 350, nena: 116, nen: 92, princesa: 118, cavaller: 104, bruixa: 128,
  gat: 196, gos: 195, llop: 252, conill: 134, ocell: 145, peix: 142,
};
/** Styles whose drawings are wider than the shared proportions (measured the same way). */
export const AMPLADA_ESTIL = {
  vectorial: { drac: 378, nena: 121, princesa: 125, cavaller: 108, gat: 218, gos: 231, llop: 299, conill: 155, peix: 150 },
};
/** Share of the drawing that must not be covered (a tail tip or a wing may overlap a neighbour a little). */
export const NUCLI = 0.8;
/** Breathing room between two neighbours' footprints. */
export const AIRE = 14;
const ADHESIU = 100; // a sticker is drawn 100 units wide (escena.js adhesiu)

/** Drawing width of a sticker (escena.js adhesiu) at scale 1: one emoji, a little row of them («tres pomes»), or
 * a sign with the word, as wide as its letters. */
export function ampladaAdhesiu({ emoji = null, quants = 1, paraula = "" } = {}) {
  if (emoji) {
    const n = Math.min(5, Math.max(1, quants ?? 1));
    return n > 1 ? 64 * (n - 1) + 76 : ADHESIU;
  }
  return Math.min(220, Math.max(80, String(paraula).length * 15 + 34));
}

/** Half the footprint of a character id drawn at scale `s` in style `estil` (copies `gat#2` and stickers
 * `extra:…` included; an id nobody measured, like the emoji puppet, counts as 0.9 × its height). */
export function mig(id, s = 1, alcada = 160, estil = null) {
  const b = String(id).split("#")[0];
  const w = b.startsWith("extra:") ? ADHESIU : AMPLADA_ESTIL[estil]?.[b] ?? AMPLADA[b] ?? 0.9 * alcada;
  return (NUCLI * w * s) / 2;
}

/** How much two footprints overlap, as a share of the narrower one (0 = apart, 1 = one fully covers the other). */
export function solapament(a, b) {
  const inter = Math.min(a.x + a.mig, b.x + b.mig) - Math.max(a.x - a.mig, b.x - b.mig);
  return inter <= 0 ? 0 : inter / (2 * Math.min(a.mig, b.mig));
}

/** How much of the stage a soft obstacle (a place's hero object, a tree, a bed) is worth: a spot that covers
 * 1 px of it counts as this many px farther away. Soft obstacles are stood clear of when it is cheap, in front of
 * when the alternative is the far side of the stage. */
export const PES_TOU = 1.5;
/** Covered ground below this (px, breathing room included) still counts as free (rounding, a hair of the air). */
const TOLERANCIA = 2;

/**
 * The nearest spot to `x` where a footprint of half-width `m` covers nobody in `ocupats` ([{x, mig}]), inside
 * [vora0, vora1]. `costat` (-1 | 1) prefers that side of `x` when two spots are equally near (the side the actor
 * came from, so it never crosses over its target). With no free spot left (a crowded stage), the spot that
 * covers the least. `tous` ([{x, mig}]) are soft obstacles: covering them only makes a spot dearer (`PES_TOU`
 * px of distance per px covered), it never rules it out.
 */
export function lliure(x, ocupats, m, { vora = [90, 1110], costat = 0, aire = AIRE, tous = [] } = {}) {
  const [v0, v1] = vora;
  const dins = (c) => Math.min(v1, Math.max(v0, c));
  const cand = new Set([dins(x)]);
  for (const o of [...ocupats, ...tous]) {
    cand.add(dins(o.x - o.mig - m - aire));
    cand.add(dins(o.x + o.mig + m + aire));
  }
  const tapa = (c, llista, ai) => llista.reduce((s, o) => s + Math.max(0, Math.min(c + m, o.x + o.mig) - Math.max(c - m, o.x - o.mig) + ai), 0);
  let millor = null;
  for (const c of cand) {
    const k = tapa(c, ocupats, aire);
    const k1 = k < TOLERANCIA ? 0 : k;
    const d = Math.abs(c - x) + PES_TOU * tapa(c, tous, 0) + (costat && Math.sign(c - x) === -costat ? 0.5 : 0); // ties go to `costat`
    if (!millor || k1 < millor.k - 1e-6 || (Math.abs(k1 - millor.k) < 1e-6 && d < millor.d)) millor = { c, k: k1, d };
  }
  return millor.c;
}

/** Pairs of footprints that overlap more than `llindar` (stage check and the end-of-sentence relax). */
export function solapats(peces, llindar = 0.3) {
  const out = [];
  for (let i = 0; i < peces.length; i++)
    for (let j = i + 1; j < peces.length; j++) {
      const k = solapament(peces[i], peces[j]);
      if (k > llindar) out.push([peces[i], peces[j], k]);
    }
  return out;
}

/** How wide (between the outer characters' centres) a cast may stand and still read as one group. */
export const ABAST = 640;

/**
 * Pull a spread cast together: footprints ([{x, mig, fix}]) wider than `abast` get the loose ones (`fix` false)
 * that stand outside the group's window moved in to the nearest free spot inside it, nearest first. The window
 * holds every fixed footprint (whoever the sentence moved or holds in place: the text separated them, so they
 * stay). Returns the new x of each footprint, in order; a loose one with no free room inside keeps its x, and
 * nothing moves when the fixed ones alone are already wider than `abast`.
 */
export function aplega(peces, { abast = ABAST, vora = [90, 1110], aire = AIRE, pas = 380 } = {}) {
  const xs = peces.map((p) => p.x);
  if (peces.length < 2 || Math.max(...xs) - Math.min(...xs) <= abast) return xs;
  const fixes = peces.filter((p) => p.fix);
  // the window: around the fixed ones (on everyone's middle when nobody is fixed), inside the stage
  let w0;
  if (fixes.length) {
    const f0 = Math.min(...fixes.map((p) => p.x)), f1 = Math.max(...fixes.map((p) => p.x));
    if (f1 - f0 > abast) return xs;
    w0 = Math.min(f0, Math.max(f1 - abast, (f0 + f1) / 2 - abast / 2));
  } else w0 = peces.reduce((s, p) => s + p.x, 0) / peces.length - abast / 2;
  w0 = Math.max(vora[0], Math.min(w0, vora[1] - abast));
  const w1 = w0 + abast;
  const dins = (p) => p.x >= w0 - 1e-6 && p.x <= w1 + 1e-6;
  const quiets = peces.map((p, i) => ({ ...p, i })).filter((p) => p.fix || dins(p));
  const fora = peces.map((p, i) => ({ ...p, i })).filter((p) => !p.fix && !dins(p))
    .sort((a, b) => Math.min(Math.abs(a.x - w0), Math.abs(a.x - w1)) - Math.min(Math.abs(b.x - w0), Math.abs(b.x - w1)));
  const out = [...xs];
  for (const [k, p] of fora.entries()) {
    const v = [Math.max(w0, vora[0], p.mig + 10), Math.min(w1, vora[1])];
    const altres = [...quiets, ...fora.slice(k + 1)]; // the loose ones still to move stand where they are
    const c = v[0] <= v[1] ? lliure(p.x < w0 ? w0 : w1, altres, p.mig, { vora: v, aire }) : p.x;
    const xoca = altres.some((o) => Math.min(c + p.mig, o.x + o.mig) - Math.max(c - p.mig, o.x - o.mig) + aire > TOLERANCIA);
    if (v[0] > v[1] || xoca || Math.abs(c - p.x) > pas) { quiets.push(p); continue; } // no room: stays
    out[p.i] = c;
    quiets.push({ ...p, x: c });
  }
  return out;
}
