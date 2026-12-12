// Style pack «Ombres xineses»: a shadow-puppet theatre. Dark silhouettes on a glowing backlit screen, cut-out lace
// details the light shines through, visible control rods, pendulum-like limbs, a gentle candle flicker, and the light's
// colour carrying the emotion. Depth = blur: what is far from the screen is softer and lighter. Skill: .claude/skills/estil-ombres-xineses.
const OMBRA = "#1A120D";
const FORAT = "#FFD98E"; // the colour of the light seen through a cut-out hole
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;
const s = (d) => `<path d="${d}" fill="${OMBRA}"/>`;
const forat = (d) => `<path d="${d}" fill="${FORAT}" opacity=".9"/>`;
const tall = (d, w = 3) => `<path d="${d}" fill="none" stroke="${FORAT}" stroke-width="${w}" stroke-linecap="round"/>`;
const vareta = (d, w = 5) => `<path d="${d}" fill="none" stroke="${OMBRA}" stroke-width="${w}" stroke-linecap="round"/>`;
const ESTATS = {neutre: "rgba(255,190,90,0)", content: "rgba(255,200,60,.16)", trist: "rgba(70,110,200,.28)", sorpres: "rgba(255,120,160,.14)",
  enfadat: "rgba(220,50,30,.2)", espantat: "rgba(110,70,190,.26)", cansat: "rgba(40,20,10,.25)"};
const arbre = (x, k = 1) => `<g transform="translate(${x} 500) scale(${k})">${s("M -10 0 L -6 -100 L 6 -100 L 10 0 Z")}${s(ell(0, -140, 60, 54))}${forat(ell(-16, -150, 6, 4))}${forat(ell(18, -126, 5, 4))}${forat(ell(8, -164, 4, 3))}</g>`;

const drac = () => `
  <g data-part="cua" data-pivot="-55 -75">
    ${s("M -46 -98 C -112 -100 -154 -72 -166 -28 C -170 -10 -146 -4 -138 -20 C -128 -48 -102 -60 -46 -56 Z")}
    ${s("M -152 -22 L -192 -40 L -168 0 Z")}
    ${forat(ell(-96, -78, 5, 3))}${forat(ell(-122, -62, 4, 3))}
  </g>
  <g data-part="ala" data-pivot="-10 -128">
    ${s("M -10 -128 C -40 -194 -94 -222 -136 -210 C -116 -188 -116 -168 -124 -150 C -100 -156 -82 -146 -72 -132 C -54 -138 -30 -128 -10 -110 Z")}
    ${forat("M -40 -150 C -60 -178 -84 -192 -104 -194 C -92 -184 -86 -172 -84 -160 C -70 -160 -56 -156 -40 -150 Z")}
    ${forat(ell(-104, -166, 5, 4))}${forat(ell(-60, -140, 4, 3))}
  </g>
  <g data-part="pota-e" data-pivot="-30 -42">${s(ell(-30, -16, 24, 18))}</g>
  ${[200, 224, 248, 272].map((a) => {
    const r = (a * Math.PI) / 180;
    const bx = 76 * Math.cos(r), by = -85 + 64 * Math.sin(r);
    const nx = Math.cos(r), ny = Math.sin(r);
    return s(`M ${bx - ny * 13} ${by + nx * 13} L ${bx + nx * 30} ${by + ny * 30} L ${bx + ny * 13} ${by - nx * 13} Z`);
  }).join("")}
  ${s(ell(0, -85, 78, 66))}
  ${[0, 1, 2, 3].map((i) => forat(`M ${-4 + i * 18} -68 q 7 -9 14 0 q -7 9 -14 0 Z`)).join("")}
  ${[0, 1, 2].map((i) => forat(ell(4 + i * 20, -44, 3, 3))).join("")}
  <g data-part="pota-d" data-pivot="32 -42">${s(ell(34, -16, 26, 18))}</g>
  <g data-part="cap" data-pivot="42 -128">
    ${s("M 52 -206 L 40 -246 L 74 -212 Z")}${s("M 84 -212 L 90 -252 L 108 -208 Z")}
    ${s(ell(78, -168, 52, 46))}
    ${s(ell(124, -150, 37, 27))}
    ${forat(ell(148, -160, 3.5, 2.5))}
    <g data-ull="84 -176">${forat(ell(84, -176, 11, 12))}<circle cx="88" cy="-175" r="5" fill="${OMBRA}"/></g>
    ${forat("M 66 -198 q 18 -10 36 -2 q -18 -3 -36 2 Z")}
    <g class="boca boca-neutre">${forat("M 108 -137 q 16 7 34 -2 q -16 4 -34 2 Z")}</g>
    <g class="boca boca-content">${forat("M 104 -140 Q 124 -116 148 -140 Q 124 -128 104 -140 Z")}</g>
    <g class="boca boca-trist">${forat("M 108 -128 q 16 -11 34 0 q -16 -6 -34 0 Z")}</g>
    <g class="boca boca-sorpres">${forat(ell(126, -132, 6, 8))}</g>
  </g>`;

