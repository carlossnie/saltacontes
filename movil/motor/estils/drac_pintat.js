// Style pack «Drac pintat»: crisp pure white storybook paper anchored by a single organic watercolour splash,
// lively hand-drawn dip-pen ink slightly off-register from translucent pencil/watercolour washes, cross-hatch details,
// 12 fps hand-drawn cadence + adaptive boiling ink (8 fps lively, 4 fps sad/tired).
// Skills: .claude/skills/estil-drac-pintat + .claude/skills/animacio-principis-disney + .claude/skills/animacio-escenes.

const INK = "#231F1E";
const C = {
  paper: "#FFFFFF",
  pistatxo: "#E4EFD6",
  pistatxoFosc: "#C6DEB0",
  drac: "#7FC0AE",
  dracFosc: "#599C8B",
  panxa: "#F6E3B4",
  vermell: "#E2434B",
  vermellFosc: "#B83038",
  gengibre: "#D97838",
  groc: "#F2C14E",
  cel: "#C5DAE4",
  celFosc: "#8EB8CC",
  terra: "#8F7771",
  pedra: "#E6DDD0",
  rosa: "#F0A1AE",
  pruna: "#7C5696",
  fulla: "#88BD70",
  fullaFosc: "#5D8F4B",
};

const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;

/** Offset translucent watercolour/pencil wash + energetic dip-pen ink outline (slightly imperfect registration). */
const forma = (d, fill, sw = 3.2) =>
  `<path d="${d}" fill="${fill}" fill-opacity=".86" transform="translate(2.4 1.8)"/>` +
  `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"/>`;

const linia = (d, sw = 2.4, color = INK, op = 1) =>
  `<path d="${d}" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"${op < 1 ? ` opacity="${op}"` : ""}/>`;

const ratlles = (d, color = INK) => linia(d, 1.5, color, 0.45);

// ── 12 catalogue characters (full native anatomical drawings, zero generic blobs) ───────────────────

const drac = () => `
  <g data-part="cua" data-pivot="-56 -74">
    ${forma("M -50 -96 C -112 -98 -154 -72 -166 -28 C -170 -12 -150 -8 -142 -22 C -130 -52 -100 -64 -50 -58 Z", C.drac, 3.2)}
    ${forma("M -112 -86 L -124 -104 L -98 -90 Z", C.vermell, 2.4)}
    ${forma("M -144 -64 L -162 -78 L -136 -54 Z", C.vermell, 2.4)}
    ${forma("M -154 -24 L -190 -40 L -170 -4 Z", C.vermell, 2.8)}
  </g>
  <g data-part="ala-d" data-pivot="-4 -132">
    ${forma("M -4 -132 C -34 -198 -88 -226 -132 -210 C -114 -190 -112 -172 -122 -156 C -98 -160 -82 -150 -74 -138 C -54 -142 -28 -134 -4 -116 Z", C.vermellFosc, 2.8)}
    ${linia("M -18 -136 L -104 -192 M -34 -132 L -84 -154", 2.1, INK, 0.65)}
  </g>
  <g data-part="pota-e" data-pivot="-30 -44">
    ${forma(ell(-30, -16, 26, 17), C.dracFosc, 3)}
    ${linia("M -44 -4 L -40 -12 M -32 -2 L -30 -10 M -20 -4 L -20 -11", 2.2)}
  </g>
  <g>
    ${[198, 222, 246, 268].map((a) => {
      const r = (a * Math.PI) / 180;
      const bx = 76 * Math.cos(r), by = -86 + 64 * Math.sin(r);
      const nx = Math.cos(r), ny = Math.sin(r);
      return forma(`M ${bx - ny * 13} ${by + nx * 13} L ${bx + nx * 28} ${by + ny * 28} L ${bx + ny * 13} ${by - nx * 13} Z`, C.vermell, 2.6);
    }).join("")}
    ${forma(ell(0, -86, 78, 65), C.drac, 3.4)}
    <path d="${ell(22, -76, 44, 48)}" fill="${C.panxa}" fill-opacity=".88" transform="translate(2 1.5)"/>
    ${linia("M 0 -98 Q 22 -94 44 -98 M -4 -76 Q 22 -70 48 -76 M 2 -54 Q 22 -49 42 -55", 2, INK, 0.55)}
    ${ratlles("M -52 -96 L -38 -84 M -54 -76 L -36 -66 M -42 -58 L -28 -50")}
  </g>
  <g data-part="ala" data-pivot="-14 -124">
    ${forma("M -14 -124 C -46 -188 -98 -216 -140 -200 C -120 -180 -118 -162 -128 -146 C -104 -150 -86 -142 -78 -130 C -58 -134 -34 -126 -14 -108 Z", C.vermell, 3)}
    ${linia("M -26 -128 L -114 -186 M -44 -124 L -94 -148 M -30 -118 L -64 -128", 2.2, INK, 0.72)}
  </g>
  <g data-part="pota-d" data-pivot="32 -44">
    ${forma(ell(34, -16, 28, 17), C.drac, 3)}
    ${linia("M 22 -4 L 24 -12 M 34 -2 L 35 -10 M 46 -4 L 46 -11", 2.2)}
  </g>
  <g data-part="cap" data-pivot="42 -128">
    ${forma("M 52 -206 C 44 -238 32 -246 42 -224 L 68 -210 Z", C.gengibre, 2.8)}
    ${forma("M 84 -212 C 86 -244 76 -250 80 -226 L 106 -208 Z", C.gengibre, 2.8)}
    ${forma(ell(78, -168, 52, 46), C.drac, 3.4)}
    ${forma("M 102 -174 C 132 -178 164 -166 164 -148 C 164 -130 132 -120 100 -126 Z", C.drac, 3.2)}
    <ellipse cx="150" cy="-156" rx="4" ry="2.8" fill="${INK}"/>
    <ellipse cx="138" cy="-159" rx="2.6" ry="1.8" fill="${INK}" opacity=".6"/>
    <ellipse cx="98" cy="-145" rx="11" ry="6.5" fill="${C.rosa}" opacity=".7"/>
    <circle cx="106" cy="-154" r="1.8" fill="${C.terra}"/><circle cx="114" cy="-151" r="1.6" fill="${C.terra}"/><circle cx="110" cy="-146" r="1.5" fill="${C.terra}"/>
    <g data-ull="84 -176">
      ${forma(ell(84, -176, 15, 16), "#FFFFFF", 2.6)}
      <circle cx="88" cy="-175" r="6.8" fill="${INK}"/><circle cx="90.5" cy="-178" r="2.3" fill="#FFFFFF"/>
    </g>
    ${linia("M 66 -199 Q 84 -207 100 -198", 2.8)}
    <g class="boca boca-neutre">${linia("M 108 -134 Q 126 -128 148 -136", 2.6)}</g>
    <g class="boca boca-content">${forma("M 106 -139 L 148 -139 Q 128 -114 106 -139 Z", INK, 2.4)}</g>
    <g class="boca boca-trist">${linia("M 110 -126 Q 128 -139 146 -126", 2.6)}</g>
    <g class="boca boca-sorpres"><path d="${ell(128, -131, 7.5, 9.5)}" fill="${INK}"/></g>
  </g>`;

