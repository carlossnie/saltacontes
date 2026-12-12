// The Saltacontes boy: one SVG rig, the same on every paper page (docs/disseny-app.md §2).
// Spiky black hair, freckles, warm yellow skin, orange T-shirt, dark shorts, tomàquet shoes. Limbs are thick round
// strokes with an ink outline, so he scales from a phone to 4K and takes his colours from CSS (dark mode, avatar).
//
// Motion (skills animacio-principis-disney + animacio-escenes): every joint is a spring (fixed 240 Hz step) pulled
// towards a target pose; actions block phases (anticipation, launch, passing, contact, overshoot, settle) by setting
// targets over time, and the springs add the follow-through. One requestAnimationFrame loop for every character on
// the page, paused while the tab is hidden. Reduced motion: travel becomes a short cross-fade, celebrations a nod.
//
// Wardrobe ("vestit"): a plain object, one id per body part, any missing or unknown key = its default
// (OPCIONS_VESTIT lists the ids, the first one is the default; VESTIT_PER_DEFECTE; normalitzaVestit(v)).
// Keys: pell, cabell, colorCabell, barret, ulleres, estampat, pantalo, colorPantalo, sabates, complement,
// pigues (freckles / rosy cheeks), celles (eyebrows). New ids are only ever appended, so saved outfits stay valid.
// API (on top of the actions listed in frontend/AGENTS.md):
//   crearPersonatge(el, { mida, mirant, x, y, avatar, vestit, pausaFora })
//     no avatar and no vestit → follows the child's settings (ajust "avatar" + "vestit", live through escolta);
//     pausaFora: true → paused while the container is off screen (IntersectionObserver).
//   p.vesteix(vestit) → p      applies an outfit at once (only the changed layers / CSS vars).
//   p.pausa(si = true) → p     stops stepping and painting this character (resumes without a jump).
//   p.gira(cap, { queda })     queda: true keeps the turn even after actions that return to front.
//   p.saluda()                 a ~1 s wave with the near arm (a smile under reduced motion).
//   capSVG(avatar, vestit)     head-only SVG string (fixed markup, ids validated) for the header and chips.
//   joc: false                 opts out of play (on by default, on every page): a tap makes him talk or emote (too
//                              many quick taps and he gets cross), a drag lifts him like an invisible hand holding his
//                              collar (he dangles and swings, never below his floor, never off screen); let go in the
//                              air and he falls, lands dizzy, shakes it off and walks back. Play only offsets the
//                              drawing (joc.dx, joc.alt): this.x / this.y stay the page's, so he returns to wherever
//                              the page wants him by then.
import { ajust, ambCelebracions, ambPersonatge, escolta, movimentReduit } from "./ajustos.js";
import { anuncia } from "./anuncia.js";

const NS = "http://www.w3.org/2000/svg";
const PAS = 1 / 240;
const RAD = Math.PI / 180;
const VB = { x: -60, y: -128, w: 120, h: 138 }; // feet at y = 0; 10 units under them for the shadow
const CELEBRACIONS = ["puny", "salt-obert", "voltereta", "ballet"];
export const AVATARS = {
  taronja: { samarreta: "hsl(26 88% 56%)", fosc: "hsl(22 80% 40%)" },
  blau: { samarreta: "hsl(200 62% 52%)", fosc: "hsl(204 60% 34%)" },
  verd: { samarreta: "hsl(94.5 42% 46%)", fosc: "hsl(94.5 44% 30%)" },
  lila: { samarreta: "hsl(317 34% 56%)", fosc: "hsl(317 30% 38%)" },
  groc: { samarreta: "hsl(46 90% 58%)", fosc: "hsl(40 78% 40%)" },
  vermell: { samarreta: "hsl(356 66% 52%)", fosc: "hsl(356 60% 36%)" },
  rosa: { samarreta: "hsl(335 72% 72%)", fosc: "hsl(335 48% 50%)" },
  turquesa: { samarreta: "hsl(176 55% 44%)", fosc: "hsl(178 56% 29%)" },
  gris: { samarreta: "hsl(30 6% 62%)", fosc: "hsl(30 6% 42%)" },
};

// what he says when played with (short, warm; a tap cycles through FRASES_TOC)
const FRASES_TOC = ["Hola!", "Hi, hi! Fa pessigolles!", "Llegim un conte?", "Visca!", "Som-hi!", "M'encanten els contes!",
  "Ets genial!", "Hop! Hop!"];
const FRASES_AVIS = ["Ei! Més a poc a poc!", "Uf, quantes pessigolles!", "Ja n'hi ha prou, eh?"];
const FRASES_ENFADAT = ["Grrr! Prou, que m'enfado!", "Prou! Ara estic enfadat!"];
const FRASES_CALMA = ["Ja està. Amics?", "Uf… ja se m'ha passat."];
const FRASES_AGAFAT = ["Uaaa! Estic volant!", "Ei! On em portes?", "Que alt!"];
const FRASES_MAREIG = ["Quin mareig…", "Uf, tot dona voltes!"];
const triaDe = (llista, rnd) => llista[Math.floor(rnd() * llista.length)];

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeInOut = (u) => (u < 0.5 ? 2 * u * u : 1 - (-2 * u + 2) ** 2 / 2);
const easeOut = (u) => 1 - (1 - u) ** 3;
const easeIn = (u) => u * u * u;

// seeded noise for blinks and glances (never Math.random inside a step)
function llavor(s) {
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

class Molla {
  constructor(x, freq = 4, zeta = 0.5) { this.x = x; this.v = 0; this.obj = x; this.freq = freq; this.zeta = zeta; }
  pas(dt) {
    const w = 2 * Math.PI * this.freq;
    const a = -w * w * (this.x - this.obj) - 2 * this.zeta * w * this.v;
    this.v += a * dt;
    this.x += this.v * dt;
  }
  salta(x) { this.x = this.obj = x; this.v = 0; }
}

// the rest pose; arms/legs: [angle from straight down (+ = forward), bend at elbow/knee]
const REPOS = { bL: [-10, 14], bN: [10, 14], cL: [-3, 4], cN: [3, 4], incl: 0, cap: 0, sy: 1, alt: 0, rot: 0 };

// ── drawing helpers ──
const el = (tag, attrs = {}, pare) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (pare) pare.append(e);
  return e;
};
const f1 = (n) => (Math.round(n * 10) / 10).toString();
// per-frame writes: touch the DOM only when the string changed (the idle boy rewrote ~800 attributes a second)
const at = (e, k, v) => {
  const c = e.__pj || (e.__pj = {});
  if (c[k] !== v) { c[k] = v; e.setAttribute(k, v); }
};

// ── wardrobe ──
export const OPCIONS_VESTIT = Object.freeze({
  pell: Object.freeze(["groc", "rosada", "torrada", "bruna", "fosca"]),
  cabell: Object.freeze(["punxes", "arrissat", "llis", "cua", "rapat", "afro", "monyo", "cresta"]),
  colorCabell: Object.freeze(["negre", "castany", "ros", "pelroig", "blau", "rosa", "lila", "verd", "platejat"]),
  barret: Object.freeze(["cap", "gorra", "corona", "bruixa", "flor", "casc", "pirata", "conill", "drac", "copa"]),
  ulleres: Object.freeze(["cap", "rodones", "estrelles", "antifac", "sol", "cors"]),
  estampat: Object.freeze(["llisa", "ratlles", "estrella", "cor", "llamp", "lluna", "flor", "nota"]),
  pantalo: Object.freeze(["curt", "llarg", "faldilla"]),
  colorPantalo: Object.freeze(["fosc", "texans", "vermell", "verd", "groc", "lila"]),
  sabates: Object.freeze(["tomaquet", "blaves", "grogues", "verdes", "daurades", "roses", "liles"]),
  complement: Object.freeze(["cap", "capa", "bufanda", "motxilla", "ales", "llacet"]),
  pigues: Object.freeze(["pigues", "galtes", "totes", "cap"]),
  celles: Object.freeze(["cap", "fines", "gruixudes"]),
});
export const VESTIT_PER_DEFECTE = Object.freeze(Object.fromEntries(Object.entries(OPCIONS_VESTIT).map(([k, v]) => [k, v[0]])));

/** Any value → a complete outfit made only of known ids (unknown or missing → default). */
export function normalitzaVestit(vestit) {
  const v = vestit && typeof vestit === "object" ? vestit : {};
  const r = {};
  for (const [k, ids] of Object.entries(OPCIONS_VESTIT)) r[k] = ids.includes(v[k]) ? v[k] : ids[0];
  return r;
}

const LINIA = "var(--linia, #2B2118)";
const PELL = "var(--pell, hsl(46 92% 74%))";
const CAB = "var(--cabell, #1E1712)";
const PIGUES = "var(--pigues, hsl(18 60% 52%))";
const CREMA = "hsl(42 70% 96% / .93)";
const traç = (w) => ({ stroke: LINIA, "stroke-width": w, "stroke-linejoin": "round", "stroke-linecap": "round" });
// null = the default: the CSS var is removed so paper.css (and dark mode) decide
const PELLS = { // [--pell, --pell-fosca, --pigues]: freckles darker than the skin so they stay readable
  groc: null,
  rosada: ["hsl(20 80% 85%)", "hsl(10 58% 72%)", "hsl(10 55% 56%)"],
  torrada: ["hsl(30 62% 68%)", "hsl(24 52% 54%)", "hsl(18 55% 40%)"],
  bruna: ["hsl(26 46% 50%)", "hsl(20 46% 38%)", "hsl(18 50% 28%)"],
  fosca: ["hsl(22 42% 34%)", "hsl(18 42% 24%)", "hsl(16 40% 17%)"],
};
const COLORS_CABELL = { negre: null, castany: "hsl(22 48% 30%)", ros: "hsl(44 82% 62%)", pelroig: "hsl(16 76% 46%)", blau: "hsl(212 72% 52%)",
  rosa: "hsl(330 68% 66%)", lila: "hsl(272 46% 58%)", verd: "hsl(150 48% 40%)", platejat: "hsl(210 12% 80%)" };
const COLORS_PANTALO = { fosc: null, texans: "hsl(214 46% 42%)", vermell: "hsl(356 60% 44%)", verd: "hsl(140 36% 34%)", groc: "hsl(44 78% 50%)",
  lila: "hsl(272 32% 46%)" };
const COLORS_SABATA = { tomaquet: null, blaves: "hsl(208 62% 48%)", grogues: "hsl(46 92% 58%)", verdes: "hsl(130 42% 40%)", daurades: "hsl(43 90% 54%)",
  roses: "hsl(335 70% 64%)", liles: "hsl(272 40% 52%)" };

function estrella(cx, cy, r, ri) {
  const p = [];
  for (let i = 0; i < 10; i++) {
    const a = (i * 36 - 90) * RAD, q = i % 2 ? ri : r;
    p.push(`${f1(cx + Math.cos(a) * q)} ${f1(cy + Math.sin(a) * q)}`);
  }
  return `M ${p.join(" L ")} Z`;
}