const castell = () => `
  ${s("M 640 500 C 680 440 760 422 800 422 C 840 422 920 440 960 500 Z")}
  ${s("M 740 470 L 740 340 L 860 340 L 860 470 Z")}
  ${[748, 778, 808, 838].map((x) => s(`M ${x} 342 L ${x} 320 L ${x + 16} 320 L ${x + 16} 342 Z`)).join("")}
  ${s("M 712 470 L 712 292 L 766 292 L 766 470 Z")}${s("M 834 470 L 834 292 L 888 292 L 888 470 Z")}
  ${s("M 704 296 L 739 222 L 774 296 Z")}${s("M 826 296 L 861 222 L 896 296 Z")}
  ${s("M 737 224 L 741 224 L 741 188 L 737 188 Z M 741 188 L 770 196 L 741 205 Z")}
  ${s("M 859 224 L 863 224 L 863 188 L 859 188 Z M 863 188 L 892 196 L 863 205 Z")}
  ${forat("M 784 470 L 784 424 C 784 400 816 400 816 424 L 816 470 Z")}
  ${forat("M 733 330 h 12 v 22 h -12 Z")}${forat("M 855 330 h 12 v 22 h -12 Z")}
  ${forat(ell(800, 380, 9, 9))}`;

// La nena (same rig and geometry as in the other styles) as a puppet: eyes, mouth and a star cut out.
const nena = () => `
  <g data-part="pota-e" data-pivot="-12 -64">${s("M -19 -66 L -6 -66 L -7 -14 L -18 -14 Z")}${s(ell(-12, -9, 15, 9))}</g>
  <g data-part="braç-e" data-pivot="-20 -128">${s("M -24 -132 C -36 -116 -42 -100 -42 -86 C -42 -79 -32 -79 -32 -86 C -32 -100 -26 -112 -14 -124 Z")}</g>
  <g>${s("M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z")}${forat("M 0 -120 L 3 -113 L 10 -112 L 4 -108 L 6 -100 L 0 -104 L -6 -100 L -4 -108 L -10 -112 L -3 -113 Z")}${forat(ell(-22, -76, 4, 3))}${forat(ell(0, -72, 4, 3))}${forat(ell(22, -76, 4, 3))}</g>
  <g data-part="pota-d" data-pivot="12 -64">${s("M 6 -66 L 19 -66 L 18 -14 L 7 -14 Z")}${s(ell(14, -9, 15, 9))}</g>
  <g data-part="braç-d" data-pivot="20 -128">${s("M 14 -124 C 26 -112 32 -100 32 -86 C 32 -79 42 -79 42 -86 C 42 -100 36 -116 24 -132 Z")}</g>
  <g data-part="cap" data-pivot="0 -140">
    ${s(ell(-38, -178, 16, 18))}${s(ell(42, -178, 16, 18))}${s(ell(2, -180, 38, 37))}${s("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z")}
    <g data-ull="-3 -180">${forat(ell(-3, -180, 4, 6))}</g><g data-ull="19 -180">${forat(ell(19, -180, 4, 6))}</g>
    <g class="boca boca-neutre"><path d="M 2 -161 Q 9 -158 16 -161" fill="none" stroke="${FORAT}" stroke-width="3" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 0 -164 Q 9 -151 18 -164" fill="none" stroke="${FORAT}" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-trist"><path d="M 2 -156 Q 9 -162 16 -156" fill="none" stroke="${FORAT}" stroke-width="3" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres"><path d="${ell(9, -159, 4, 5.5)}" fill="${FORAT}"/></g>
  </g>`;