const cara = (x, y) => `
  <ellipse cx="${x - 14}" cy="${y + 15}" rx="7.5" ry="4.5" fill="${C.rosa}" opacity=".72"/>
  <ellipse cx="${x + 26}" cy="${y + 15}" rx="7.5" ry="4.5" fill="${C.rosa}" opacity=".72"/>
  <circle cx="${x - 12}" cy="${y + 8}" r="1.5" fill="${C.terra}"/><circle cx="${x - 7}" cy="${y + 10}" r="1.4" fill="${C.terra}"/>
  <circle cx="${x + 20}" cy="${y + 8}" r="1.5" fill="${C.terra}"/><circle cx="${x + 25}" cy="${y + 10}" r="1.4" fill="${C.terra}"/>
  <g data-ull="${x - 5} ${y}"><ellipse cx="${x - 5}" cy="${y}" rx="4.2" ry="6" fill="${INK}"/><circle cx="${x - 3.6}" cy="${y - 2}" r="1.5" fill="#FFF"/></g>
  <g data-ull="${x + 17} ${y}"><ellipse cx="${x + 17}" cy="${y}" rx="4.2" ry="6" fill="${INK}"/><circle cx="${x + 18.4}" cy="${y - 2}" r="1.5" fill="#FFF"/></g>
  ${linia(`M ${x + 6} ${y - 1} L ${x + 9} ${y + 9} L ${x + 4} ${y + 10}`, 2)}
  <g class="boca boca-neutre">${linia(`M ${x} ${y + 19} Q ${x + 7} ${y + 23} ${x + 15} ${y + 19}`, 2.4)}</g>
  <g class="boca boca-content">${forma(`M ${x - 2} ${y + 16} L ${x + 17} ${y + 16} Q ${x + 7} ${y + 32} ${x - 2} ${y + 16} Z`, INK, 2)}</g>
  <g class="boca boca-trist">${linia(`M ${x} ${y + 24} Q ${x + 7} ${y + 17} ${x + 15} ${y + 24}`, 2.4)}</g>
  <g class="boca boca-sorpres"><path d="${ell(x + 7, y + 21, 4.5, 6)}" fill="${INK}"/></g>`;

const VESTIT_CURT = "M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z";
const VESTIT_LLARG = "M -22 -134 C -34 -100 -48 -52 -54 -24 C -20 -16 20 -16 54 -24 C 48 -52 34 -100 22 -134 C 10 -140 -10 -140 -22 -134 Z";

const persona = (o) => {
  const cuixa = o.llarg ? -30 : o.cuixa ?? -66;
  const cama = (x) =>
    forma(`M ${x - 6} ${cuixa} L ${x + 6} ${cuixa} L ${x + 5} -14 L ${x - 5} -14 Z`, o.cames ?? o.pell, 2.6) +
    forma(ell(x, -9, 15, 8.5), o.sabata, 2.6);
  const ma = (x) => forma(ell(x, -84, 7, 7), o.pell, 2.4);
  const potaE = `<g data-part="pota-e" data-pivot="-12 -64">${cama(-12)}</g>`;
  const potaD = `<g data-part="pota-d" data-pivot="12 -64">${cama(12)}</g>`;
  return `${potaE}${o.llarg ? potaD : ""}
  <g data-part="braç-e" data-pivot="-20 -128">${forma("M -24 -132 C -36 -116 -42 -100 -42 -88 L -32 -88 C -32 -100 -26 -112 -14 -124 Z", o.maniga ?? o.pell, 2.6)}${ma(-37)}</g>
  <g>${o.cos}</g>${o.llarg ? "" : potaD}
  <g data-part="braç-d" data-pivot="20 -128">${o.ma ?? ""}${forma("M 14 -124 C 26 -112 32 -100 32 -88 L 42 -88 C 42 -100 36 -116 24 -132 Z", o.maniga ?? o.pell, 2.6)}${ma(37)}</g>
  <g data-part="cap" data-pivot="0 -140">${o.darrere ?? ""}${forma(ell(2, -180, 38, 37), o.pell, 3.2)}${o.davant ?? ""}${cara(2, -180)}${o.barret ?? ""}</g>`;
};

const nena = () => persona({
  pell: "#F3C4A4", sabata: "#5B3E6E", maniga: C.vermell,
  cos: forma(VESTIT_CURT, C.vermell, 3) + ratlles("M -26 -112 L 26 -112 M -30 -92 L 30 -92 M -34 -74 L 34 -74") + `<circle cx="0" cy="-114" r="5" fill="${C.groc}"/>`,
  darrere: forma(ell(-38, -176, 15, 17), C.gengibre, 2.8) + forma(ell(42, -176, 15, 17), C.gengibre, 2.8),
  davant: forma("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z", C.gengibre, 2.8) +
    linia("M -24 -204 L -28 -184 M -10 -206 L -12 -188 M 8 -206 L 10 -188 M 24 -204 L 28 -184", 1.8),
});

