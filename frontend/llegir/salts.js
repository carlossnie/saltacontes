// The boy's jumps in the library (#289), built on the public API of comu/personatge.js (durant, objectiu, posa, the
// springs in `m`, x/y/escala/opacitat): nothing here changes the shared rig.
//  - `passa(p, dir)`: the little hop that drives the carousel, the world slides under him while he hops on the spot.
//  - `saltaAlQuadre(p, quadre, tipus)`: the dive into a painting, as in Super Mario 64: a crouch (anticipation), a high
//    arc, a pose in the air that changes with the jump, head first into the canvas, and the painting swallows him
//    (he shrinks into the point he hits while the surface ripples). Four everyday jumps picked at random and a
//    legendary backflip one time in twenty.
// Principles (skill animacio-principis-disney): anticipation before every launch, slow in/out on the arc, squash on
// the crouch and stretch on the launch, overlapping action from the springs; reduced motion is the caller's job.

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeIn = (u) => u * u * u;
const easeOut = (u) => 1 - (1 - u) ** 3;
const easeInOut = (u) => (u < 0.5 ? 2 * u * u : 1 - (-2 * u + 2) ** 2 / 2);
const tram = (u, a, b) => clamp((u - a) / (b - a), 0, 1);

export const SALTS = ["capbussada", "bomba", "estrella", "tirabuixo"];
export const LLEGENDARI = "llegendari";
export const NOMS = { capbussada: "Capbussada", bomba: "Bomba", estrella: "Estrella", tirabuixo: "Tirabuixó", llegendari: "Mortal enrere" };

/** One jump: the legendary backflip 1 time in 20, else one of the four at random. */
export function triaSalt(rnd = Math.random) {
  return rnd() < 1 / 20 ? LLEGENDARI : SALTS[Math.floor(rnd() * SALTS.length)];
}

// his standing pose (the one comu/personatge.js rests in), with the arm up when he holds the mode's icon
function descansa(p) {
  p.objectiu({ bL: [-10, 14], bN: p.objecte ? [52, 82] : [10, 14], cL: [-3, 4], cN: [3, 4], incl: 0, sy: 1, alt: 0 },
    { freq: 4.2, zeta: 0.5 });
}

const ocupats = new WeakSet();

/** The hop that moves the carousel one tale towards `dir` (+1 right, -1 left). Skipped while a hop is running. */
export async function passa(p, dir) {
  if (!p || ocupats.has(p)) return;
  ocupats.add(p);
  try {
    const y0 = p.y;
    p.gir.obj = dir;
    p.objectiu({ sy: 0.8, incl: 5, bN: [-40, 40], bL: [-40, 40], cN: [20, 40], cL: [10, 40] }, { freq: 11, zeta: 0.7 });
    await p.durant(80, () => {});
    p.m.sy.v += 5;
    p.objectiu({ sy: 1.07, incl: 12, bN: [70, 30], bL: [-50, 30], cN: [55, 80], cL: [-15, 25] });
    await p.durant(300, (u) => { p.y = y0 + Math.sin(Math.PI * u) * p.mida * 0.2; });
    p.y = y0;
    descansa(p);
    p.m.sy.v -= 5;
  } finally {
    ocupats.delete(p);
  }
}

/**
 * Jump into the painting whose centre is at `quadre` {x, y, w, h, sostre} (px in p's container, y up from its bottom;
 * `sostre`, the container's height, keeps the arc on screen).
 * `onImpacte()` fires when his hands touch the canvas; `onPas(x, y, u)` every step (trails). Resolves once swallowed.
 */
