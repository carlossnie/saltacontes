// The Saltacontes boy: one SVG rig, the same on every paper page (docs/disseny-app.md §2).
// Spiky black hair, freckles, warm yellow skin, orange T-shirt, dark shorts, tomàquet shoes. Limbs are thick round
// strokes with an ink outline, so he scales from a phone to 4K and takes his colours from CSS (dark mode, avatar).
//
// Motion (skills animacio-principis-disney + animacio-escenes): every joint is a spring (fixed 240 Hz step) pulled
// towards a target pose; actions block phases (anticipation, launch, passing, contact, overshoot, settle) by setting
// targets over time, and the springs add the follow-through. One requestAnimationFrame loop for every character on
// the page, paused while the tab is hidden. Reduced motion: travel becomes a short cross-fade, celebrations a nod.
import { ajust, ambCelebracions, ambPersonatge, movimentReduit } from "./ajustos.js";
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
};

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

/** The head alone (for the avatar button), as an SVG string. */
export function capSVG(avatar = "taronja") {
  const c = AVATARS[avatar] || AVATARS.taronja;
  return `<svg viewBox="-25 -36 50 54" aria-hidden="true" style="--samarreta:${c.samarreta}">
  <path d="M -22 18 Q -20 4 0 4 Q 20 4 22 18 Z" fill="${c.samarreta}" stroke="var(--linia, #2B2118)" stroke-width="2"/>
  <circle cx="0" cy="-10" r="15" fill="var(--pell, hsl(46 92% 74%))" stroke="var(--linia, #2B2118)" stroke-width="2"/>
  <path d="${CABELL}" fill="var(--cabell, #1E1712)" stroke="var(--linia, #2B2118)" stroke-width="1.6" stroke-linejoin="round" transform="translate(0 -10)"/>
  <circle cx="-15.5" cy="-9" r="3.6" fill="var(--pell, hsl(46 92% 74%))" stroke="var(--linia, #2B2118)" stroke-width="1.8"/>
  <circle cx="15.5" cy="-9" r="3.6" fill="var(--pell, hsl(46 92% 74%))" stroke="var(--linia, #2B2118)" stroke-width="1.8"/>
  <path d="M -8 -11 q 2.4 -3 4.8 0 M 3.2 -11 q 2.4 -3 4.8 0" fill="none" stroke="var(--linia, #2B2118)" stroke-width="1.9" stroke-linecap="round"/>
  <path d="M -5 -4 q 5 4.8 10 0" fill="none" stroke="var(--linia, #2B2118)" stroke-width="1.9" stroke-linecap="round"/>
  <g fill="hsl(18 60% 52%)"><circle cx="-9" cy="-5.5" r=".9"/><circle cx="-11" cy="-4" r=".9"/><circle cx="9.5" cy="-5.5" r=".9"/><circle cx="11.5" cy="-4" r=".9"/></g>
</svg>`;
}

// spiky hair over a head of radius 15 centred at 0,0 (drawn facing right: the spikes lean back)
const CABELL = "M -15 1 C -17 -6 -16 -12 -12 -15 L -19 -19 L -9 -18.5 L -11 -26 L -3 -19.5 L -1 -28 L 3.5 -19.5 L 9 -25 L 9 -17 L 15 -18 L 13.5 -9 C 10 -12 3 -13 -3 -11 C -8 -9.5 -12 -5 -15 1 Z";

const tots = new Set();
let numFiltres = 0;
let rellotge = null, darrer = 0;
let manual = false;
function bucle(ara) {
  rellotge = null;
  if (document.hidden || manual) return;
  const dt = Math.min(0.05, (ara - (darrer || ara)) / 1000);
  darrer = ara;
  for (const p of tots) p._avanca(dt);
  if (tots.size) rellotge = requestAnimationFrame(bucle);
}
const engega = () => { if (!rellotge && tots.size && !document.hidden) { darrer = 0; rellotge = requestAnimationFrame(bucle); } };
document.addEventListener("visibilitychange", engega);

/** Review pages and screenshot scripts only: stop the clock and step it by hand (frame-exact filmstrips). */
export const rellotgeDeProves = {
  atura() { manual = true; },
  segueix() { manual = false; engega(); },
  async avanca(ms) {
    for (let t = 0; t < ms; t += 16) {
      for (const p of tots) p._avanca(0.016);
      await new Promise((r) => setTimeout(r, 0));
    }
  },
};

