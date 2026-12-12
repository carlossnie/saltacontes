// Style pack «Conte dibuixat»: ink and watercolour picture book. Warm paper, brown-black ink slightly off-register
// from a translucent watercolour fill, lines that boil (3 drawings looping at 8 fps). Skill: .claude/skills/estil-conte-dibuixat.
const INK = "#2B2118";
const C = {tomaquet: "#E4572E", fosc: "#B8432A", girasol: "#F3B33D", panxa: "#F8D9A0", rosa: "#F2A7B5", fulla: "#6BAA4B",
  fullaClara: "#A9CF8E", cel: "#BFDDEE", pedra: "#E9DCC3", paper: "#FBF4E4"};

/** Ellipse as a path, so fill and ink can share it. */
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;
/** Watercolour fill + ink line drawn a little off-register: the single most "hand-made" trick. */
const forma = (d, fill, sw = 4.5) =>
  `<path d="${d}" fill="${fill}" fill-opacity=".9"/>` +
  `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round" transform="translate(-2.5 -1.5)"/>`;
const linia = (d, sw = 3.5, color = INK) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"/>`;

const drac = () => `
  <g data-part="cua" data-pivot="-55 -75">
    ${forma("M -50 -96 C -110 -96 -150 -70 -160 -30 C -163 -14 -145 -10 -138 -22 C -128 -50 -100 -62 -50 -58 Z", C.tomaquet)}
    ${forma("M -150 -24 L -184 -38 L -165 -4 Z", C.girasol, 4)}
  </g>
  <g data-part="ala" data-pivot="-10 -128">
    ${forma("M -10 -128 C -40 -190 -90 -216 -130 -206 C -112 -186 -112 -168 -120 -152 C -98 -156 -82 -148 -74 -136 C -56 -140 -32 -132 -10 -112 Z", C.fosc)}
    ${linia("M -22 -132 L -104 -190 M -40 -128 L -84 -150", 3, "#8E3320")}
  </g>
  <g data-part="pota-e" data-pivot="-30 -42">${forma(ell(-30, -14, 27, 18), C.fosc)}</g>
  <g>
    ${[200, 222, 244, 266].map((a) => {
      const r = (a * Math.PI) / 180;
      const bx = 78 * Math.cos(r), by = -85 + 66 * Math.sin(r);
      const nx = Math.cos(r), ny = Math.sin(r);
      return forma(`M ${bx - ny * 14} ${by + nx * 14} L ${bx + nx * 28} ${by + ny * 28} L ${bx + ny * 14} ${by - nx * 14} Z`, C.girasol, 3.5);
    }).join("")}
    ${forma(ell(0, -85, 78, 66), C.tomaquet)}
    <path d="${ell(22, -76, 44, 48)}" fill="${C.panxa}" fill-opacity=".9"/>
    ${linia("M 2 -98 Q 22 -94 42 -98 M -2 -76 Q 22 -71 46 -77 M 4 -54 Q 22 -50 40 -55", 2.5, "#C79B62")}
  </g>
  <g data-part="pota-d" data-pivot="32 -42">${forma(ell(34, -14, 29, 18), C.tomaquet)}</g>
  <g data-part="cap" data-pivot="42 -128">
    ${forma("M 52 -206 L 42 -242 L 72 -212 Z", C.girasol, 4)}
    ${forma("M 84 -212 L 90 -248 L 106 -208 Z", C.girasol, 4)}
    ${forma(ell(78, -168, 52, 46), C.tomaquet)}
    ${forma(ell(124, -150, 37, 27), C.tomaquet)}
    <ellipse cx="148" cy="-160" rx="4" ry="3" fill="${INK}"/>
    <ellipse cx="98" cy="-146" rx="11" ry="7" fill="${C.rosa}" opacity=".85"/>
    <g data-ull="84 -176">
      ${forma(ell(84, -176, 15, 17), "#FFFDF6", 3.5)}
      <circle cx="88" cy="-175" r="7.5" fill="${INK}"/><circle cx="91" cy="-178" r="2.6" fill="#fff"/>
    </g>
    ${linia("M 68 -200 Q 84 -207 100 -199", 3.5)}
    <g class="boca boca-neutre">${linia("M 108 -134 Q 124 -128 142 -136")}</g>
    <g class="boca boca-content">${linia("M 104 -138 Q 124 -116 147 -139", 4)}</g>
    <g class="boca boca-trist">${linia("M 108 -128 Q 124 -139 142 -128")}</g>
    <g class="boca boca-sorpres"><path d="${ell(126, -131, 7, 9)}" fill="#5A2A1F" stroke="${INK}" stroke-width="3"/></g>
  </g>`;