const part = (nom, pivot, dibuix) => `<g data-part="${nom}" data-pivot="${pivot}">${dibuix}</g>`;
const ull = (x, y, rx = 4, ry = 6) => `<g data-ull="${x} ${y}">${forat(ell(x, y, rx, ry))}</g>`;
const boca = (nom, dibuix) => `<g class="boca boca-${nom}">${dibuix}</g>`;
const boques = (x, y) => [
  boca("neutre", tall(`M ${x - 6} ${y} q 6 4 12 0`, 2.5)),
  boca("content", tall(`M ${x - 8} ${y - 2} q 8 12 16 0`)),
  boca("trist", tall(`M ${x - 6} ${y + 3} q 6 -6 12 0`, 2.5)),
  boca("sorpres", forat(ell(x, y + 1, 4, 5))),
].join("");
const estrella = (x, y, r) => forat(`M ${x - r} ${y} q ${r} 0 ${r} ${-r} q 0 ${r} ${r} ${r} q ${-r} 0 ${-r} ${r} q 0 ${-r} ${-r} ${-r} Z`);

// Bipeds share joints and eye centres. Hats, hems and props distinguish the silhouettes.
const persona = ({cos, toc = "", ma = "", faldilla = false}) => {
  const cama = (x) => s(`M ${x - 6} -68 h 12 l -1 56 h -10 Z`) + s(ell(x + 3, -9, 14, 9));
  const dreta = part("pota-d", "12 -64", cama(12));
  return part("pota-e", "-12 -64", cama(-12)) + (faldilla ? dreta : "") +
    part("braç-e", "-20 -128", s("M -21 -134 Q -40 -120 -44 -89 Q -42 -77 -33 -84 Q -32 -105 -14 -124 Z")) +
    cos + (faldilla ? "" : dreta) +
    part("braç-d", "20 -128", ma + s("M 21 -134 Q 40 -120 44 -89 Q 42 -77 33 -84 Q 32 -105 14 -124 Z")) +
    part("cap", "0 -140", s("M -9 -153 H 10 L 12 -132 H -11 Z") + s(ell(2, -180, 39, 38)) +
      toc + ull(-3, -180) + ull(19, -180) + boques(9, -161));
};

const nen = () => persona({
  cos: s("M -23 -136 Q 0 -145 23 -136 L 34 -58 H 6 L 0 -71 L -6 -58 H -34 Z") +
    tall("M -19 -111 Q 0 -106 19 -111 M -20 -99 Q 0 -94 20 -99"),
  toc: s("M -37 -186 Q -48 -218 -18 -227 Q 5 -237 27 -222 Q 48 -219 43 -190 L 31 -202 L 18 -195 L 5 -205 L -13 -196 L -26 -202 Z") +
    tall("M -22 -215 Q -9 -224 9 -222"),
});
const princesa = () => persona({
  cos: s("M -22 -136 Q 0 -144 22 -136 C 25 -90 49 -52 58 -24 Q 0 -8 -58 -24 C -49 -52 -25 -90 -22 -136 Z") +
    tall("M -43 -39 Q 0 -29 43 -39 M -33 -54 Q 0 -45 33 -54") + estrella(0, -114, 9),
  toc: s("M -35 -205 Q -59 -166 -49 -134 Q -28 -141 -26 -168 L 31 -169 Q 32 -146 52 -138 Q 60 -173 38 -204 Z") +
    s("M -24 -213 L -26 -240 L -10 -225 L 1 -249 L 13 -225 L 30 -240 L 26 -213 Z") +
    forat(ell(1, -227, 4, 6)),
  faldilla: true,
});
const cavaller = () => persona({
  cos: s("M -24 -137 Q 0 -144 24 -137 L 33 -74 Q 0 -50 -33 -74 Z") +
    tall("M -23 -79 Q 0 -69 23 -79 M -25 -88 Q 0 -77 25 -88") + estrella(0, -110, 12),
  toc: s("M -40 -168 Q -54 -221 -12 -226 Q 37 -236 45 -192 L 44 -159 L 33 -162 L 30 -191 Q 4 -203 -29 -191 L -30 -163 Z") +
    s("M -6 -218 Q -12 -250 29 -254 Q 13 -242 11 -219 Z") +
    tall("M -26 -208 Q 1 -218 28 -208"),
  ma: s("M 34 -94 Q 59 -86 80 -95 L 77 -68 Q 72 -53 56 -46 Q 39 -56 35 -70 Z") + estrella(57, -73, 10),
});
const bruixa = () => persona({
  cos: s("M -21 -136 Q 0 -145 21 -136 Q 28 -76 54 -24 L 26 -28 L 14 -18 L -8 -27 L -29 -19 L -55 -26 Q -28 -76 -21 -136 Z") +
    estrella(-12, -92, 8) + estrella(19, -62, 10) + estrella(-26, -45, 6),
  toc: s("M -38 -204 Q -60 -169 -51 -146 L -42 -153 L -35 -146 L -25 -169 H 30 L 43 -148 L 48 -154 L 56 -146 Q 57 -181 39 -205 Z") +
    s("M -62 -195 Q -47 -205 -27 -206 Q -14 -263 41 -286 Q 20 -255 32 -208 Q 52 -208 66 -195 Q 0 -183 -62 -195 Z") +
    tall("M -23 -213 Q 2 -221 30 -215", 4),
  ma: vareta("M 47 -39 L 62 -169", 6) + s("M 39 -41 L 56 -39 L 59 -8 L 27 -11 Z") + tall("M 39 -33 L 33 -17 M 49 -32 L 47 -17", 2),
  faldilla: true,
});