const nen = () => persona({
  pell: "#A87552", sabata: C.vermell, cuixa: -60, maniga: C.drac,
  cos: forma("M -22 -134 C -28 -112 -30 -92 -30 -78 L 30 -78 C 30 -92 28 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", C.drac, 3) +
    ratlles("M -24 -114 L 24 -114 M -26 -98 L 26 -98") +
    forma("M -31 -82 L 31 -82 L 33 -56 L 4 -56 L 0 -68 L -4 -56 L -33 -56 Z", "#5E86A8", 2.8),
  davant: forma("M -37 -182 C -44 -222 -2 -232 18 -224 C 42 -224 48 -200 41 -182 C 34 -196 20 -200 8 -196 C -6 -204 -24 -200 -37 -182 Z", "#2B2118", 2.8),
});

const princesa = () => persona({
  pell: "#F3C4A4", sabata: C.rosa, llarg: true, maniga: C.rosa,
  cos: forma(VESTIT_LLARG, C.rosa, 3) + ratlles("M -40 -54 Q 0 -46 40 -54 M -48 -36 Q 0 -28 48 -36") +
    `<circle cx="0" cy="-114" r="6" fill="${C.groc}" stroke="${INK}" stroke-width="1.8"/>`,
  darrere: forma("M -38 -190 C -54 -160 -56 -140 -48 -128 C -24 -132 28 -132 52 -128 C 60 -140 58 -160 42 -190 Z", C.groc, 2.8),
  davant: forma("M -37 -186 C -36 -226 40 -228 41 -186 C 28 -204 10 -208 -2 -200 C -14 -208 -28 -202 -37 -186 Z", C.groc, 2.8),
  barret: forma("M -20 -212 L -16 -238 L -5 -222 L 3 -244 L 11 -222 L 22 -238 L 24 -212 Q 2 -206 -20 -212 Z", C.groc, 2.6) + `<circle cx="3" cy="-216" r="3.5" fill="${C.vermell}"/>`,
});

const cavaller = () => persona({
  // Inspired directly by Nicola Smith's storybook knights: sketchy silver-blue armour ribs + red/white shield!
  pell: "#D9A06E", sabata: "#5E4B42", cames: "#8B9AA4", maniga: C.cel,
  cos: forma(VESTIT_CURT, C.cel, 3) + ratlles("M -24 -116 Q 0 -110 24 -116 M -28 -96 Q 0 -90 28 -96 M -34 -76 Q 0 -70 34 -76") +
    forma("M 6 -110 L 42 -114 L 46 -74 L 24 -56 L 4 -74 Z", "#FFFFFF", 2.6) +
    `<path d="M 6 -110 L 25 -112 L 25 -85 L 5 -85 Z M 25 -85 L 45 -85 L 46 -74 L 25 -57 Z" fill="${C.vermell}" opacity=".88"/>` +
    linia("M 25 -112 L 25 -57 M 5 -85 L 45 -85", 2.4),
  ma: forma("M 34 -90 L 38 -158 L 46 -166 L 48 -90 Z", "#E2EAEE", 2.6) + linia("M 26 -92 L 54 -92", 4.5, INK),
  davant: forma("M -38 -186 C -38 -230 42 -230 42 -186 Q 2 -198 -38 -186 Z", C.cel, 2.8) +
    linia("M -24 -204 L -22 -192 M -10 -208 L -10 -195 M 4 -208 L 4 -195 M 18 -206 L 18 -193", 1.8),
  barret: forma("M 0 -218 C -6 -246 18 -258 34 -248 C 20 -244 14 -234 10 -216 Z", C.vermell, 2.6),
});

const bruixa = () => persona({
  pell: "#B57A52", sabata: "#3A2416", llarg: true, maniga: C.pruna,
  cos: forma(VESTIT_LLARG, C.pruna, 3) + [[-24, -60], [20, -88], [-10, -34], [30, -40], [-6, -108]]
    .map(([x, y]) => forma(`M ${x} ${y - 7} L ${x + 2} ${y - 2} L ${x + 7} ${y} L ${x + 2} ${y + 2} L ${x} ${y + 7} L ${x - 2} ${y + 2} L ${x - 7} ${y} L ${x - 2} ${y - 2} Z`, C.groc, 1.5)).join(""),
  ma: linia("M 30 -40 L 52 -170", 5, C.terra) + forma("M 22 -40 L 38 -40 L 44 -6 L 14 -6 Z", C.groc, 2.4),
  darrere: forma("M -40 -188 C -56 -164 -54 -144 -46 -134 C -24 -138 28 -138 50 -134 C 58 -144 60 -164 44 -188 Z", C.gengibre, 2.8),
  davant: forma("M -37 -188 C -30 -206 34 -206 41 -188 C 24 -196 -20 -196 -37 -188 Z", C.gengibre, 2.6),
  barret: forma("M -60 -196 Q 2 -216 64 -196 Q 4 -184 -60 -196 Z", C.pruna, 3) +
    forma("M -28 -202 C -20 -242 2 -270 40 -290 C 24 -264 24 -236 34 -204 Q 2 -210 -28 -202 Z", C.pruna, 3) +
    linia("M -26 -210 Q 3 -218 34 -212", 4.5, C.groc),
});

const pota = (x, top, color, w = 7) => forma(`M ${x - w} ${top} L ${x + w} ${top} L ${x + w} -7 C ${x + w} 1 ${x - w} 1 ${x - w} -7 Z`, color, 2.6);
const morro = (ex, y, mx, my, nas = INK) => `
  <ellipse cx="${ex + 4}" cy="${y + 14}" rx="6" ry="4" fill="${C.rosa}" opacity=".72"/>
  <g data-ull="${ex} ${y}"><ellipse cx="${ex}" cy="${y}" rx="4" ry="5.8" fill="${INK}"/><circle cx="${ex + 1.3}" cy="${y - 2}" r="1.4" fill="#FFF"/></g>
  <g data-ull="${ex + 20} ${y}"><ellipse cx="${ex + 20}" cy="${y}" rx="4" ry="5.8" fill="${INK}"/><circle cx="${ex + 21.3}" cy="${y - 2}" r="1.4" fill="#FFF"/></g>
  <path d="${ell(mx, my - 9, 5, 3.6)}" fill="${nas}"/>
  <g class="boca boca-neutre">${linia(`M ${mx - 9} ${my} Q ${mx - 4} ${my + 4} ${mx} ${my} Q ${mx + 4} ${my + 4} ${mx + 9} ${my}`, 2.2)}</g>
  <g class="boca boca-content">${forma(`M ${mx - 10} ${my - 1} L ${mx + 10} ${my - 1} Q ${mx} ${my + 13} ${mx - 10} ${my - 1} Z`, INK, 2)}</g>
  <g class="boca boca-trist">${linia(`M ${mx - 8} ${my + 6} Q ${mx} ${my} ${mx + 8} ${my + 6}`, 2.2)}</g>
  <g class="boca boca-sorpres"><path d="${ell(mx, my + 4, 4, 5)}" fill="${INK}"/></g>`;