// La nena: a biped on the shared rig (legs pota-e/pota-d, arms braç-e/braç-d, cap), about 230 units tall.
const PELL = "#C68B59", CABELL = "#3A2416", VESTIT = "#8E5BA8", SABATA = "#5B3E6E";
const nena = () => `
  <g data-part="pota-e" data-pivot="-12 -64">${forma("M -19 -66 L -6 -66 L -7 -14 L -18 -14 Z", PELL, 3.5)}${forma(ell(-12, -9, 15, 9), SABATA, 3.5)}</g>
  <g data-part="braç-e" data-pivot="-20 -128">${forma("M -24 -132 C -36 -116 -42 -100 -42 -86 C -42 -79 -32 -79 -32 -86 C -32 -100 -26 -112 -14 -124 Z", PELL, 3.5)}</g>
  <g>
    ${forma("M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z", VESTIT)}
    ${linia("M -36 -72 Q 0 -66 36 -72", 2.5, "#6E3F87")}<circle cx="0" cy="-112" r="5" fill="${C.girasol}"/>
  </g>
  <g data-part="pota-d" data-pivot="12 -64">${forma("M 6 -66 L 19 -66 L 18 -14 L 7 -14 Z", PELL, 3.5)}${forma(ell(14, -9, 15, 9), SABATA, 3.5)}</g>
  <g data-part="braç-d" data-pivot="20 -128">${forma("M 14 -124 C 26 -112 32 -100 32 -86 C 32 -79 42 -79 42 -86 C 42 -100 36 -116 24 -132 Z", PELL, 3.5)}</g>
  <g data-part="cap" data-pivot="0 -140">
    ${forma(ell(-38, -178, 16, 18), CABELL, 3.5)}${forma(ell(42, -178, 16, 18), CABELL, 3.5)}
    ${forma(ell(2, -180, 38, 37), PELL)}
    ${forma("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z", CABELL, 4)}
    <ellipse cx="-12" cy="-165" rx="7" ry="4.5" fill="${C.rosa}" opacity=".85"/><ellipse cx="28" cy="-165" rx="7" ry="4.5" fill="${C.rosa}" opacity=".85"/>
    <g data-ull="-3 -180"><ellipse cx="-3" cy="-180" rx="5" ry="7" fill="${INK}"/><circle cx="-1.5" cy="-182.5" r="1.8" fill="#fff"/></g>
    <g data-ull="19 -180"><ellipse cx="19" cy="-180" rx="5" ry="7" fill="${INK}"/><circle cx="20.5" cy="-182.5" r="1.8" fill="#fff"/></g>
    <g class="boca boca-neutre">${linia("M 2 -161 Q 9 -158 16 -161", 3)}</g>
    <g class="boca boca-content">${linia("M 0 -164 Q 9 -151 18 -164", 3.5)}</g>
    <g class="boca boca-trist">${linia("M 2 -156 Q 9 -162 16 -156", 3)}</g>
    <g class="boca boca-sorpres"><path d="${ell(9, -159, 4, 5.5)}" fill="#5A2A1F" stroke="${INK}" stroke-width="2.5"/></g>
  </g>`;

// ── the shared biped (nen, princesa, cavaller, bruixa): same rig and pivots as the nena, different clothes ──
/** Face on a head centred at (x, y): cheeks, two eyes, the four mouths. */
const cara = (x, y) => `
  <ellipse cx="${x - 14}" cy="${y + 15}" rx="7" ry="4.5" fill="${C.rosa}" opacity=".85"/><ellipse cx="${x + 26}" cy="${y + 15}" rx="7" ry="4.5" fill="${C.rosa}" opacity=".85"/>
  <g data-ull="${x - 5} ${y}"><ellipse cx="${x - 5}" cy="${y}" rx="5" ry="7" fill="${INK}"/><circle cx="${x - 3.5}" cy="${y - 2.5}" r="1.8" fill="#fff"/></g>
  <g data-ull="${x + 17} ${y}"><ellipse cx="${x + 17}" cy="${y}" rx="5" ry="7" fill="${INK}"/><circle cx="${x + 18.5}" cy="${y - 2.5}" r="1.8" fill="#fff"/></g>
  <g class="boca boca-neutre">${linia(`M ${x} ${y + 19} Q ${x + 7} ${y + 22} ${x + 14} ${y + 19}`, 3)}</g>
  <g class="boca boca-content">${linia(`M ${x - 2} ${y + 16} Q ${x + 7} ${y + 29} ${x + 16} ${y + 16}`, 3.5)}</g>
  <g class="boca boca-trist">${linia(`M ${x} ${y + 24} Q ${x + 7} ${y + 18} ${x + 14} ${y + 24}`, 3)}</g>
  <g class="boca boca-sorpres"><path d="${ell(x + 7, y + 21, 4, 5.5)}" fill="#5A2A1F" stroke="${INK}" stroke-width="2.5"/></g>`;
const VESTIT_CURT = "M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z";
const VESTIT_LLARG = "M -22 -134 C -34 -100 -48 -52 -54 -24 C -20 -16 20 -16 54 -24 C 48 -52 34 -100 22 -134 C 10 -140 -10 -140 -22 -134 Z";
/** o: pell, cos (torso SVG), sabata, cames (leg colour), maniga (sleeve colour), llarg (long dress: both legs behind),
 *  darrere / davant (hair behind and in front of the face), barret (on top), ma (something held in the near hand). */
const persona = (o) => {
  const cuixa = o.llarg ? -30 : o.cuixa ?? -66; // under a long dress only the shins show (the fill is translucent)
  const cama = (x) => forma(`M ${x - 6.5} ${cuixa} L ${x + 6.5} ${cuixa} L ${x + 5.5} -14 L ${x - 5.5} -14 Z`, o.cames ?? o.pell, 3.5) + forma(ell(x, -9, 15, 9), o.sabata, 3.5);
  const ma = (x) => forma(ell(x, -84, 7.5, 7.5), o.pell, 3);
  const potaE = `<g data-part="pota-e" data-pivot="-12 -64">${cama(-12)}</g>`;
  const potaD = `<g data-part="pota-d" data-pivot="12 -64">${cama(12)}</g>`;
  return `${potaE}${o.llarg ? potaD : ""}
  <g data-part="braç-e" data-pivot="-20 -128">${forma("M -24 -132 C -36 -116 -42 -100 -42 -88 L -32 -88 C -32 -100 -26 -112 -14 -124 Z", o.maniga ?? o.pell, 3.5)}${ma(-37)}</g>
  <g>${o.cos}</g>${o.llarg ? "" : potaD}
  <g data-part="braç-d" data-pivot="20 -128">${o.ma ?? ""}${forma("M 14 -124 C 26 -112 32 -100 32 -88 L 42 -88 C 42 -100 36 -116 24 -132 Z", o.maniga ?? o.pell, 3.5)}${ma(37)}</g>
  <g data-part="cap" data-pivot="0 -140">${o.darrere ?? ""}${forma(ell(2, -180, 38, 37), o.pell)}${o.davant ?? ""}${cara(2, -180)}${o.barret ?? ""}</g>`;
};