const pota = (x, y, w = 7) => s(`M ${x - w} ${y} h ${2 * w} V -9 q 0 9 ${-w} 9 q ${-w} 0 ${-w} -9 Z`);
const morro = (x, y, nas, baix) =>
  ull(x, y) + ull(x + 20, y) + forat(ell(nas, baix - 9, 4.5, 3)) + boques(nas, baix);

const gat = () => `
  ${part("cua", "-44 -62", s("M -42 -67 C -74 -70 -94 -99 -87 -128 Q -84 -143 -73 -137 Q -67 -133 -73 -121 C -78 -100 -63 -82 -36 -58 Z"))}
  ${part("pota-e", "-28 -48", pota(-20, -48) + pota(-34, -48))}
  ${part("pota-d", "28 -48", pota(38, -48) + pota(24, -48))}
  ${s(ell(0, -62, 50, 29))}
  ${tall("M -32 -79 q 5 7 0 13 M -19 -84 q 5 8 0 15 M -5 -85 q 5 7 0 13")}
  ${part("cap", "38 -82", s("M 23 -113 L 26 -147 L 51 -125 L 61 -125 L 84 -148 L 86 -110 Z") +
    s(ell(54, -99, 34, 30)) + forat("M 30 -129 L 31 -138 L 42 -128 Z M 73 -129 L 81 -139 L 81 -128 Z") +
    morro(52, -104, 72, -84) + vareta("M 84 -94 L 102 -99 M 85 -87 L 104 -85", 2.5))}
`;
const gos = () => `
  ${part("cua", "-54 -80", s("M -54 -87 Q -72 -101 -73 -122 Q -70 -135 -62 -127 Q -61 -105 -45 -75 Z"))}
  ${part("pota-e", "-32 -54", pota(-20, -54, 8) + pota(-37, -54, 8))}
  ${part("pota-d", "30 -54", pota(42, -54, 8) + pota(25, -54, 8))}
  ${s(ell(0, -72, 60, 31))}
  ${part("cap", "44 -92", s(ell(58, -115, 36, 31)) + s(ell(91, -101, 24, 17)) +
    s("M 36 -138 Q 23 -141 18 -112 Q 16 -91 27 -89 Q 39 -93 48 -133 Z") +
    tall("M 32 -132 Q 24 -122 24 -105 M 38 -93 Q 54 -86 73 -92") +
    forat(ell(54, -84, 5, 5)) + morro(56, -122, 100, -96))}
`;
const llop = () => `
  ${part("cua", "-58 -78", s("M -56 -86 Q -99 -98 -121 -54 L -123 -46 L -111 -49 L -107 -41 L -98 -46 L -91 -38 Q -78 -64 -54 -70 Z") +
    tall("M -107 -56 Q -100 -61 -93 -62"))}
  ${part("pota-e", "-34 -60", pota(-22, -60, 8) + pota(-39, -60, 8))}
  ${part("pota-d", "32 -60", pota(44, -60, 8) + pota(27, -60, 8))}
  ${s(ell(0, -80, 63, 32))}
  ${tall("M -27 -64 Q 0 -53 26 -64")}
  ${part("cap", "46 -100", s("M 32 -127 L 38 -169 Q 45 -172 61 -142 L 67 -143 Q 79 -171 89 -169 L 92 -128 Z") +
    s("M 30 -118 Q 30 -151 63 -151 Q 87 -149 95 -126 Q 113 -122 130 -110 Q 136 -102 124 -94 L 85 -91 L 70 -80 L 64 -89 L 52 -82 L 49 -94 Q 32 -96 30 -118 Z") +
    tall("M 43 -153 L 48 -143 M 83 -155 L 79 -144") + morro(56, -128, 112, -98))}
`;
const conill = () => `
  ${part("cua", "-36 -56", s(ell(-41, -56, 14, 13)) + forat(ell(-44, -57, 4, 4)))}
  ${part("pota-e", "-14 -30", s(ell(-14, -10, 25, 10)))}
  ${part("pota-d", "22 -40", pota(29, -40, 6) + pota(17, -40, 6))}
  ${s(ell(0, -46, 39, 35))}
  ${tall("M -18 -36 Q -15 -19 0 -18")}
  ${part("cap", "26 -78", s("M 26 -110 C 15 -132 11 -172 23 -180 C 37 -178 38 -134 37 -110 Z M 40 -110 C 39 -142 47 -181 59 -179 C 74 -177 58 -130 51 -108 Z") +
    s(ell(42, -94, 29, 27)) + tall("M 23 -168 Q 21 -153 30 -129 M 58 -168 Q 53 -151 49 -132", 4) + morro(36, -100, 62, -82))}
`;

