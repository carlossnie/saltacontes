// Style pack «Plastilina»: soft modelling clay. Chunky rounded forms, light from the top-left baked into radial
// gradients, a wet highlight, no outlines (a darker rim of the same hue), jelly springs and stop-motion at 15 fps with
// a tiny "hand-moved" jitter. Skill: .claude/skills/estil-plastilina.
const K = {
  verd: ["#B6E27A", "#7CC242", "#4E8A22"], groc: ["#FFE79A", "#FFD45C", "#E0A92B"], taronja: ["#FFB27A", "#FF8A3D", "#D35F14"],
  verdFosc: ["#86C25A", "#5AA02C", "#3B6E19"], rosa: ["#FFC9D6", "#FF9EB5", "#E06F8C"], lila: ["#E3D3FF", "#C2A6F2", "#8E6CC9"],
  lilaFosc: ["#A986D6", "#7A52AD", "#52327D"], blau: ["#BFE6FF", "#8CCBF2", "#5A9BC8"], blauFosc: ["#84BCE6", "#4F8EC2", "#306491"],
  marro: ["#C99A73", "#A87450", "#7A4F30"], marroFosc: ["#9E714F", "#7A4F30", "#52331C"], blanc: ["#FFFFFF", "#F5F1EA", "#D9D1C3"],
  cel: ["#DDF2FF", "#BEE3F8", "#A6D5F2"], pedra: ["#DCD6EA", "#B3ABC9", "#857BA3"], roca: ["#C9BAAC", "#A39282", "#756657"],
  pell: ["#E8B48A", "#C68B59", "#9A6438"], pellFosca: ["#B8845E", "#8D5A3B", "#613B22"], pellClara: ["#FCE2C8", "#F1C9A5", "#CC9B72"],
  pellMitja: ["#F0C298", "#D9A06E", "#A87143"], pellBruna: ["#D9A078", "#B57A52", "#865432"],
  cabell: ["#6A4A36", "#3A2416", "#22140C"], cabellFosc: ["#4D3B32", "#261B16", "#140D0A"], ros: ["#FFDF8A", "#E8B04A", "#B88122"],
  gespa: ["#A8DB7E", "#86C25A", "#5E9A39"], vermell: ["#FF907D", "#E4573E", "#B0321E"],
  gris: ["#E6EAF0", "#B9C0CA", "#87909E"], grisFosc: ["#B3BBC6", "#848E9B", "#5A6370"],
  beix: ["#EFE4D2", "#C9B79C", "#9A866B"], beixFosc: ["#CAB89E", "#A08D72", "#73624A"],
  turquesa: ["#92E3D7", "#4FB3A6", "#2D8277"], turquesaFosc: ["#69BFB2", "#358C80", "#1E6057"],
  sorra: ["#FCE7B8", "#EBCB8B", "#C29C55"], aigua: ["#B3E2FC", "#74B8E4", "#4689B8"], covaFosc: ["#695850", "#42342F", "#241B18"],
};
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;
/** A lump of clay: gradient fill, darker rim, and a soft wet highlight up-left (gradient, no blur filter). */
const fang = (d, c, {brill = true, bx = 0, by = 0, br = 0} = {}) =>
  `<path d="${d}" fill="url(#pl-${c})" stroke="${K[c][2]}" stroke-width="2.5" stroke-linejoin="round"/>` +
  (brill && br ? `<ellipse cx="${bx}" cy="${by}" rx="${(br * 1.25).toFixed(1)}" ry="${(br * 0.72).toFixed(1)}" fill="url(#pl-brill)" transform="rotate(-25 ${bx} ${by})"/>` : "");