// spiky hair over a head of radius 15 centred at 0,0 (drawn facing right: the spikes lean back)
const CABELL = "M -15 1 C -17 -6 -16 -12 -12 -15 L -19 -19 L -9 -18.5 L -11 -26 L -3 -19.5 L -1 -28 L 3.5 -19.5 L 9 -25 L 9 -17 L 15 -18 L 13.5 -9 C 10 -12 3 -13 -3 -11 C -8 -9.5 -12 -5 -15 1 Z";
// Layers as [tag, attrs] lists, built into the rig with el() and into capSVG as markup (constants only).
const CABELLS = { // hair coordinates (head facing right, front = +x)
  punxes: [["path", { d: CABELL, fill: CAB, ...traç(1.5) }]],
  arrissat: [
    ["path", { d: "M -15 2 Q -20 -1 -17 -6 Q -21 -11 -16 -14 Q -17 -20 -11 -20 Q -9 -26 -3 -23 Q 1 -27 5 -22.5 Q 10 -25 11.5 -19 Q 17 -18 14.5 -12 Q 17 -8 13.5 -8 C 10 -11 3 -12 -3 -10.5 C -8 -9 -12 -4 -15 2 Z", fill: CAB, ...traç(1.5) }],
    ["path", { d: "M -13 -12.5 q 2 -2.2 4 0 M -4.5 -18 q 2 -2.2 4 0 M 5 -15.5 q 2 -2.2 4 0", fill: "none", ...traç(1) }],
  ],
  llis: [["path", { d: "M -16 5 C -18 -6 -13 -16.5 -1 -16.5 C 9.5 -16.5 15 -11.5 15 -5.5 L 12.5 -7.2 L 10.8 -5.2 L 8.6 -7.6 L 6.4 -5.6 L 4.4 -8.4 C -1 -8.8 -7 -6.5 -11 -1 L -12 5 Z", fill: CAB, ...traç(1.5) }]],
  cua: [
    ["path", { d: "M -13.5 -10 C -21 -12 -25.5 -4 -23 4.5 C -22 7.5 -19 8.5 -18 6 C -20 1 -19 -4.5 -14 -5.5 Z", fill: CAB, ...traç(1.5) }],
    ["path", { d: "M -15 1 C -17 -9 -10 -16.4 -1 -16.4 C 8.5 -16.4 14.3 -12 14.6 -6.5 C 10 -10 3 -11 -3 -10 C -8 -9 -12 -5 -15 1 Z", fill: CAB, ...traç(1.5) }],
    ["circle", { cx: -14.8, cy: -8, r: 2.2, fill: "var(--tomaquet, hsl(6 72% 54%))", ...traç(1.1) }],
  ],
  rapat: [["path", { d: "M -14.6 0.5 C -16.4 -9 -10 -15.6 -1 -15.6 C 8 -15.6 13.8 -11.5 14.2 -7 C 10 -9.6 3 -10.4 -3 -9.4 C -8 -8.4 -12 -5 -14.6 0.5 Z", fill: CAB, ...traç(1.5) }]],
  afro: [
    ["path", { d: "M -16 6 Q -24 3 -21 -4 Q -26 -11 -19.5 -16 Q -20 -24 -11.5 -24.5 Q -7 -31 0.5 -28 Q 8 -31 11.5 -24 Q 19 -23 17.5 -15.5 Q 21 -10.5 15.5 -7 C 10 -10.5 3 -11 -3 -9.6 C -8 -8.4 -12 -3 -16 6 Z", fill: CAB, ...traç(1.5) }],
    ["path", { d: "M -17 -9 q 2 -2.4 4.2 0 M -10 -20 q 2 -2.4 4.2 0 M 1 -23 q 2 -2.4 4.2 0 M 9 -17.5 q 2 -2.4 4.2 0 M -16 -1 q 1.8 -2.2 3.8 0", fill: "none", ...traç(1) }],
  ],
  monyo: [
    ["circle", { cx: -8.5, cy: -18.5, r: 6, fill: CAB, ...traç(1.5) }],
    ["path", { d: "M -15 1 C -17 -9 -10 -16.4 -1 -16.4 C 8.5 -16.4 14.3 -12 14.6 -6.5 C 10 -10 3 -11 -3 -10 C -8 -9 -12 -5 -15 1 Z", fill: CAB, ...traç(1.5) }],
    ["path", { d: "M -13.4 -14.6 Q -8.5 -12.6 -4.2 -15", fill: "none", stroke: "var(--tomaquet, hsl(6 72% 54%))", "stroke-width": 2.2, "stroke-linecap": "round" }],
  ],
  cresta: [
    ["path", { d: "M -14.6 0.5 C -16.4 -9 -10 -15.6 -1 -15.6 C 8 -15.6 13.8 -11.5 14.2 -7 C 10 -9.6 3 -10.4 -3 -9.4 C -8 -8.4 -12 -5 -14.6 0.5 Z", fill: CAB, ...traç(1.5) }],
    ["path", { d: "M -9 -13.5 L -12 -22 L -5 -17 L -4 -27 L 1 -17.5 L 4.5 -26 L 6.5 -16 L 12 -21 L 10.5 -12.5 Q 0 -16.5 -9 -13.5 Z", fill: CAB, ...traç(1.5) }],
  ],
};
// hats: head coordinates; the hair is clipped to this shape under a hat so spikes never poke through
// A dome (circle of radius r around the head, open below) instead of a flat cut: wide styles like the afro stay a
// rounded mass hugging the skull under the hat, never a flat black slab sticking out on both sides.
const cupula = (r, cy = -1) => `M -40 40 V ${cy} H ${-r} A ${r} ${r} 0 0 1 ${r} ${cy} H 40 V 40 Z`;
const CLIP_BARRET = {
  gorra: cupula(16.2),
  corona: cupula(17),
  bruixa: cupula(16.4),
  casc: "M -20.5 -1 a 20.5 20.5 0 1 0 41 0 a 20.5 20.5 0 1 0 -41 0 Z",
  pirata: cupula(16.2),
  drac: cupula(16.6),
  copa: cupula(16.6),
};
const BLAU_GORRA = "hsl(205 64% 48%)", LILA_BRUIXA = "hsl(272 34% 40%)", OR = "hsl(45 92% 56%)";
const VERMELL_PIRATA = "hsl(356 66% 50%)", VERD_DRAC = "hsl(150 46% 44%)", NEGRE_COPA = "hsl(250 18% 22%)", BLANC = "hsl(40 60% 97%)";
const BANDA_FLOR = "M -14.6 -2.5 Q -13.6 -16.6 1 -16.9 Q 13.2 -16.6 14.7 -5";
const BARRETS = {
  cap: [],
  gorra: [
    ["path", { d: "M -15.2 -5.5 C -16 -16 -8 -21 0.5 -21 C 9 -21 15.5 -16 15.6 -7 Q 0 -10.5 -15.2 -5.5 Z", fill: BLAU_GORRA, ...traç(1.5) }],
    ["path", { d: "M -4 -20.4 Q -2 -14 -4.5 -8.4 M 5 -20.4 Q 7.5 -14 7.8 -8.6", fill: "none", ...traç(0.9) }],
    ["circle", { cx: 0.5, cy: -21, r: 1.6, fill: BLAU_GORRA, ...traç(1.1) }],
  ],
  corona: [
    ["path", { d: "M -9.5 -13.5 L -11 -24.5 L -5.2 -18.6 L 0 -26.5 L 5.2 -18.6 L 11 -24.5 L 9.5 -13.5 Q 0 -15.5 -9.5 -13.5 Z", fill: OR, ...traç(1.4), transform: "rotate(-8)" }],
    ["path", { d: "M -9.8 -16.2 Q 0 -18.2 9.8 -16.2", fill: "none", ...traç(1), transform: "rotate(-8)" }],
    ...[[-11, -24.5], [0, -26.5], [11, -24.5]].map(([cx, cy]) => ["circle", { cx, cy, r: 1.3, fill: OR, ...traç(1), transform: "rotate(-8)" }]),
    ...[[-5.2, -15, "hsl(356 70% 52%)"], [0, -15.4, "hsl(205 72% 52%)"], [5.2, -15, "hsl(356 70% 52%)"]]
      .map(([cx, cy, fill]) => ["circle", { cx, cy, r: 1.25, fill, ...traç(0.8), transform: "rotate(-8)" }]),
  ],
  bruixa: [
    ["path", { d: "M -22 -11.5 Q 0 -18.5 23 -12.5 Q 1 -7.5 -22 -11.5 Z", fill: LILA_BRUIXA, ...traç(1.5) }],
    ["path", { d: "M -10.5 -14.5 C -8.5 -22 -8 -29 -13 -34.5 C -3.5 -31.5 4.5 -24 10.5 -15.5 Z", fill: LILA_BRUIXA, ...traç(1.5) }],
    ["path", { d: "M -10.4 -15.2 Q 0 -17.6 10.6 -16.4 L 10.2 -13.8 Q 0 -15.2 -10.8 -12.9 Z", fill: OR, ...traç(1.1) }],
    ["path", { d: estrella(-1.2, -23, 2.8, 1.2), fill: OR, ...traç(0.9) }],
  ],
  flor: [
    ["path", { d: BANDA_FLOR, fill: "none", stroke: LINIA, "stroke-width": 4.6, "stroke-linecap": "round" }],
    ["path", { d: BANDA_FLOR, fill: "none", stroke: "hsl(330 64% 62%)", "stroke-width": 2.6, "stroke-linecap": "round" }],
    ...[0, 72, 144, 216, 288].map((a) => ["circle", { cx: f1(8.5 + Math.cos((a - 90) * RAD) * 2.7), cy: f1(-14.5 + Math.sin((a - 90) * RAD) * 2.7), r: 2.4, fill: "hsl(40 80% 97%)", ...traç(1) }]),
    ["circle", { cx: 8.5, cy: -14.5, r: 1.8, fill: "hsl(45 95% 55%)", ...traç(0.9) }],
  ],
  casc: [
    ["circle", { cx: 0, cy: -1, r: 21.5, fill: "hsl(195 80% 88% / .24)", stroke: LINIA, "stroke-width": 1.5 }],
    ["path", { d: "M -14 -12 Q -8 -19.5 1 -20 M 13.5 5.5 Q 15.6 2 16 -2.5", fill: "none", stroke: "hsl(0 0% 100% / .8)", "stroke-width": 2.2, "stroke-linecap": "round" }],
    ["path", { d: "M -14 16 Q 0 22 14 16 L 13 20.5 Q 0 26 -13 20.5 Z", fill: "hsl(210 12% 74%)", ...traç(1.4) }],
  ],
  pirata: [
    ["path", { d: "M -15 -7 L -21.5 -11 L -20.5 -3.4 Z M -15 -4.6 L -20 0.6 L -16 1.6 Z", fill: VERMELL_PIRATA, ...traç(1.2) }],
    ["path", { d: "M -15.4 -3 C -16 -15 -8 -18 0.5 -18 C 9 -18 15.6 -13.5 15.7 -5 Q 0 -9.5 -15.4 -3 Z", fill: VERMELL_PIRATA, ...traç(1.5) }],
    ...[[-8, -11.5], [-1, -14.5], [6, -13], [11.5, -9], [-3.5, -9.2], [3.5, -9.8]].map(([cx, cy]) => ["circle", { cx, cy, r: 1.15, fill: BLANC }]),
  ],
  conill: [
    ...[[-6, -27, -14], [6, -28, 12]].flatMap(([cx, cy, a]) => [
      ["ellipse", { cx, cy, rx: 3.8, ry: 9.5, fill: BLANC, ...traç(1.4), transform: `rotate(${a} ${cx} ${cy + 8})` }],
      ["ellipse", { cx, cy: cy + 0.6, rx: 1.8, ry: 6.6, fill: "hsl(340 72% 80%)", transform: `rotate(${a} ${cx} ${cy + 8})` }]]),
    ["path", { d: BANDA_FLOR, fill: "none", stroke: LINIA, "stroke-width": 4.6, "stroke-linecap": "round" }],
    ["path", { d: BANDA_FLOR, fill: "none", stroke: BLANC, "stroke-width": 2.6, "stroke-linecap": "round" }],
  ],
  drac: [
    ["path", { d: "M -7.5 -13.6 Q -11 -22 -6 -27.5 Q -5.6 -20.5 -2 -14.8 Z", fill: VERD_DRAC, ...traç(1.4) }],
    ["path", { d: "M 4 -15 Q 6 -23.5 12.5 -26 Q 9.5 -19.6 9.8 -13 Z", fill: VERD_DRAC, ...traç(1.4) }],
    ["path", { d: "M -14.8 -4 Q -14.6 -12.5 -9 -14.4 L -2 -15.4 L 5 -15.4 L 11.5 -13.4 Q 15 -10.5 15.3 -6.5 Q 0 -11 -14.8 -4 Z", fill: VERD_DRAC, ...traç(1.4) }],
    ...[[-11, -9.5], [-4, -12], [3.5, -12.4], [10.5, -10]].map(([cx, cy]) => ["circle", { cx, cy, r: 1.1, fill: "hsl(48 90% 62%)" }]),
  ],
  copa: [
    ["path", { d: "M -10 -13.5 L -11 -31 Q 0 -33 11 -31 L 10 -13.5 Q 0 -15.5 -10 -13.5 Z", fill: NEGRE_COPA, ...traç(1.5) }],
    ["path", { d: "M -10.3 -17.5 Q 0 -19.5 10.3 -17.5 L 10.1 -14.8 Q 0 -16.8 -10.2 -14.8 Z", fill: VERMELL_PIRATA, ...traç(1) }],
    ["path", { d: "M -18 -12.6 Q 0 -16.6 18 -12.6 Q 0 -9.6 -18 -12.6 Z", fill: NEGRE_COPA, ...traç(1.5) }],
    ["path", { d: estrella(14, -28, 2.6, 1.1), fill: OR, ...traç(0.8) }],
  ],
};
// the cap's visor turns with the head: front view (a brim over the forehead) ↔ profile (pointing forward)
const VISERA_F = [-13, -7.5, 0, -2.5, 13, -7.5, 0, -5, -13, -7.5];
const VISERA_P = [9, -8.5, 20, -10, 24.5, -6.5, 17, -4.6, 9, -5.4];
const visera = (p) => {
  const n = VISERA_F.map((a, i) => f1(lerp(a, VISERA_P[i], p)));
  return `M ${n[0]} ${n[1]} Q ${n[2]} ${n[3]} ${n[4]} ${n[5]} Q ${n[6]} ${n[7]} ${n[8]} ${n[9]} Z`;
};
// glasses sit on the eyes (head coordinates); a lens is drawn centred at 0,0 and moved onto each eye
const LENTS = {
  rodones: { r: 3.8, forma: ["circle", { r: 3.8, fill: "hsl(200 70% 92% / .3)", ...traç(1.3) }] },
  estrelles: { r: 4.2, forma: ["path", { d: estrella(0, 0.3, 5.2, 2.7), fill: "hsl(330 85% 72% / .42)", ...traç(1.2) }] },
  sol: { r: 4.1, forma: ["path", { d: "M -4.1 -2.4 Q 0 -3.6 4.1 -2.4 Q 4.4 2.6 0 3.4 Q -4.4 2.6 -4.1 -2.4 Z", fill: "hsl(222 28% 16% / .9)", ...traç(1.3) }] },
  cors: { r: 4, forma: ["path", { d: "M 0 3.8 C -6 0.4 -5.4 -4.4 -2.3 -4.4 C -1 -4.4 0 -3.5 0 -2.4 C 0 -3.5 1 -4.4 2.3 -4.4 C 5.4 -4.4 6 0.4 0 3.8 Z", fill: "hsl(350 85% 66% / .5)", ...traç(1.2) }] },
};
const COLOR_ANTIFAC = "hsl(222 55% 32%)";
// eyebrows over each eye (eye coordinates), in the hair colour; rosy cheeks
const CELLES = { fines: { d: "M -2.6 -3.9 Q 0 -5.4 2.7 -4", w: 1.1 }, gruixudes: { d: "M -2.8 -3.8 Q 0 -5.6 2.9 -4", w: 2 } };
const GALTA = "hsl(350 82% 68% / .55)";
const NUSOS_ANTIFAC = ["path", { d: "M -14.6 -4.2 L -20.5 -7.5 L -19.4 -2.6 Z M -14.6 -1.6 L -19.6 1.8 L -15.8 2.8 Z", fill: COLOR_ANTIFAC, ...traç(1.1) }];
const antifac = (xs, dos) => {
  const forat = (x) => `M ${f1(x - 2.9)} -2.2 a 2.9 2.7 0 1 0 5.8 0 a 2.9 2.7 0 1 0 -5.8 0 Z`;
  return `M -13.6 -6.4 Q 0 -8.8 13.6 -6.4 Q 15.6 -3 14.9 0.6 Q 0 3 -14.9 0.6 Q -15.6 -3 -13.6 -6.4 Z ${dos ? forat(xs[0]) : ""} ${forat(xs[1])}`;
};
// torso coordinates (hips at 0,0)
const SAMARRETA = "M -7.5 -26.5 Q 0 -29.5 8 -26.5 Q 10.6 -16 10.4 -3.6 Q 0 -1.4 -10 -3.6 Q -10.4 -16 -7.5 -26.5 Z";
const ESTAMPATS = {
  llisa: [],
  ratlles: [-23.5, -18, -12.5, -7].map((y) => ["rect", { x: -12, y, width: 24, height: 2.5, fill: CREMA }]),
  estrella: [["path", { d: estrella(0.5, -15, 6, 2.6), fill: CREMA, ...traç(1.1) }]],
  cor: [["path", { d: "M 0.5 -9.6 C -6.5 -13.6 -6 -20.4 -2.2 -20.4 C -0.6 -20.4 0.5 -19 0.5 -17.8 C 0.5 -19 1.6 -20.4 3.2 -20.4 C 7 -20.4 7.5 -13.6 0.5 -9.6 Z", fill: CREMA, ...traç(1.1) }]],
  llamp: [["path", { d: "M 2.6 -23 L -4 -13.8 L 0.2 -13.8 L -2.2 -6.8 L 5.2 -16.6 L 1.2 -16.6 L 4 -23 Z", fill: CREMA, ...traç(1.1) }]],
  lluna: [["path", { d: "M 3 -22 A 7 7 0 1 0 3.4 -8.4 A 5.4 5.4 0 1 1 3 -22 Z", fill: "hsl(48 92% 70%)", ...traç(1.1) }]],
  flor: [...[0, 72, 144, 216, 288].map((a) => ["circle", { cx: f1(0.5 + Math.cos((a - 90) * RAD) * 3.6), cy: f1(-15 + Math.sin((a - 90) * RAD) * 3.6), r: 3, fill: CREMA, ...traç(1) }]),
    ["circle", { cx: 0.5, cy: -15, r: 2.2, fill: "hsl(45 95% 55%)", ...traç(0.9) }]],
  nota: [["path", { d: "M -2.6 -9.6 a 2.8 2.1 -20 1 0 5.4 -1.4 a 2.8 2.1 -20 1 0 -5.4 1.4 Z", fill: CREMA, ...traç(1.1) }],
    ["path", { d: "M 2.7 -10.6 L 2.7 -22 Q 7 -20 6.6 -15.8", fill: "none", stroke: LINIA, "stroke-width": 3.2, "stroke-linecap": "round", "stroke-linejoin": "round" }],
    ["path", { d: "M 2.7 -10.6 L 2.7 -22 Q 7 -20 6.6 -15.8", fill: "none", stroke: CREMA, "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }]],
};
const PANTALONS = {
  curt: "M -8.5 -6 L 9 -6 L 10.4 5.5 Q 5 7.2 1 4.4 Q -4 7.2 -9.6 5.5 Z",
  llarg: "M -8.5 -6 L 9 -6 L 10 4 Q 5 5.6 1 3.6 Q -4 5.6 -9.2 4 Z",
  faldilla: "M -8.5 -6 L 9 -6 L 13.5 7.5 Q 7 9.6 0.5 8 Q -6 9.6 -12.5 7.5 Z",
};
const COLOR_CAPA = "hsl(352 64% 46%)", COLOR_BUFANDA = "hsl(354 62% 50%)", COLOR_ALES = "hsl(186 70% 86% / .9)";
const ALA = "M -3 -25 C -14 -36 -26 -28 -21 -18 C -27 -13 -20 -4 -12 -10 C -12 -4 -5 -6 -4 -12 Z";
const COMPLEMENTS = { // behind the body (darrere) and over the T-shirt (davant); torso coordinates
  capa: {
    darrere: [["path", { d: "M -7.5 -27.5 Q 0 -29.5 8 -27.5 L 13.5 5.5 Q 7 7.5 0 6 Q -7 7.5 -13.5 5.5 Z", fill: COLOR_CAPA, ...traç(1.6) }],
      ["path", { d: "M -3 -25 Q -4.5 -10 -7 4.5 M 3.5 -25 Q 5 -10 7 4.5", fill: "none", stroke: "hsl(352 60% 34%)", "stroke-width": 1, "stroke-linecap": "round" }]],
    davant: [["circle", { cx: 0.4, cy: -26.8, r: 1.6, fill: OR, ...traç(1) }]],
  },
  motxilla: {
    darrere: [["path", { d: "M -7 -24 Q -7 -28.5 -2.5 -28.5 L 2.5 -28.5 Q 7 -28.5 7 -24 L 7 -9 Q 7 -6.5 4.5 -6.5 L -4.5 -6.5 Q -7 -6.5 -7 -9 Z", fill: "hsl(45 80% 52%)", ...traç(1.6) }],
      ["path", { d: "M -5 -15 L 5 -15 L 5 -9.5 Q 5 -8.5 4 -8.5 L -4 -8.5 Q -5 -8.5 -5 -9.5 Z", fill: "hsl(38 70% 42%)", ...traç(1.2) }]],
    davant: [["path", { d: "M -5.5 -27.5 Q -6.5 -18 -5 -9 M 5.5 -27.5 Q 6.5 -18 5 -9", fill: "none", stroke: LINIA, "stroke-width": 3.6, "stroke-linecap": "round" }],
      ["path", { d: "M -5.5 -27.5 Q -6.5 -18 -5 -9 M 5.5 -27.5 Q 6.5 -18 5 -9", fill: "none", stroke: "hsl(38 70% 40%)", "stroke-width": 2.1, "stroke-linecap": "round" }]],
  },
  ales: { // a pair of wings behind the shoulders (fairy, bird or dragon): they flap with the cape's spring
    darrere: [["path", { d: ALA, fill: COLOR_ALES, ...traç(1.4) }], ["path", { d: ALA, fill: COLOR_ALES, ...traç(1.4), transform: "scale(-1 1)" }],
      ["path", { d: "M -5 -22 Q -14 -26 -18 -19 M 5 -22 Q 14 -26 18 -19", fill: "none", stroke: "hsl(190 50% 60%)", "stroke-width": 1, "stroke-linecap": "round" }]],
    davant: [],
  },
  llacet: {
    darrere: [],
    davant: [["path", { d: "M 0.4 -26.4 L -5.4 -29.4 L -5.4 -23.6 Z M 0.4 -26.4 L 6.2 -29.4 L 6.2 -23.6 Z", fill: VERMELL_PIRATA, ...traç(1.2) }],
      ["circle", { cx: 0.4, cy: -26.4, r: 1.6, fill: VERMELL_PIRATA, ...traç(1) }]],
  },
  bufanda: {
    darrere: [],
    cua: [["path", { d: "M -2.2 0 L 2.2 0 L 2.8 10.5 L -2.6 11 Z", fill: COLOR_BUFANDA, ...traç(1.3) }],
      ["path", { d: "M -2.4 5 L 2.6 4.8", fill: "none", stroke: CREMA, "stroke-width": 1.1 }],
      ["path", { d: "M -2 11 L -2.2 13 M 0 10.8 L 0 12.8 M 2 10.6 L 2.2 12.6", fill: "none", ...traç(0.9) }]],
    davant: [["path", { d: "M -9 -27.8 Q 0 -24.6 9.4 -27.8 L 10 -23.2 Q 0 -20 -9.6 -23.2 Z", fill: COLOR_BUFANDA, ...traç(1.4) }],
      ["path", { d: "M -9.3 -25.5 Q 0 -22.3 9.7 -25.5", fill: "none", stroke: CREMA, "stroke-width": 1.1 }]],
  },
};

const dibuixa = (llista, pare) => llista.map(([t, a]) => el(t, a, pare));
const marcatge = (llista) => llista.map(([t, a]) => `<${t} ${Object.entries(a).map(([k, v]) => `${k}="${v}"`).join(" ")}/>`).join("");
let numCaps = 0;

/** The head alone (header avatar, settings chips), as an SVG string: fixed markup built only from known ids. */
export function capSVG(avatar = ajust("avatar") || "taronja", vestit = ajust("vestit")) {
  const c = Object.hasOwn(AVATARS, avatar) ? AVATARS[avatar] : AVATARS.taronja;
  const v = normalitzaVestit(vestit);
  const vars = [`--samarreta:${c.samarreta}`];
  const p = PELLS[v.pell];
  if (p) vars.push(`--pell:${p[0]}`, `--pell-fosca:${p[1]}`, `--pigues:${p[2]}`);
  if (COLORS_CABELL[v.colorCabell]) vars.push(`--cabell:${COLORS_CABELL[v.colorCabell]}`);
  let defs = "", retall = "";
  if (CLIP_BARRET[v.barret]) {
    const id = `pj-cap-pel-${++numCaps}`;
    defs = `<defs><clipPath id="${id}"><path d="${CLIP_BARRET[v.barret]}"/></clipPath></defs>`;
    retall = ` clip-path="url(#${id})"`;
  }
  const ullX = [-5.6, 5.6];
  let ulleres = "";
  if (v.ulleres === "antifac") {
    ulleres = marcatge([NUSOS_ANTIFAC, ["path", { d: antifac(ullX, true), fill: COLOR_ANTIFAC, "fill-rule": "evenodd", ...traç(1.2) }]]);
  } else if (LENTS[v.ulleres]) {
    const { r, forma } = LENTS[v.ulleres];
    ulleres = ullX.map((x) => `<g transform="translate(${x} -1.8)">${marcatge([forma])}</g>`).join("") + marcatge([
      ["path", { d: `M ${f1(ullX[0] + r)} -2.2 Q 0 -3.4 ${f1(ullX[1] - r)} -2.2 M ${f1(ullX[0] - r)} -2 L -14.6 -2.6 M ${f1(ullX[1] + r)} -2 L 14.6 -2.6`, fill: "none", ...traç(1.2) }]]);
  }
  const barret = v.barret === "gorra" ? marcatge([...BARRETS.gorra, ["path", { d: visera(0), fill: "hsl(205 60% 36%)", ...traç(1.4) }]]) : marcatge(BARRETS[v.barret]);
  const capa = v.complement === "capa" ? marcatge([["path", { d: "M -25 18 Q -24 2 -10 3 L 10 3 Q 24 2 25 18 Z", fill: COLOR_CAPA, ...traç(2) }]])
    : v.complement === "ales" ? marcatge([["path", { d: "M -8 8 C -20 -4 -27 6 -23 14 L -12 12 Z M 8 8 C 20 -4 27 6 23 14 L 12 12 Z", fill: COLOR_ALES, ...traç(1.6) }]]) : "";
  const sobre = v.complement === "bufanda"
    ? marcatge([["path", { d: "M -11 5 Q 0 9.5 11 5 L 11.5 9.5 Q 0 14 -11.5 9.5 Z", fill: COLOR_BUFANDA, ...traç(1.8) }]])
    : v.complement === "motxilla" ? marcatge(COMPLEMENTS.motxilla.davant.map(([t, a]) => [t, { ...a, d: "M -9 8 L -9.5 18 M 9 8 L 9.5 18" }]))
    : v.complement === "llacet" ? marcatge([["path", { d: "M 0 7.5 L -7 4 L -7 11 Z M 0 7.5 L 7 4 L 7 11 Z", fill: VERMELL_PIRATA, ...traç(1.6) }], ["circle", { cx: 0, cy: 7.5, r: 2, fill: VERMELL_PIRATA, ...traç(1.3) }]]) : "";
  return `<svg viewBox="-25 -36 50 54" aria-hidden="true" style="${vars.join(";")}">${defs}${capa}
  <path d="M -22 18 Q -20 4 0 4 Q 20 4 22 18 Z" fill="${c.samarreta}" stroke="${LINIA}" stroke-width="2"/>${sobre}
  <g transform="translate(0 -10)">
  <circle cx="0" cy="0" r="15" fill="${PELL}" stroke="${LINIA}" stroke-width="2"/>
  <g${retall}>${marcatge(CABELLS[v.cabell])}</g>
  <circle cx="-15.5" cy="1" r="3.6" fill="${PELL}" stroke="${LINIA}" stroke-width="1.8"/>
  <circle cx="15.5" cy="1" r="3.6" fill="${PELL}" stroke="${LINIA}" stroke-width="1.8"/>
  <path d="M -8 -1 q 2.4 -3 4.8 0 M 3.2 -1 q 2.4 -3 4.8 0" fill="none" stroke="${LINIA}" stroke-width="1.9" stroke-linecap="round"/>
  <path d="M -5 6 q 5 4.8 10 0" fill="none" stroke="${LINIA}" stroke-width="1.9" stroke-linecap="round"/>
  ${v.pigues === "galtes" || v.pigues === "totes" ? `<g fill="${GALTA}"><ellipse cx="-10" cy="5.4" rx="3" ry="1.9"/><ellipse cx="10.5" cy="5.4" rx="3" ry="1.9"/></g>` : ""}
  ${v.pigues === "pigues" || v.pigues === "totes" ? `<g fill="${PIGUES}"><circle cx="-9" cy="4.5" r=".9"/><circle cx="-11" cy="6" r=".9"/><circle cx="9.5" cy="4.5" r=".9"/><circle cx="11.5" cy="6" r=".9"/></g>` : ""}
  ${CELLES[v.celles] ? `<path d="M -8.4 -5.2 Q -5.6 -7 -2.8 -5.4 M 2.8 -5.4 Q 5.6 -7 8.4 -5.2" fill="none" stroke="${CAB}" stroke-width="${CELLES[v.celles].w + 0.4}" stroke-linecap="round"/>` : ""}
  ${ulleres}${barret}
  </g>
</svg>`;
}

const tots = new Set();
// while he is played with he is drawn on this layer over the whole page (no container clips or covers him)
let capaJoc = null;
function capaDalt() {
  if (!capaJoc || !capaJoc.isConnected) {
    capaJoc = document.createElement("div");
    capaJoc.className = "personatge-capa";
    capaJoc.setAttribute("aria-hidden", "true");
    document.body.append(capaJoc);
  }
  return capaJoc;
}
let numFiltres = 0;
let rellotge = null, darrer = 0;
let manual = false;
function bucle(ara) {
  rellotge = null;
  if (document.hidden || manual) return;
  const dt = Math.min(0.05, (ara - (darrer || ara)) / 1000);
  darrer = ara;
  let actius = 0;
  for (const p of tots) if (!p.pausat) { p._avanca(dt); actius++; }
  if (actius) rellotge = requestAnimationFrame(bucle);
}
const hiHaActius = () => { for (const p of tots) if (!p.pausat) return true; return false; };
// darrer = 0: the first frame after a (re)start steps dt 0, so nothing jumps after a pause
const engega = () => { if (!rellotge && hiHaActius() && !document.hidden) { darrer = 0; rellotge = requestAnimationFrame(bucle); } };
document.addEventListener("visibilitychange", engega);

/** Review pages and screenshot scripts only: stop the clock and step it by hand (frame-exact filmstrips). */
export const rellotgeDeProves = {
  atura() { manual = true; },
  segueix() { manual = false; engega(); },
  async avanca(ms) {
    for (let t = 0; t < ms; t += 16) {
      for (const p of tots) if (!p.pausat) p._avanca(0.016);
      await new Promise((r) => setTimeout(r, 0));
    }
  },
};

class Personatge {
  constructor(contenidor, { mida = 140, mirant = "front", x = 0, y = 0, avatar, vestit, pausaFora = false, joc = true } = {}) {
    this.pare = contenidor;
    this.avatar = avatar;
    // no explicit look → the child's settings, live
    this.segueixAjustos = avatar == null && vestit == null;
    if (getComputedStyle(contenidor).position === "static") contenidor.style.position = "relative";
    this.mida = mida;
    this.x = x;
    this.y = y;
    this.escala = 1;
    this.opacitat = 1;
    this.t = 0;
    this.rnd = llavor(7);
    this.feines = []; // per-frame callbacks of running actions
    this.cua = Promise.resolve();
    this.gir = new Molla(mirant === "dreta" ? 1 : mirant === "esquerra" ? -1 : 0, 3.2, 0.62);
    // Which side the drawing faces. It changes only past a clear turn: a spring settling on "front" overshoots
    // around 0, and flipping on every sign change mirrored the face back and forth while standing still.
    this.costat = mirant === "esquerra" ? -1 : 1;
    this.m = {};
    for (const k of ["incl", "cap", "sy", "alt", "rot"]) this.m[k] = new Molla(REPOS[k], 4, 0.45);
    this.m.sy.freq = 3.4; this.m.sy.zeta = 0.32; // squash rebounds (overshoot)
    this.m.cap.freq = 2.6; this.m.cap.zeta = 0.5; // the head trails the body
    this.m.rot.freq = 6; this.m.rot.zeta = 0.9;
    for (const k of ["bL", "bN", "cL", "cN"]) this.m[k] = [new Molla(REPOS[k][0], 4.2, 0.5), new Molla(REPOS[k][1], 4.2, 0.5)];
    this.cabell = new Molla(0, 2.2, 0.3); // hair tufts follow the head
    this.voleiana = new Molla(0, 1.8, 0.35); // cape and scarf tail trail behind (degrees, + = backwards)
    this.girQueda = null;
    this.mirada = { x: new Molla(0, 6, 0.8), y: new Molla(0, 6, 0.8) };
    this.parpella = 0; // 0 open … 1 closed
    this.properParpelleig = 1.5;
    this.properaOllada = 5;
    this.cara = "neutre"; // neutre | content | sorpres
    this.objecte = null;
    this.pols = [];
    this.bal = new Molla(0, 1.4, 0.16); // pendulum swing while held (degrees around the neck)
    this.joc = { fase: null, dx: 0, alt: 0, t: 0, tocs: [], iFrase: 0, iEmote: 0 };
    this.repos();
    this._construeix();
    if (joc) this._muntaJoc();
    this.vesteix(vestit ?? (this.segueixAjustos ? ajust("vestit") : undefined));
    this.mesura(mida);
    if (this.segueixAjustos) {
      this.deixaDEscoltar = escolta((a) => { this.aplicaAvatar(a.avatar); this.vesteix(a.vestit); });
    }
    this._pausaMa = false;
    this._fora = false;
    if (pausaFora && typeof IntersectionObserver === "function") {
      this.observador = new IntersectionObserver((entrades) => {
        this._fora = !entrades[entrades.length - 1].isIntersecting;
        if (!this.pausat && !manual) engega();
      });
      this.observador.observe(contenidor);
    }
    tots.add(this);
    if (!manual) engega();
  }

  get pausat() { return this._pausaMa || this._fora; }

  /** Stop (or resume) stepping and painting this character; the others keep moving. */
  pausa(si = true) {
    this._pausaMa = !!si;
    if (!this.pausat && !manual) engega();
    return this;
  }

  // ── build the SVG once; every frame only rewrites a few attributes ──
  _construeix() {
    const arrel = this.arrel = document.createElement("div");
    arrel.className = "personatge";
    arrel.setAttribute("aria-hidden", "true");
    const svg = this.svg = el("svg", { viewBox: `${VB.x} ${VB.y} ${VB.w} ${VB.h}` });
    this.aplicaAvatar(this.avatar || ajust("avatar"));
    this.ombra = el("ellipse", { cx: 0, cy: 1, rx: 17, ry: 3.2, fill: "var(--ombra-personatge, hsl(28 45% 30% / .28))" }, svg);
    this.grupPols = el("g", { fill: "var(--pols, hsl(36 40% 72% / .8))" }, svg);
    // Drawn on paper: the ink line wobbles a little (static, like a hand-inked drawing) and the fills carry the
    // paper's grain. Built once per character; the turbulence never changes, so nothing «boils».
    const id = `pj-paper-${++numFiltres}`;
    const defs = el("defs", {}, svg);
    const filtre = el("filter", { id, x: "-8%", y: "-6%", width: "116%", height: "112%", "color-interpolation-filters": "sRGB" }, defs);
    // clips of the wardrobe: the print stays on the T-shirt, the hair under a hat
    el("path", { d: SAMARRETA }, el("clipPath", { id: `${id}-sam` }, defs));
    this.retallPel = el("path", { d: CLIP_BARRET.casc }, el("clipPath", { id: `${id}-pel` }, defs));
    this.idRetallPel = `url(#${id}-pel)`;
    el("feTurbulence", { type: "fractalNoise", baseFrequency: "0.3", numOctaves: "2", seed: "4", result: "ona" }, filtre);
    el("feDisplacementMap", { in: "SourceGraphic", in2: "ona", scale: "0.7", xChannelSelector: "R", yChannelSelector: "G", result: "traç" }, filtre);
    el("feTurbulence", { type: "fractalNoise", baseFrequency: "1.3 0.7", numOctaves: "2", seed: "11", result: "fibra" }, filtre);
    el("feColorMatrix", { in: "fibra", type: "matrix", values: "0 0 0 0 0.17  0 0 0 0 0.11  0 0 0 0 0.05  0.55 0 0 0 -0.3", result: "gra" }, filtre);
    el("feComposite", { in: "gra", in2: "traç", operator: "in", result: "graDins" }, filtre);
    const fusio = el("feMerge", {}, filtre);
    el("feMergeNode", { in: "traç" }, fusio);
    el("feMergeNode", { in: "graDins" }, fusio);
    const cos = this.cos = el("g", { filter: `url(#${id})` }, svg);
    const linia = "var(--linia, #2B2118)";
    const membre = (pare, color, gruix) => {
      const g = el("g", {}, pare);
      return {
        g,
        vora: el("path", { fill: "none", stroke: linia, "stroke-width": gruix + 3, "stroke-linecap": "round", "stroke-linejoin": "round" }, g),
        contorns: el("g", {}, g), // outlines of the sleeve, hand and shoe: under every fill, so the limb reads as one piece
        ple: el("path", { fill: "none", stroke: color, "stroke-width": gruix, "stroke-linecap": "round", "stroke-linejoin": "round" }, g),
      };
    };
    // a limb's extra piece: its outline goes under the limb's fill, its fill over it
    const peça = (d, tag, attrsVora, attrsPle) => {
      const vora = el(tag, attrsVora, d.contorns);
      const ple = el(tag, attrsPle, d.g);
      return { vora, ple, set(k, v) { at(vora, k, v); at(ple, k, v); } };
    };
    const pell = "var(--pell, hsl(46 92% 74%))";
    this.d = {};
    this.darrere = el("g", {}, cos); // cape, backpack: behind every limb
    const braçPeces = (d, maniga) => {
      d.maniga = peça(d, "path", { fill: "none", stroke: linia, "stroke-width": 11.6, "stroke-linecap": "round" },
        { fill: "none", stroke: maniga, "stroke-width": 8.8, "stroke-linecap": "round" });
      d.ma = peça(d, "circle", { r: 5.5, fill: linia }, { r: 4, fill: pell });
    };
    const sabata = (d) => peça(d, "path", { fill: linia, stroke: linia, "stroke-width": 3.2, "stroke-linejoin": "round" },
      { fill: "var(--sabata, var(--tomaquet))" });
    this.d.bL = membre(cos, pell, 5.4);
    braçPeces(this.d.bL, "var(--samarreta-fosc)");
    this.d.cL = membre(cos, pell, 6);
    this.d.cL.sabata = sabata(this.d.cL);
    this.d.cN = membre(cos, pell, 6);
    this.d.cN.sabata = sabata(this.d.cN);
    // torso: shorts + T-shirt, drawn around the hips (0,0) and rotated by the lean
    const tors = this.tors = el("g", {}, cos);
    this.pantalo = el("path", { d: PANTALONS.curt, fill: "var(--pantalo, #2A2420)", stroke: linia, "stroke-width": 1.6, "stroke-linejoin": "round" }, tors);
    this.samarreta = el("path", { d: SAMARRETA, fill: "var(--samarreta)", stroke: linia, "stroke-width": 1.7, "stroke-linejoin": "round" }, tors);
    this.estampat = el("g", {}, tors); // print, clipped to the T-shirt, then the T-shirt's outline again over it
    el("path", { d: "M -3 -27.6 Q 0.6 -24.4 4 -27.6", fill: "none", stroke: linia, "stroke-width": 1.4, "stroke-linecap": "round" }, tors);
    this.davant = el("g", {}, tors); // straps, scarf, cape clasp
    this.idRetallSam = `url(#${id}-sam)`;
    // head
    const cap = this.cap = el("g", {}, cos);
    this.orellaDarrere = el("circle", { r: 3.6, fill: pell, stroke: linia, "stroke-width": 1.6 }, cap);
    el("circle", { cx: 0, cy: 0, r: 15, fill: pell, stroke: linia, "stroke-width": 1.8 }, cap);
    this.vermell = el("ellipse", { cx: 0, cy: 3, rx: 12, ry: 9, fill: "hsl(356 85% 56%)", opacity: 0 }, cap); // cross: red face
    this.pigues = el("g", {}, cap);
    this.pigues2 = el("g", {}, cap);
    this.punts = [], this.galtes = []; // freckles and rosy cheeks share the cheek groups that follow the turn
    for (const g of [this.pigues, this.pigues2]) {
      this.galtes.push(el("ellipse", { cx: -0.6, cy: 1.6, rx: 2.9, ry: 1.8, fill: GALTA, display: "none" }, g));
      const pu = el("g", { fill: PIGUES }, g);
      for (const [px, py] of [[0, 0], [-2.2, 1.4], [0.4, 2.6]]) el("circle", { cx: px, cy: py, r: 0.85 }, pu);
      this.punts.push(pu);
    }
    this.orella = el("g", {}, cap);
    el("ellipse", { rx: 3.3, ry: 4.3, fill: "var(--pell-fosca, hsl(36 80% 62%))", stroke: linia, "stroke-width": 1.5 }, this.orella);
    el("path", { d: "M 1 -1.8 Q -1.4 -1 -0.6 1.6", fill: "none", stroke: linia, "stroke-width": 1.1, "stroke-linecap": "round" }, this.orella);
    this.nas = el("path", { fill: "none", stroke: linia, "stroke-width": 1.5, "stroke-linecap": "round" }, cap);
    this.ulls = [0, 1].map((k) => {
      const g = el("g", {}, cap);
      const obert = el("g", {}, g);
      const blanc = null;
      const nina = el("ellipse", { rx: 1.75, ry: 2.3, fill: linia }, obert);
      const brill = el("circle", { r: 0.6, fill: "#FFFDF6" }, obert);
      const feliç = el("path", { d: "M -2.4 0.8 Q 0 -2.6 2.4 0.8", fill: "none", stroke: linia, "stroke-width": 1.8, "stroke-linecap": "round" }, g);
      const cella = el("path", { fill: "none", stroke: CAB, "stroke-linecap": "round", display: "none" }, g);
      const espiral = el("path", { d: "M 0 0 a 0.7 0.7 0 1 1 1.4 0 a 1.4 1.4 0 1 1 -2.8 0 a 2.1 2.1 0 1 1 4.2 0", fill: "none",
        stroke: linia, "stroke-width": 0.9, "stroke-linecap": "round", opacity: 0 }, g);
      const enfadat = el("path", { d: k ? "M -2.6 -4 L 2.8 -6.2" : "M -2.8 -6.2 L 2.6 -4", fill: "none", stroke: linia,
        "stroke-width": 1.7, "stroke-linecap": "round", opacity: 0 }, g);
      return { g, obert, blanc, nina, brill, feliç, cella, espiral, enfadat };
    });
    this.boca = el("path", { fill: "none", stroke: linia, "stroke-width": 1.7, "stroke-linecap": "round", "stroke-linejoin": "round" }, cap);
    this.pelRetall = el("g", {}, cap); // not transformed: the clip stays on the head while the hair swings
    this.pel = el("g", {}, this.pelRetall);
    this.ulleresG = el("g", {}, cap);
    this.barretG = el("g", {}, cap);
    this.estrelles = el("g", { opacity: 0, fill: OR, stroke: linia, "stroke-width": 0.7, "stroke-linejoin": "round" }, cap);
    for (let i = 0; i < 3; i++) el("path", { d: estrella(0, 0, 3.4, 1.5) }, this.estrelles);
    // near arm last (over the body) and the object it holds
    this.d.bN = membre(cos, pell, 5.4);
    braçPeces(this.d.bN, "var(--samarreta)");
    this.maObjecte = el("g", {}, cos);
    arrel.append(svg);
    this.pare.append(arrel);
  }

  aplicaAvatar(nom) {
    const c = AVATARS[nom] || AVATARS.taronja;
    this.svg.style.setProperty("--samarreta", c.samarreta);
    this.svg.style.setProperty("--samarreta-fosc", c.fosc);
  }

  /** Dress him: an outfit object (missing/unknown keys = default). Only the parts that changed are redrawn. */
  vesteix(vestit) {
    const v = normalitzaVestit(vestit);
    const ant = this.vestit || {};
    this.vestit = v;
    const st = this.svg.style;
    const color = (nom, c) => { if (c) st.setProperty(nom, c); else st.removeProperty(nom); };
    if (v.pell !== ant.pell) {
      const p = PELLS[v.pell] || [];
      color("--pell", p[0]); color("--pell-fosca", p[1]); color("--pigues", p[2]);
    }
    if (v.colorCabell !== ant.colorCabell) color("--cabell", COLORS_CABELL[v.colorCabell]);
    if (v.pigues !== ant.pigues) {
      const punts = v.pigues === "pigues" || v.pigues === "totes", galtes = v.pigues === "galtes" || v.pigues === "totes";
      for (const g of this.punts) g.setAttribute("display", punts ? "inline" : "none");
      for (const g of this.galtes) g.setAttribute("display", galtes ? "inline" : "none");
    }
    if (v.celles !== ant.celles) {
      this.ulls.forEach((u, k) => {
        const c = CELLES[v.celles];
        if (!c) return u.cella.setAttribute("display", "none");
        u.cella.setAttribute("display", "inline");
        u.cella.setAttribute("d", c.d);
        u.cella.setAttribute("stroke-width", c.w);
      });
    }
    if (v.colorPantalo !== ant.colorPantalo) color("--pantalo", COLORS_PANTALO[v.colorPantalo]);
    if (v.sabates !== ant.sabates) color("--sabata", COLORS_SABATA[v.sabates]);
    if (v.cabell !== ant.cabell) {
      this.pel.replaceChildren();
      dibuixa(CABELLS[v.cabell], this.pel);
    }
    if (v.barret !== ant.barret) {
      this.barretG.replaceChildren();
      dibuixa(BARRETS[v.barret], this.barretG);
      this.visera = v.barret === "gorra" ? el("path", { d: visera(0), fill: "hsl(205 60% 36%)", ...traç(1.4) }, this.barretG) : null;
      if (CLIP_BARRET[v.barret]) {
        this.retallPel.setAttribute("d", CLIP_BARRET[v.barret]);
        this.pelRetall.setAttribute("clip-path", this.idRetallPel);
      } else this.pelRetall.removeAttribute("clip-path");
    }
    if (v.ulleres !== ant.ulleres) {
      const g = this.ulleresG;
      g.replaceChildren();
      this.lents = this.pont = this.patilles = this.antifac = null;
      if (v.ulleres === "antifac") {
        dibuixa([NUSOS_ANTIFAC], g);
        this.antifac = el("path", { fill: COLOR_ANTIFAC, "fill-rule": "evenodd", ...traç(1.2) }, g);
      } else if (LENTS[v.ulleres]) {
        const { r, forma } = LENTS[v.ulleres];
        this.radiLent = r;
        const fil = { fill: "none", ...traç(1.2) };
        this.patilles = [el("path", fil, g), el("path", fil, g)];
        this.pont = el("path", fil, g);
        this.lents = [0, 1].map(() => dibuixa([forma], g)[0]);
      }
    }
    if (v.estampat !== ant.estampat) {
      const g = this.estampat;
      g.replaceChildren();
      this.estampatDins = null;
      if (ESTAMPATS[v.estampat].length) {
        this.estampatDins = el("g", {}, el("g", { "clip-path": this.idRetallSam }, g));
        dibuixa(ESTAMPATS[v.estampat], this.estampatDins);
        el("path", { d: SAMARRETA, fill: "none", stroke: LINIA, "stroke-width": 1.7, "stroke-linejoin": "round" }, g);
      }
    }
    if (v.pantalo !== ant.pantalo) {
      this.pantalo.setAttribute("d", PANTALONS[v.pantalo]);
      const llarg = v.pantalo === "llarg"; // long trousers: the whole leg takes the trousers' colour
      for (const d of [this.d.cL, this.d.cN]) {
        d.ple.setAttribute("stroke", llarg ? "var(--pantalo, #2A2420)" : PELL);
        d.ple.setAttribute("stroke-width", llarg ? 7 : 6);
        d.vora.setAttribute("stroke-width", llarg ? 10 : 9);
      }
    }
    if (v.complement !== ant.complement) {
      this.darrere.replaceChildren();
      this.davant.replaceChildren();
      this.capa = this.motxilla = this.tirants = this.cuaBufanda = null;
      const c = COMPLEMENTS[v.complement];
      if (c) {
        const g = el("g", {}, this.darrere);
        dibuixa(c.darrere, g);
        if (v.complement === "capa" || v.complement === "ales") this.capa = g; else this.motxilla = g;
        if (c.cua) dibuixa(c.cua, this.cuaBufanda = el("g", {}, this.davant));
        const d = el("g", {}, this.davant);
        dibuixa(c.davant, d);
        if (v.complement === "motxilla") this.tirants = d;
      }
    }
    if (this.w) this._pinta(); // after the first mesura; also repaints a paused character
    return this;
  }

  /** Size in px (height of the drawing). Pages call it on resize. */
  mesura(mida) {
    this.mida = mida;
    const h = mida, w = (mida * VB.w) / VB.h;
    this.svg.setAttribute("width", f1(w));
    this.svg.setAttribute("height", f1(h));
    this.w = w;
    this._posa();
  }

  _posa() {
    const peus = (-VB.y / VB.h) * this.mida; // px from the top of the svg to the feet
    const e = this._estil || (this._estil = {});
    const posa = (k, v) => { if (e[k] !== v) { e[k] = v; this.arrel.style[k] = v; } };
    let ox = 0, oy = 0;
    if (this._dalt) { // on the top layer: same place on screen as inside the container
      const cr = this.pare.getBoundingClientRect();
      ox = cr.left; oy = cr.bottom - capaJoc.clientHeight;
    }
    posa("transform", `translate3d(${f1(ox + this.x + this.joc.dx - this.w / 2)}px, ${f1(oy - this.y + (this.mida - peus))}px, 0) scale(${this.escala.toFixed(3)})`);
    posa("transformOrigin", `50% ${f1(peus)}px`);
    posa("opacity", this.opacitat.toFixed(3));
  }

  // ── the clock ──
  _avanca(dt) {
    // inline custom property set by tema.js: no style recalculation every frame (was getComputedStyle)
    const v = Number(document.documentElement.style.getPropertyValue("--velocitat")) || 1;
    let resta = dt * v;
    const tela = this.capa || this.cuaBufanda;
    const quiet = tela && this._quiet();
    while (resta > 1e-6) {
      const h = Math.min(PAS, resta);
      resta -= h;
      this.t += h;
      const x0 = this.x;
      for (const f of [...this.feines]) f(h);
      if (this.joc.fase) this._pasJoc(h);
      this.bal.pas(h);
      const vx = (this.x - x0) / h;
      this._vida(h);
      this.gir.pas(h);
      for (const k of ["incl", "cap", "sy", "alt", "rot"]) this.m[k].pas(h);
      for (const k of ["bL", "bN", "cL", "cN"]) { this.m[k][0].pas(h); this.m[k][1].pas(h); }
      const capV = this.m.cap.v + this.m.incl.v + this.m.alt.v * 2;
      this.cabell.obj = clamp(-capV * 0.035, -5, 5); // a small sway: the hair stays on the head
      this.cabell.pas(h);
      if (tela) { // cloth trails the speed, the lean and the fall of a jump
        if (quiet) this.voleiana.salta(0);
        else {
          this.voleiana.obj = clamp(Math.abs(vx) / this.mida * 16 + Math.max(0, this.m.incl.x) * 0.6 - this.m.alt.v * 0.08, -8, 60);
          this.voleiana.pas(h);
        }
      }
      this.mirada.x.pas(h); this.mirada.y.pas(h);
      for (const p of this.pols) { p.t += h; p.x += p.vx * h; p.y += p.vy * h; p.vy += 18 * h; }
    }
    this.pols = this.pols.filter((p) => p.t < p.vida);
    this._pinta();
  }

  // idle life: breathing, blinks every 2-5 s (sometimes double), an occasional glance
  _vida(h) {
    this.properParpelleig -= h;
    if (this.properParpelleig <= 0) {
      this.parpelleig = 0.16;
      this.properParpelleig = 2 + this.rnd() * 3;
      if (this.rnd() < 0.2) this.properParpelleig = 0.28;
    }
    if (this.parpelleig > 0) {
      this.parpelleig -= h;
      this.parpella = Math.sin(clamp(1 - this.parpelleig / 0.16, 0, 1) * Math.PI);
    } else this.parpella = 0;
    if (this.objectiuMirada) return;
    this.properaOllada -= h;
    if (this.properaOllada <= 0) {
      const costat = this.rnd() < 0.5 ? -1 : 1;
      this.mirada.x.obj = costat * 0.9;
      this.mirada.y.obj = this.rnd() * 0.6 - 0.3;
      this.tornaOllada = 1.1;
      this.properaOllada = 6 + this.rnd() * 5;
    }
    if (this.tornaOllada > 0) {
      this.tornaOllada -= h;
      if (this.tornaOllada <= 0) { this.mirada.x.obj = 0; this.mirada.y.obj = 0; }
    }
  }

  _pinta() {
    const g = clamp(this.gir.x, -1, 1);
    if (g > 0.12) this.costat = 1; else if (g < -0.12) this.costat = -1;
    const s = this.costat;
    const perfil = Math.abs(g); // 0 front … 1 profile
    const m = this.m;
    const respira = 1 + Math.sin(this.t * 2 * Math.PI * 0.3) * 0.012;
    const sy = clamp(m.sy.x, 0.62, 1.4) * respira;
    const sx = 1 / Math.sqrt(sy);
    at(this.cos, "transform", `translate(0 ${f1(-m.alt.x)}) rotate(${f1(this.bal.x)} 0 -66) scale(${(s * sx).toFixed(3)} ${sy.toFixed(3)}) rotate(${f1(m.rot.x)} 0 -48)`);
    const om = clamp(1 - m.alt.x / 70, 0.35, 1);
    at(this.ombra, "rx", f1(17 * om * this.escala));
    at(this.ombra, "opacity", om.toFixed(2));

    // hips, lean, shoulders, neck (units; y up is negative)
    const H = [0, -34];
    const inc = m.incl.x * RAD;
    const rotP = (px, py) => [H[0] + px * Math.cos(inc) - py * Math.sin(inc), H[1] + px * Math.sin(inc) + py * Math.cos(inc)];
    const torsT = `translate(0 -34) rotate(${f1(m.incl.x)})`;
    at(this.tors, "transform", torsT);
    at(this.darrere, "transform", torsT);
    const ampleEsp = lerp(8.6, 2.4, perfil), ampleMal = lerp(4.6, 1.6, perfil);

    // limbs: two segments, angles from straight down (+ = forward)
    const membre = (d, arrel, [a, b], [l1, l2], extra = 0) => {
      const a1 = (a + extra) * RAD, a2 = (a + extra + b) * RAD;
      const j = [arrel[0] + Math.sin(a1) * l1, arrel[1] + Math.cos(a1) * l1];
      const e = [j[0] + Math.sin(a2) * l2, j[1] + Math.cos(a2) * l2];
      const path = `M ${f1(arrel[0])} ${f1(arrel[1])} L ${f1(j[0])} ${f1(j[1])} L ${f1(e[0])} ${f1(e[1])}`;
      at(d.vora, "d", path);
      at(d.ple, "d", path);
      return { j, e, a2 };
    };
    const cama = (d, k, dx) => {
      const r = membre(d, [H[0] + dx, H[1] + 2], [m[k][0].x, -Math.abs(m[k][1].x)], [15.5, 16]);
      const ang = r.a2 / RAD * 0.55 + (m[k][0].x < -20 ? -12 : 0);
      d.sabata.set("d", "M -3.2 -2.2 Q -3.6 2.6 0 2.8 L 7 2.8 Q 9.6 2.6 9 0.2 Q 8.2 -2 4 -2.6 Q 0 -3.4 -3.2 -2.2 Z");
      d.sabata.set("transform", `translate(${f1(r.e[0])} ${f1(r.e[1] - 1)}) rotate(${f1(-ang)})`);
    };
    cama(this.d.cL, "cL", -ampleMal);
    cama(this.d.cN, "cN", ampleMal);
    const espL = rotP(-ampleEsp - 0.6, -24), espN = rotP(ampleEsp + 0.6, -24);
    const braç = (d, k, esp) => {
      const r = membre(d, esp, [m[k][0].x, m[k][1].x], [12.5, 12], m.incl.x);
      const a1 = (m[k][0].x + m.incl.x) * RAD;
      d.maniga.set("d", `M ${f1(esp[0])} ${f1(esp[1])} L ${f1(esp[0] + Math.sin(a1) * 4.6)} ${f1(esp[1] + Math.cos(a1) * 4.6)}`);
      d.ma.set("cx", f1(r.e[0]));
      d.ma.set("cy", f1(r.e[1]));
      return r;
    };
    braç(this.d.bL, "bL", espL);
    const bn = braç(this.d.bN, "bN", espN);
    at(this.maObjecte, "transform", `translate(${f1(bn.e[0])} ${f1(bn.e[1])}) rotate(${f1(-(m.bN[0].x + m.bN[1].x + m.incl.x) * 0.6)})`);

    // head: on the neck, tilted by its own spring; face features slide with the turn
    const coll = rotP(0, -28);
    const capInc = m.incl.x * 0.6 + m.cap.x;
    const C = [coll[0] + Math.sin(capInc * RAD) * 16.5, coll[1] - Math.cos(capInc * RAD) * 16.5];
    at(this.cap, "transform", `translate(${f1(C[0])} ${f1(C[1])}) rotate(${f1(capInc)}) scale(1.14)`);
    at(this.pel, "transform", `translate(${f1(lerp(0.6, -1.2, perfil))} 0) rotate(${f1(this.cabell.x)} 0 0) scale(1.05)`);
    at(this.orella, "transform", `translate(${f1(lerp(-15, -5.2, perfil))} 2) scale(${lerp(-1, 0.9, perfil).toFixed(2)} ${lerp(1, 0.9, perfil).toFixed(2)})`);
    at(this.orellaDarrere, "cx", f1(lerp(15.4, 12, perfil)));
    at(this.orellaDarrere, "cy", "1.2");
    at(this.orellaDarrere, "opacity", perfil > 0.45 ? "0" : "1");
    at(this.pigues, "transform", `translate(${f1(lerp(-9.4, 5.2, perfil))} 3.6)`);
    at(this.pigues2, "transform", "translate(9.6 3.6) scale(-1 1)");
    at(this.pigues2, "opacity", clamp(1 - perfil * 2, 0, 1).toFixed(2));
    at(this.nas, "d", `M ${f1(lerp(0, 14.4, perfil))} ${f1(lerp(1.6, -0.6, perfil))} q ${f1(lerp(1.2, 2.2, perfil))} 1.8 ${f1(lerp(-1.4, -0.2, perfil))} 2.6`);
    const mx = this.mirada.x.x * 1.1, my = this.mirada.y.x * 0.9;
    const xs = [lerp(-5.4, 3.4, perfil), lerp(5.4, 9.2, perfil)];
    this.ulls.forEach((u, k) => {
      at(u.g, "transform", `translate(${f1(xs[k])} -2.2)`);
      const gran = this.cara === "sorpres" ? 1.3 : 1;
      const esc = Math.max(0.08, (1 - this.parpella) * gran);
      at(u.obert, "transform", `scale(${gran.toFixed(2)} ${esc.toFixed(2)})`);
      at(u.obert, "opacity", this.cara === "content" || this.cara === "marejat" ? "0" : "1");
      at(u.feliç, "opacity", this.cara === "content" ? "1" : "0");
      at(u.espiral, "opacity", this.cara === "marejat" ? "1" : "0");
      if (this.cara === "marejat") at(u.espiral, "transform", `rotate(${f1((this.t * 420) % 360)} 0.35 0)`);
      at(u.enfadat, "opacity", this.cara === "enfadat" ? "1" : "0");
      at(u.nina, "cx", f1(clamp(mx + perfil * 0.5, -1, 1.1)));
      at(u.nina, "cy", f1(my));
      at(u.brill, "cx", f1(clamp(mx + perfil * 0.5, -1, 1.1) + 0.6));
      at(u.brill, "cy", f1(my - 0.7));
      if (k === 0) at(u.g, "opacity", perfil > 0.85 ? "0.0" : "1"); // the far eye hides in profile
    });
    const bx = lerp(0, 8.4, perfil);
    at(this.vermell, "opacity", this.cara === "enfadat" ? "0.42" : "0");
    if (this.cara === "marejat") {
      at(this.boca, "d", `M ${f1(bx - 4.5)} 7.4 q 1.5 -1.8 3 0 t 3 0 t 3 0`);
      at(this.boca, "fill", "none");
    } else if (this.cara === "enfadat") {
      at(this.boca, "d", `M ${f1(bx - 4)} 9 Q ${f1(bx)} 5.2 ${f1(bx + 4)} 9`);
      at(this.boca, "fill", "none");
    } else if (this.cara === "sorpres") {
      at(this.boca, "d", `M ${f1(bx - 1.6)} 8 a 1.8 2.3 0 1 0 3.6 0 a 1.8 2.3 0 1 0 -3.6 0`);
      at(this.boca, "fill", "hsl(8 60% 36%)");
    } else if (this.cara === "content") {
      at(this.boca, "d", `M ${f1(bx - 4.6)} 5.4 Q ${f1(bx)} 12.6 ${f1(bx + 4.6)} 5.4 Z`);
      at(this.boca, "fill", "hsl(8 60% 36%)");
    } else {
      at(this.boca, "d", `M ${f1(bx - 4.2)} 6 Q ${f1(bx)} 10.4 ${f1(bx + 4.2)} 6`);
      at(this.boca, "fill", "none");
    }
    // wardrobe pieces that follow the turn (front view ↔ profile)
    const vol = this.voleiana.x;
    if (this.capa) at(this.capa, "transform", `translate(${f1(lerp(0, -4, perfil))} 0) rotate(${f1(vol * perfil)} 0 -27) scale(${lerp(1, 0.6, perfil).toFixed(2)} 1)`);
    if (this.cuaBufanda) at(this.cuaBufanda, "transform", `translate(${f1(lerp(-4.5, -7, perfil))} -24.5) rotate(${f1(vol * lerp(0.25, 0.9, perfil))})`);
    if (this.motxilla) at(this.motxilla, "transform", `translate(${f1(lerp(0, -9, perfil))} 0)`);
    if (this.tirants) at(this.tirants, "transform", `translate(${f1(lerp(0, -3, perfil))} 0) scale(${lerp(1, 0.25, perfil).toFixed(2)} 1)`);
    if (this.estampatDins) at(this.estampatDins, "transform", `translate(${f1(lerp(0, 2.4, perfil))} 0) scale(${lerp(1, 0.72, perfil).toFixed(2)} 1)`);
    if (this.visera) at(this.visera, "d", visera(perfil));
    const ullLluny = perfil > 0.85 ? "0" : "1";
    if (this.lents) {
      const r = this.radiLent;
      this.lents.forEach((l, k) => at(l, "transform", `translate(${f1(xs[k])} -2.2)`));
      at(this.lents[0], "opacity", ullLluny);
      at(this.pont, "opacity", ullLluny);
      at(this.pont, "d", `M ${f1(xs[0] + r)} -2.6 Q ${f1((xs[0] + xs[1]) / 2)} -3.9 ${f1(xs[1] - r)} -2.6`);
      at(this.patilles[0], "d", `M ${f1(lerp(xs[0] - r, xs[1] - r, perfil))} -2.4 L ${f1(lerp(-14.6, -5.4, perfil))} ${f1(lerp(-3, -0.8, perfil))}`);
      at(this.patilles[1], "d", `M ${f1(xs[1] + r)} -2.4 L 14.6 -3`);
      at(this.patilles[1], "opacity", clamp(1 - perfil * 2, 0, 1).toFixed(2));
    }
    if (this.antifac) at(this.antifac, "d", antifac(xs, ullLluny === "1"));
    // dizzy stars circling over his head
    const marejat = this.cara === "marejat";
    at(this.estrelles, "opacity", marejat ? "1" : "0");
    if (marejat) this.estrelles.childNodes.forEach((e, k) => {
      const a = this.t * 5 + (k * 2 * Math.PI) / 3;
      at(e, "transform", `translate(${f1(Math.cos(a) * 15)} ${f1(-23 + Math.sin(a) * 4)})`);
    });
    // dust puffs
    while (this.grupPols.childElementCount < this.pols.length) el("circle", {}, this.grupPols);
    [...this.grupPols.children].forEach((c, k) => {
      const p = this.pols[k];
      if (!p) { at(c, "r", "0"); return; }
      const u = p.t / p.vida;
      at(c, "cx", f1(p.x));
      at(c, "cy", f1(p.y));
      at(c, "r", f1(p.r * (0.6 + u)));
      at(c, "opacity", (1 - u).toFixed(2));
    });
    this._posa();
  }

  // ── helpers for actions ──
  /** Run `fn(u, dt)` every step for `ms` milliseconds of character time; resolves at the end. */
  durant(ms, fn) {
    return new Promise((fet) => {
      let t = 0;
      const dur = ms / 1000;
      const f = (h) => {
        t += h;
        const u = clamp(t / dur, 0, 1);
        fn(u, h);
        if (u >= 1) {
          this.feines = this.feines.filter((x) => x !== f);
          fet();
        }
      };
      this.feines.push(f);
      if (!manual) engega();
    });
  }

  espera(ms) { return this.durant(ms, () => {}); }

  /** Queue an action so calls made one after another play in order. */
  _cua(fn) {
    const r = this.cua.then(() => (this.destruit ? undefined : fn()));
    this.cua = r.catch(() => {});
    return r;
  }

  objectiu(pose, { freq, zeta } = {}) {
    for (const [k, v] of Object.entries(pose)) {
      const mm = this.m[k];
      if (!mm) continue;
      if (Array.isArray(mm)) {
        mm.forEach((s, i) => { if (v[i] != null) { s.obj = v[i]; if (freq) s.freq = freq; if (zeta) s.zeta = zeta; } });
      } else { mm.obj = v; if (freq) mm.freq = freq; if (zeta != null) mm.zeta = zeta; }
    }
  }

  _relaxa() {
    for (const k of ["bL", "bN", "cL", "cN"]) for (const s of this.m[k]) { s.freq = 4.2; s.zeta = 0.5; }
    this.m.incl.freq = 4; this.m.incl.zeta = 0.45;
    this.m.alt.freq = 4; this.m.alt.zeta = 0.45;
  }

  /** Instant pose and place, for arrivals and reduced motion. */
  posa({ x = this.x, y = this.y, mirant, escala = 1, opacitat = 1 } = {}) {
    this.x = x; this.y = y; this.escala = escala; this.opacitat = opacitat;
    if (mirant) this.gir.salta(mirant === "dreta" ? 1 : mirant === "esquerra" ? -1 : 0);
    for (const [k, v] of Object.entries(REPOS)) {
      const mm = this.m[k];
      if (Array.isArray(mm)) mm.forEach((s, i) => s.salta(v[i])); else mm.salta(v);
    }
    this._pinta();
  }

  _quiet() { return movimentReduit() || !ambPersonatge(); }

  /** Reduced motion / hidden: a short cross-fade to the new place instead of travelling. */
  async _fon(canvi) {
    if (!ambPersonatge()) { canvi(); this._pinta(); return; }
    await this.durant(110, (u) => { this.opacitat = 1 - u; });
    canvi();
    await this.durant(110, (u) => { this.opacitat = u; });
    this.opacitat = 1;
  }

  // ── public API ──
  repos() {
    this.cara = "neutre";
    this.objectiu(REPOS);
    this.objectiu({ incl: 0, cap: 0 });
  }

  mira(x, y) {
    const r = this.svg.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height * 0.3;
    const dx = x - cx, dy = y - cy, n = Math.hypot(dx, dy) || 1;
    const s = this.costat;
    this.objectiuMirada = true;
    this.mirada.x.obj = clamp((dx / n) * s, -1, 1);
    this.mirada.y.obj = clamp(dy / n, -1, 1);
    this.m.cap.obj = clamp((dy / n) * 10 * (dx * s >= 0 ? 1 : -1), -9, 9);
  }

  miraEndavant() {
    this.objectiuMirada = false;
    this.mirada.x.obj = 0; this.mirada.y.obj = 0;
    this.m.cap.obj = 0;
  }

  /** Turn to "dreta" | "esquerra" | "front". The turn holds until another one; with { queda: true } it also
   *  survives actions that end facing front (empeny, salt-obert): handy for a showroom. */
  gira(cap, { queda = false } = {}) {
    return this._cua(() => this._gira(cap, queda));
  }

  /** Showroom turntable: face any angle between -1 (left profile) and 1 (right profile), held like gira(…, {queda}).
   *  Immediate (no queue), so a finger dragging on the stage turns him live. */
  giraA(valor) {
    const obj = clamp(Number(valor) || 0, -1, 1);
    this.girQueda = obj;
    if (this._quiet()) this.gir.salta(obj); else this.gir.obj = obj;
  }

  async _gira(cap, queda = false) {
    const obj = cap === "dreta" ? 1 : cap === "esquerra" ? -1 : 0;
    this.girQueda = queda ? obj : null;
    if (this._quiet()) { this.gir.salta(obj); return; }
    if (Math.abs(this.gir.x - obj) < 0.05) return;
    this.gir.obj = obj;
    this.m.cap.v += (obj - this.gir.x) * 12; // the head leads the turn, gently
    await this.durant(260, () => {});
  }

  camina(x) { return this._cua(() => this._viatja(x, false)); }
  corre(x) { return this._cua(() => this._viatja(x, true)); }

  async _viatja(x, correr) {
    const dist = x - this.x;
    if (Math.abs(dist) < 2) return;
    if (this._quiet()) return this._fon(() => { this.x = x; this.gir.salta(Math.sign(dist)); });
    const dir = Math.sign(dist);
    correr = correr && Math.abs(dist) > this.mida * 1.1;
    this.gir.obj = dir;
    if (correr) return this._corre(x, dir);
    // walk: steps driven by distance so feet never slide; ease in and out
    const pas = this.mida * 0.36;
    const dur = clamp(Math.abs(dist) / (this.mida * 1.9) * 1000, 380, 2200);
    const x0 = this.x;
    this.objectiu({ incl: 4 });
    for (const k of ["bL", "bN", "cL", "cN"]) for (const s of this.m[k]) { s.freq = 9; s.zeta = 0.7; }
    await this.durant(dur, (u) => {
      const e = easeInOut(u);
      this.x = x0 + dist * e;
      const fase = (Math.abs(dist) * e / pas) * Math.PI;
      const amp = Math.min(1, u * 6, (1 - u) * 6);
      const sn = Math.sin(fase), cs = Math.cos(fase);
      this.objectiu({
        cN: [26 * sn * amp, 38 * Math.max(0, cs) * amp + 4], cL: [-26 * sn * amp, 38 * Math.max(0, -cs) * amp + 4],
        bN: [-22 * sn * amp, 18 + 8 * Math.max(0, sn)], bL: [22 * sn * amp, 18 + 8 * Math.max(0, -sn)],
        alt: 1.6 * Math.abs(cs) * amp,
      });
    });
    this.x = x;
    this._relaxa();
    this.objectiu(REPOS);
    this.m.sy.v -= 1.2;
    await this.espera(160);
  }

  async _corre(x, dir) {
    const x0 = this.x, dist = x - x0;
    const pas = this.mida * 0.62;
    // anticipation: crouch and lean back, arms pulled
    this.objectiu({ sy: 0.84, incl: -8, bN: [-40, 70], bL: [30, 70], cN: [10, 30], cL: [-6, 30] }, { freq: 8, zeta: 0.7 });
    await this.durant(110, () => {});
    this.m.sy.v += 4;
    this.objectiu({ sy: 1, incl: 15 });
    this._pols(dir, 4);
    for (const k of ["bL", "bN", "cL", "cN"]) for (const s of this.m[k]) { s.freq = 12; s.zeta = 0.75; }
    const durada = clamp(Math.abs(dist) / (this.mida * 6.2) * 1000, 320, 520);
    const fre = 0.78; // the last part of the run is the skid
    await this.durant(durada, (u) => {
      const e = u < fre ? (u / fre) * 0.9 : 0.9 + 0.1 * easeOut((u - fre) / (1 - fre));
      this.x = x0 + dist * e;
      if (u < fre) {
        const fase = (Math.abs(dist) * e / pas) * Math.PI;
        const sn = Math.sin(fase), cs = Math.cos(fase);
        this.objectiu({
          cN: [48 * sn, 95 * Math.max(0, cs) + 10], cL: [-48 * sn, 95 * Math.max(0, -cs) + 10],
          bN: [-50 * sn, 90], bL: [50 * sn, 90], alt: 4.5 * Math.abs(cs), incl: 15,
        });
      } else {
        this.objectiu({ incl: -12, cN: [32, 8], cL: [-12, 30], bN: [-20, 40], bL: [40, 30], alt: 0, sy: 0.9 });
        if (!this.derrapa) { this.derrapa = true; this._pols(-dir, 6); }
      }
    });
    this.derrapa = false;
    this.x = x;
    this._relaxa();
    this.objectiu({ ...REPOS, incl: 3 });
    this.m.sy.v -= 3;
    await this.espera(200);
    this.objectiu({ incl: 0 });
  }

  _pols(dir, n) {
    for (let i = 0; i < n; i++) {
      this.pols.push({ x: -dir * (2 + i * 2) * (this.gir.x < 0 ? -1 : 1) * 0, y: -1, vx: -dir * (14 + this.rnd() * 22) * (this.gir.x < 0 ? -1 : 1),
        vy: -(10 + this.rnd() * 16), r: 2 + this.rnd() * 2.4, t: 0, vida: 0.45 + this.rnd() * 0.25 });
    }
  }

  /** Arc jump to (x, y) px in the container (y up from the container's bottom). */
  salta(x, y = this.y) { return this._cua(() => this._salta(x, y)); }

  async _salta(x, y) {
    if (this._quiet()) return this._fon(() => { this.x = x; this.y = y; });
    const x0 = this.x, y0 = this.y, dir = Math.sign(x - x0) || 1;
    this.gir.obj = dir;
    this.objectiu({ sy: 0.78, incl: -6, bN: [-50, 40], bL: [-40, 40], cN: [20, 40], cL: [0, 40] }, { freq: 8, zeta: 0.7 });
    await this.durant(150, () => {});
    this.m.sy.v += 5;
    this.objectiu({ sy: 1.12, incl: 10, bN: [150, 10], bL: [120, 20], cN: [30, 60], cL: [-20, 30] });
    const pic = Math.max(Math.abs(y - y0), 0) * 0.6 + this.mida * 0.55;
    await this.durant(460, (u) => {
      const e = easeInOut(u);
      this.x = x0 + (x - x0) * e;
      this.y = lerp(y0, y, e) + 4 * e * (1 - e) * pic;
      if (u > 0.55) this.objectiu({ sy: 1, bN: [60, 30], bL: [40, 30], cN: [12, 30], cL: [-6, 20] });
    });
    this.x = x; this.y = y;
    this._relaxa();
    this.objectiu(REPOS);
    this.m.sy.v -= 6;
    this._pols(1, 3); this._pols(-1, 3);
    await this.espera(220);
  }

  /** Push with a hand towards a side of the screen; `onContacte` fires at full reach. */
  empeny(ma = "ma-dreta", { cap, onContacte } = {}) { return this._cua(() => this._empeny(ma, cap, onContacte)); }

  async _empeny(ma, cap, onContacte) {
    // facing front, his right hand is on the screen's left
    const dir = cap === "dreta" ? 1 : cap === "esquerra" ? -1 : ma === "ma-dreta" ? -1 : 1;
    if (this._quiet()) { onContacte?.(); return; }
    this.gir.obj = dir * 0.62; // three-quarter towards what he pushes
    // which arm reaches: his right hand is near when he faces right, far when he faces left
    const prop = (ma === "ma-dreta") === (dir > 0) ? "bN" : "bL";
    const altre = prop === "bN" ? "bL" : "bN";
    this.objectiu({ incl: -7, [prop]: [-35, 95], [altre]: [-5, 30], sy: 0.94, cN: [-4, 8], cL: [10, 12] }, { freq: 7, zeta: 0.6 });
    await this.durant(170, () => {});
    this.objectiu({ incl: 14, [prop]: [88, 2], [altre]: [-30, 40], sy: 1.03, cN: [18, 4], cL: [-14, 10] }, { freq: 10, zeta: 0.55 });
    await this.durant(150, () => {});
    onContacte?.();
    this.m.incl.v -= 40;
    await this.durant(220, () => {});
    this._relaxa();
    this.objectiu(REPOS);
    this.gir.obj = this.girQueda ?? 0;
    await this.espera(200);
  }

  /** A joyful move: "puny" (fist up), "salt-obert" (star jump), "voltereta" (somersault), "ballet" (tiptoe spin). */
  celebra(tipus) {
    return this._cua(async () => {
      if (!ambCelebracions() || this._quiet()) return this._assenteix();
      const t = CELEBRACIONS.includes(tipus) ? tipus : CELEBRACIONS[Math.floor(this.rnd() * CELEBRACIONS.length)];
      this.cara = "content";
      await this[`_${t.replace("-", "_")}`]();
      this.cara = "neutre";
    });
  }

  async _ajup(ms = 140) {
    this.objectiu({ sy: 0.76, incl: 4, bN: [-30, 50], bL: [-30, 50], cN: [24, 50], cL: [10, 50], alt: 0 }, { freq: 9, zeta: 0.7 });
    await this.durant(ms, () => {});
    this.m.sy.v += 6;
  }

  async _aterra() {
    this.objectiu({ ...REPOS, alt: 0 });
    this._relaxa();
    this.m.sy.v -= 6;
    this._pols(1, 3); this._pols(-1, 3);
    await this.espera(260);
  }

  async _salt(alt, ms, pose, cada) {
    this.objectiu(pose, { freq: 7, zeta: 0.55 });
    this.m.alt.freq = 12; this.m.alt.zeta = 0.9;
    await this.durant(ms, (u) => {
      this.m.alt.obj = 4 * u * (1 - u) * alt;
      cada?.(u);
    });
    this.m.alt.obj = 0;
  }

  async _puny() {
    await this._ajup();
    await this._salt(26, 520, { sy: 1.12, bN: [172, 0], bL: [-30, 60], cN: [40, 90], cL: [-10, 40], incl: -2 });
    await this._aterra();
  }

  async _salt_obert() {
    this.gir.obj = 0;
    await this._ajup();
    await this._salt(24, 520, { sy: 1.08, bN: [125, 0], bL: [-125, 0], cN: [34, 0], cL: [-34, 0], incl: 0 });
    await this._aterra();
    if (this.girQueda != null) this.gir.obj = this.girQueda;
  }

  async _voltereta() {
    await this._ajup(170);
    const s = this.gir.x < 0 ? -1 : 1;
    await this._salt(34, 640, { sy: 1, bN: [70, 90], bL: [60, 90], cN: [80, 120], cL: [70, 120], incl: 10 }, (u) => {
      this.m.rot.salta(360 * easeInOut(clamp((u - 0.1) / 0.8, 0, 1)) * s);
    });
    this.m.rot.salta(0);
    await this._aterra();
  }

  async _ballet() {
    const g0 = this.gir.x >= 0 ? 1 : -1;
    this.objectiu({ sy: 1.07, bN: [158, 30], bL: [-158, 30], cN: [8, 0], cL: [-8, 0], alt: 3 }, { freq: 6, zeta: 0.6 });
    this.gir.freq = 9;
    await this.durant(900, (u) => {
      this.gir.obj = Math.cos(u * Math.PI * 4) * g0;
    });
    this.gir.freq = 3.2;
    this.gir.obj = g0;
    this.objectiu({ ...REPOS });
    this.m.sy.v -= 3;
    await this.espera(220);
  }

  async _assenteix() {
    this.cara = "content";
    this.objectiu({ cap: 9 });
    await this.durant(180, () => {});
    this.objectiu({ cap: -3 });
    await this.durant(180, () => {});
    this.objectiu({ cap: 0 });
    await this.espera(200);
    this.cara = "neutre";
  }

  /** A friendly wave with the near arm (~1 s): dip, arm up, three waves from the elbow, settle. */
  saluda() {
    return this._cua(async () => {
      this.cara = "content";
      if (this._quiet()) { await this.espera(600); this.cara = "neutre"; return; }
      this.objectiu({ sy: 0.95, bN: [20, 60] }, { freq: 8, zeta: 0.6 });
      await this.durant(110, () => {});
      this.m.sy.v += 2;
      this.objectiu({ sy: 1.02, bN: [145, 25], cap: 5, incl: -2 }, { freq: 7, zeta: 0.55 });
      await this.durant(200, () => {});
      for (const k of this.m.bN) { k.freq = 9; k.zeta = 0.6; }
      await this.durant(650, (u) => {
        const o = Math.sin(u * Math.PI * 6);
        this.objectiu({ bN: [145 + 8 * o, 25 + 28 * o] });
      });
      this._relaxa();
      this.objectiu({ ...REPOS, cap: 0, incl: 0 });
      if (this.objecte) this.objectiu({ bN: [52, 82] }); // back to holding the icon
      await this.espera(220);
      this.cara = "neutre";
    });
  }

  reacciona(tipus = "content") {
    return this._cua(async () => {
      if (this._quiet()) {
        this.cara = tipus === "sorpres" ? "sorpres" : "content";
        await this.espera(500);
        this.cara = "neutre";
        return;
      }
      if (tipus === "sorpres") {
        this.cara = "sorpres";
        this.objectiu({ incl: -9, alt: 5, bN: [40, 80], bL: [30, 80], sy: 1.08 }, { freq: 8, zeta: 0.5 });
        await this.durant(260, () => {});
        this.objectiu({ alt: 0 });
        await this.espera(420);
      } else if (tipus === "anima") {
        this.cara = "content";
        for (let i = 0; i < 2; i++) {
          this.objectiu({ incl: 8, bN: [110, 120], cap: 6 }, { freq: 9, zeta: 0.5 });
          await this.durant(160, () => {});
          this.objectiu({ incl: 2, bN: [70, 110], cap: -2 });
          await this.durant(160, () => {});
        }
      } else {
        this.cara = "content";
        this.objectiu({ sy: 0.86 }, { freq: 9 });
        await this.durant(110, () => {});
        this.m.sy.v += 4;
        await this._salt(9, 300, { sy: 1.04, bN: [40, 40], bL: [-30, 40] });
        this.m.sy.v -= 4;
        this.objectiu({ cap: 8 });
        await this.durant(180, () => {});
        this.objectiu({ cap: 0 });
      }
      this._relaxa();
      this.objectiu(REPOS);
      await this.espera(240);
      this.cara = "neutre";
    });
  }

  /** Paper speech bubble over his head; also read by screen readers. */
  parla(text, { durada } = {}) {
    anuncia(text);
    this.bombolla?.remove();
    if (!ambPersonatge()) return;
    const b = this.bombolla = document.createElement("div");
    b.className = "bombolla-paper entra";
    b.setAttribute("aria-hidden", "true"); // the live region already says it
    b.textContent = text;
    let ox = 0, oy = 0;
    if (this._dalt) { // he is on the top layer: so is what he says
      const cr = this.pare.getBoundingClientRect();
      ox = cr.left; oy = capaJoc.clientHeight - cr.bottom;
      capaJoc.append(b);
    } else this.pare.append(b);
    const amplePare = this._dalt ? capaJoc.clientWidth : this.pare.clientWidth;
    const w = b.offsetWidth;
    const x = ox + this.x + this.joc.dx;
    const left = clamp(x - w / 2, 4, Math.max(4, amplePare - w - 4));
    b.style.left = `${left}px`;
    b.style.bottom = `${oy + this.y + this.joc.alt + this.mida * 0.98}px`;
    b.style.setProperty("--cua", `${clamp(x - left, 16, w - 16)}px`);
    clearTimeout(this.tempsBombolla);
    this.tempsBombolla = setTimeout(() => { if (this.bombolla === b) { b.remove(); this.bombolla = null; } },
      durada ?? 2400 + text.length * 55);
  }

  /** Hold the icon of the reading mode: "micro", "llibre", "llapis" or null. */
  sosté(icona) {
    if (icona === this.objecte) return;
    this.objecte = icona;
    this.maObjecte.replaceChildren();
    if (!icona) { this.objectiu({ bN: REPOS.bN }); return; }
    const linia = "var(--linia, #2B2118)";
    if (icona === "micro") {
      el("rect", { x: -2.6, y: -13, width: 5.2, height: 8.5, rx: 2.6, fill: "var(--tomaquet)", stroke: linia, "stroke-width": 1.4 }, this.maObjecte);
      el("path", { d: "M -1 -4.5 L -1 0 L 1 0 L 1 -4.5", fill: "#2A2420", stroke: linia, "stroke-width": 1 }, this.maObjecte);
    } else if (icona === "llibre") {
      el("path", { d: "M -9 -10 L 0 -8 L 9 -10 L 9 1 L 0 3 L -9 1 Z", fill: "var(--salvia)", stroke: linia, "stroke-width": 1.4, "stroke-linejoin": "round" }, this.maObjecte);
      el("path", { d: "M 0 -8 L 0 3", stroke: linia, "stroke-width": 1.2 }, this.maObjecte);
    } else if (icona === "llapis") {
      el("path", { d: "M -1.8 2 L -1.8 -14 L 1.8 -14 L 1.8 2 L 0 6 Z", fill: "var(--girasol)", stroke: linia, "stroke-width": 1.3, "stroke-linejoin": "round" }, this.maObjecte);
    }
    this.objectiu({ bN: [52, 82] });
    if (!this._quiet()) this.m.bN[0].v += 120;
  }

  /** Dive into a door or a cover at (x, y) px of the container: shrink with perspective towards the point. */
  entra({ x = this.x, y = this.y + this.mida * 0.4 } = {}) {
    return this._cua(async () => {
      if (this._quiet()) { await this.durant(160, (u) => { this.opacitat = 1 - u; }); return; }
      const x0 = this.x, y0 = this.y;
      this.gir.obj = 0;
      this.objectiu({ sy: 0.82, bN: [-30, 40], bL: [-30, 40] }, { freq: 9 });
      await this.durant(120, () => {});
      this.m.sy.v += 5;
      this.objectiu({ sy: 1.1, bN: [150, 0], bL: [-150, 0], cN: [10, 30], cL: [-10, 30] });
      await this.durant(420, (u) => {
        const e = easeIn(u);
        this.x = lerp(x0, x, easeOut(u));
        this.y = lerp(y0, y - this.mida * 0.3 * (1 - e), e) + Math.sin(u * Math.PI) * this.mida * 0.18;
        this.escala = lerp(1, 0.12, e);
        this.opacitat = 1 - clamp((u - 0.6) / 0.4, 0, 1);
      });
    });
  }

  /** Come out of a point (the reverse of entra). */
  surt({ x = this.x, y = this.y } = {}, des = { x: this.x, y: this.y }) {
    return this._cua(async () => {
      this.x = x; this.y = y; this.escala = 0.15; this.opacitat = 0;
      if (this._quiet()) { this.posa({ x: des.x, y: des.y }); return; }
      this.objectiu({ bN: [140, 0], bL: [-140, 0], sy: 1.1 });
      await this.durant(380, (u) => {
        const e = easeOut(u);
        this.x = lerp(x, des.x, e);
        this.y = lerp(y, des.y, e) + Math.sin(u * Math.PI) * this.mida * 0.25;
        this.escala = lerp(0.15, 1, e);
        this.opacitat = clamp(u * 3, 0, 1);
      });
      this.escala = 1; this.opacitat = 1;
      await this._aterra();
    });
  }

  // ── play (on by default; crearPersonatge(…, { joc: false }) opts out) ──
  // A tap: he talks or emotes; many quick taps and he gets cross. A drag: an invisible hand lifts him by the collar,
  // he dangles and swings; let go in the air and he falls, lands dizzy and walks back. Everything here only offsets
  // the drawing (joc.dx px sideways, joc.alt px up), so the page's x / y stay its own and he walks back to them.
  _muntaJoc() {
    const r = this.toc = el("rect", { x: -24, y: -118, width: 48, height: 120, fill: "none", "pointer-events": "all", class: "personatge-toc" });
    this.cos.prepend(r);
    r.addEventListener("touchstart", (e) => e.preventDefault(), { passive: false }); // the finger drags him, not the page
    r.addEventListener("pointerdown", (e) => this._premJoc(e));
    r.addEventListener("pointermove", (e) => this._mouJoc(e));
    r.addEventListener("pointerup", (e) => this._deixaJoc(e, false));
    r.addEventListener("pointercancel", (e) => this._deixaJoc(e, true));
    r.addEventListener("lostpointercapture", (e) => this._deixaJoc(e, true));
  }

  /** Over everything while played with (true), back into the page's container when play ends (false). */
  _aDalt(si) {
    if (!!si === !!this._dalt || this.destruit) return;
    this._dalt = !!si;
    if (si) capaDalt().append(this.arrel); else this.pare.append(this.arrel);
    this._estil = null; // repaint the transform for the new parent
    this._posa();
  }

  _premJoc(e) {
    const j = this.joc;
    if (e.button !== 0 || this.destruit || j.premut || !ambPersonatge()) return;
    e.preventDefault();
    e.stopPropagation(); // the stage under him (swipes, turntables) does not see it
    this._aDalt(true); // before the capture: moving the node later would drop it
    try { this.toc.setPointerCapture(e.pointerId); } catch { /* old browsers: moves still arrive while over him */ }
    const cr = this.pare.getBoundingClientRect();
    j.premut = { id: e.pointerId, x0: e.clientX, y0: e.clientY, t0: performance.now(), mogut: false,
      offX: e.clientX - cr.left - (this.x + j.dx), offY: cr.bottom - e.clientY - (this.y + j.alt) };
  }

  _mouJoc(e) {
    const j = this.joc, p = j.premut;
    if (!p || p.id !== e.pointerId) return;
    e.stopPropagation();
    if (!p.mogut) {
      if (Math.hypot(e.clientX - p.x0, e.clientY - p.y0) < 7) return;
      p.mogut = true;
      if (!j.fase) j.gir0 = this.girQueda ?? this.gir.obj;
      j.fase = "agafat"; j.t = 0; j.vx = 0; j.va = 0;
      this.cara = "sorpres";
      document.documentElement.classList.add("agafant-personatge");
      this.parla(triaDe(FRASES_AGAFAT, this.rnd), { durada: 1500 });
    }
    // keep the grabbed point under the finger, inside the screen, never below his floor
    const cr = this.pare.getBoundingClientRect();
    const mig = this.w / 2;
    const xPant = clamp(e.clientX - p.offX, mig, Math.max(mig, innerWidth - mig)); // his centre on screen
    j.objDx = xPant - cr.left - this.x;
    const sostre = Math.max(0, cr.bottom - this.y - this.mida * 1.05); // head under the top of the screen
    j.objAlt = clamp(cr.bottom - e.clientY - p.offY - this.y, 0, sostre);
    if (!manual) engega();
  }

  _deixaJoc(e, cancel) {
    const j = this.joc, p = j.premut;
    if (!p || p.id !== e.pointerId) return;
    j.premut = null;
    document.documentElement.classList.remove("agafant-personatge");
    if (p.mogut) {
      if (this._quiet()) { // reduced motion: back to his place with a short cross-fade
        j.fase = "fon";
        this._fon(() => { j.dx = 0; j.alt = 0; this.m.alt.salta(0); this.bal.salta(0); this.cara = "neutre"; })
          .then(() => { if (j.fase === "fon") this._acabaJoc(); });
        return;
      }
      j.fase = "cau"; j.t = 0;
      j.cr = this.pare.getBoundingClientRect(); // read once: no layout reads in the 240 Hz steps
      j.altMax = j.alt;
      j.va = clamp(j.va, -1200, 700);
      j.vx = clamp(j.vx * 0.5, -900, 900);
    } else if (!cancel && performance.now() - p.t0 < 650) this._tocat();
    if (!j.fase) this._aDalt(false);
  }

  _tocat() {
    const j = this.joc, ara = performance.now();
    j.tocs = j.tocs.filter((t) => ara - t < 3500);
    j.tocs.push(ara);
    if (j.fase === "enfadat") return;
    if (ara < (j.calmaFins || 0)) { this.parla("Hmpf!", { durada: 1100 }); return; }
    const n = j.tocs.length;
    if (n >= 7) { // too many: he gets cross (stomps, red face, steam), then makes up
      j.tocs = [];
      j.gir0 = this.girQueda ?? this.gir.obj;
      this.gir.obj = 0;
      j.fase = "enfadat"; j.t = 0; j.vapor = 0;
      this.parla(triaDe(FRASES_ENFADAT, this.rnd), { durada: 2000 });
      if (!manual) engega();
      return;
    }
    if (n >= 4) { this.parla(triaDe(FRASES_AVIS, this.rnd), { durada: 1500 }); this._emocio(() => this.reacciona("sorpres")); return; }
    if (j.fase) return; // dizzy or walking back: busy
    this.parla(FRASES_TOC[j.iFrase++ % FRASES_TOC.length], { durada: 1900 });
    const emotes = [() => this.saluda(), () => this.reacciona("content"), () => this.celebra(), () => this.reacciona("anima"),
      () => this.reacciona("sorpres")];
    this._emocio(emotes[j.iEmote++ % emotes.length]);
  }

  /** One emote at a time: taps while one plays only change what he says (a spam never piles up a queue). */
  _emocio(fn) {
    const j = this.joc;
    if (j.emocio) return;
    j.emocio = true;
    Promise.resolve(fn()).finally(() => { j.emocio = false; });
  }

  _acabaJoc() {
    const j = this.joc;
    j.fase = null; j.dx = 0; j.alt = 0;
    this.bal.obj = 0;
    this.m.rot.obj = 0;
    this.cara = "neutre";
    this._relaxa();
    this.objectiu(REPOS);
    if (j.gir0 != null) this.gir.obj = j.gir0;
    this._aDalt(false);
  }

  /** One fixed step of play; runs after the page's actions, so while he plays his pose is his own. */
  _pasJoc(h) {
    const j = this.joc;
    j.t += h;
    const u2px = this.mida / VB.h; // px per drawing unit
    const quiet = this._quiet();
    const dinsPantalla = () => {
      const cr = j.cr, mig = this.w / 2;
      const x = clamp(cr.left + this.x + j.dx, mig, Math.max(mig, innerWidth - mig));
      j.dx = x - cr.left - this.x;
    };
    if (j.fase === "agafat") {
      const dx0 = j.dx, a0 = j.alt;
      const k = 1 - Math.exp(-h * (quiet ? 80 : 24));
      j.dx += ((j.objDx ?? j.dx) - j.dx) * k;
      j.alt += ((j.objAlt ?? j.alt) - j.alt) * k;
      const f = Math.min(1, h * 12);
      j.vx += ((j.dx - dx0) / h - j.vx) * f;
      j.va += ((j.alt - a0) / h - j.va) * f;
      if (quiet) { this.m.alt.salta(j.alt / u2px); return; }
      const s = j.t;
      if (s > 0.7 && this.cara === "sorpres") this.cara = "content"; // the fright passes: floating is fun
      // held by the collar: the body trails the hand like a pendulum, legs paddle, arms loose and up
      this.bal.obj = clamp(j.vx * 0.04, -40, 40) + Math.sin(s * 2.1) * 4;
      const p = Math.sin(s * 3.4), q = Math.sin(s * 2.5 + 1);
      this.objectiu({ cN: [16 + 18 * p, 26 + 12 * p], cL: [-8 - 18 * p, 30 - 12 * p], bN: [62 + 14 * q, 36], bL: [-58 + 14 * q, 36],
        incl: 0, rot: 0, sy: 1.05, cap: clamp(-j.vx * 0.012, -10, 10) });
      const flota = j.alt > 6 ? Math.sin(s * 2.6) * 2.4 : 0; // a slow hover
      this.m.alt.salta(Math.max(0, j.alt / u2px + flota));
    } else if (j.fase === "cau") {
      j.va -= 2600 * h;
      j.alt += j.va * h;
      const sostre = Math.max(0, j.cr.bottom - this.y - this.mida * 1.05);
      if (j.alt > sostre) { j.alt = sostre; j.va = Math.min(0, j.va); } // a throw up stops at the top of the screen
      j.altMax = Math.max(j.altMax, j.alt);
      j.vx *= 1 - Math.min(1, h * 1.5);
      j.dx += j.vx * h;
      dinsPantalla();
      this.cara = "sorpres";
      this.bal.obj = 0;
      const ag = Math.sin(j.t * 26); // arms windmill on the way down
      this.objectiu({ bN: [150 + 18 * ag, 20], bL: [-150 + 18 * ag, 20], cN: [24, 30], cL: [-14, 36], incl: -4, rot: 0, sy: 1.08 });
      if (j.alt <= 0) {
        j.alt = 0;
        const fort = j.altMax > this.mida * 0.35;
        this.m.sy.salta(fort ? 0.66 : 0.84);
        this.m.sy.v += fort ? 4 : 2;
        this.bal.salta(0);
        this._pols(1, fort ? 6 : 3); this._pols(-1, fort ? 6 : 3);
        this.cara = fort ? "marejat" : "neutre";
        this._relaxa();
        if (fort) this.parla(triaDe(FRASES_MAREIG, this.rnd), { durada: 2000 });
        j.fase = fort ? "marejat" : "torna"; j.t = 0; j.dx0 = null;
      }
      this.m.alt.salta(j.alt / u2px);
    } else if (j.fase === "marejat") {
      this.m.alt.salta(0);
      const s = j.t;
      if (s < 1.9) { // head circles, body sways, stars spin
        const w = s * 6.5, fluix = Math.min(1, s * 3);
        this.objectiu({ cap: Math.sin(w) * 13 * fluix, incl: Math.cos(w) * 6 * fluix, sy: 0.95, bN: [14, 12], bL: [-14, 12],
          cN: [5 + 4 * Math.sin(w * 0.5), 6], cL: [-5 - 4 * Math.sin(w * 0.5), 6] }, { freq: 4, zeta: 0.5 });
      } else if (s < 2.35) { // shakes it off
        this.cara = "neutre";
        this.objectiu({ cap: Math.sin(s * 42) * 11, incl: 0, sy: 1 });
      } else { j.fase = "torna"; j.t = 0; j.dx0 = null; this.objectiu({ cap: 0 }); }
    } else if (j.fase === "torna") {
      this.m.alt.salta(0);
      if (j.dx0 == null) {
        j.dx0 = j.dx;
        j.dur = clamp(Math.abs(j.dx) / (this.mida * 1.9), 0.38, 2.4);
        if (Math.abs(j.dx) < 2) { this._acabaJoc(); return; }
        this.gir.obj = -Math.sign(j.dx);
        this.objectiu({ incl: 4 });
        for (const k of ["bL", "bN", "cL", "cN"]) for (const sm of this.m[k]) { sm.freq = 9; sm.zeta = 0.7; }
      }
      const u = clamp(j.t / j.dur, 0, 1), e = easeInOut(u);
      j.dx = j.dx0 * (1 - e);
      const fase = (Math.abs(j.dx0) * e / (this.mida * 0.36)) * Math.PI;
      const amp = Math.min(1, u * 6, (1 - u) * 6);
      const sn = Math.sin(fase), cs = Math.cos(fase);
      this.objectiu({
        cN: [26 * sn * amp, 38 * Math.max(0, cs) * amp + 4], cL: [-26 * sn * amp, 38 * Math.max(0, -cs) * amp + 4],
        bN: [-22 * sn * amp, 18 + 8 * Math.max(0, sn)], bL: [22 * sn * amp, 18 + 8 * Math.max(0, -sn)],
      });
      this.m.alt.salta(1.6 * Math.abs(cs) * amp);
      if (u >= 1) this._acabaJoc();
    } else if (j.fase === "enfadat") {
      this.m.alt.salta(0);
      const s = j.t;
      if (quiet) { this.cara = "enfadat"; if (s > 1.4) this._calma(); return; }
      if (s < 1.9) { // stomps, fists down, head shaking, steam from the head
        this.cara = "enfadat";
        const w = Math.sin(s * 9);
        this.objectiu({ incl: 5, cap: Math.sin(s * 17) * 5, bN: [-24, 24], bL: [24, 24], sy: 1 - 0.06 * Math.abs(w),
          cN: [14 * Math.max(0, w), 56 * Math.max(0, w) + 4], cL: [-14 * Math.max(0, -w), 56 * Math.max(0, -w) + 4] }, { freq: 10, zeta: 0.6 });
        const pic = w > 0 ? 1 : -1;
        if (j.pic != null && pic !== j.pic) this._pols(pic, 2); // a stomp lands: dust
        j.pic = pic;
        j.vapor -= h;
        if (j.vapor <= 0) {
          j.vapor = 0.22;
          for (const sx of [-1, 1]) this.pols.push({ x: sx * 13, y: -112, vx: sx * (8 + this.rnd() * 10), vy: -(30 + this.rnd() * 18),
            r: 2.6 + this.rnd() * 1.8, t: 0, vida: 0.6 });
        }
      } else this._calma();
    }
  }

  _calma() {
    const j = this.joc;
    j.calmaFins = performance.now() + 2200;
    j.pic = null;
    this._acabaJoc();
    this.parla(triaDe(FRASES_CALMA, this.rnd), { durada: 2200 });
    this._emocio(() => this.reacciona("content"));
  }

  estat() {
    const r = this.svg.getBoundingClientRect();
    return { x: this.x, y: this.y, mida: this.mida, mirant: this.gir.obj > 0.3 ? "dreta" : this.gir.obj < -0.3 ? "esquerra" : "front",
      vx: (r.left + r.width / 2) / innerWidth, vy: r.bottom / innerHeight };
  }

  destrueix() {
    this.destruit = true;
    if (this.joc.premut) document.documentElement.classList.remove("agafant-personatge");
    tots.delete(this);
    this.deixaDEscoltar?.();
    this.observador?.disconnect();
    this.arrel.remove();
    this.bombolla?.remove();
    clearTimeout(this.tempsBombolla);
  }
}

/** The character inside `contenidor` (position: relative/absolute). x, y in px from its bottom-left corner. */
export function crearPersonatge(contenidor, opcions = {}) {
  return new Personatge(contenidor, opcions);
}
