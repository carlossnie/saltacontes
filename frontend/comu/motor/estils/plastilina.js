// Style pack «Plastilina»: soft modelling clay. Chunky rounded forms, light from the top-left baked into radial
// gradients, a wet highlight, no outlines (a darker rim of the same hue), jelly springs and stop-motion at 15 fps with
// a tiny "hand-moved" jitter. Skill: .claude/skills/estil-plastilina.
const K = {
  verd: ["#B6E27A", "#7CC242", "#4E8A22"], groc: ["#FFE79A", "#FFD45C", "#E0A92B"], taronja: ["#FFB27A", "#FF8A3D", "#D35F14"],
  verdFosc: ["#86C25A", "#5AA02C", "#3B6E19"], rosa: ["#FFC9D6", "#FF9EB5", "#E06F8C"], lila: ["#E3D3FF", "#C2A6F2", "#8E6CC9"],
  blau: ["#BFE6FF", "#8CCBF2", "#5A9BC8"], marro: ["#C99A73", "#A87450", "#7A4F30"], blanc: ["#FFFFFF", "#F5F1EA", "#D9D1C3"],
  cel: ["#DDF2FF", "#BEE3F8", "#A6D5F2"], pedra: ["#DCD6EA", "#B3ABC9", "#857BA3"],
  pell: ["#E8B48A", "#C68B59", "#9A6438"], cabell: ["#6A4A36", "#3A2416", "#22140C"], gespa: ["#A8DB7E", "#86C25A", "#5E9A39"],
};
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;
/** A lump of clay: gradient fill, darker rim, and a soft wet highlight up-left. */
const fang = (d, c, {brill = true, bx = 0, by = 0, br = 0} = {}) =>
  `<path d="${d}" fill="url(#pl-${c})" stroke="${K[c][2]}" stroke-width="2.5" stroke-linejoin="round"/>` +
  (brill && br ? `<ellipse cx="${bx}" cy="${by}" rx="${br}" ry="${br * 0.55}" fill="#fff" opacity=".42" filter="url(#pl-suau)" transform="rotate(-25 ${bx} ${by})"/>` : "");
const bola = (cx, cy, rx, ry, c) => fang(ell(cx, cy, rx, ry), c, {bx: cx - rx * 0.35, by: cy - ry * 0.45, br: Math.min(rx, ry) * 0.35});

const drac = () => `
  <g data-part="cua" data-pivot="-55 -75">
    ${fang("M -46 -100 C -112 -102 -156 -74 -166 -30 C -170 -8 -144 -2 -136 -20 C -126 -48 -100 -60 -46 -54 Z", "verd", {bx: -110, by: -86, br: 14})}
    ${bola(-160, -24, 16, 14, "taronja")}
  </g>
  <g data-part="ala" data-pivot="-10 -128">
    ${fang("M -8 -126 C -36 -192 -92 -220 -134 -208 C -114 -186 -114 -166 -124 -150 C -100 -156 -82 -146 -72 -132 C -54 -138 -30 -128 -8 -108 Z", "verdFosc", {bx: -70, by: -180, br: 12})}
  </g>
  <g data-part="pota-e" data-pivot="-30 -42">${bola(-30, -18, 30, 22, "verdFosc")}</g>
  <g>
    ${[205, 232, 259].map((a) => {
      const r = (a * Math.PI) / 180;
      return bola(84 * Math.cos(r), -88 + 72 * Math.sin(r), 17, 17, "taronja");
    }).join("")}
    ${bola(0, -86, 84, 72, "verd")}
    ${bola(24, -74, 48, 52, "groc")}
  </g>
  <g data-part="pota-d" data-pivot="32 -42">${bola(36, -18, 32, 22, "verd")}</g>
  <g data-part="cap" data-pivot="42 -128">
    ${bola(50, -222, 12, 20, "groc")}${bola(94, -226, 12, 20, "groc")}
    ${bola(78, -170, 58, 50, "verd")}
    ${bola(128, -150, 40, 30, "verd")}
    <circle cx="152" cy="-160" r="4.5" fill="${K.verd[2]}"/>
    ${bola(104, -140, 12, 8, "rosa")}
    <g data-ull="84 -182">${bola(84, -182, 22, 24, "blanc")}<circle cx="90" cy="-180" r="11" fill="#1d1a16"/><circle cx="94" cy="-185" r="3.5" fill="#fff"/></g>
    <g class="boca boca-neutre"><path d="M 112 -136 q 16 7 34 -2" fill="none" stroke="#3c2a1e" stroke-width="6" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 108 -140 Q 128 -110 152 -140 Z" fill="#5A2A1F" stroke="#3c2a1e" stroke-width="3" stroke-linejoin="round"/>${bola(130, -126, 9, 5, "rosa")}</g>
    <g class="boca boca-trist"><path d="M 112 -127 q 16 -12 34 0" fill="none" stroke="#3c2a1e" stroke-width="6" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres">${bola(130, -131, 9, 11, "marro")}</g>
  </g>`;