const bola = (cx, cy, rx, ry, c) => fang(ell(cx, cy, rx, ry), c, {bx: cx - rx * 0.35, by: cy - ry * 0.45, br: Math.min(rx, ry) * 0.35});
const ull = (cx, cy, rx = 9, ry = 10, pr = 5) =>
  `<g data-ull="${cx} ${cy}">${bola(cx, cy, rx, ry, "blanc")}<circle cx="${cx + 2}" cy="${cy + 1}" r="${pr}" fill="#1d1d1d"/><circle cx="${cx + 2 + pr * 0.32}" cy="${cy - pr * 0.32}" r="${(pr * 0.32).toFixed(1)}" fill="#fff"/></g>`;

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
    ${ull(-3, -180)}${ull(21, -180)}
    <g class="boca boca-neutre"><path d="M 2 -161 Q 9 -158 16 -161" fill="none" stroke="#5A2A1F" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 0 -164 Q 9 -151 18 -164" fill="none" stroke="#5A2A1F" stroke-width="4.0" stroke-linecap="round"/></g>
    <g class="boca boca-trist"><path d="M 2 -156 Q 9 -162 16 -156" fill="none" stroke="#5A2A1F" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres"><path d="${ell(9, -159, 4, 5.5)}" fill="#5A2A1F"/></g>
  </g>`;

// ── shared clay biped (nen, princesa, cavaller, bruixa): same rig and pivots as nena ──
const cara = (x, y) => `
  <ellipse cx="${x - 14}" cy="${y + 16}" rx="7" ry="4.5" fill="#FF9EB5" opacity=".8"/><ellipse cx="${x + 26}" cy="${y + 16}" rx="7" ry="4.5" fill="#FF9EB5" opacity=".8"/>
  ${ull(x - 5, y)}${ull(x + 19, y)}
  <g class="boca boca-neutre"><path d="M ${x} ${y + 19} Q ${x + 7} ${y + 22} ${x + 14} ${y + 19}" fill="none" stroke="#5A2A1F" stroke-width="3.5" stroke-linecap="round"/></g>
  <g class="boca boca-content"><path d="M ${x - 2} ${y + 16} Q ${x + 7} ${y + 29} ${x + 16} ${y + 16}" fill="none" stroke="#5A2A1F" stroke-width="4" stroke-linecap="round"/></g>
  <g class="boca boca-trist"><path d="M ${x} ${y + 24} Q ${x + 7} ${y + 18} ${x + 14} ${y + 24}" fill="none" stroke="#5A2A1F" stroke-width="3.5" stroke-linecap="round"/></g>
  <g class="boca boca-sorpres"><path d="${ell(x + 7, y + 21, 4.5, 5.5)}" fill="#5A2A1F"/></g>`;

const VESTIT_CURT = "M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z";
const VESTIT_LLARG = "M -22 -134 C -34 -100 -48 -52 -54 -24 C -20 -16 20 -16 54 -24 C 48 -52 34 -100 22 -134 C 10 -140 -10 -140 -22 -134 Z";

const persona = (o) => {
  const cuixa = o.llarg ? -30 : o.cuixa ?? -66;
  const cama = (x) =>
    fang(`M ${x - 6.5} ${cuixa} L ${x + 6.5} ${cuixa} L ${x + 5.5} -14 L ${x - 5.5} -14 Z`, o.cames ?? o.pell, {brill: false}) +
    bola(x, -9, 16, 10, o.sabata);
  const ma = (x) => bola(x, -84, 8, 8, o.pell);
  const potaE = `<g data-part="pota-e" data-pivot="-12 -64">${cama(-12)}</g>`;
  const potaD = `<g data-part="pota-d" data-pivot="12 -64">${cama(12)}</g>`;
  return `${potaE}${o.llarg ? potaD : ""}
  <g data-part="braç-e" data-pivot="-20 -128">${fang("M -24 -132 C -36 -116 -42 -100 -42 -88 L -32 -88 C -32 -100 -26 -112 -14 -124 Z", o.maniga ?? o.pell, {brill: false})}${ma(-37)}</g>
  <g>${o.cos}</g>${o.llarg ? "" : potaD}
  <g data-part="braç-d" data-pivot="20 -128">${o.ma ?? ""}${fang("M 14 -124 C 26 -112 32 -100 32 -88 L 42 -88 C 42 -100 36 -116 24 -132 Z", o.maniga ?? o.pell, {brill: false})}${ma(37)}</g>
  <g data-part="cap" data-pivot="0 -140">${o.darrere ?? ""}${bola(2, -180, 39, 38, o.pell)}${o.davant ?? ""}${cara(2, -180)}${o.barret ?? ""}</g>`;
};

const nen = () => persona({
  pell: "pellFosca", sabata: "taronja", cuixa: -60, maniga: "verd",
  cos: fang("M -22 -134 C -28 -112 -30 -92 -30 -78 L 30 -78 C 30 -92 28 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "verd", {bx: -10, by: -112, br: 10}) +
    bola(0, -104, 16, 4, "groc") +
    fang("M -31 -82 L 31 -82 L 33 -56 L 4 -56 L 0 -68 L -4 -56 L -33 -56 Z", "blauFosc", {bx: -14, by: -72, br: 8}),
  davant: fang("M -37 -182 C -44 -222 -2 -232 18 -224 C 42 -224 48 -200 41 -182 C 34 -196 20 -200 8 -196 C -6 -204 -24 -200 -37 -182 Z", "cabellFosc", {bx: -10, by: -214, br: 10}) +
    bola(-30, -206, 10, 10, "cabellFosc") + bola(34, -208, 10, 10, "cabellFosc"),
});

const princesa = () => persona({
  pell: "pellClara", sabata: "rosa", llarg: true, maniga: "rosa",
  cos: fang(VESTIT_LLARG, "rosa", {bx: -16, by: -92, br: 14}) +
    bola(0, -114, 7, 7, "groc") + bola(-26, -34, 12, 8, "lila") + bola(0, -30, 12, 8, "lila") + bola(26, -34, 12, 8, "lila"),
  darrere: fang("M -38 -190 C -54 -160 -56 -140 -48 -128 C -24 -132 28 -132 52 -128 C 60 -140 58 -160 42 -190 Z", "ros", {brill: false}),
  davant: fang("M -37 -186 C -36 -226 40 -228 41 -186 C 28 -204 10 -208 -2 -200 C -14 -208 -28 -202 -37 -186 Z", "ros", {bx: -8, by: -212, br: 10}),
  barret: fang("M -20 -212 L -16 -238 L -5 -222 L 3 -244 L 11 -222 L 22 -238 L 24 -212 Q 2 -206 -20 -212 Z", "groc", {bx: -2, by: -224, br: 6}) +
    bola(3, -216, 4.5, 4.5, "vermell"),
});

const cavaller = () => persona({
  pell: "pellMitja", sabata: "marroFosc", cames: "grisFosc", maniga: "gris",
  cos: fang(VESTIT_CURT, "gris", {bx: -14, by: -112, br: 10}) +
    fang("M -16 -132 L 16 -132 L 26 -62 L -26 -62 Z", "vermell", {bx: -4, by: -108, br: 8}) +
    fang("M -6 -116 L 6 -116 L 6 -104 L 18 -104 L 18 -92 L 6 -92 L 6 -78 L -6 -78 L -6 -92 L -18 -92 L -18 -104 L -6 -104 Z", "groc", {brill: false}),
  ma: fang("M 33 -90 L 37 -158 Q 41 -168 45 -158 L 47 -90 Z", "gris", {bx: 39, by: -136, br: 5}) +
    bola(40, -92, 14, 4.5, "groc"),
  davant: fang("M -40 -180 C -42 -232 46 -232 44 -180 L 44 -166 L 32 -168 C 32 -184 30 -198 26 -200 L -22 -200 C -28 -196 -28 -184 -28 -168 L -40 -166 Z", "gris", {bx: -8, by: -214, br: 12}),
  barret: fang("M 0 -214 C -8 -246 18 -260 36 -250 C 22 -246 14 -236 10 -214 Z", "vermell", {bx: 12, by: -244, br: 7}),
});

const bruixa = () => persona({
  pell: "pellBruna", sabata: "cabell", llarg: true, maniga: "lilaFosc",
  cos: fang(VESTIT_LLARG, "lilaFosc", {bx: -16, by: -92, br: 14}) +
    [[-24, -60], [20, -88], [-10, -34], [30, -40], [-6, -108]].map(([x, y]) => bola(x, y, 6, 6, "groc")).join(""),
  ma: fang("M 26 -40 L 48 -170 L 56 -168 L 34 -38 Z", "marro", {brill: false}) +
    fang("M 20 -42 L 40 -42 Q 46 -12 42 -6 L 14 -6 Q 12 -14 20 -42 Z", "groc", {bx: 26, by: -24, br: 7}),
  darrere: fang("M -40 -188 C -56 -164 -54 -144 -46 -134 C -24 -138 28 -138 50 -134 C 58 -144 60 -164 44 -188 Z", "taronja", {brill: false}),
  davant: fang("M -37 -188 C -30 -206 34 -206 41 -188 C 24 -196 -20 -196 -37 -188 Z", "taronja", {brill: false}),
  barret: fang("M -60 -196 Q 2 -216 64 -196 Q 4 -184 -60 -196 Z", "lilaFosc", {bx: -14, by: -198, br: 10}) +
    fang("M -28 -202 C -20 -242 2 -270 40 -290 C 24 -264 24 -236 34 -204 Q 2 -210 -28 -202 Z", "lilaFosc", {bx: -4, by: -236, br: 10}) +
    bola(2, -212, 26, 5, "groc"),
});

// ── quadrupeds (gat, gos, llop, conill): same rig pivots as dibuixat.js ──
const pota = (x, top, c, w = 8) =>
  fang(`M ${x - w} ${top} L ${x + w} ${top} L ${x + w} -7 C ${x + w} 2 ${x - w} 2 ${x - w} -7 Z`, c, {brill: false});

const morro = (ex, y, mx, my, nas = "cabell") => `
  <ellipse cx="${ex + 4}" cy="${y + 15}" rx="6.5" ry="4" fill="#FF9EB5" opacity=".8"/>
  ${ull(ex, y, 7.5, 8.5, 4.2)}${ull(ex + 20, y, 7.5, 8.5, 4.2)}
  ${bola(mx, my - 9, 6.5, 5, nas)}
  <g class="boca boca-neutre"><path d="M ${mx - 9} ${my} Q ${mx - 4} ${my + 4} ${mx} ${my} Q ${mx + 4} ${my + 4} ${mx + 9} ${my}" fill="none" stroke="#3c2a1e" stroke-width="3" stroke-linecap="round"/></g>
  <g class="boca boca-content"><path d="M ${mx - 11} ${my - 1} Q ${mx} ${my + 13} ${mx + 11} ${my - 1}" fill="none" stroke="#3c2a1e" stroke-width="3.5" stroke-linecap="round"/></g>
  <g class="boca boca-trist"><path d="M ${mx - 8} ${my + 6} Q ${mx} ${my} ${mx + 8} ${my + 6}" fill="none" stroke="#3c2a1e" stroke-width="3" stroke-linecap="round"/></g>
  <g class="boca boca-sorpres">${bola(mx, my + 4, 4.5, 5.5, "marroFosc")}</g>`;

const gat = () => `
  <g data-part="cua" data-pivot="-44 -62">
    ${fang("M -44 -66 C -78 -70 -96 -104 -84 -134 C -80 -144 -66 -140 -68 -130 C -76 -106 -66 -84 -40 -54 Z", "taronja", {bx: -76, by: -112, br: 8})}
  </g>
  <g data-part="pota-e" data-pivot="-28 -48">${pota(-20, -48, "marro", 8)}${pota(-32, -48, "taronja", 8)}</g>
  <g data-part="pota-d" data-pivot="28 -48">${pota(36, -48, "marro", 8)}${pota(24, -48, "taronja", 8)}</g>
  <g>${bola(0, -62, 52, 30, "taronja")}${bola(6, -50, 30, 14, "groc")}${bola(-18, -82, 5, 9, "marro")}${bola(-2, -84, 5, 9, "marro")}</g>
  <g data-part="cap" data-pivot="38 -82">
    ${fang("M 24 -114 Q 26 -148 34 -146 Q 46 -138 50 -124 Z", "taronja", {brill: false})}${fang("M 62 -124 Q 76 -148 84 -144 Q 86 -128 82 -114 Z", "taronja", {brill: false})}
    ${bola(35, -130, 5, 6, "rosa")}${bola(75, -130, 5, 6, "rosa")}
    ${bola(54, -100, 36, 32, "taronja")}
    ${morro(52, -104, 72, -84, "rosa")}
    <path d="M 86 -92 L 104 -96 M 86 -86 L 104 -84" fill="none" stroke="${K.marro[2]}" stroke-width="2.5" stroke-linecap="round"/>
  </g>`;

const gos = () => `
  <g data-part="cua" data-pivot="-54 -80">
    ${fang("M -54 -84 C -74 -98 -82 -122 -72 -134 C -60 -130 -58 -104 -46 -76 Z", "marro", {bx: -68, by: -116, br: 7})}
  </g>
  <g data-part="pota-e" data-pivot="-32 -54">${pota(-22, -54, "marroFosc", 9)}${pota(-36, -54, "marro", 9)}</g>
  <g data-part="pota-d" data-pivot="30 -54">${pota(40, -54, "marroFosc", 9)}${pota(26, -54, "marro", 9)}</g>
  <g>${bola(0, -72, 62, 32, "marro")}${bola(-16, -82, 18, 14, "beix")}</g>
  <g data-part="cap" data-pivot="44 -92">
    ${bola(54, -92, 24, 7, "vermell")}
    ${bola(60, -116, 36, 33, "marro")}${bola(90, -100, 24, 18, "beix")}
    ${morro(56, -122, 100, -96, "cabell")}
    <g>${fang("M 38 -140 C 20 -136 16 -106 26 -92 C 38 -88 48 -110 52 -134 Z", "marroFosc", {bx: 30, by: -120, br: 7})}</g>
  </g>`;

const llop = () => `
  <g data-part="cua" data-pivot="-58 -78">
    ${fang("M -58 -86 C -92 -94 -118 -76 -124 -48 C -106 -50 -94 -44 -88 -36 C -80 -56 -70 -66 -54 -70 Z", "grisFosc", {bx: -92, by: -76, br: 10})}
    ${bola(-110, -46, 14, 9, "blanc")}
  </g>
  <g data-part="pota-e" data-pivot="-34 -60">${pota(-24, -60, "grisFosc", 9)}${pota(-38, -60, "gris", 9)}</g>
  <g data-part="pota-d" data-pivot="32 -60">${pota(42, -60, "grisFosc", 9)}${pota(28, -60, "gris", 9)}</g>
  <g>${bola(0, -80, 66, 34, "grisFosc")}${bola(12, -64, 38, 14, "blanc")}</g>
  <g data-part="cap" data-pivot="46 -100">
    ${fang("M 36 -132 Q 38 -170 46 -166 Q 56 -152 60 -140 Z", "grisFosc", {brill: false})}${fang("M 66 -142 Q 82 -172 90 -164 Q 92 -146 88 -132 Z", "grisFosc", {brill: false})}
    ${bola(62, -122, 36, 32, "grisFosc")}${bola(98, -108, 26, 15, "blanc")}
    ${morro(56, -128, 112, -98, "cabell")}
  </g>`;

const conill = () => `
  <g data-part="cua" data-pivot="-36 -56">${bola(-42, -58, 15, 14, "blanc")}</g>
  <g data-part="pota-e" data-pivot="-14 -30">${bola(-6, -9, 24, 10, "beixFosc")}${bola(-16, -10, 25, 11, "beix")}</g>
  <g data-part="pota-d" data-pivot="22 -40">${pota(28, -40, "beixFosc", 7)}${pota(18, -40, "beix", 7)}</g>
  <g>${bola(0, -48, 40, 36, "beix")}${bola(12, -40, 22, 22, "blanc")}</g>
  <g data-part="cap" data-pivot="26 -78">
    ${fang("M 26 -110 C 14 -140 14 -170 24 -178 C 34 -172 38 -140 36 -110 Z", "beixFosc", {bx: 24, by: -152, br: 6})}
    ${fang("M 40 -110 C 38 -144 46 -174 58 -176 C 66 -168 58 -136 50 -108 Z", "beix", {bx: 50, by: -152, br: 6})}
    ${bola(51, -142, 4.5, 18, "rosa")}
    ${bola(42, -94, 30, 28, "beix")}
    ${morro(36, -100, 62, -82, "rosa")}
  </g>`;

// ── winged (ocell) and swimmer (peix): same rig pivots as dibuixat.js ──
const ocell = () => `
  <g data-part="cua" data-pivot="-26 -54">
    ${fang("M -24 -58 Q -54 -78 -68 -74 Q -62 -62 -70 -50 Q -48 -44 -26 -44 Z", "blauFosc", {bx: -52, by: -64, br: 7})}
  </g>
  <g data-part="pota-e" data-pivot="-6 -26">${fang("M -9 -28 L -3 -28 L -4 -4 L -10 -4 Z", "taronja", {brill: false})}${bola(-8, -3, 9, 4, "taronja")}</g>
  <g data-part="pota-d" data-pivot="8 -26">${fang("M 5 -28 L 11 -28 L 10 -4 L 4 -4 Z", "taronja", {brill: false})}${bola(8, -3, 9, 4, "taronja")}</g>
  <g>${bola(0, -52, 36, 30, "blau")}${bola(10, -42, 22, 16, "groc")}</g>
  <g data-part="ala" data-pivot="-4 -62">
    ${fang("M -4 -64 C -20 -92 -46 -100 -58 -90 C -48 -82 -40 -66 -36 -52 C -22 -50 -10 -54 -4 -64 Z", "blauFosc", {bx: -34, by: -80, br: 8})}
  </g>
  <g data-part="cap" data-pivot="16 -72">
    ${bola(22, -114, 7, 9, "blauFosc")}${bola(32, -112, 6, 8, "blau")}
    ${bola(26, -88, 26, 24, "blau")}
    ${fang("M 46 -94 Q 64 -92 68 -88 Q 62 -82 46 -82 Z", "groc", {bx: 54, by: -90, br: 4})}
    <ellipse cx="30" cy="-77" rx="5.5" ry="3.5" fill="#FF9EB5" opacity=".85"/>
    ${ull(34, -94, 8, 9, 4.5)}
    <g class="boca boca-neutre"><path d="M 48 -87 L 62 -88" fill="none" stroke="${K.groc[2]}" stroke-width="2.5" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 48 -87 L 62 -88" fill="none" stroke="${K.groc[2]}" stroke-width="2.5" stroke-linecap="round"/><path d="M 24 -75 Q 30 -70 36 -75" fill="none" stroke="#3c2a1e" stroke-width="3" stroke-linecap="round"/></g>
    <g class="boca boca-trist"><path d="M 48 -87 L 62 -88" fill="none" stroke="${K.groc[2]}" stroke-width="2.5" stroke-linecap="round"/><path d="M 28 -105 L 40 -101" fill="none" stroke="#3c2a1e" stroke-width="3" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres">${fang("M 47 -84 Q 58 -78 62 -76 Q 52 -74 46 -76 Z", "groc", {brill: false})}</g>
  </g>`;

const peix = () => `
  <g data-part="cua" data-pivot="-42 -46">
    ${fang("M -40 -46 C -56 -60 -72 -76 -82 -76 C -76 -60 -76 -32 -82 -16 C -72 -16 -56 -32 -40 -46 Z", "groc", {bx: -68, by: -56, br: 8})}
  </g>
  <g>${fang("M -22 -70 C -14 -96 18 -96 28 -74 Z", "turquesaFosc", {bx: 2, by: -84, br: 7})}
    ${bola(0, -46, 54, 34, "turquesa")}
    ${bola(-14, -46, 6, 26, "groc")}${bola(6, -46, 6, 28, "groc")}</g>
  <g data-part="ala" data-pivot="10 -38">
    ${fang("M 10 -40 C 0 -28 -10 -22 -20 -24 C -14 -34 -4 -40 10 -40 Z", "turquesaFosc", {bx: -4, by: -32, br: 5})}
  </g>
  <g data-part="cap" data-pivot="24 -46">
    <ellipse cx="30" cy="-35" rx="6.5" ry="4" fill="#FF9EB5" opacity=".85"/>
    ${ull(30, -54, 10, 11, 5.2)}
    <g class="boca boca-neutre"><path d="M 44 -38 Q 48 -35 53 -40" fill="none" stroke="#3c2a1e" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 40 -40 Q 46 -29 54 -40" fill="none" stroke="#3c2a1e" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-trist"><path d="M 42 -34 Q 47 -40 53 -34" fill="none" stroke="#3c2a1e" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres">${bola(48, -38, 4.5, 5.5, "marroFosc")}</g>
  </g>`;

// ── places (all 11 catalogue places modelled in soft clay) ──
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

const casa = () => `
  ${fang("M 844 352 Q 844 302 852 300 L 866 300 Q 872 302 872 368 Z", "vermell", {bx: 854, by: 318, br: 5})}
  ${bola(856, 282, 12, 10, "blanc")}${bola(868, 262, 15, 11, "blanc")}${bola(858, 242, 11, 9, "blanc")}
  ${fang("M 712 492 Q 710 392 722 386 L 878 386 Q 890 392 888 492 Z", "beix", {bx: 750, by: 410, br: 16})}
  ${fang("M 692 394 Q 796 290 800 296 Q 804 290 908 394 Q 800 402 692 394 Z", "taronja", {bx: 774, by: 344, br: 16})}
  ${fang("M 780 492 L 780 436 Q 800 412 820 436 L 820 492 Z", "marro", {brill: false})}${bola(810, 462, 4, 4, "groc")}
  ${bola(746, 428, 17, 15, "blau")}${bola(854, 428, 17, 15, "blau")}`;

const escola = () => `
  ${fang("M 676 492 Q 674 366 688 360 L 912 360 Q 926 366 924 492 Z", "sorra", {bx: 720, by: 388, br: 18})}
  ${fang("M 658 368 Q 800 304 942 368 Q 800 376 658 368 Z", "vermell", {bx: 760, by: 336, br: 16})}
  ${fang("M 772 320 Q 772 272 782 268 L 818 268 Q 828 272 828 320 Z", "sorra", {bx: 788, by: 284, br: 8})}
  ${fang("M 762 274 Q 800 232 838 274 Z", "vermell", {bx: 790, by: 256, br: 8})}
  ${bola(800, 294, 11, 13, "groc")}
  ${fang("M 797 238 L 797 204 L 803 204 L 803 238 Z", "marro", {brill: false})}
  ${fang("M 802 204 Q 820 210 836 202 Q 820 194 802 192 Z", "verd", {bx: 816, by: 200, br: 5})}
  ${bola(800, 340, 17, 17, "blanc")}<path d="M 800 340 L 800 330 M 800 340 L 808 344" fill="none" stroke="${K.marro[2]}" stroke-width="3" stroke-linecap="round"/>
  ${[710, 756, 844, 890].map((x) => bola(x, 400, 15, 16, "blau")).join("")}
  ${fang("M 778 492 L 778 430 Q 800 416 822 430 L 822 492 Z", "blauFosc", {bx: 792, by: 446, br: 8})}`;

const ciutat = () => [
  [640, 380, 90, "rosa", "taronja"], [726, 330, 80, "sorra", "blauFosc"], [802, 296, 92, "lila", "vermell"],
  [890, 352, 84, "verd", "lilaFosc"], [970, 392, 70, "beix", "taronja"],
].map(([x, y, w, paret, teulada]) => `
  ${fang(`M ${x} 492 L ${x} ${y + 8} Q ${x} ${y} ${x + 10} ${y} L ${x + w - 10} ${y} Q ${x + w} ${y} ${x + w} ${y + 8} L ${x + w} 492 Z`, paret, {bx: x + 22, by: y + 26, br: 10})}
  ${fang(`M ${x - 8} ${y + 6} Q ${x + w / 2} ${y - 42} ${x + w + 8} ${y + 6} Z`, teulada, {bx: x + w * 0.42, by: y - 10, br: 9})}
  ${Array.from({length: Math.floor((492 - y - 50) / 46)}, (_, i) => bola(x + 24, y + 28 + i * 46, 10, 12, "groc") + bola(x + w - 24, y + 28 + i * 46, 10, 12, "groc")).join("")}
  ${fang(`M ${x + w / 2 - 12} 492 L ${x + w / 2 - 12} 466 Q ${x + w / 2} 454 ${x + w / 2 + 12} 466 L ${x + w / 2 + 12} 492 Z`, "marro", {brill: false})}`).join("");

const cova = () => `
  ${fang("M 590 500 C 630 390 720 320 830 312 C 950 320 1020 400 1070 500 Z", "roca", {brill: false})}
  ${bola(700, 392, 28, 20, "roca")}${bola(956, 408, 30, 22, "roca")}
  ${fang("M 744 500 C 740 408 900 408 896 500 Z", "covaFosc", {brill: false})}
  ${fang("M 760 426 Q 772 456 782 424 Z", "roca", {brill: false})}${fang("M 858 424 Q 868 454 880 428 Z", "roca", {brill: false})}`;

const ones = (y0, n = 9, x0 = 40, pas = 140) =>
  Array.from({length: n}, (_, i) => bola(x0 + i * pas, y0 + (i % 2) * 20, 26, 7, "cel")).join("");

const vaixell = () => `
  ${fang("M 808 460 L 808 318 L 816 318 L 816 460 Z", "marro", {brill: false})}
  ${fang("M 818 326 C 862 360 880 410 882 446 L 818 446 Z", "blanc", {bx: 842, by: 390, br: 12})}
  ${fang("M 806 340 C 778 380 768 420 768 446 L 806 446 Z", "groc", {bx: 790, by: 404, br: 9})}
  ${fang("M 816 318 Q 834 320 848 326 Q 834 334 816 334 Z", "vermell", {brill: false})}
  ${fang("M 724 448 L 906 448 C 896 482 872 494 840 496 L 780 496 C 750 492 734 478 724 448 Z", "vermell", {bx: 778, by: 468, br: 16})}
  ${bola(814, 468, 54, 4.5, "blanc")}`;

const para_sol = () => `
  ${fang("M 816 496 L 808 352 L 816 352 L 824 496 Z", "marro", {brill: false})}
  ${fang("M 728 376 C 748 316 882 310 902 356 Q 816 374 728 376 Z", "vermell", {bx: 786, by: 338, br: 14})}
  ${fang("M 786 364 C 790 336 816 320 832 318 C 820 334 814 352 814 364 Z", "blanc", {brill: false})}
  ${fang("M 852 358 C 858 340 860 328 858 320 C 878 328 892 342 896 354 Z", "blanc", {brill: false})}
  ${bola(810, 322, 8, 8, "groc")}
  ${fang("M 900 496 L 904 466 L 938 466 L 942 496 Z", "blau", {bx: 916, by: 478, br: 6})}${bola(921, 465, 17, 4, "blauFosc")}`;

const nuvol = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})">
  ${bola(-48, 4, 44, 28, "blanc")}${bola(0, -14, 52, 38, "blanc")}${bola(50, 6, 40, 26, "blanc")}</g>`;

