// Style pack «Paper retallat»: cut construction paper, collage and pop-up book. Flat saturated colours, no outlines,
// a white torn core showing at every edge, soft drop shadows between layers, brass split pins at the joints, and
// stop-motion timing (12 drawings a second). Skill: .claude/skills/estil-paper-retallat.
const P = {teal: "#2A9D8F", tealFosc: "#1F7A70", mostassa: "#E9C46A", coral: "#E76F51", marina: "#264653",
  rosa: "#F4A6B8", crema: "#FFF8EA", cel: "#CDE7EE", verd: "#8AB17D", verdFosc: "#5E8C55", mur: "#F2DDBB", porpra: "#7B5EA7"};

// deterministic jitter so every render cuts the same paper
const rnd = (s) => {
  const x = Math.sin(s * 91.7 + 13.3) * 43758.5453;
  return x - Math.floor(x);
};
/** A paper ellipse: slightly irregular outline, with the white torn core peeking out underneath. */
const tros = (cx, cy, rx, ry, fill, seed, core = true) => {
  const pts = (grow, sd) =>
    Array.from({length: 30}, (_, i) => {
      const a = (i / 30) * Math.PI * 2;
      const j = 1 + (rnd(sd + i) - 0.5) * 0.05;
      return `${(cx + Math.cos(a) * (rx + grow) * j).toFixed(1)},${(cy + Math.sin(a) * (ry + grow) * j).toFixed(1)}`;
    }).join(" ");
  return (core ? `<polygon points="${pts(3, seed + 40)}" fill="${P.crema}"/>` : "") + `<polygon points="${pts(0, seed)}" fill="${fill}"/>`;
};
/** Any path as paper: a white torn edge (wide light stroke) under the colour. */
const retall = (d, fill, edge = 5) => `<path d="${d}" fill="${P.crema}" stroke="${P.crema}" stroke-width="${edge}" stroke-linejoin="round"/><path d="${d}" fill="${fill}"/>`;
const pin = (x, y) => `<circle cx="${x}" cy="${y}" r="5.5" fill="#C9A227"/><circle cx="${x - 1.5}" cy="${y - 1.5}" r="2" fill="#F6E39A"/>`;

const drac = () => `
  <g data-part="cua" data-pivot="-55 -75" filter="url(#pap-ombra)">
    ${retall("M -48 -96 C -110 -96 -150 -70 -160 -30 C -163 -14 -145 -10 -138 -22 C -128 -50 -100 -62 -48 -58 Z", P.teal)}
    ${retall("M -150 -24 L -186 -40 L -166 -2 Z", P.coral)}
    ${pin(-55, -75)}
  </g>
  <g data-part="ala" data-pivot="-10 -128" filter="url(#pap-ombra)">
    ${retall("M -10 -128 C -40 -190 -90 -216 -130 -206 C -112 -186 -112 -168 -120 -152 C -98 -156 -82 -148 -74 -136 C -56 -140 -32 -132 -10 -112 Z", P.tealFosc)}
    ${retall("M -24 -130 C -48 -170 -78 -188 -104 -190 C -80 -176 -62 -156 -50 -134 Z", P.teal, 3)}
  </g>
  <g data-part="pota-e" data-pivot="-30 -42" filter="url(#pap-ombra)">${tros(-30, -16, 26, 18, P.tealFosc, 3)}${pin(-30, -38)}</g>
  <g filter="url(#pap-ombra)">
    ${[200, 224, 248, 272].map((a, i) => {
      const r = (a * Math.PI) / 180;
      const bx = 76 * Math.cos(r), by = -85 + 64 * Math.sin(r);
      const nx = Math.cos(r), ny = Math.sin(r);
      return retall(`M ${bx - ny * 15} ${by + nx * 15} L ${bx + nx * 30} ${by + ny * 30} L ${bx + ny * 15} ${by - nx * 15} Z`, i % 2 ? P.coral : P.mostassa, 4);
    }).join("")}
    ${tros(0, -85, 78, 66, P.teal, 7)}
    ${tros(22, -76, 44, 48, P.mostassa, 11, false)}
    ${[0, 1, 2].map((i) => `<path d="M ${4 + i * 3} ${-98 + i * 22} q 18 6 36 0" fill="none" stroke="#D4A944" stroke-width="5" stroke-linecap="round"/>`).join("")}
  </g>
  <g data-part="pota-d" data-pivot="32 -42" filter="url(#pap-ombra)">${tros(34, -16, 28, 18, P.teal, 5)}${pin(32, -38)}</g>
  <g data-part="cap" data-pivot="42 -128" filter="url(#pap-ombra)">
    ${retall("M 52 -206 L 40 -244 L 74 -212 Z", P.mostassa, 4)}${retall("M 84 -212 L 90 -250 L 108 -208 Z", P.mostassa, 4)}
    ${tros(78, -168, 52, 46, P.teal, 13)}
    ${tros(124, -150, 37, 27, P.teal, 17)}
    <circle cx="148" cy="-160" r="4" fill="${P.marina}"/>
    ${tros(98, -144, 11, 7, P.rosa, 19, false)}
    <g data-ull="84 -176">${tros(84, -176, 15, 17, "#FFFFFF", 23, false)}<circle cx="88" cy="-175" r="8" fill="${P.marina}"/><circle cx="91" cy="-178" r="2.6" fill="#fff"/></g>
    <path d="M 68 -201 l 30 -4" stroke="${P.marina}" stroke-width="6" stroke-linecap="round"/>
    <g class="boca boca-neutre"><path d="M 108 -136 q 16 8 34 -2" fill="none" stroke="${P.marina}" stroke-width="5" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 104 -140 Q 124 -112 148 -140 Z" fill="${P.marina}"/><path d="M 116 -128 q 8 6 18 0" fill="${P.rosa}"/></g>
    <g class="boca boca-trist"><path d="M 108 -128 q 16 -12 34 0" fill="none" stroke="${P.marina}" stroke-width="5" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres">${tros(126, -131, 8, 10, P.marina, 29, false)}</g>
    ${pin(42, -128)}
  </g>`;