const nen = () => persona({
  pell: "#8D5A3B", sabata: C.tomaquet, cuixa: -60, maniga: C.fulla,
  cos: forma("M -22 -134 C -28 -112 -30 -92 -30 -78 L 30 -78 C 30 -92 28 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", C.fulla) +
    linia("M -26 -104 Q 0 -100 26 -104", 2.5, "#4C8034") +
    forma("M -31 -82 L 31 -82 L 33 -56 L 4 -56 L 0 -68 L -4 -56 L -33 -56 Z", "#4F7CAC", 4),
  davant: forma("M -37 -182 C -44 -222 -2 -232 18 -224 C 42 -224 48 -200 41 -182 C 34 -196 20 -200 8 -196 C -6 -204 -24 -200 -37 -182 Z", "#1E1410", 4) +
    `<circle cx="-30" cy="-206" r="9" fill="#1E1410"/><circle cx="34" cy="-208" r="9" fill="#1E1410"/>`,
});

const princesa = () => persona({
  pell: "#F1C9A5", sabata: C.rosa, llarg: true, maniga: C.rosa,
  cos: forma(VESTIT_LLARG, C.rosa) + linia("M -44 -50 Q 0 -42 44 -50 M -50 -34 Q 0 -26 50 -34", 2.5, "#D9788E") +
    `<circle cx="0" cy="-114" r="6" fill="${C.girasol}" stroke="${INK}" stroke-width="2"/>`,
  darrere: forma("M -38 -190 C -54 -160 -56 -140 -48 -128 C -24 -132 28 -132 52 -128 C 60 -140 58 -160 42 -190 Z", "#E8B04A"),
  davant: forma("M -37 -186 C -36 -226 40 -228 41 -186 C 28 -204 10 -208 -2 -200 C -14 -208 -28 -202 -37 -186 Z", "#E8B04A", 4),
  barret: forma("M -20 -212 L -16 -238 L -5 -222 L 3 -244 L 11 -222 L 22 -238 L 24 -212 Q 2 -206 -20 -212 Z", C.girasol, 3.5) +
    `<circle cx="3" cy="-216" r="3.5" fill="${C.tomaquet}"/>`,
});

const ARMADURA = "#B9BDC4";
const cavaller = () => persona({
  pell: "#D9A06E", sabata: "#6B4A33", cames: "#7A6A5A", maniga: ARMADURA,
  cos: forma(VESTIT_CURT, ARMADURA) + forma("M -16 -132 L 16 -132 L 26 -62 L -26 -62 Z", C.tomaquet, 3.5) +
    forma("M -6 -116 L 6 -116 L 6 -104 L 18 -104 L 18 -92 L 6 -92 L 6 -78 L -6 -78 L -6 -92 L -18 -92 L -18 -104 L -6 -104 Z", C.girasol, 2.5),
  ma: forma("M 33 -90 L 37 -158 L 45 -164 L 47 -90 Z", "#C9A36B", 3.5) + linia("M 26 -92 L 54 -92", 5, "#8E5BA8"),
  davant: forma("M -40 -180 C -42 -232 46 -232 44 -180 L 44 -166 L 32 -168 C 32 -184 30 -198 26 -200 L -22 -200 C -28 -196 -28 -184 -28 -168 L -40 -166 Z", ARMADURA, 4),
  barret: forma("M 0 -214 C -8 -246 18 -260 36 -250 C 22 -246 14 -236 10 -214 Z", C.tomaquet, 3.5),
});

const bruixa = () => persona({
  pell: "#B57A52", sabata: "#3A2416", llarg: true, maniga: "#5B3E6E",
  cos: forma(VESTIT_LLARG, "#5B3E6E") + [[-24, -60], [20, -88], [-10, -34], [30, -40], [-6, -108]]
    .map(([x, y]) => forma(`M ${x} ${y - 7} L ${x + 2} ${y - 2} L ${x + 7} ${y} L ${x + 2} ${y + 2} L ${x} ${y + 7} L ${x - 2} ${y + 2} L ${x - 7} ${y} L ${x - 2} ${y - 2} Z`, C.girasol, 1.5)).join(""),
  ma: linia("M 30 -40 L 52 -170", 6, "#9A6A44") + forma("M 22 -40 L 38 -40 L 44 -6 L 14 -6 Z", C.girasol, 3),
  darrere: forma("M -40 -188 C -56 -164 -54 -144 -46 -134 C -24 -138 28 -138 50 -134 C 58 -144 60 -164 44 -188 Z", C.tomaquet),
  davant: forma("M -37 -188 C -30 -206 34 -206 41 -188 C 24 -196 -20 -196 -37 -188 Z", C.tomaquet, 3.5),
  barret: forma("M -60 -196 Q 2 -216 64 -196 Q 4 -184 -60 -196 Z", "#8E5BA8", 4) +
    forma("M -28 -202 C -20 -242 2 -270 40 -290 C 24 -264 24 -236 34 -204 Q 2 -210 -28 -202 Z", "#8E5BA8", 4) +
    linia("M -26 -210 Q 3 -218 34 -212", 5, C.girasol),
});