const arcSantMarti = () => [["vermell", 300], ["groc", 276], ["verd", 252], ["blau", 228]]
  .map(([c, r]) => `<path d="M ${640 - r} 520 A ${r} ${r} 0 0 1 ${640 + r} 520" fill="none" stroke="${K[c][1]}" stroke-width="24" stroke-linecap="round" stroke-opacity=".75"/>`).join("");

const riuAigua = () => `
  ${fang("M -30 462 C 240 450 420 480 640 468 C 860 456 1040 478 1240 464 L 1240 542 C 1040 558 860 532 640 548 C 420 562 240 530 -30 544 Z", "aigua", {brill: false})}
  ${ones(488, 8, 60, 160)}${ones(520, 8, 130, 160)}
  ${[740, 770, 860, 890].map((x, i) => fang(`M ${x - 3} 472 Q ${x + (i % 2 ? 6 : -4)} 430 ${x + (i % 2 ? 10 : -6)} ${390 + (i % 2) * 14} L ${x + (i % 2 ? 15 : -1)} ${390 + (i % 2) * 14} Q ${x + (i % 2 ? 11 : 1)} 430 ${x + 3} 472 Z`, "verdFosc", {brill: false})).join("")}
  ${[748, 878].map((x) => bola(x + 6, 418, 7, 16, "marro")).join("")}`;

