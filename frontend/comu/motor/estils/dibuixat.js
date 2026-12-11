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
      <feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="${k * 7 + 2}"/>
      <feDisplacementMap in="SourceGraphic" scale="3.2" xChannelSelector="R" yChannelSelector="G"/></filter>`).join(""),
  fons: (lloc) => `<g filter="url(#dib-boil-0)">
    <rect x="-10" y="-10" width="1220" height="520" fill="${C.cel}" opacity=".45"/>
    ${sol(150, 110)}
    ${forma("M -20 500 C 120 380 300 370 470 440 C 560 400 620 400 700 460 C 740 488 780 506 830 524 L -20 524 Z", C.fullaClara)}
    ${forma("M 790 524 C 840 510 870 496 900 488 C 980 400 1120 380 1240 420 L 1240 524 L 790 524 Z", C.fullaClara)}
    ${arbre(90, 1.05)}${arbre(1165, 0.8)}
    ${lloc === "muntanya" ? muntanya() : ""}${lloc === "bosc" ? arbre(340, 0.9) + arbre(980, 1.1) + arbre(640, 0.8) : ""}
    ${lloc === "castell" ? castell() : ""}
    ${forma("M -20 492 C 300 482 700 500 1000 488 C 1100 484 1180 490 1240 488 L 1240 620 L -20 620 Z", "#8FBF6A")}
  </g>`,
  espurna: (i) => forma("M 0 -16 Q 3 -3 16 0 Q 3 3 0 16 Q -3 3 -16 0 Q -3 -3 0 -16 Z", i % 2 ? C.girasol : C.rosa, 2.5),
  llocs: ["castell", "bosc", "muntanya"], // drawn places; the engine adds a fallback prop for the rest
  personatges: {drac, nena}, // drawn characters; the rest use the engine's fallback puppet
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