// ── quadrupeds (gat, gos, llop, conill): back legs = pota-e, front legs = pota-d (near + far, darker, in one group) ──
const pota = (x, top, color, w = 7) => forma(`M ${x - w} ${top} L ${x + w} ${top} L ${x + w} -7 C ${x + w} 1 ${x - w} 1 ${x - w} -7 Z`, color, 3.5);
/** Snout face: eyes at (ex, y) and (ex + 20, y), mouth under the nose at (mx, my). */
const morro = (ex, y, mx, my, nas = INK) => `
  <ellipse cx="${ex + 4}" cy="${y + 14}" rx="6" ry="4" fill="${C.rosa}" opacity=".8"/>
  <g data-ull="${ex} ${y}"><ellipse cx="${ex}" cy="${y}" rx="4.5" ry="6.5" fill="${INK}"/><circle cx="${ex + 1.5}" cy="${y - 2.5}" r="1.7" fill="#fff"/></g>
  <g data-ull="${ex + 20} ${y}"><ellipse cx="${ex + 20}" cy="${y}" rx="4.5" ry="6.5" fill="${INK}"/><circle cx="${ex + 21.5}" cy="${y - 2.5}" r="1.7" fill="#fff"/></g>
  <path d="${ell(mx, my - 9, 5.5, 4)}" fill="${nas}"/>
  <g class="boca boca-neutre">${linia(`M ${mx - 9} ${my} Q ${mx - 4} ${my + 4} ${mx} ${my} Q ${mx + 4} ${my + 4} ${mx + 9} ${my}`, 2.5)}</g>
  <g class="boca boca-content">${linia(`M ${mx - 11} ${my - 1} Q ${mx} ${my + 13} ${mx + 11} ${my - 1}`, 3)}</g>
  <g class="boca boca-trist">${linia(`M ${mx - 8} ${my + 6} Q ${mx} ${my} ${mx + 8} ${my + 6}`, 2.5)}</g>
  <g class="boca boca-sorpres"><path d="${ell(mx, my + 4, 4, 5)}" fill="#5A2A1F" stroke="${INK}" stroke-width="2.5"/></g>`;

const GAT = "#E8913A", GAT_FOSC = "#C06F24";
const gat = () => `
  <g data-part="cua" data-pivot="-44 -62">${forma("M -44 -66 C -78 -70 -96 -104 -84 -134 C -80 -142 -68 -140 -70 -130 C -78 -106 -68 -84 -40 -54 Z", GAT, 4)}${linia("M -80 -100 L -68 -98 M -84 -118 L -72 -118", 3, GAT_FOSC)}</g>
  <g data-part="pota-e" data-pivot="-28 -48">${pota(-20, -48, GAT_FOSC)}${pota(-32, -48, GAT)}</g>
  <g data-part="pota-d" data-pivot="28 -48">${pota(36, -48, GAT_FOSC)}${pota(24, -48, GAT)}</g>
  <g>${forma(ell(0, -62, 50, 28), GAT)}<path d="${ell(6, -50, 30, 12)}" fill="${C.panxa}" fill-opacity=".9"/>
    ${linia("M -20 -88 Q -16 -76 -22 -66 M -2 -90 Q 2 -78 -4 -68 M -36 -82 Q -32 -72 -38 -64", 3, GAT_FOSC)}</g>
  <g data-part="cap" data-pivot="38 -82">
    ${forma("M 26 -116 L 28 -148 L 50 -126 Z", GAT, 4)}${forma("M 62 -126 L 82 -148 L 82 -116 Z", GAT, 4)}
    <path d="M 31 -126 L 32 -138 L 42 -128 Z M 70 -128 L 78 -138 L 78 -126 Z" fill="${C.rosa}"/>
    ${forma(ell(54, -100, 34, 30), GAT)}${linia("M 44 -126 L 46 -116 M 56 -128 L 56 -118", 3, GAT_FOSC)}
    ${morro(52, -104, 72, -84, C.rosa)}
    ${linia("M 84 -92 L 102 -96 M 84 -86 L 102 -84", 2, INK)}
  </g>`;

const GOS = "#B07A4A", GOS_FOSC = "#7E5230";
const gos = () => `
  <g data-part="cua" data-pivot="-54 -80">${forma("M -54 -84 C -72 -98 -80 -120 -72 -132 C -62 -128 -60 -104 -48 -76 Z", GOS, 4)}</g>
  <g data-part="pota-e" data-pivot="-32 -54">${pota(-22, -54, GOS_FOSC, 8)}${pota(-36, -54, GOS, 8)}</g>
  <g data-part="pota-d" data-pivot="30 -54">${pota(40, -54, GOS_FOSC, 8)}${pota(26, -54, GOS, 8)}</g>
  <g>${forma(ell(0, -72, 60, 30), GOS)}<path d="${ell(-16, -82, 18, 14)}" fill="${C.panxa}" fill-opacity=".8"/></g>
  <g data-part="cap" data-pivot="44 -92">
    ${linia("M 34 -96 Q 54 -84 74 -92", 7, C.tomaquet)}
    ${forma(ell(60, -116, 34, 31), GOS)}${forma(ell(90, -100, 22, 16), C.panxa)}
    ${morro(56, -122, 100, -96)}
    <g>${forma("M 38 -140 C 22 -136 18 -108 26 -94 C 36 -90 46 -110 50 -134 Z", GOS_FOSC, 4)}</g>
  </g>`;