const flor = (x, c) => `${bola(x, 488, 8, 8, c)}`;

const OBJECTES = {
  castell, casa, escola, ciutat, cova, muntanya,
  bosc: () => arbre(340, 0.85) + arbre(990, 1.05) + arbre(640, 0.8),
  mar: vaixell, platja: para_sol, riu: () => "", cel: () => nuvol(820, 330, 1.3),
};
const TERRA_COLOR = {platja: "sorra", cova: "roca", ciutat: "pedra", escola: "beix"};
const terra = (lloc) => {
  if (lloc === "mar") return fang("M -30 440 C 300 428 700 450 1000 436 C 1100 432 1180 438 1240 436 L 1240 640 L -30 640 Z", "aigua", {brill: false}) + ones(472) + ones(542, 9, 90);
  if (lloc === "cel") return nuvol(120, 520, 1.5) + nuvol(420, 540, 1.7) + nuvol(760, 530, 1.6) + nuvol(1100, 525, 1.5) +
    fang("M -30 530 C 300 516 700 534 1240 520 L 1240 640 L -30 640 Z", "blanc", {brill: false});
  const flors = ["platja", "cova", "ciutat", "escola"].includes(lloc)
    ? ""
    : [180, 260, 560, 980, 1100].map((x, i) => flor(x, ["rosa", "groc", "lila", "taronja", "rosa"][i])).join("");
  return fang("M -30 490 C 300 478 700 500 1000 486 C 1100 482 1180 488 1240 486 L 1240 640 L -30 640 Z", TERRA_COLOR[lloc] ?? "gespa", {brill: false}) +
    (lloc === "riu" ? riuAigua() : "") + flors;
};
const turons = (lloc) => {
  if (lloc === "mar" || lloc === "cel") return "";
  if (lloc === "platja") return fang("M -30 420 C 300 410 700 426 1240 414 L 1240 500 L -30 500 Z", "aigua", {brill: false}) + ones(446, 9, 60);
  return fang("M -30 500 C 120 360 330 350 520 450 C 600 410 680 410 740 470 C 780 488 820 506 870 524 L -30 524 Z", "gespa", {brill: false}) +
    fang("M 770 524 C 820 510 850 496 880 488 C 960 400 1120 370 1240 410 L 1240 524 L 770 524 Z", "gespa", {brill: false}) +
    (["ciutat", "escola", "platja"].includes(lloc) ? "" : arbre(92));
};