export async function saltaAlQuadre(p, quadre, tipus = triaSalt(), { onImpacte, onPas } = {}) {
  const M = p.mida;
  const dir = Math.sign(quadre.x - p.x) || 1;
  const llegendari = tipus === LLEGENDARI;
  p.gir.obj = dir;
  p.cara = "content";

  // ── run-up: standing right under the painting he trots back a step or two, turns and leaps in on a slant,
  //    as Mario does into a painting (a jump straight up from below reads as a lift, not a dive) ──
  if (Math.abs(quadre.x - p.x) < M * 0.8) {
    const xa = p.x, ya = p.y, enrere = M * (llegendari ? 0.55 : 0.75);
    p.gir.obj = -dir;
    p.objectiu({ incl: 10, bN: [-40, 30], bL: [40, 30], cN: [25, 30], cL: [-20, 30] }, { freq: 8, zeta: 0.6 });
    await p.durant(300, (u) => {
      p.x = xa - dir * enrere * easeInOut(u);
      p.y = ya + Math.abs(Math.sin(u * Math.PI * 2)) * M * 0.07;
    });
    p.y = ya;
    p.gir.obj = dir;
  }
  // ── anticipation: the legendary jump steps back and leans away first, as before a backflip ──
  if (llegendari) {
    const xa = p.x;
    p.objectiu({ incl: -12, bN: [-30, 20], bL: [-30, 20], cN: [-10, 20], cL: [12, 20] }, { freq: 7, zeta: 0.6 });
    await p.durant(220, (u) => { p.x = xa - dir * M * 0.22 * easeOut(u); });
  }
  p.objectiu({ sy: 0.72, incl: 8, bN: [-65, 55], bL: [-65, 55], cN: [32, 64], cL: [22, 64], rot: 0 }, { freq: 9, zeta: 0.7 });
  await p.durant(llegendari ? 260 : 170, () => {});

  // ── the flight ──
  const xs = p.x, ys = p.y;
  const ye = quadre.y;
  // the peak: a little over the point he dives at (higher for the backflip), never above the top of the screen
  const cim = Math.min(Math.max(ys, ye) + M * (llegendari ? 0.95 : 0.55), (quadre.sostre ?? Infinity) - M * 1.08);
  const control = 2 * cim - (ys + ye) / 2; // the quadratic's peak sits at `cim`
  const ms = { capbussada: 640, bomba: 720, estrella: 720, tirabuixo: 760, llegendari: 1000 }[tipus] || 680;
  p.m.sy.v += 7;
  p.objectiu({ sy: 1.14, incl: 0, bN: [150, 10], bL: [150, 10], cN: [-10, 10], cL: [-25, 20] }, { freq: 7, zeta: 0.55 });
  const fases = new Set();
  const una = (nom, fn) => { if (!fases.has(nom)) { fases.add(nom); fn(); } };
  let tocat = false;
  await p.durant(ms, (u) => {
    p.x = lerp(xs, quadre.x, easeInOut(u));
    p.y = (1 - u) ** 2 * ys + 2 * (1 - u) * u * control + u * u * ye;
    const cap = 72 * easeIn(tram(u, 0.6, 0.86)); // head first into the canvas at the end of every jump
    let rot = cap;
    if (tipus === "capbussada") {
      una("superman", () => p.objectiu({ bN: [172, 0], bL: [168, 4], cN: [-12, 6], cL: [-24, 10], sy: 1.08 }));
      rot = 85 * easeInOut(tram(u, 0.3, 0.86));
    } else if (tipus === "bomba") {
      if (u > 0.12 && u < 0.62) una("tuck", () => p.objectiu({ sy: 0.86, bN: [95, 120], bL: [95, 120], cN: [105, 140], cL: [100, 140] }, { freq: 10 }));
      rot = 360 * easeInOut(tram(u, 0.12, 0.64)) + cap;
    } else if (tipus === "estrella") {
      if (u > 0.22) una("estrella", () => p.objectiu({ bN: [150, 0], bL: [-150, 0], cN: [32, 0], cL: [-32, 0], sy: 1.1 }, { freq: 9 }));
      rot = Math.sin(tram(u, 0.22, 0.6) * Math.PI) * -10 + cap;
    } else if (tipus === "tirabuixo") {
      if (u > 0.1 && u < 0.62) p.gir.obj = Math.cos(tram(u, 0.1, 0.62) * Math.PI * 4) * dir;
      una("braços", () => p.objectiu({ bN: [175, 0], bL: [-175, 0], cN: [6, 0], cL: [-6, 0], sy: 1.12 }, { freq: 8 }));
      rot = cap;
    } else if (llegendari) {
      if (u > 0.1 && u < 0.66) una("tuck", () => p.objectiu({ sy: 0.88, bN: [100, 110], bL: [100, 110], cN: [110, 140], cL: [105, 140] }, { freq: 10 }));
      rot = -360 * easeInOut(tram(u, 0.1, 0.66)) + cap;
    }
    if (u >= 0.6) {
      una("dive", () => { p.gir.obj = dir; p.objectiu({ bN: [172, 0], bL: [168, 4], cN: [-12, 6], cL: [-24, 10], sy: 1.1 }, { freq: 9 }); });
    }
    p.m.rot.salta(rot);
    // the painting swallows him: he shrinks into the point he hits
    p.escala = lerp(1, 0.16, easeIn(tram(u, 0.8, 1)));
    p.opacitat = 1 - tram(u, 0.9, 1);
    if (!tocat && u >= 0.82) { tocat = true; onImpacte?.(); }
    onPas?.(p.x, p.y, u);
  });
  p.opacitat = 0;
  if (!tocat) onImpacte?.();
}