const LLOP = "#8C96A0", LLOP_FOSC = "#646E79", LLOP_CLAR = "#D9DDE0";
const llop = () => `
  <g data-part="cua" data-pivot="-58 -78">${forma("M -58 -86 C -90 -92 -116 -76 -122 -50 C -104 -52 -94 -46 -88 -38 C -80 -56 -70 -66 -54 -70 Z", LLOP, 4)}${forma("M -122 -50 C -112 -54 -100 -50 -94 -42 C -104 -38 -116 -40 -122 -50 Z", LLOP_CLAR, 3)}</g>
  <g data-part="pota-e" data-pivot="-34 -60">${pota(-24, -60, LLOP_FOSC, 8)}${pota(-38, -60, LLOP, 8)}</g>
  <g data-part="pota-d" data-pivot="32 -60">${pota(42, -60, LLOP_FOSC, 8)}${pota(28, -60, LLOP, 8)}</g>
  <g>${forma(ell(0, -80, 64, 32), LLOP)}<path d="${ell(12, -64, 38, 12)}" fill="${LLOP_CLAR}" fill-opacity=".9"/></g>
  <g data-part="cap" data-pivot="46 -100">
    ${forma("M 36 -132 L 38 -170 L 60 -142 Z", LLOP, 4)}${forma("M 66 -144 L 86 -172 L 90 -134 Z", LLOP, 4)}
    ${forma(ell(62, -122, 34, 30), LLOP)}${forma("M 80 -120 C 100 -122 120 -114 124 -104 C 120 -94 96 -92 80 -98 Z", LLOP_CLAR, 4)}
    ${morro(56, -128, 112, -98)}
  </g>`;

const CONILL = "#C9B79C", CONILL_FOSC = "#A08D72";
const conill = () => `
  <g data-part="cua" data-pivot="-36 -56">${forma(ell(-42, -58, 13, 12), "#FFFDF6", 3.5)}</g>
  <g data-part="pota-e" data-pivot="-14 -30">${forma(ell(-6, -8, 24, 9), CONILL_FOSC, 3.5)}${forma(ell(-16, -9, 24, 10), CONILL, 3.5)}</g>
  <g data-part="pota-d" data-pivot="22 -40">${pota(28, -40, CONILL_FOSC, 6)}${pota(18, -40, CONILL, 6)}</g>
  <g>${forma(ell(0, -48, 38, 34), CONILL)}<path d="${ell(12, -40, 20, 20)}" fill="#FFFDF6" fill-opacity=".9"/></g>
  <g data-part="cap" data-pivot="26 -78">
    ${forma("M 26 -110 C 14 -140 14 -170 24 -178 C 34 -172 38 -140 36 -110 Z", CONILL_FOSC, 4)}
    ${forma("M 40 -110 C 38 -144 46 -174 58 -176 C 66 -168 58 -136 50 -108 Z", CONILL, 4)}
    <path d="M 46 -116 C 46 -140 52 -160 57 -166 C 58 -150 52 -130 48 -114 Z" fill="${C.rosa}"/>
    ${forma(ell(42, -94, 28, 26), CONILL)}
    ${morro(36, -100, 62, -82, C.rosa)}
  </g>`;

// ── winged (ocell, as the drac) and swimmer (peix: cua, ala = side fin, cap = the front of the body) ──
const OCELL = "#5AA0D8", OCELL_FOSC = "#3C78AA";
const ocell = () => `
  <g data-part="cua" data-pivot="-26 -54">${forma("M -24 -58 L -68 -78 L -62 -62 L -72 -50 L -26 -44 Z", OCELL_FOSC, 3.5)}</g>
  <g data-part="pota-e" data-pivot="-6 -26">${linia("M -6 -28 L -8 -4 M -16 -2 L 0 -2", 3.5, "#C98A1C")}</g>
  <g data-part="pota-d" data-pivot="8 -26">${linia("M 8 -28 L 8 -4 M 0 -2 L 16 -2", 3.5, "#C98A1C")}</g>
  <g>${forma(ell(0, -52, 34, 28), OCELL)}<path d="${ell(10, -42, 20, 14)}" fill="${C.panxa}" fill-opacity=".9"/></g>
  <g data-part="ala" data-pivot="-4 -62">${forma("M -4 -64 C -20 -92 -46 -100 -58 -90 C -48 -82 -40 -66 -36 -52 C -22 -50 -10 -54 -4 -64 Z", OCELL_FOSC, 3.5)}</g>
  <g data-part="cap" data-pivot="16 -72">
    ${forma(ell(26, -88, 24, 22), OCELL)}${linia("M 18 -110 Q 22 -122 30 -116 M 24 -110 Q 34 -122 38 -112", 3)}
    ${forma("M 46 -94 L 68 -88 L 46 -82 Z", C.girasol, 3)}
    <ellipse cx="30" cy="-78" rx="5" ry="3.5" fill="${C.rosa}" opacity=".85"/>
    <g data-ull="34 -94"><ellipse cx="34" cy="-94" rx="4.5" ry="6.5" fill="${INK}"/><circle cx="35.5" cy="-96.5" r="1.7" fill="#fff"/></g>
    <g class="boca boca-neutre">${linia("M 47 -86 L 62 -87", 2)}</g>
    <g class="boca boca-content">${linia("M 47 -86 L 62 -87", 2)}${linia("M 24 -76 Q 30 -72 36 -76", 2.5)}</g>
    <g class="boca boca-trist">${linia("M 47 -86 L 62 -87", 2)}${linia("M 28 -104 L 40 -100", 2.5)}</g>
    <g class="boca boca-sorpres">${forma("M 47 -84 L 62 -76 L 46 -76 Z", C.girasol, 2.5)}</g>
  </g>`;

