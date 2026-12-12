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

/**
 * The nearest spot to `x` where a footprint of half-width `m` covers nobody in `ocupats` ([{x, mig}]), inside
 * [vora0, vora1]. `costat` (-1 | 1) prefers that side of `x` when two spots are equally near (the side the actor
 * came from, so it never crosses over its target). With no free spot left (a crowded stage), the spot that
 * covers the least.
 */
export function lliure(x, ocupats, m, { vora = [90, 1110], costat = 0, aire = AIRE } = {}) {
  const [v0, v1] = vora;
  const dins = (c) => Math.min(v1, Math.max(v0, c));
  const cand = new Set([dins(x)]);
  for (const o of ocupats) {
    cand.add(dins(o.x - o.mig - m - aire));
    cand.add(dins(o.x + o.mig + m + aire));
  }
  const cost = (c) => ocupats.reduce((s, o) => s + Math.max(0, Math.min(c + m, o.x + o.mig) - Math.max(c - m, o.x - o.mig) + aire), 0);
  let millor = null;
  for (const c of cand) {
    const k = cost(c);
    const d = Math.abs(c - x) + (costat && Math.sign(c - x) === -costat ? 0.5 : 0); // ties go to `costat`
    if (!millor || k < millor.k - 1e-6 || (Math.abs(k - millor.k) < 1e-6 && d < millor.d)) millor = { c, k, d };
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