const castell = () => `
  ${fang("M 640 500 C 680 432 760 414 800 414 C 840 414 920 432 960 500 Z", "gespa", {bx: 760, by: 436, br: 26})}
  ${fang("M 742 470 Q 740 340 760 338 L 842 338 Q 860 340 858 470 Z", "rosa", {bx: 770, by: 360, br: 14})}
  ${[756, 786, 816].map((x) => bola(x + 12, 330, 14, 12, "rosa")).join("")}
  ${fang("M 712 470 Q 710 300 724 292 L 756 292 Q 768 300 766 470 Z", "lila", {bx: 726, by: 312, br: 9})}
  ${fang("M 834 470 Q 832 300 846 292 L 878 292 Q 890 300 888 470 Z", "lila", {bx: 848, by: 312, br: 9})}
  ${fang("M 702 300 Q 739 210 776 300 Z", "taronja", {bx: 728, by: 270, br: 9})}
  ${fang("M 824 300 Q 861 210 898 300 Z", "taronja", {bx: 850, by: 270, br: 9})}
  ${fang("M 784 470 L 784 424 Q 800 392 816 424 L 816 470 Z", "marro", {brill: false})}
  ${bola(739, 338, 9, 12, "groc")}${bola(861, 338, 9, 12, "groc")}`;

const arbre = (x, s = 1) => `<g transform="translate(${x} 500) scale(${s})">${fang("M -12 0 Q -10 -60 -6 -100 L 8 -100 Q 12 -60 12 0 Z", "marro", {brill: false})}${bola(0, -140, 62, 56, "verdFosc")}${bola(-30, -160, 30, 26, "verd")}</g>`;
const muntanya = () => fang("M 600 500 C 680 420 760 262 830 225 C 884 252 966 384 1080 500 Z", "pedra", {brill: false}) + fang("M 790 264 L 830 225 L 870 260 L 852 272 L 832 258 L 812 276 Z", "blanc", {brill: false});
// La nena (same rig and geometry as in the other styles), modelled in clay.
const nena = () => `
  <g data-part="pota-e" data-pivot="-12 -64">${fang("M -19 -66 L -6 -66 L -7 -14 L -18 -14 Z", "pell", {brill: false})}${bola(-12, -9, 16, 10, "blau")}</g>
  <g data-part="braç-e" data-pivot="-20 -128">${fang("M -24 -132 C -36 -116 -42 -100 -42 -86 C -42 -79 -32 -79 -32 -86 C -32 -100 -26 -112 -14 -124 Z", "pell", {brill: false})}</g>
  <g>${fang("M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z", "lila", {bx: -14, by: -112, br: 10})}${bola(0, -112, 6, 6, "groc")}</g>
  <g data-part="pota-d" data-pivot="12 -64">${fang("M 6 -66 L 19 -66 L 18 -14 L 7 -14 Z", "pell", {brill: false})}${bola(14, -9, 16, 10, "blau")}</g>
  <g data-part="braç-d" data-pivot="20 -128">${fang("M 14 -124 C 26 -112 32 -100 32 -86 C 32 -79 42 -79 42 -86 C 42 -100 36 -116 24 -132 Z", "pell", {brill: false})}</g>
  <g data-part="cap" data-pivot="0 -140">
    ${bola(-38, -178, 17, 19, "cabell")}${bola(42, -178, 17, 19, "cabell")}${bola(2, -180, 39, 38, "pell")}${fang("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z", "cabell", {brill: false})}
    <ellipse cx="-12" cy="-164" rx="7" ry="4.5" fill="#FF9EB5" opacity=".8"/><ellipse cx="28" cy="-164" rx="7" ry="4.5" fill="#FF9EB5" opacity=".8"/>
    <g data-ull="-3 -180">${bola(-3, -180, 9, 10, "blanc")}<circle cx="-1" cy="-179" r="5" fill="#1d1d1d"/><circle cx="0.5" cy="-181" r="1.6" fill="#fff"/></g>
    <g data-ull="21 -180">${bola(21, -180, 9, 10, "blanc")}<circle cx="23" cy="-179" r="5" fill="#1d1d1d"/><circle cx="24.5" cy="-181" r="1.6" fill="#fff"/></g>
    <g class="boca boca-neutre"><path d="M 2 -161 Q 9 -158 16 -161" fill="none" stroke="#5A2A1F" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 0 -164 Q 9 -151 18 -164" fill="none" stroke="#5A2A1F" stroke-width="4.0" stroke-linecap="round"/></g>
    <g class="boca boca-trist"><path d="M 2 -156 Q 9 -162 16 -156" fill="none" stroke="#5A2A1F" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres"><path d="${ell(9, -159, 4, 5.5)}" fill="#5A2A1F"/></g>
  </g>`;