const PEIX = "#4FB3A6", PEIX_FOSC = "#2F8A7E";
const peix = () => `
  <g data-part="cua" data-pivot="-42 -46">${forma("M -40 -46 C -56 -60 -72 -76 -82 -76 C -76 -60 -76 -32 -82 -16 C -72 -16 -56 -32 -40 -46 Z", C.girasol, 4)}</g>
  <g>${forma("M -22 -70 C -14 -96 18 -96 28 -74 Z", PEIX_FOSC, 3.5)}
    ${forma(ell(0, -46, 52, 32), PEIX)}
    ${linia("M -16 -74 Q -8 -46 -16 -18 M 4 -78 Q 12 -46 4 -14", 6, C.girasol)}</g>
  <g data-part="ala" data-pivot="10 -38">${forma("M 10 -40 C 0 -28 -10 -22 -20 -24 C -14 -34 -4 -40 10 -40 Z", PEIX_FOSC, 3)}</g>
  <g data-part="cap" data-pivot="24 -46">
    <ellipse cx="30" cy="-36" rx="6" ry="4" fill="${C.rosa}" opacity=".85"/>
    <g data-ull="30 -54">${forma(ell(30, -54, 9, 10), "#FFFDF6", 3)}<circle cx="32" cy="-53" r="5" fill="${INK}"/><circle cx="34" cy="-55.5" r="1.7" fill="#fff"/></g>
    <g class="boca boca-neutre">${linia("M 44 -38 Q 48 -36 52 -40", 3)}</g>
    <g class="boca boca-content">${linia("M 40 -40 Q 46 -30 53 -40", 3)}</g>
    <g class="boca boca-trist">${linia("M 42 -34 Q 47 -40 52 -34", 3)}</g>
    <g class="boca boca-sorpres"><path d="${ell(48, -38, 4, 5)}" fill="#5A2A1F" stroke="${INK}" stroke-width="2.5"/></g>
  </g>`;

const muntanya = () => forma("M 600 500 C 680 420 760 262 830 225 C 884 252 966 384 1080 500 Z", "#A9BCC8") + forma("M 790 264 L 830 225 L 870 260 L 852 272 L 832 258 L 812 276 Z", "#FFFDF6", 3.5);

const sol = (x, y) =>
  Array.from({length: 9}, (_, i) => {
    const a = (i / 9) * Math.PI * 2;
    return linia(`M ${x + Math.cos(a) * 58} ${y + Math.sin(a) * 58} L ${x + Math.cos(a) * 82} ${y + Math.sin(a) * 82}`, 4, "#C98A1C");
  }).join("") + forma(ell(x, y, 44, 44), C.girasol);

const arbre = (x, s = 1) => `<g transform="translate(${x} 500) scale(${s})">
  ${forma("M -10 0 C -8 -40 -9 -70 -5 -96 L 7 -96 C 10 -70 8 -40 12 0 Z", "#9A6A44", 4)}
  ${forma(ell(0, -138, 62, 52), C.fulla)}${forma(ell(-34, -116, 36, 30), C.fulla)}
  <path d="${ell(14, -158, 22, 14)}" fill="${C.fullaClara}" opacity=".7"/></g>`;

const castell = () => `
  ${forma("M 640 500 C 680 440 760 420 800 420 C 840 420 920 440 960 500 Z", C.fulla)}
  ${forma("M 740 470 L 740 340 L 860 340 L 860 470 Z", C.pedra)}
  ${[748, 778, 808, 838].map((x) => forma(`M ${x} 340 L ${x} 322 L ${x + 16} 322 L ${x + 16} 340`, C.pedra, 4)).join("")}
  ${forma("M 712 470 L 712 292 L 766 292 L 766 470 Z", C.pedra)}
  ${forma("M 834 470 L 834 292 L 888 292 L 888 470 Z", C.pedra)}
  ${forma("M 704 296 L 739 230 L 774 296 Z", C.tomaquet)}
  ${forma("M 826 296 L 861 230 L 896 296 Z", C.tomaquet)}
  ${forma("M 784 470 L 784 420 C 784 396 816 396 816 420 L 816 470 Z", "#5B3E6E")}
  ${forma("M 731 330 h 16 v 24 h -16 Z", C.girasol, 3.5)}${forma("M 853 330 h 16 v 24 h -16 Z", C.girasol, 3.5)}
  ${linia("M 739 232 L 739 196 M 861 232 L 861 196", 3.5)}
  ${forma("M 739 196 Q 756 200 772 192 Q 756 186 739 182 Z", "#8E5BA8", 3)}${forma("M 861 196 Q 878 200 894 192 Q 878 186 861 182 Z", C.girasol, 3)}`;

const casa = () => `
  ${forma("M 712 492 L 712 386 L 888 386 L 888 492 Z", "#F5E3C0")}
  ${forma("M 846 348 L 846 300 L 870 300 L 870 368 Z", "#B8432A", 4)}
  ${forma("M 694 392 L 800 300 L 906 392 Z", C.tomaquet)}
  ${forma("M 780 492 L 780 434 C 780 418 820 418 820 434 L 820 492 Z", "#9A6A44")}<circle cx="811" cy="462" r="3" fill="${INK}"/>
  ${forma("M 730 412 h 34 v 30 h -34 Z", C.cel, 3.5)}${forma("M 836 412 h 34 v 30 h -34 Z", C.cel, 3.5)}
  ${linia("M 747 412 v 30 M 730 427 h 34 M 853 412 v 30 M 836 427 h 34", 2.5)}
  ${linia("M 850 290 C 840 270 866 262 856 240", 3, "#A79C8E")}`;