const gat = () => `
  <g data-part="cua" data-pivot="-44 -62">${forma("M -44 -66 C -78 -70 -96 -104 -84 -134 C -80 -142 -68 -140 -70 -130 C -78 -106 -68 -84 -40 -54 Z", C.gengibre, 3)}${linia("M -80 -100 L -68 -98 M -84 -118 L -72 -118", 2.4, "#A6531E")}</g>
  <g data-part="pota-e" data-pivot="-28 -48">${pota(-20, -48, "#B56028")}${pota(-32, -48, C.gengibre)}</g>
  <g data-part="pota-d" data-pivot="28 -48">${pota(36, -48, "#B56028")}${pota(24, -48, C.gengibre)}</g>
  <g>${forma(ell(0, -62, 50, 28), C.gengibre, 3.2)}<path d="${ell(6, -50, 30, 12)}" fill="${C.panxa}" fill-opacity=".88"/>
    ${linia("M -20 -88 Q -16 -76 -22 -66 M -2 -90 Q 2 -78 -4 -68 M -36 -82 Q -32 -72 -38 -64", 2.4, "#A6531E")}</g>
  <g data-part="cap" data-pivot="38 -82">
    ${forma("M 26 -116 L 28 -148 L 50 -126 Z", C.gengibre, 2.8)}${forma("M 62 -126 L 82 -148 L 82 -116 Z", C.gengibre, 2.8)}
    <path d="M 31 -126 L 32 -138 L 42 -128 Z M 70 -128 L 78 -138 L 78 -126 Z" fill="${C.rosa}"/>
    ${forma(ell(54, -100, 34, 30), C.gengibre, 3.2)}${morro(52, -104, 72, -84, C.rosa)}
    ${linia("M 84 -92 L 104 -97 M 84 -86 L 104 -83", 1.8)}
  </g>`;

const gos = () => `
  <g data-part="cua" data-pivot="-54 -80">${forma("M -54 -84 C -72 -98 -80 -120 -72 -132 C -62 -128 -60 -104 -48 -76 Z", "#B58258", 3)}</g>
  <g data-part="pota-e" data-pivot="-32 -54">${pota(-22, -54, "#855A38", 8)}${pota(-36, -54, "#B58258", 8)}</g>
  <g data-part="pota-d" data-pivot="30 -54">${pota(40, -54, "#855A38", 8)}${pota(26, -54, "#B58258", 8)}</g>
  <g>${forma(ell(0, -72, 60, 30), "#B58258", 3.2)}<path d="${ell(-16, -82, 18, 14)}" fill="${C.panxa}" fill-opacity=".85"/>${ratlles("M -28 -68 L -10 -68 M 8 -66 L 26 -66")}</g>
  <g data-part="cap" data-pivot="44 -92">
    ${linia("M 34 -96 Q 54 -84 74 -92", 6, C.vermell)}
    ${forma(ell(60, -116, 34, 31), "#B58258", 3.2)}${forma(ell(90, -100, 22, 16), C.panxa, 2.8)}
    ${morro(56, -122, 100, -96)}
    ${forma("M 38 -140 C 22 -136 18 -108 26 -94 C 36 -90 46 -110 50 -134 Z", "#855A38", 2.8)}
  </g>`;

const llop = () => `
  <g data-part="cua" data-pivot="-58 -78">${forma("M -58 -86 C -90 -92 -116 -76 -122 -50 C -104 -52 -94 -46 -88 -38 C -80 -56 -70 -66 -54 -70 Z", "#98A4AE", 3)}${forma("M -122 -50 C -112 -54 -100 -50 -94 -42 C -104 -38 -116 -40 -122 -50 Z", "#E2E6E9", 2.4)}</g>
  <g data-part="pota-e" data-pivot="-34 -60">${pota(-24, -60, "#707C86", 8)}${pota(-38, -60, "#98A4AE", 8)}</g>
  <g data-part="pota-d" data-pivot="32 -60">${pota(42, -60, "#707C86", 8)}${pota(28, -60, "#98A4AE", 8)}</g>
  <g>${forma(ell(0, -80, 64, 32), "#98A4AE", 3.2)}<path d="${ell(12, -64, 38, 12)}" fill="#E2E6E9" fill-opacity=".9"/>${ratlles("M -32 -86 L -14 -82 M -20 -74 L 0 -72")}</g>
  <g data-part="cap" data-pivot="46 -100">
    ${forma("M 36 -132 L 38 -170 L 60 -142 Z", "#98A4AE", 2.8)}${forma("M 66 -144 L 86 -172 L 90 -134 Z", "#98A4AE", 2.8)}
    ${forma(ell(62, -122, 34, 30), "#98A4AE", 3.2)}${forma("M 80 -120 C 100 -122 120 -114 124 -104 C 120 -94 96 -92 80 -98 Z", "#E2E6E9", 2.8)}
    ${morro(56, -128, 112, -98)}
  </g>`;

const conill = () => `
  <g data-part="cua" data-pivot="-36 -56">${forma(ell(-42, -58, 13, 12), "#FFFFFF", 2.6)}</g>
  <g data-part="pota-e" data-pivot="-14 -30">${forma(ell(-6, -8, 24, 9), "#B3A189", 2.6)}${forma(ell(-16, -9, 24, 10), "#D6C5AC", 2.6)}</g>
  <g data-part="pota-d" data-pivot="22 -40">${pota(28, -40, "#B3A189", 6)}${pota(18, -40, "#D6C5AC", 6)}</g>
  <g>${forma(ell(0, -48, 38, 34), "#D6C5AC", 3.2)}<path d="${ell(12, -40, 20, 20)}" fill="#FFFFFF" fill-opacity=".9"/></g>
  <g data-part="cap" data-pivot="26 -78">
    ${forma("M 26 -110 C 14 -140 14 -170 24 -178 C 34 -172 38 -140 36 -110 Z", "#B3A189", 2.8)}
    ${forma("M 40 -110 C 38 -144 46 -174 58 -176 C 66 -168 58 -136 50 -108 Z", "#D6C5AC", 2.8)}
    <path d="M 46 -116 C 46 -140 52 -160 57 -166 C 58 -150 52 -130 48 -114 Z" fill="${C.rosa}"/>
    ${forma(ell(42, -94, 28, 26), "#D6C5AC", 3.2)}${morro(36, -100, 62, -82, C.rosa)}
  </g>`;