export default {
  id: "plastilina",
  nom: "Plastilina",
  centre: 88,
  passos: 15, // stop-motion on twos (at 30 fps): clay is moved by hand between photos
  molles: {cos: {f: 2.3, z: 0.24}, cua: {f: 2, z: 0.32}, ala: {f: 2.8, z: 0.36}, cap: {f: 2.4, z: 0.38}}, // jelly
  css: `.estil-plastilina { position: relative; background: linear-gradient(#CFEAFB, #EAF6FF 70%); }
    .estil-plastilina .actor { filter: url(#pl-ombra); }
    .estil-plastilina::after { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; opacity: .28;
      background-image: url("data:image/svg+xml;utf8,${encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160"><filter id="f"><feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="1" seed="3"/><feColorMatrix values="0 0 0 0 .35 0 0 0 0 .3 0 0 0 0 .25 0 0 0 .32 0"/></filter><rect width="160" height="160" filter="url(#f)"/></svg>',
      )}"); }`,
  defs:
    Object.entries(K).map(([n, [l, b, d]]) => `<radialGradient id="pl-${n}" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="${l}"/><stop offset=".55" stop-color="${b}"/><stop offset="1" stop-color="${d}"/></radialGradient>`).join("") +
    `<radialGradient id="pl-brill"><stop offset="0" stop-color="#fff" stop-opacity=".46"/><stop offset=".55" stop-color="#fff" stop-opacity=".26"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
     <filter id="pl-ombra" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="8" stdDeviation="4.5" flood-color="#2b3a4a" flood-opacity=".22"/></filter>`,
  fons: (lloc) => `
    ${lloc === "cel" ? arcSantMarti() : ""}
    ${bola(1040, 110, 52, 52, "groc")}
    <g opacity=".97">${nuvol(280, 112, 1)}${nuvol(650, 84, 0.72)}${lloc === "cel" ? nuvol(980, 160, 0.78) : ""}</g>
    ${turons(lloc)}
    ${lloc === "mar"
      ? terra(lloc) + `<g filter="url(#pl-ombra)">${vaixell()}</g>`
      : (["bosc", "muntanya", "riu", "cel"].includes(lloc) ? `<g class="heroi">${OBJECTES[lloc]?.() ?? ""}</g>` : `<g class="heroi"><g filter="url(#pl-ombra)">${OBJECTES[lloc]?.() ?? ""}</g></g>`) + terra(lloc)}`,
  objecte: (lloc) => OBJECTES[lloc]?.() ?? "",
  espurna: (i) => bola(0, 0, 10, 10, ["rosa", "groc", "lila", "taronja", "blau"][i % 5]),
  llocs: Object.keys(OBJECTES),
  personatges: {drac, nena, nen, princesa, cavaller, bruixa, gat, gos, llop, conill, ocell, peix},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  // each "photo" the puppet sits a fraction of a pixel elsewhere: the hand-moved look of stop-motion
  tick(e) {
    const q = Math.floor(e.t * 15);
    if (q === e._plQ) return;
    e._plQ = q;
    const j = (n) => ((Math.sin(q * 12.9898 + n * 78.233) * 43758.5453) % 1) * 0.9;
    (e._plActors ??= e.capa("actors")).setAttribute("transform", `translate(${j(1).toFixed(2)} ${j(2).toFixed(2)})`);
  },
};