const ocell = () => `
  ${part("cua", "-26 -54", s("M -23 -59 L -72 -79 L -64 -65 L -75 -63 L -66 -56 L -75 -48 L -24 -44 Z"))}
  ${part("pota-e", "-6 -26", vareta("M -6 -28 L -8 -4 M -16 -2 H 0", 4))}
  ${part("pota-d", "8 -26", vareta("M 8 -28 V -4 M 0 -2 H 16", 4))}
  ${s(ell(0, -52, 34, 28))}
  ${part("ala", "-4 -62", s("M -2 -63 Q -20 -99 -58 -92 Q -46 -80 -49 -73 L -39 -72 L -42 -64 L -32 -63 L -33 -53 Q -12 -48 -2 -63 Z") +
    tall("M -42 -83 Q -32 -79 -24 -70 M -33 -70 Q -25 -65 -18 -64") + forat(ell(-12, -63, 3, 3)))}
  ${part("cap", "16 -72", s(ell(26, -88, 24, 22)) + s("M 15 -102 Q 12 -120 29 -121 L 25 -112 Q 36 -123 42 -114 L 32 -104 Z M 45 -96 L 70 -88 L 45 -80 Z") +
    ull(34, -94) +
    boca("neutre", tall("M 48 -87 L 60 -88", 2)) +
    boca("content", tall("M 46 -88 q 7 6 15 0", 2.5)) +
    boca("trist", tall("M 46 -84 q 6 -5 12 -4", 2)) +
    boca("sorpres", forat(ell(51, -87, 4, 3.5))))}
`;
const peix = () => `
  ${part("cua", "-42 -46", s("M -40 -46 Q -59 -68 -84 -77 Q -77 -47 -84 -15 Q -60 -23 -40 -46 Z") +
    tall("M -77 -63 Q -67 -59 -58 -51 M -77 -29 Q -67 -33 -58 -41"))}
  ${s("M -30 -68 Q -13 -102 18 -92 L 27 -70 Z")}
  ${s(ell(-10, -46, 46, 33))}
  ${tall("M -30 -65 q 10 5 0 10 M -34 -50 q 10 5 0 10 M -25 -39 q 10 5 0 10 M -13 -68 q 10 5 0 10")}
  ${part("ala", "10 -38", s("M 11 -41 Q 2 -19 -23 -23 Q -20 -38 11 -41 Z") + tall("M 3 -36 L -15 -27", 2))}
  ${part("cap", "24 -46", s(ell(23, -46, 35, 29)) + ull(30, -54, 6, 8) +
    tall("M 17 -54 Q 12 -44 18 -36", 2) + boques(46, -38))}
`;