const ocell = () => `
  <g data-part="cua" data-pivot="-26 -54">${forma("M -24 -58 L -68 -78 L -62 -62 L -72 -50 L -26 -44 Z", C.celFosc, 2.6)}</g>
  <g data-part="pota-e" data-pivot="-6 -26">${linia("M -6 -28 L -8 -4 M -16 -2 L 0 -2", 2.6, C.gengibre)}</g>
  <g data-part="pota-d" data-pivot="8 -26">${linia("M 8 -28 L 8 -4 M 0 -2 L 16 -2", 2.6, C.gengibre)}</g>
  <g>${forma(ell(0, -52, 34, 28), C.cel, 3)}<path d="${ell(10, -42, 20, 14)}" fill="${C.panxa}" fill-opacity=".9"/></g>
  <g data-part="ala" data-pivot="-4 -62">${forma("M -4 -64 C -20 -92 -46 -100 -58 -90 C -48 -82 -40 -66 -36 -52 C -22 -50 -10 -54 -4 -64 Z", C.celFosc, 2.8)}</g>
  <g data-part="cap" data-pivot="16 -72">
    ${forma(ell(26, -88, 24, 22), C.cel, 3)}${linia("M 18 -110 Q 22 -122 30 -116 M 24 -110 Q 34 -122 38 -112", 2.4)}
    ${forma("M 46 -94 L 68 -88 L 46 -82 Z", C.groc, 2.4)}
    <ellipse cx="30" cy="-78" rx="5" ry="3.5" fill="${C.rosa}" opacity=".8"/>
    <g data-ull="34 -94"><ellipse cx="34" cy="-94" rx="4.2" ry="6" fill="${INK}"/><circle cx="35.3" cy="-96" r="1.5" fill="#FFF"/></g>
    <g class="boca boca-neutre">${linia("M 47 -86 L 62 -87", 1.8)}</g>
    <g class="boca boca-content">${linia("M 47 -86 L 62 -87", 1.8)}${linia("M 24 -76 Q 30 -72 36 -76", 2)}</g>
    <g class="boca boca-trist">${linia("M 47 -86 L 62 -87", 1.8)}${linia("M 28 -104 L 40 -100", 2)}</g>
    <g class="boca boca-sorpres">${forma("M 47 -84 L 62 -76 L 46 -76 Z", C.groc, 2)}</g>
  </g>`;

const peix = () => `
  <g data-part="cua" data-pivot="-42 -46">${forma("M -40 -46 C -56 -60 -72 -76 -82 -76 C -76 -60 -76 -32 -82 -16 C -72 -16 -56 -32 -40 -46 Z", C.groc, 2.8)}</g>
  <g>${forma("M -22 -70 C -14 -96 18 -96 28 -74 Z", C.dracFosc, 2.6)}${forma(ell(0, -46, 52, 32), C.drac, 3)}
    ${linia("M -16 -74 Q -8 -46 -16 -18 M 4 -78 Q 12 -46 4 -14", 4.5, C.groc)}</g>
  <g data-part="ala" data-pivot="10 -38">${forma("M 10 -40 C 0 -28 -10 -22 -20 -24 C -14 -34 -4 -40 10 -40 Z", C.dracFosc, 2.4)}</g>
  <g data-part="cap" data-pivot="24 -46">
    <ellipse cx="30" cy="-36" rx="6" ry="4" fill="${C.rosa}" opacity=".8"/>
    <g data-ull="30 -54">${forma(ell(30, -54, 9, 10), "#FFFFFF", 2.4)}<circle cx="32" cy="-53" r="4.6" fill="${INK}"/><circle cx="33.8" cy="-55" r="1.5" fill="#FFF"/></g>
    <g class="boca boca-neutre">${linia("M 44 -38 Q 48 -36 52 -40", 2.4)}</g>
    <g class="boca boca-content">${linia("M 40 -40 Q 46 -30 53 -40", 2.6)}</g>
    <g class="boca boca-trist">${linia("M 42 -34 Q 47 -40 52 -34", 2.4)}</g>
    <g class="boca boca-sorpres"><path d="${ell(48, -38, 4, 5)}" fill="${INK}"/></g>
  </g>`;

// ── 11 catalogue places (4-layer spot-illustration wash + detailed sketchy landmarks + swaying foreground) ──

const WASH_COLOR = {
  bosc: "#E4EFD6", castell: "#EFE6D2", muntanya: "#E2ECF0", casa: "#EBF1D9",
  escola: "#F4EBD5", ciutat: "#E7ECE2", cova: "#E6DFD3", mar: "#D4EDF5",
  platja: "#F9EFC7", riu: "#D9EFEA", cel: "#DDF0FA",
};

/** Signature organic watercolour blotch floating on crisp white paper. */
const tacaFons = (lloc) =>
  `<path d="M 74 532 C 26 462 24 276 86 196 C 72 96 226 32 372 78 C 468 18 690 20 792 86 C 958 40 1138 122 1102 252 C 1172 332 1148 486 1054 536 C 892 586 248 584 74 532 Z" fill="${WASH_COLOR[lloc] ?? C.pistatxo}"/>`;

const sol = (x, y) =>
  Array.from({length: 9}, (_, i) => {
    const a = (i / 9) * Math.PI * 2;
    return linia(`M ${x + Math.cos(a) * 52} ${y + Math.sin(a) * 52} L ${x + Math.cos(a) * 76} ${y + Math.sin(a) * 76}`, 2.8, C.gengibre);
  }).join("") + forma(ell(x, y, 40, 40), C.groc, 2.8);