class Personatge {
  constructor(contenidor, { mida = 140, mirant = "front", x = 0, y = 0, avatar } = {}) {
    this.pare = contenidor;
    this.avatar = avatar;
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
    this.mirada = { x: new Molla(0, 6, 0.8), y: new Molla(0, 6, 0.8) };
    this.parpella = 0; // 0 open … 1 closed
    this.properParpelleig = 1.5;
    this.properaOllada = 5;
    this.cara = "neutre"; // neutre | content | sorpres
    this.objecte = null;
    this.pols = [];
    this.repos();
    this._construeix();
    this.mesura(mida);
    tots.add(this);
    if (!manual) engega();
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
    const filtre = el("filter", { id, x: "-8%", y: "-6%", width: "116%", height: "112%", "color-interpolation-filters": "sRGB" }, el("defs", {}, svg));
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
      return { vora, ple, set(k, v) { vora.setAttribute(k, v); ple.setAttribute(k, v); } };
    };
    const pell = "var(--pell, hsl(46 92% 74%))";
    this.d = {};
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
    el("path", { d: "M -8.5 -6 L 9 -6 L 10.4 5.5 Q 5 7.2 1 4.4 Q -4 7.2 -9.6 5.5 Z", fill: "var(--pantalo, #2A2420)", stroke: linia, "stroke-width": 1.6, "stroke-linejoin": "round" }, tors);
    this.samarreta = el("path", { d: "M -7.5 -26.5 Q 0 -29.5 8 -26.5 Q 10.6 -16 10.4 -3.6 Q 0 -1.4 -10 -3.6 Q -10.4 -16 -7.5 -26.5 Z", fill: "var(--samarreta)", stroke: linia, "stroke-width": 1.7, "stroke-linejoin": "round" }, tors);
    el("path", { d: "M -3 -27.6 Q 0.6 -24.4 4 -27.6", fill: "none", stroke: linia, "stroke-width": 1.4, "stroke-linecap": "round" }, tors);
    // head
    const cap = this.cap = el("g", {}, cos);
    this.orellaDarrere = el("circle", { r: 3.6, fill: pell, stroke: linia, "stroke-width": 1.6 }, cap);
    el("circle", { cx: 0, cy: 0, r: 15, fill: pell, stroke: linia, "stroke-width": 1.8 }, cap);
    this.pigues = el("g", { fill: "hsl(18 60% 52%)" }, cap);
    this.pigues2 = el("g", { fill: "hsl(18 60% 52%)" }, cap);
    for (const g of [this.pigues, this.pigues2]) for (const [px, py] of [[0, 0], [-2.2, 1.4], [0.4, 2.6]]) el("circle", { cx: px, cy: py, r: 0.85 }, g);
    this.orella = el("g", {}, cap);
    el("ellipse", { rx: 3.3, ry: 4.3, fill: "var(--pell-fosca, hsl(36 80% 62%))", stroke: linia, "stroke-width": 1.5 }, this.orella);
    el("path", { d: "M 1 -1.8 Q -1.4 -1 -0.6 1.6", fill: "none", stroke: linia, "stroke-width": 1.1, "stroke-linecap": "round" }, this.orella);
    this.nas = el("path", { fill: "none", stroke: linia, "stroke-width": 1.5, "stroke-linecap": "round" }, cap);
    this.ulls = [0, 1].map(() => {
      const g = el("g", {}, cap);
      const obert = el("g", {}, g);
      const blanc = null;
      const nina = el("ellipse", { rx: 1.75, ry: 2.3, fill: linia }, obert);
      const brill = el("circle", { r: 0.6, fill: "#FFFDF6" }, obert);
      const feliç = el("path", { d: "M -2.4 0.8 Q 0 -2.6 2.4 0.8", fill: "none", stroke: linia, "stroke-width": 1.8, "stroke-linecap": "round" }, g);
      return { g, obert, blanc, nina, brill, feliç };
    });
    this.boca = el("path", { fill: "none", stroke: linia, "stroke-width": 1.7, "stroke-linecap": "round", "stroke-linejoin": "round" }, cap);
    this.pel = el("path", { d: CABELL, fill: "var(--cabell, #1E1712)", stroke: linia, "stroke-width": 1.5, "stroke-linejoin": "round" }, cap);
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
    this.arrel.style.transform = `translate3d(${f1(this.x - this.w / 2)}px, ${f1(-this.y + (this.mida - peus))}px, 0) scale(${this.escala.toFixed(3)})`;
    this.arrel.style.transformOrigin = `50% ${f1(peus)}px`;
    this.arrel.style.opacity = this.opacitat.toFixed(3);
  }

  // ── the clock ──
  _avanca(dt) {
    // inline custom property set by tema.js: no style recalculation every frame (was getComputedStyle)
    const v = Number(document.documentElement.style.getPropertyValue("--velocitat")) || 1;
    let resta = dt * v;
    while (resta > 1e-6) {
      const h = Math.min(PAS, resta);
      resta -= h;
      this.t += h;
      for (const f of [...this.feines]) f(h);
      this._vida(h);
      this.gir.pas(h);
      for (const k of ["incl", "cap", "sy", "alt", "rot"]) this.m[k].pas(h);
      for (const k of ["bL", "bN", "cL", "cN"]) { this.m[k][0].pas(h); this.m[k][1].pas(h); }
      const capV = this.m.cap.v + this.m.incl.v + this.m.alt.v * 2;
      this.cabell.obj = clamp(-capV * 0.08, -14, 14);
      this.cabell.pas(h);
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
    this.cos.setAttribute("transform", `translate(0 ${f1(-m.alt.x)}) scale(${(s * sx).toFixed(3)} ${sy.toFixed(3)}) rotate(${f1(m.rot.x)} 0 -48)`);
    const om = clamp(1 - m.alt.x / 70, 0.35, 1);
    this.ombra.setAttribute("rx", f1(17 * om * this.escala));
    this.ombra.setAttribute("opacity", om.toFixed(2));

    // hips, lean, shoulders, neck (units; y up is negative)
    const H = [0, -34];
    const inc = m.incl.x * RAD;
    const rotP = (px, py) => [H[0] + px * Math.cos(inc) - py * Math.sin(inc), H[1] + px * Math.sin(inc) + py * Math.cos(inc)];
    this.tors.setAttribute("transform", `translate(0 -34) rotate(${f1(m.incl.x)})`);
    const ampleEsp = lerp(8.6, 2.4, perfil), ampleMal = lerp(4.6, 1.6, perfil);

    // limbs: two segments, angles from straight down (+ = forward)
    const membre = (d, arrel, [a, b], [l1, l2], extra = 0) => {
      const a1 = (a + extra) * RAD, a2 = (a + extra + b) * RAD;
      const j = [arrel[0] + Math.sin(a1) * l1, arrel[1] + Math.cos(a1) * l1];
      const e = [j[0] + Math.sin(a2) * l2, j[1] + Math.cos(a2) * l2];
      const path = `M ${f1(arrel[0])} ${f1(arrel[1])} L ${f1(j[0])} ${f1(j[1])} L ${f1(e[0])} ${f1(e[1])}`;
      d.vora.setAttribute("d", path);
      d.ple.setAttribute("d", path);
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
    this.maObjecte.setAttribute("transform", `translate(${f1(bn.e[0])} ${f1(bn.e[1])}) rotate(${f1(-(m.bN[0].x + m.bN[1].x + m.incl.x) * 0.6)})`);

    // head: on the neck, tilted by its own spring; face features slide with the turn
    const coll = rotP(0, -28);
    const capInc = m.incl.x * 0.6 + m.cap.x;
    const C = [coll[0] + Math.sin(capInc * RAD) * 16.5, coll[1] - Math.cos(capInc * RAD) * 16.5];
    this.cap.setAttribute("transform", `translate(${f1(C[0])} ${f1(C[1])}) rotate(${f1(capInc)}) scale(1.14)`);
    this.pel.setAttribute("transform", `translate(${f1(lerp(1.8, -1.6, perfil))} 0) rotate(${f1(this.cabell.x)} 0 -8) scale(1.1)`);
    this.orella.setAttribute("transform", `translate(${f1(lerp(-15, -5.2, perfil))} 2) scale(${lerp(-1, 0.9, perfil).toFixed(2)} ${lerp(1, 0.9, perfil).toFixed(2)})`);
    this.orellaDarrere.setAttribute("cx", f1(lerp(15.4, 12, perfil)));
    this.orellaDarrere.setAttribute("cy", "1.2");
    this.orellaDarrere.setAttribute("opacity", perfil > 0.45 ? "0" : "1");
    this.pigues.setAttribute("transform", `translate(${f1(lerp(-9.4, 5.2, perfil))} 3.6)`);
    this.pigues2.setAttribute("transform", "translate(9.6 3.6) scale(-1 1)");
    this.pigues2.setAttribute("opacity", clamp(1 - perfil * 2, 0, 1).toFixed(2));
    this.nas.setAttribute("d", `M ${f1(lerp(0, 14.4, perfil))} ${f1(lerp(1.6, -0.6, perfil))} q ${f1(lerp(1.2, 2.2, perfil))} 1.8 ${f1(lerp(-1.4, -0.2, perfil))} 2.6`);
    const mx = this.mirada.x.x * 1.1, my = this.mirada.y.x * 0.9;
    const xs = [lerp(-5.4, 3.4, perfil), lerp(5.4, 9.2, perfil)];
    this.ulls.forEach((u, k) => {
      u.g.setAttribute("transform", `translate(${f1(xs[k])} -2.2)`);
      const gran = this.cara === "sorpres" ? 1.3 : 1;
      const esc = Math.max(0.08, (1 - this.parpella) * gran);
      u.obert.setAttribute("transform", `scale(${gran.toFixed(2)} ${esc.toFixed(2)})`);
      u.obert.setAttribute("opacity", this.cara === "content" ? "0" : "1");
      u.feliç.setAttribute("opacity", this.cara === "content" ? "1" : "0");
      u.nina.setAttribute("cx", f1(clamp(mx + perfil * 0.5, -1, 1.1)));
      u.nina.setAttribute("cy", f1(my));
      u.brill.setAttribute("cx", f1(clamp(mx + perfil * 0.5, -1, 1.1) + 0.6));
      u.brill.setAttribute("cy", f1(my - 0.7));
      if (k === 0) u.g.setAttribute("opacity", perfil > 0.85 ? "0.0" : "1"); // the far eye hides in profile
    });
    const bx = lerp(0, 8.4, perfil);
    if (this.cara === "sorpres") {
      this.boca.setAttribute("d", `M ${f1(bx - 1.6)} 8 a 1.8 2.3 0 1 0 3.6 0 a 1.8 2.3 0 1 0 -3.6 0`);
      this.boca.setAttribute("fill", "hsl(8 60% 36%)");
    } else if (this.cara === "content") {
      this.boca.setAttribute("d", `M ${f1(bx - 4.6)} 5.4 Q ${f1(bx)} 12.6 ${f1(bx + 4.6)} 5.4 Z`);
      this.boca.setAttribute("fill", "hsl(8 60% 36%)");
    } else {
      this.boca.setAttribute("d", `M ${f1(bx - 4.2)} 6 Q ${f1(bx)} 10.4 ${f1(bx + 4.2)} 6`);
      this.boca.setAttribute("fill", "none");
    }
    // dust puffs
    while (this.grupPols.childElementCount < this.pols.length) el("circle", {}, this.grupPols);
    [...this.grupPols.children].forEach((c, k) => {
      const p = this.pols[k];
      if (!p) { c.setAttribute("r", "0"); return; }
      const u = p.t / p.vida;
      c.setAttribute("cx", f1(p.x));
      c.setAttribute("cy", f1(p.y));
      c.setAttribute("r", f1(p.r * (0.6 + u)));
      c.setAttribute("opacity", (1 - u).toFixed(2));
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

  gira(cap) {
    return this._cua(() => this._gira(cap));
  }

  async _gira(cap) {
    const obj = cap === "dreta" ? 1 : cap === "esquerra" ? -1 : 0;
    if (this._quiet()) { this.gir.salta(obj); return; }
    if (Math.abs(this.gir.x - obj) < 0.05) return;
    this.gir.obj = obj;
    this.m.cap.v += (obj - this.gir.x) * 30; // the head leads the turn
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
    this.gir.obj = 0;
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
    this.pare.append(b);
    const amplePare = this.pare.clientWidth;
    const w = b.offsetWidth;
    const left = clamp(this.x - w / 2, 4, Math.max(4, amplePare - w - 4));
    b.style.left = `${left}px`;
    b.style.bottom = `${this.y + this.mida * 0.98}px`;
    b.style.setProperty("--cua", `${clamp(this.x - left, 16, w - 16)}px`);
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

  estat() {
    const r = this.svg.getBoundingClientRect();
    return { x: this.x, y: this.y, mida: this.mida, mirant: this.gir.obj > 0.3 ? "dreta" : this.gir.obj < -0.3 ? "esquerra" : "front",
      vx: (r.left + r.width / 2) / innerWidth, vy: r.bottom / innerHeight };
  }

  destrueix() {
    this.destruit = true;
    tots.delete(this);
    this.arrel.remove();
    this.bombolla?.remove();
    clearTimeout(this.tempsBombolla);
  }
}

/** The character inside `contenidor` (position: relative/absolute). x, y in px from its bottom-left corner. */
export function crearPersonatge(contenidor, opcions = {}) {
  return new Personatge(contenidor, opcions);
}