const sol = (x, y) => {
  const pts = Array.from({length: 24}, (_, i) => {
    const a = (i / 24) * Math.PI * 2;
    const r = i % 2 ? 50 : 72;
    return `${x + Math.cos(a) * r},${y + Math.sin(a) * r}`;
  }).join(" ");
  return `<g filter="url(#pap-ombra)"><polygon points="${pts}" fill="${P.coral}"/>${tros(x, y, 46, 46, P.mostassa, 31)}</g>`;
};
const nuvol = (x, y, s) => `<g transform="translate(${x} ${y}) scale(${s})" filter="url(#pap-ombra)">${tros(-40, 6, 46, 30, "#fff", 41, false)}${tros(10, -10, 56, 40, "#fff", 43, false)}${tros(56, 8, 42, 28, "#fff", 47, false)}</g>`;
const arbre = (x, s, seed) => `<g transform="translate(${x} 500) scale(${s})" filter="url(#pap-ombra)">
  ${retall("M -12 0 L -8 -100 L 8 -100 L 12 0 Z", "#9C6644")}
  ${tros(0, -140, 60, 58, P.verdFosc, seed)}${tros(-26, -158, 34, 30, P.verd, seed + 3)}</g>`;

const castell = () => `<g filter="url(#pap-ombra)">
  ${retall("M 640 500 C 680 436 760 418 800 418 C 840 418 920 436 960 500 Z", P.verd)}
  ${retall("M 740 470 L 740 340 L 860 340 L 860 470 Z", P.mur)}
  ${[748, 778, 808, 838].map((x) => retall(`M ${x} 342 L ${x} 322 L ${x + 16} 322 L ${x + 16} 342 Z`, P.mur, 4)).join("")}
  ${retall("M 712 470 L 712 292 L 766 292 L 766 470 Z", P.mur)}${retall("M 834 470 L 834 292 L 888 292 L 888 470 Z", P.mur)}
  ${retall("M 702 298 L 739 228 L 776 298 Z", P.coral)}${retall("M 824 298 L 861 228 L 898 298 Z", P.coral)}
  ${retall("M 784 470 L 784 420 C 784 396 816 396 816 420 L 816 470 Z", P.marina)}
  ${retall("M 731 330 h 16 v 24 h -16 Z", P.mostassa, 3)}${retall("M 853 330 h 16 v 24 h -16 Z", P.mostassa, 3)}
  ${retall("M 737 230 L 741 230 L 741 192 L 737 192 Z", P.marina, 2)}${retall("M 741 192 L 772 200 L 741 210 Z", P.porpra, 3)}
  ${retall("M 859 230 L 863 230 L 863 192 L 859 192 Z", P.marina, 2)}${retall("M 863 192 L 894 200 L 863 210 Z", P.mostassa, 3)}
  ${[[752, 380], [800, 360], [840, 400]].map(([x, y]) => `<rect x="${x}" y="${y}" width="22" height="10" fill="#E2C79A"/>`).join("")}</g>`;

const muntanya = () => `<g filter="url(#pap-ombra)">${retall("M 600 500 C 680 420 760 262 830 225 C 884 252 966 384 1080 500 Z", "#8E9AAF")}${retall("M 790 264 L 830 225 L 870 260 L 852 272 L 832 258 L 812 276 Z", P.crema, 3)}</g>`;