const nuvol = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})">${forma("M -88 18 C -108 18 -110 -10 -86 -14 C -84 -42 -46 -48 -32 -28 C -22 -60 28 -60 36 -28 C 58 -42 94 -28 86 -6 C 110 -2 108 18 86 18 Z", "#FFFFFF", 2.8)}</g>`;

const roure = (x, s = 1) => `<g transform="translate(${x} 500) scale(${s})">
  ${forma("M -14 2 C -12 -52 -11 -102 -8 -144 L 10 -144 C 13 -102 14 -52 18 2 Z", C.terra, 3)}
  ${linia("M -6 -96 L -34 -128 M 8 -106 L 36 -136", 4.5, C.terra)}
  ${ratlles("M -4 -18 L -4 -78 M 5 -38 L 6 -98")}
  ${forma(ell(-38, -148, 44, 34), C.pistatxoFosc, 2.8)}
  ${forma(ell(38, -150, 40, 32), C.fulla, 2.8)}
  ${forma(ell(0, -182, 62, 48), C.pistatxoFosc, 3)}
  ${ratlles("M -28 -192 Q -10 -198 6 -190 M 14 -168 Q 32 -174 44 -166")}
</g>`;

const pi = (x, s = 1) => `<g transform="translate(${x} 500) scale(${s})">
  ${forma("M -9 2 L -7 -124 L 9 -124 L 11 2 Z", C.terra, 2.8)}
  ${forma("M -64 -92 L 0 -174 L 64 -92 Z", C.fullaFosc, 2.8)}
  ${forma("M -52 -140 L 0 -218 L 52 -140 Z", C.fulla, 2.8)}
  ${forma("M -38 -184 L 0 -252 L 38 -184 Z", C.pistatxoFosc, 2.8)}
</g>`;

const bolet = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})">
  ${forma("M -5 0 L -5 -18 L 5 -18 L 5 0 Z", "#FFFFFF", 2.2)}
  ${forma("M -18 -16 C -18 -36 18 -36 18 -16 Z", C.vermell, 2.4)}
  <circle cx="-6" cy="-24" r="2.8" fill="#FFFFFF"/><circle cx="7" cy="-22" r="2.4" fill="#FFFFFF"/>