const escola = () => `
  ${forma("M 676 492 L 676 360 L 924 360 L 924 492 Z", "#F2C9A0")}
  ${forma("M 660 366 L 800 312 L 940 366 Z", C.tomaquet)}
  ${forma("M 772 318 L 772 268 L 828 268 L 828 318 Z", "#F2C9A0", 4)}${forma("M 764 272 L 800 238 L 836 272 Z", C.tomaquet, 4)}
  ${forma(ell(800, 292, 10, 12), C.girasol, 3)}
  ${linia("M 800 238 L 800 206", 3.5)}${forma("M 800 206 Q 818 212 834 204 Q 818 196 800 194 Z", C.fulla, 3)}
  ${forma(ell(800, 340, 16, 16), "#FFFDF6", 3.5)}${linia("M 800 340 L 800 330 M 800 340 L 808 344", 2.5)}
  ${[696, 744, 836, 884].map((x) => forma(`M ${x} 384 h 30 v 32 h -30 Z`, C.cel, 3.5)).join("")}
  ${forma("M 778 492 L 778 424 L 822 424 L 822 492 Z", "#4F7CAC")}${linia("M 800 424 v 68", 2.5)}`;

const ciutat = () => [
  [640, 380, 90, C.pedra, C.fosc], [726, 330, 80, "#F5E3C0", "#4F7CAC"], [802, 296, 92, "#F2C9A0", C.tomaquet],
  [890, 352, 84, "#D7E4C4", "#8E5BA8"], [970, 392, 70, "#F5E3C0", C.fosc],
].map(([x, y, w, paret, teulada]) => `
  ${forma(`M ${x} 492 L ${x} ${y} L ${x + w} ${y} L ${x + w} 492 Z`, paret)}
  ${forma(`M ${x - 8} ${y + 4} L ${x + w / 2} ${y - 34} L ${x + w + 8} ${y + 4} Z`, teulada, 4)}
  ${Array.from({length: Math.floor((492 - y - 50) / 46)}, (_, i) => forma(`M ${x + 14} ${y + 16 + i * 46} h 20 v 24 h -20 Z M ${x + w - 34} ${y + 16 + i * 46} h 20 v 24 h -20 Z`, C.girasol, 3)).join("")}
  ${forma(`M ${x + w / 2 - 12} 492 L ${x + w / 2 - 12} 462 L ${x + w / 2 + 12} 462 L ${x + w / 2 + 12} 492 Z`, "#9A6A44", 3.5)}`).join("");

const cova = () => `
  ${forma("M 590 500 C 630 390 720 322 830 312 C 950 322 1020 400 1070 500 Z", "#A39382")}
  ${linia("M 660 420 Q 690 410 700 430 M 960 410 Q 990 420 984 446 M 840 340 Q 870 336 880 352", 3, "#7D6E5F")}
  <path d="M 744 500 C 740 410 900 410 896 500 Z" fill="#3B2E2A"/>
  ${linia("M 744 500 C 740 410 900 410 896 500", 5)}
  ${forma("M 760 432 L 772 452 L 782 430 Z M 858 430 L 868 450 L 880 434 Z", "#A39382", 3)}`;

const ones = (y0, n = 9, x0 = 30, pas = 140) => linia(Array.from({length: n}, (_, i) => `M ${x0 + i * pas} ${y0 + (i % 2) * 22} q 14 -10 28 0 q 14 10 28 0`).join(" "), 3, "#FFFDF6");
const vaixell = () => `
  ${linia("M 812 462 L 812 318", 5)}
  ${forma("M 818 326 C 860 360 878 410 880 446 L 818 446 Z", "#FFFDF6", 4)}${forma("M 806 340 C 780 380 770 420 770 446 L 806 446 Z", C.girasol, 4)}
  ${forma("M 818 318 L 846 326 L 818 334 Z", C.tomaquet, 3)}
  ${forma("M 726 448 L 904 448 C 894 480 870 492 840 494 L 780 494 C 752 490 736 476 726 448 Z", C.tomaquet)}
  ${linia("M 740 466 L 890 466", 3, "#FFFDF6")}`;

const para_sol = () => `
  ${linia("M 820 496 L 812 352", 5, "#9A6A44")}
  ${forma("M 730 376 C 750 320 880 312 900 356 Z", C.tomaquet)}
  ${forma("M 788 362 C 790 336 816 322 830 320 C 818 334 812 350 812 360 Z", "#FFFDF6", 3)}
  ${forma("M 850 356 C 856 340 858 330 856 322 C 876 330 890 342 894 354 Z", "#FFFDF6", 3)}
  ${forma("M 900 496 L 904 466 L 938 466 L 942 496 Z", C.cel, 3.5)}${linia("M 904 466 Q 921 444 938 466", 3)}`;

const nuvol = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})">${forma("M -90 20 C -110 20 -112 -10 -88 -14 C -86 -44 -46 -50 -32 -30 C -22 -62 30 -62 38 -30 C 60 -44 96 -30 88 -6 C 112 -2 110 20 88 20 Z", "#FFFDF6", 4)}</g>`;
const arcSantMarti = () => [[C.tomaquet, 300], [C.girasol, 278], [C.fulla, 256], ["#5AA0D8", 234]]
  .map(([c, r]) => `<path d="M ${640 - r} 520 A ${r} ${r} 0 0 1 ${640 + r} 520" fill="none" stroke="${c}" stroke-width="22" stroke-opacity=".55"/>`).join("");