const finestra = (x, y, w = 24, h = 30) => forat(`M ${x} ${y + h} v ${-h + 9} q ${w / 2} -18 ${w} 0 v ${h - 9} Z`);
const casa = () => `
  ${s("M 709 492 V 381 L 800 300 L 846 340 V 314 H 869 V 361 L 905 392 H 889 V 492 Z")}
  ${tall("M 726 386 L 800 320 L 873 386", 4)}
  ${finestra(785, 422, 30, 66)}${finestra(734, 417)}${finestra(842, 417)}
  ${forat(ell(800, 371, 11, 11))}
`;
const escola = () => `
  ${s("M 674 492 V 361 L 657 360 L 765 316 V 279 L 749 279 L 800 240 L 851 279 H 835 V 316 L 943 360 H 926 V 492 Z")}
  ${forat(ell(800, 340, 16, 16))}${vareta("M 800 330 V 340 L 809 345", 3)}
  ${finestra(788, 283, 24, 28)}${finestra(778, 423, 44, 66)}
  ${[696, 739, 837, 880].map((x) => finestra(x, 380)).join("")}
`;
const ciutat = () => [
  [642, 377, 62], [711, 323, 63], [782, 262, 76], [866, 332, 61], [935, 384, 59],
].map(([x, y, w], i) => `
  ${s(`M ${x} 492 V ${y + 22} h -5 l ${w / 2 + 5} -22 l ${w / 2 + 5} 22 h -5 V 492 Z`)}
  ${Array.from({length: Math.floor((448 - y) / 39)}, (_, n) =>
    finestra(x + 10, y + 32 + 39 * n, 13, 19) + finestra(x + w - 23, y + 32 + 39 * n, 13, 19)).join("")}
  ${finestra(x + w / 2 - 9, 461, 18, 30)}
  ${i === 2 ? forat(ell(x + w / 2, y + 24, 7, 7)) : ""}
`).join("");
const cova = () => `
  <path fill="${OMBRA}" fill-rule="evenodd" d="M 592 500 Q 658 360 775 327 L 820 312 Q 982 337 1062 500 Z
    M 735 504 Q 739 448 775 424 L 784 443 L 799 418 Q 820 410 842 420 L 852 441 L 866 428 Q 899 451 903 504 Z"/>
  ${tall("M 675 427 Q 688 409 712 405 M 931 402 Q 963 417 979 440 M 785 354 Q 819 338 855 356", 4)}
`;
const muntanya = () => `
  ${s("M 600 500 C 680 420 760 262 830 225 C 884 252 966 384 1080 500 Z")}
  ${forat("M 795 271 Q 820 246 830 242 Q 848 252 869 278 L 847 272 L 834 285 L 819 269 L 806 280 Z")}
  ${tall("M 754 345 Q 775 312 798 294 M 869 303 Q 898 330 916 359", 4)}
`;
const ones = (x, y, n, pas) => tall(Array.from({length: n}, (_, i) =>
  `M ${x + i * pas} ${y + (i % 2) * 13} q 12 -9 24 0 t 24 0`).join(" "), 4);