// La nena (same rig and geometry as in the other styles), cut from card.
const PELL = "#C68B59", CABELL = "#3A2416";
const nena = () => `
  <g data-part="pota-e" data-pivot="-12 -64" filter="url(#pap-ombra)">${retall("M -19 -66 L -6 -66 L -7 -14 L -18 -14 Z", PELL, 3)}${tros(-12, -9, 15, 9, P.marina, 71)}</g>
  <g data-part="braç-e" data-pivot="-20 -128" filter="url(#pap-ombra)">${retall("M -24 -132 C -36 -116 -42 -100 -42 -86 C -42 -79 -32 -79 -32 -86 C -32 -100 -26 -112 -14 -124 Z", PELL, 3)}</g>
  <g filter="url(#pap-ombra)">${retall("M -22 -134 C -30 -110 -40 -84 -44 -64 C -20 -56 20 -56 44 -64 C 40 -84 30 -110 22 -134 C 10 -140 -10 -140 -22 -134 Z", P.porpra)}${tros(0, -112, 6, 6, P.mostassa, 73, false)}</g>
  <g data-part="pota-d" data-pivot="12 -64" filter="url(#pap-ombra)">${retall("M 6 -66 L 19 -66 L 18 -14 L 7 -14 Z", PELL, 3)}${tros(14, -9, 15, 9, P.marina, 75)}</g>
  <g data-part="braç-d" data-pivot="20 -128" filter="url(#pap-ombra)">${retall("M 14 -124 C 26 -112 32 -100 32 -86 C 32 -79 42 -79 42 -86 C 42 -100 36 -116 24 -132 Z", PELL, 3)}${pin(20, -126)}</g>
  <g data-part="cap" data-pivot="0 -140" filter="url(#pap-ombra)">
    ${tros(-38, -178, 16, 18, CABELL, 77)}${tros(42, -178, 16, 18, CABELL, 79)}${tros(2, -180, 38, 37, PELL, 81)}${retall("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z", CABELL, 4)}
    ${tros(-12, -165, 7, 4.5, P.rosa, 83, false)}${tros(28, -165, 7, 4.5, P.rosa, 85, false)}
    <g data-ull="-3 -180"><ellipse cx="-3" cy="-180" rx="5" ry="7" fill="${P.marina}"/><circle cx="-1.5" cy="-182.5" r="1.8" fill="#fff"/></g>
    <g data-ull="19 -180"><ellipse cx="19" cy="-180" rx="5" ry="7" fill="${P.marina}"/><circle cx="20.5" cy="-182.5" r="1.8" fill="#fff"/></g>
    <g class="boca boca-neutre"><path d="M 2 -161 Q 9 -158 16 -161" fill="none" stroke="${P.marina}" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-content"><path d="M 0 -164 Q 9 -151 18 -164" fill="none" stroke="${P.marina}" stroke-width="4.0" stroke-linecap="round"/></g>
    <g class="boca boca-trist"><path d="M 2 -156 Q 9 -162 16 -156" fill="none" stroke="${P.marina}" stroke-width="3.5" stroke-linecap="round"/></g>
    <g class="boca boca-sorpres"><path d="${ell(9, -159, 4, 5.5)}" fill="${P.marina}"/></g>
  </g>`;
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;

export default {
  id: "paper",
  nom: "Paper retallat",
  centre: 85,
  passos: 12, // stop-motion: the drawing updates 12 times a second, the simulation stays smooth
  molles: {cos: {f: 2.8, z: 0.42}, cua: {f: 2.4, z: 0.45}, ala: {f: 3, z: 0.5}, cap: {f: 2.6, z: 0.55}},
  css: `.estil-paper { background: ${P.cel}; }
    .estil-paper::after { content: ""; position: absolute; inset: 0; pointer-events: none; mix-blend-mode: multiply; opacity: .55;
      background-image: url("data:image/svg+xml;utf8,${encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><filter id="f"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" seed="9"/><feColorMatrix values="0 0 0 0 .55 0 0 0 0 .5 0 0 0 0 .42 0 0 0 .22 0"/></filter><rect width="300" height="300" filter="url(#f)"/></svg>',
      )}"); }`,
  defs: `<filter id="pap-ombra" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="3" dy="5" stdDeviation="2.2" flood-color="#2b1d10" flood-opacity=".28"/></filter>`,
  fons: (lloc) => `
    ${sol(1040, 110)}${nuvol(260, 110, 0.9)}${nuvol(640, 70, 0.7)}
    <g filter="url(#pap-ombra)">${retall("M -30 500 C 120 360 330 350 520 450 C 600 410 680 410 740 470 C 780 488 820 506 870 524 L -30 524 Z", P.verd)}</g>
    <g filter="url(#pap-ombra)">${retall("M 770 524 C 820 510 850 496 880 488 C 960 400 1120 370 1240 410 L 1240 524 L 770 524 Z", P.verd)}</g>
    ${arbre(92, 1.05, 51)}${arbre(1168, 0.8, 57)}
    ${lloc === "muntanya" ? muntanya() : ""}${lloc === "bosc" ? arbre(340, 0.9, 61) + arbre(980, 1.1, 67) : ""}
    ${lloc === "castell" ? castell() : ""}
    <g filter="url(#pap-ombra)">${retall("M -30 490 C 300 478 700 500 1000 486 C 1100 482 1180 488 1240 486 L 1240 640 L -30 640 Z", P.verdFosc)}</g>`,
  espurna: (i) => tros(0, 0, 12, 7, [P.coral, P.mostassa, P.rosa, P.teal][i % 4], 60 + i, false),
  llocs: ["castell", "bosc", "muntanya"],
  personatges: {drac, nena},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
};