const riuAigua = () => `${forma("M -20 462 C 240 452 420 480 640 468 C 860 456 1040 478 1240 464 L 1240 540 C 1040 556 860 530 640 546 C 420 560 240 528 -20 542 Z", "#7FB7D9")}
  ${ones(486, 8, 60, 160)}${ones(518, 8, 130, 160)}
  ${[740, 770, 860, 890].map((x, i) => linia(`M ${x} 470 C ${x - 4} 440 ${x + 6} 410 ${x + (i % 2 ? 10 : -6)} ${390 + (i % 2) * 14}`, 4, "#4C8034")).join("")}
  ${[748, 878].map((x) => forma(ell(x + 6, 418, 6, 16), "#9A6A44", 3)).join("")}`;

/** The place's hero object (middle ground). Also the fallback prop for styles that do not draw a place yet. */
const OBJECTES = {
  castell, casa, escola, ciutat, cova, muntanya,
  bosc: () => arbre(340, 0.9) + arbre(980, 1.1) + arbre(640, 0.8),
  mar: vaixell, platja: para_sol, riu: () => "", cel: () => nuvol(820, 330, 1.3),
};
const TERRA_COLOR = {platja: "#EBCB8B", cova: "#B9A98E", ciutat: "#C9BFAE", escola: "#C7B68F"};
const terra = (lloc) => {
  if (lloc === "mar") return forma("M -20 440 C 300 430 700 450 1000 436 C 1100 432 1180 438 1240 436 L 1240 620 L -20 620 Z", "#7FB7D9") + ones(470) + ones(540, 9, 90);
  if (lloc === "cel") return nuvol(120, 520, 1.6) + nuvol(420, 540, 1.8) + nuvol(760, 530, 1.7) + nuvol(1100, 525, 1.6) +
    forma("M -20 530 C 300 516 700 534 1240 520 L 1240 620 L -20 620 Z", "#FFFDF6", 0);
  return forma("M -20 492 C 300 482 700 500 1000 488 C 1100 484 1180 490 1240 488 L 1240 620 L -20 620 Z", TERRA_COLOR[lloc] ?? "#8FBF6A") +
    (lloc === "riu" ? riuAigua() : "");
};
const turons = (lloc) => {
  if (lloc === "mar" || lloc === "cel") return "";
  if (lloc === "platja") return forma("M -20 420 C 300 410 700 426 1240 414 L 1240 500 L -20 500 Z", "#7FB7D9") + ones(440, 9, 60);
  return forma("M -20 500 C 120 380 300 370 470 440 C 560 400 620 400 700 460 C 740 488 780 506 830 524 L -20 524 Z", C.fullaClara) +
    forma("M 790 524 C 840 510 870 496 900 488 C 980 400 1120 380 1240 420 L 1240 524 L 790 524 Z", C.fullaClara) +
    (["ciutat", "escola", "platja"].includes(lloc) ? "" : arbre(90, 1.05) + arbre(1165, 0.8));
};

export default {
  id: "dibuixat",
  nom: "Conte dibuixat",
  centre: 85,
  passos: 0, // smooth motion; the hand-made feel comes from the boiling line
  molles: {cos: {f: 3, z: 0.38}, cua: {f: 2.2, z: 0.4}, ala: {f: 3.2, z: 0.45}, cap: {f: 2.8, z: 0.5}},
  css: `.estil-dibuixat { background: #FBF4E4 url("data:image/svg+xml;utf8,${encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .42 0 0 0 0 .33 0 0 0 0 .2 0 0 0 .09 0"/></filter><rect width="240" height="240" filter="url(#n)"/></svg>',
  )}"); }`,
  defs: [0, 1, 2].map((k) => `<filter id="dib-boil-${k}" x="-10%" y="-10%" width="120%" height="120%">
      <feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="1" seed="${k * 7 + 2}"/>
      <feDisplacementMap in="SourceGraphic" scale="3.2" xChannelSelector="R" yChannelSelector="G"/></filter>`).join(""),
  fons: (lloc) => `<g filter="url(#dib-boil-0)">
    <rect x="-10" y="-10" width="1220" height="520" fill="${C.cel}" opacity="${lloc === "cel" ? ".8" : ".45"}"/>
    ${lloc === "cel" ? arcSantMarti() + nuvol(300, 150, 0.8) + nuvol(1000, 110, 0.7) : ""}
    ${sol(150, 110)}
    ${turons(lloc)}
    ${lloc === "mar" ? terra(lloc) + vaixell() : `<g class="heroi">${OBJECTES[lloc]?.() ?? ""}</g>` + terra(lloc)}
  </g>`,
  /** The hero object alone, without the sky and ground (escena.js uses it as the prop in other styles). */
  objecte: (lloc) => OBJECTES[lloc]?.() ?? "",
  nuvol: (s) => nuvol(0, 0, s), // drifting sky clouds (engine's sky layer)
  espurna: (i) => forma("M 0 -16 Q 3 -3 16 0 Q 3 3 0 16 Q -3 3 -16 0 Q -3 -3 0 -16 Z", i % 2 ? C.girasol : C.rosa, 2.5),
  llocs: Object.keys(OBJECTES), // every catalogue place
  personatges: {drac, nena, nen, princesa, cavaller, bruixa, gat, gos, llop, conill, ocell, peix}, // every catalogue character
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  // boil: swap between three displacement filters 8 times a second (never per frame: that reads as jitter)
  tick(e) {
    const k = Math.floor(e.t * 8) % 3;
    if (k !== this._k) {
      this._k = k;
      e.capa("actors").setAttribute("filter", `url(#dib-boil-${k})`);
      e.capa("fx").setAttribute("filter", `url(#dib-boil-${k})`);
    }
  },
};