const vaixell = () => `
  ${vareta("M 814 318 V 449", 6)}
  ${s("M 817 319 Q 835 318 854 328 L 817 337 Z M 823 342 Q 870 386 892 437 H 823 Z M 805 353 L 805 437 H 761 Q 787 404 805 353 Z")}
  ${s("M 724 447 H 908 Q 892 480 855 488 H 775 Q 742 480 724 447 Z")}
  ${tall("M 747 461 H 886 M 835 376 Q 858 401 870 428", 4)}
  ${[785, 815, 845].map((x) => forat(ell(x, 473, 4, 4))).join("")}
`;
const paraSol = () => `
  ${vareta("M 820 490 L 808 337", 7)}
  ${s("M 729 378 Q 750 336 811 318 Q 868 317 902 354 Q 877 350 857 367 Q 823 360 801 375 Q 765 364 729 378 Z")}
  ${tall("M 814 327 Q 842 337 854 354 M 802 330 Q 784 345 778 360", 4)}
  ${vareta("M 900 468 Q 915 442 931 465", 4)}
  ${s("M 894 466 H 937 L 931 492 H 902 Z")}
  ${tall("M 904 474 H 927", 3)}
`;
const riu = () => `
  <g opacity=".68">${s("M 714 390 Q 801 401 943 390 C 987 445 831 451 870 492 Q 917 547 1170 600 H 590 C 821 526 630 490 771 446 Q 837 413 714 390 Z")}</g>
  ${ones(786, 410, 2, 75)}${ones(750, 468, 2, 62)}${ones(735, 552, 3, 92)}
`;
const nuvol = (x, y, k = 1) => `<g transform="translate(${x} ${y}) scale(${k})">
  ${s("M -104 13 Q -108 -12 -80 -19 Q -76 -44 -46 -37 Q -32 -66 0 -49 Q 28 -55 46 -31 Q 76 -39 85 -12 Q 111 -11 104 15 Q 98 33 65 29 H -78 Q -102 29 -104 13 Z")}
  ${tall("M -65 12 Q -46 1 -31 9 M 31 12 Q 47 2 65 10")}
</g>`;

const LLOCS = {
  castell,
  bosc: () => arbre(340, 0.85) + arbre(990, 1.05) + arbre(700, 0.75),
  muntanya,
  casa,
  escola,
  ciutat,
  cova,
  mar: vaixell,
  platja: paraSol,
  riu,
  cel: () => nuvol(820, 344, 1.25) + nuvol(198, 445, 0.7) + nuvol(1046, 481, 0.95),
};
const TERRA = "M -30 492 C 300 482 700 500 1000 488 C 1100 484 1180 490 1240 488 L 1240 640 L -30 640 Z";
const AIGUA = "M -30 449 Q 270 433 559 450 T 1240 443 L 1240 640 H -30 Z";
const terreny = (lloc) => {
  if (lloc === "cel") return "";
  if (lloc === "mar") return `<g opacity=".58">${s(AIGUA)}</g>` + ones(30, 481, 10, 124) + ones(91, 546, 9, 128);
  if (lloc === "platja") return `
    <g opacity=".66">${s(AIGUA)}${ones(40, 460, 9, 137)}</g>
    ${s(TERRA)}${tall("M 130 513 Q 210 502 295 514 M 460 543 Q 540 536 609 545", 4)}`;
  if (lloc === "riu") return `<g opacity=".47">${s(TERRA)}</g>`;
  return s(TERRA);
};