</g>`;

const flor = (x, y, c = C.groc) => `<g transform="translate(${x} ${y})">${linia("M 0 0 L -4 -22", 2.2, C.fullaFosc)}${forma(ell(-4, -24, 6.5, 6.5), c, 2)}</g>`;

const pedra = (x, y, rx = 28, ry = 16) => forma(`M ${x - rx} ${y} C ${x - rx} ${y - ry * 1.4} ${x + rx} ${y - ry * 1.4} ${x + rx} ${y} Z`, "#D1D4D2", 2.4);

const bosc = () =>
  roure(130, 1.05) + pi(310, 0.78) + roure(640, 0.75) + pi(1030, 1.05) +
  pedra(235, 502, 30, 16) + bolet(202, 502, 1.1) + bolet(948, 502, 0.95) + flor(282, 504, C.groc) + flor(892, 504, C.rosa);

const castell = () => `
  ${forma("M 640 500 C 680 440 760 420 800 420 C 840 420 920 440 960 500 Z", C.pistatxoFosc, 2.8)}
  ${forma("M 740 470 L 740 340 L 860 340 L 860 470 Z", C.pedra, 3)}
  ${ratlles("M 756 376 L 784 376 M 812 396 L 844 396 M 762 426 L 788 426")}
  ${[748, 778, 808, 838].map((x) => forma(`M ${x} 340 L ${x} 322 L ${x + 16} 322 L ${x + 16} 340`, C.pedra, 2.6)).join("")}
  ${forma("M 712 470 L 712 292 L 766 292 L 766 470 Z", C.pedra, 3)}
  ${forma("M 834 470 L 834 292 L 888 292 L 888 470 Z", C.pedra, 3)}
  ${forma("M 704 296 L 739 230 L 774 296 Z", C.vermell, 3)}
  ${forma("M 826 296 L 861 230 L 896 296 Z", C.vermell, 3)}
  ${forma("M 784 470 L 784 420 C 784 396 816 396 816 420 L 816 470 Z", C.terra, 2.8)}
  ${forma("M 731 330 h 16 v 24 h -16 Z", C.groc, 2.4)}${forma("M 853 330 h 16 v 24 h -16 Z", C.groc, 2.4)}
  ${linia("M 739 232 L 739 194 M 861 232 L 861 194", 2.6)}
  ${forma("M 739 194 Q 756 198 772 190 Q 756 184 739 180 Z", C.pruna, 2.2)}${forma("M 861 194 Q 878 198 894 190 Q 878 184 861 180 Z", C.groc, 2.2)}`;

const muntanya = () =>
  forma("M 600 500 C 680 420 760 262 830 225 C 884 252 966 384 1080 500 Z", "#B8C8D2", 3) +
  ratlles("M 740 360 L 776 382 M 866 340 L 908 370 M 700 434 L 748 450") +
  forma("M 790 264 L 830 225 L 870 260 L 852 272 L 832 258 L 812 276 Z", "#FFFFFF", 2.6) +
  pi(112, 0.9) + pi(1080, 0.85);

const casa = () => `
  ${forma("M 712 492 L 712 386 L 888 386 L 888 492 Z", "#F7EBD2", 3)}
  ${forma("M 846 348 L 846 300 L 870 300 L 870 368 Z", C.vermellFosc, 2.8)}
  ${forma("M 694 392 L 800 300 L 906 392 Z", C.vermell, 3)}
  ${forma("M 780 492 L 780 434 C 780 418 820 418 820 434 L 820 492 Z", C.terra, 2.8)}<circle cx="811" cy="462" r="3" fill="${INK}"/>
  ${forma("M 730 412 h 34 v 30 h -34 Z", C.cel, 2.5)}${forma("M 836 412 h 34 v 30 h -34 Z", C.cel, 2.5)}
  ${linia("M 747 412 v 30 M 730 427 h 34 M 853 412 v 30 M 836 427 h 34", 1.8)}
  ${linia("M 852 290 C 842 270 868 262 858 238", 2.4, "#9A9188")}
  ${roure(130, 0.92)}${flor(684, 496, C.groc)}${flor(920, 496, C.rosa)}`;

const escola = () => `
  ${forma("M 676 492 L 676 360 L 924 360 L 924 492 Z", "#F5D9B8", 3)}
  ${forma("M 660 366 L 800 312 L 940 366 Z", C.vermell, 3)}
  ${forma("M 772 318 L 772 268 L 828 268 L 828 318 Z", "#F5D9B8", 2.8)}${forma("M 764 272 L 800 238 L 836 272 Z", C.vermell, 2.8)}
  ${forma(ell(800, 292, 10, 12), C.groc, 2.4)}
  ${linia("M 800 238 L 800 206", 2.6)}${forma("M 800 206 Q 818 212 834 204 Q 818 196 800 194 Z", C.drac, 2.2)}
  ${forma(ell(800, 340, 16, 16), "#FFFFFF", 2.6)}${linia("M 800 340 L 800 330 M 800 340 L 808 344", 2)}
  ${[696, 744, 836, 884].map((x) => forma(`M ${x} 384 h 30 v 32 h -30 Z`, C.cel, 2.4)).join("")}
  ${forma("M 778 492 L 778 424 L 822 424 L 822 492 Z", "#5E86A8", 2.8)}${linia("M 800 424 v 68", 2)}`;

const ciutat = () => [
  [640, 380, 90, C.pedra, C.vermellFosc], [726, 330, 80, "#F7EBD2", "#5E86A8"], [802, 296, 92, "#F5D9B8", C.vermell],
  [890, 352, 84, C.pistatxo, C.pruna], [970, 392, 70, "#F7EBD2", C.gengibre],
].map(([x, y, w, paret, teulada]) => `
  ${forma(`M ${x} 492 L ${x} ${y} L ${x + w} ${y} L ${x + w} 492 Z`, paret, 2.8)}
  ${forma(`M ${x - 8} ${y + 4} L ${x + w / 2} ${y - 34} L ${x + w + 8} ${y + 4} Z`, teulada, 2.8)}
  ${Array.from({length: Math.floor((492 - y - 50) / 46)}, (_, i) => forma(`M ${x + 14} ${y + 16 + i * 46} h 20 v 24 h -20 Z M ${x + w - 34} ${y + 16 + i * 46} h 20 v 24 h -20 Z`, C.groc, 2.2)).join("")}
  ${forma(`M ${x + w / 2 - 12} 492 L ${x + w / 2 - 12} 462 L ${x + w / 2 + 12} 462 L ${x + w / 2 + 12} 492 Z`, C.terra, 2.4)}`).join("");

const cova = () => `
  ${forma("M 590 500 C 630 390 720 322 830 312 C 950 322 1020 400 1070 500 Z", "#B5A798", 3)}
  ${ratlles("M 660 420 Q 690 410 700 430 M 960 410 Q 990 420 984 446 M 840 340 Q 870 336 880 352")}
  <path d="M 744 500 C 740 410 900 410 896 500 Z" fill="#322A27"/>
  ${linia("M 744 500 C 740 410 900 410 896 500", 3.4)}
  ${forma("M 760 432 L 772 452 L 782 430 Z M 858 430 L 868 450 L 880 434 Z", "#B5A798", 2.4)}
  ${pedra(190, 502, 26, 14)}${bolet(228, 502, 1)}`;

const ones = (y0, n = 9, x0 = 30, pas = 140) =>
  linia(Array.from({length: n}, (_, i) => `M ${x0 + i * pas} ${y0 + (i % 2) * 22} q 14 -10 28 0 q 14 10 28 0`).join(" "), 2.4, "#FFFFFF");

const vaixell = () => `
  ${linia("M 812 462 L 812 318", 3.6)}
  ${forma("M 818 326 C 860 360 878 410 880 446 L 818 446 Z", "#FFFFFF", 2.8)}${forma("M 806 340 C 780 380 770 420 770 446 L 806 446 Z", C.groc, 2.8)}
  ${forma("M 818 318 L 846 326 L 818 334 Z", C.vermell, 2.4)}
  ${forma("M 726 448 L 904 448 C 894 480 870 492 840 494 L 780 494 C 752 490 736 476 726 448 Z", C.vermell, 3)}
  ${linia("M 740 466 L 890 466", 2.4, "#FFFFFF")}`;

const para_sol = () => `
  ${linia("M 820 496 L 812 352", 4, C.terra)}
  ${forma("M 730 376 C 750 320 880 312 900 356 Z", C.vermell, 3)}
  ${forma("M 788 362 C 790 336 816 322 830 320 C 818 334 812 350 812 360 Z", "#FFFFFF", 2.4)}
  ${forma("M 850 356 C 856 340 858 330 856 322 C 876 330 890 342 894 354 Z", "#FFFFFF", 2.4)}
  ${forma("M 900 496 L 904 466 L 938 466 L 942 496 Z", C.cel, 2.6)}${linia("M 904 466 Q 921 444 938 466", 2.4)}`;

const arcSantMarti = () => [[C.vermell, 300], [C.groc, 278], [C.fulla, 256], [C.celFosc, 234]]
  .map(([c, r]) => `<path d="M ${640 - r} 520 A ${r} ${r} 0 0 1 ${640 + r} 520" fill="none" stroke="${c}" stroke-width="20" stroke-opacity=".5"/>`).join("");

const riuAigua = () => `${forma("M -20 462 C 240 452 420 480 640 468 C 860 456 1040 478 1240 464 L 1240 540 C 1040 556 860 530 640 546 C 420 560 240 528 -20 542 Z", C.celFosc, 2.8)}
  ${ones(486, 8, 60, 160)}${ones(518, 8, 130, 160)}
  ${[740, 770, 860, 890].map((x, i) => linia(`M ${x} 470 C ${x - 4} 440 ${x + 6} 410 ${x + (i % 2 ? 10 : -6)} ${390 + (i % 2) * 14}`, 3, C.fullaFosc)).join("")}
  ${[748, 878].map((x) => forma(ell(x + 6, 418, 5.5, 15), C.terra, 2.4)).join("")}`;

const OBJECTES = {
  bosc, castell, muntanya, casa, escola, ciutat, cova,
  mar: vaixell, platja: para_sol, riu: () => roure(140, 0.85) + pi(1060, 0.85), cel: () => nuvol(820, 330, 1.25),
};

const terra = (lloc) => {
  if (lloc === "mar") return forma("M -20 442 C 300 432 700 450 1000 438 C 1100 434 1180 440 1240 438 L 1240 620 L -20 620 Z", C.celFosc, 2.8) + ones(472) + ones(540, 9, 90);
  if (lloc === "cel") return nuvol(120, 520, 1.55) + nuvol(420, 540, 1.75) + nuvol(760, 530, 1.65) + nuvol(1100, 525, 1.55) +
    `<path d="M -20 530 C 300 516 700 534 1240 520 L 1240 620 L -20 620 Z" fill="#FFFFFF" opacity=".9"/>`;
  if (lloc === "platja") return forma("M -20 492 C 300 482 700 500 1240 488 L 1240 620 L -20 620 Z", "#F2DA9B", 2.8);
  return linia("M 42 498 Q 360 488 640 500 T 1158 494", 2.6, INK, 0.75) +
    (lloc === "riu" ? riuAigua() : "");
};

const turons = (lloc) => {
  if (lloc === "mar" || lloc === "cel") return "";
  if (lloc === "platja") return forma("M -20 422 C 300 412 700 428 1240 416 L 1240 500 L -20 500 Z", C.celFosc, 2.6) + ones(444, 9, 60);
  // Subtle distant sketchy pine ridge inside the watercolour wash
  return `<g opacity=".65">${linia("M 110 468 Q 360 416 610 462 T 1090 452", 1.8, C.fullaFosc)}
    ${[240, 380, 480, 740, 920].map((x, i) => forma(`M ${x - 22} 460 L ${x} ${396 + (i % 2) * 16} L ${x + 22} 460 Z`, C.pistatxoFosc, 1.8)).join("")}</g>`;
};

/** Layer 4 foreground foliage / grass / reeds that gently sway in tick() without obstructing the actors. */
const davant = (lloc) => {
  if (lloc === "cel") return "";
  if (lloc === "mar") return `<g data-vent="1" data-pivot="600 595" opacity=".7">${ones(566, 9, 10, 140)}</g>`;
  const col = lloc === "platja" ? C.gengibre : C.fullaFosc;
  return `<g filter="url(#dp-boil-0)">
    <g data-vent="1" data-pivot="46 600">
      ${linia("M 46 600 Q 72 544 108 516 M 56 576 L 32 558 M 68 560 L 44 540 M 82 544 L 62 522 M 72 568 L 100 560 M 86 550 L 114 544", 3.6, col)}
    </g>
    <g data-vent="-1" data-pivot="1154 600">
      ${linia("M 1154 600 Q 1124 544 1088 516 M 1144 576 L 1168 558 M 1132 560 L 1156 540 M 1118 544 L 1138 522 M 1128 568 L 1100 560 M 1114 550 L 1086 544", 3.6, col)}
    </g>
  </g>`;
};

export default {
  id: "drac_pintat",
  nom: "Drac pintat",
  tinta: INK,
  plujaColor: "#5C7D8F",
  centre: 85,
  llum: 0.4, // the mood tint stays light: the white page and the watercolour splash must still read
  passos: 12, // lively hand-drawn "on twos" storybook feel over smooth 240 Hz Disney springs
  molles: {cos: {f: 3.1, z: 0.36}, cua: {f: 2.2, z: 0.36}, ala: {f: 3.0, z: 0.4}, "ala-d": {f: 2.6, z: 0.42}, cap: {f: 2.8, z: 0.48}},
  css: `.estil-drac_pintat { background: #FFFFFF url("data:image/svg+xml;utf8,${encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="9"/><feColorMatrix values="0 0 0 0 .35 0 0 0 0 .32 0 0 0 0 .28 0 0 0 .05 0"/></filter><rect width="240" height="240" filter="url(#n)"/></svg>',
  )}"); }`,
  defs: [0, 1, 2].map((k) => `<filter id="dp-boil-${k}" x="-10%" y="-10%" width="120%" height="120%">
      <feTurbulence type="turbulence" baseFrequency=".032" numOctaves="1" seed="${k * 13 + 3}"/>
      <feDisplacementMap in="SourceGraphic" scale="2.6" xChannelSelector="R" yChannelSelector="G"/></filter>`).join(""),
  fons: (lloc) => `<g filter="url(#dp-boil-0)">
    <rect x="-10" y="-10" width="1220" height="620" fill="${C.paper}"/>
    ${tacaFons(lloc)}
    ${lloc === "cel" ? arcSantMarti() + nuvol(300, 150, 0.78) + nuvol(1000, 110, 0.68) : ""}
    ${sol(148, 108)}
    ${turons(lloc)}
    ${lloc === "mar" ? terra(lloc) + vaixell() : `<g class="heroi">${OBJECTES[lloc]?.() ?? ""}</g>` + terra(lloc)}
  </g>`,
  davant,
  objecte: (lloc) => OBJECTES[lloc]?.() ?? "",
  nuvol: (s) => nuvol(0, 0, s),
  espurna: (i) => forma("M 0 -15 Q 3 -3 15 0 Q 3 3 0 15 Q -3 3 -15 0 Q -3 -3 0 -15 Z", i % 2 ? C.groc : C.vermell, 2.2),
  llocs: Object.keys(OBJECTES),
  personatges: {drac, nena, nen, princesa, cavaller, bruixa, gat, gos, llop, conill, ocell, peix},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  // Adaptive boil: 8 fps in lively scenes, slows gently to 4 fps in trist/cansat; sways foreground ferns in breeze
  tick(e) {
    const ritme = e.mood === "trist" || e.mood === "cansat" ? 4 : 8;
    const k = Math.floor(e.t * ritme) % 3;
    if (k !== this._k) {
      this._k = k;
      e.capa("actors").setAttribute("filter", `url(#dp-boil-${k})`);
      e.capa("fx").setAttribute("filter", `url(#dp-boil-${k})`);
    }
    if (!e.reduit) {
      const vent = Math.sin(e.t * (e.mood === "trist" ? 1.2 : 2.1)) * 3.5;
      for (const el of e.capa("davant").querySelectorAll("[data-vent]")) {
        const sign = Number(el.dataset.vent) || 1;
        el.setAttribute("transform", `rotate(${(vent * sign).toFixed(2)} ${el.dataset.pivot})`);
      }
    }
  },
};