const flor = (x, c) => `${bola(x, 488, 8, 8, c)}`;

export default {
  id: "plastilina",
  nom: "Plastilina",
  centre: 88,
  passos: 15, // stop-motion on twos (at 30 fps): clay is moved by hand between photos
  molles: {cos: {f: 2.3, z: 0.24}, cua: {f: 2, z: 0.32}, ala: {f: 2.8, z: 0.36}, cap: {f: 2.4, z: 0.38}}, // jelly
  css: `.estil-plastilina { background: linear-gradient(#CFEAFB, #EAF6FF 70%); }
    .estil-plastilina::after { content: ""; position: absolute; inset: 0; pointer-events: none; mix-blend-mode: multiply; opacity: .35;
      background-image: url("data:image/svg+xml;utf8,${encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200"><filter id="f"><feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="2" seed="3"/><feColorMatrix values="0 0 0 0 .5 0 0 0 0 .45 0 0 0 0 .4 0 0 0 .35 0"/></filter><rect width="200" height="200" filter="url(#f)"/></svg>',
      )}"); }`,
  defs:
    Object.entries(K).map(([n, [l, b, d]]) => `<radialGradient id="pl-${n}" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="${l}"/><stop offset=".55" stop-color="${b}"/><stop offset="1" stop-color="${d}"/></radialGradient>`).join("") +
    `<filter id="pl-suau" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>
     <filter id="pl-ombra" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="8" stdDeviation="6" flood-color="#2b3a4a" flood-opacity=".22"/></filter>`,
  fons: (lloc) => `
    ${bola(1040, 110, 52, 52, "groc")}
    <g opacity=".97">${bola(230, 118, 46, 30, "blanc")}${bola(282, 100, 52, 40, "blanc")}${bola(334, 120, 40, 28, "blanc")}${bola(620, 86, 34, 22, "blanc")}${bola(660, 76, 38, 28, "blanc")}</g>
    ${fang("M -30 500 C 120 360 330 350 520 450 C 600 410 680 410 740 470 C 780 488 820 506 870 524 L -30 524 Z", "gespa", {brill: false})}
    ${fang("M 770 524 C 820 510 850 496 880 488 C 960 400 1120 370 1240 410 L 1240 524 L 770 524 Z", "gespa", {brill: false})}
    ${arbre(92)}${lloc === "muntanya" ? muntanya() : ""}${lloc === "bosc" ? arbre(340, 0.85) + arbre(990, 1.05) : ""}
    <g filter="url(#pl-ombra)">${lloc === "castell" ? castell() : ""}</g>
    ${fang("M -30 490 C 300 478 700 500 1000 486 C 1100 482 1180 488 1240 486 L 1240 640 L -30 640 Z", "gespa", {brill: false})}
    ${[180, 260, 560, 980, 1100].map((x, i) => flor(x, ["rosa", "groc", "lila", "taronja", "rosa"][i])).join("")}`,
  espurna: (i) => bola(0, 0, 10, 10, ["rosa", "groc", "lila", "taronja", "blau"][i % 5]),
  llocs: ["castell", "bosc", "muntanya"],
  personatges: {drac, nena},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  prepara: (e) => e.capa("actors").setAttribute("filter", "url(#pl-ombra)"),
  // each "photo" the puppet sits a fraction of a pixel elsewhere: the hand-moved look of stop-motion
  tick(e) {
    const q = Math.floor(e.t * 15);
    const j = (n) => ((Math.sin(q * 12.9898 + n * 78.233) * 43758.5453) % 1) * 0.9;
    e.capa("actors").setAttribute("transform", `translate(${j(1).toFixed(2)} ${j(2).toFixed(2)})`);
  },
};