export default {
  id: "ombres",
  nom: "Ombres xineses",
  centre: 85,
  passos: 0, // a shadow theatre is fluid; the charm is the swing, not the stepping
  // limbs hang and swing like real rod puppets: low damping on the parts, a softer body
  molles: {cos: {f: 2.2, z: 0.5}, cua: {f: 1.5, z: 0.2}, ala: {f: 2.2, z: 0.25}, cap: {f: 1.8, z: 0.28}, "pota-e": {f: 2, z: 0.22}, "pota-d": {f: 2, z: 0.22}},
  css: `.estil-ombres { position: relative; background: radial-gradient(ellipse 70% 80% at 50% 42%, #FFF1C9 0%, #FFC873 32%, #F08A3C 62%, #9A3B1E 86%, #3B1810 100%); }
    .estil-ombres .actor { filter: url(#omb-tela); }
    .estil-ombres::after { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .5;
      background: repeating-linear-gradient(0deg, rgba(90,40,10,.06) 0 1px, transparent 1px 3px), repeating-linear-gradient(90deg, rgba(90,40,10,.05) 0 1px, transparent 1px 3px); }
    .estil-ombres .llum { position: absolute; inset: 0; pointer-events: none; transition: background-color 1.2s ease; }
    .estil-ombres .flama { position: absolute; inset: 0; pointer-events: none; will-change: opacity; background: radial-gradient(ellipse at 50% 40%, rgba(255,240,200,.35), transparent 60%); }`,
  defs: `<filter id="omb-lluny" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5"/></filter>
    <filter id="omb-prop" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.2"/></filter>
    <filter id="omb-tela" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation=".7"/></filter>`,
  fons: (lloc) => `
    <g filter="url(#omb-lluny)" opacity=".38">${lloc === "cel"
      ? nuvol(215, 308, .7) + nuvol(1020, 269, .5)
      : lloc === "mar" ? "" : s("M -30 500 C 120 360 330 350 520 450 C 600 410 680 410 740 470 C 780 488 820 506 870 524 L -30 524 Z") +
        s("M 770 524 C 820 510 850 496 880 488 C 960 400 1120 370 1240 410 L 1240 524 L 770 524 Z")}</g>
    <g filter="url(#omb-prop)" opacity=".92">
      ${["castell", "bosc", "muntanya", "casa", "riu"].includes(lloc) || !lloc ? arbre(92) : ""}
      ${terreny(lloc)}
      <g class="heroi">${LLOCS[lloc]?.() ?? ""}</g>
    </g>`,
  espurna: (i) => `<path d="M 0 -14 Q 2.5 -2.5 14 0 Q 2.5 2.5 0 14 Q -2.5 2.5 -14 0 Q -2.5 -2.5 0 -14 Z" fill="${i % 2 ? "#FFF6D8" : FORAT}"/>`,
  llocs: Object.keys(LLOCS),
  personatges: {drac, nena, nen, princesa, cavaller, bruixa, gat, gos, llop, conill, ocell, peix},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  ambient: false, // the screen's light colour already carries the emotion; no drifting clouds or rain in this theatre
  prepara(e) {
    const rods = document.createElementNS("http://www.w3.org/2000/svg", "g");
    rods.classList.add("varetes");
    e.capa("actors").before(rods);
    e._ombRods = rods;
    e._ombLines = [];
    for (const cls of ["llum", "flama"]) {
      const d = document.createElement("div");
      d.className = cls;
      e.el.appendChild(d);
      e[cls === "llum" ? "_ombLlum" : "_ombFlama"] = d;
    }
  },
  onEmocio(e, nom) {
    (e._ombLlum ?? e.el.querySelector(".llum")).style.backgroundColor = ESTATS[nom] ?? ESTATS.neutre;
  },
  // rods follow the puppet's control points (reusing <line> nodes); the candle flickers (opacity only: compositor-cheap)
  tick(e) {
    const rods = e._ombRods, pool = e._ombLines;
    let idx = 0;
    for (const a of e.actors) {
      if (a.amagat) continue;
      const h = a.y + a.alt;
      const k = a.alcada * a.s; // control points follow the puppet's size: body at 30 %, head at 62 % of its height
      const pts = [[a.x - 6 * a.dir * a.s, h - 0.3 * k, -30, "3.5"], [a.x + 0.32 * a.alcada * a.dir * a.s, h - 0.62 * k, 40, "2.5"]];
      for (const [x, y, off, sw] of pts) {
        let el = pool[idx];
        if (!el) {
          el = document.createElementNS("http://www.w3.org/2000/svg", "line");
          el.setAttribute("y1", "640");
          el.setAttribute("stroke", OMBRA);
          el.setAttribute("stroke-linecap", "round");
          el.setAttribute("opacity", ".85");
          rods.appendChild(el);
          pool[idx] = el;
        }
        const x1 = (x + off * a.dir).toFixed(1), x2 = x.toFixed(1), y2 = y.toFixed(1);
        if (el._x1 !== x1) { el._x1 = x1; el.setAttribute("x1", x1); }
        if (el._x2 !== x2) { el._x2 = x2; el.setAttribute("x2", x2); }
        if (el._y2 !== y2) { el._y2 = y2; el.setAttribute("y2", y2); }
        if (el._sw !== sw) { el._sw = sw; el.setAttribute("stroke-width", sw); }
        if (el._hid) { el._hid = false; el.removeAttribute("display"); }
        idx++;
      }
    }
    for (let i = idx; i < pool.length; i++) {
      if (!pool[i]._hid) { pool[i]._hid = true; pool[i].setAttribute("display", "none"); }
    }
    const fl = (0.75 + 0.25 * Math.sin(e.t * 7.3) * Math.sin(e.t * 3.1 + 1) + 0.1 * Math.sin(e.t * 17)).toFixed(2);
    if (fl !== e._ombFl) {
      e._ombFl = fl;
      (e._ombFlama ?? e.el.querySelector(".flama")).style.opacity = fl;
    }
  },
};
