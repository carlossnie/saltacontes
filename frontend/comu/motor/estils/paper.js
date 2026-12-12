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

const capa = (peces) => `<g filter="url(#pap-ombra)">${peces}</g>`;
const articulacio = (nom, x, y, peces) => `<g data-part="${nom}" data-pivot="${x} ${y}" filter="url(#pap-ombra)">${peces}${pin(x, y)}</g>`;
const tira = (x, y, w, h, color, vora = 4) => retall(`M ${x} ${y} h ${w} v ${h} h ${-w} Z`, color, vora);

const ull = (x, y, r = 5) => `<g data-ull="${x} ${y}">
  ${tros(x, y, r + 4, r + 5, "#fff", 91, false)}
  <circle cx="${x + 1}" cy="${y}" r="${r}" fill="${P.marina}"/>
  <circle cx="${x + 2.5}" cy="${y - 2}" r="1.7" fill="#fff"/>
</g>`;
const boques = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})" fill="${P.marina}">
  <path class="boca boca-neutre" d="M -8 -2 Q 0 3 8 -2 Q 0 6 -8 -2 Z"/>
  <path class="boca boca-content" d="M -10 -4 Q 0 0 10 -4 Q 0 16 -10 -4 Z"/>
  <path class="boca boca-trist" d="M -8 3 Q 0 -7 8 3 Q 0 -1 -8 3 Z"/>
  <path class="boca boca-sorpres" d="${ell(0, 0, 4.5, 6)}"/>
</g>`;

const persona = ({pell, maniga, mitges = pell, sabates, cos, cabell = "", barret = "", ma = ""}) => {
  const cama = (costat, x) => articulacio(`pota-${costat}`, x, -64,
    tira(x - 7, -84, 14, 71, mitges, 3) + tros(x + 2, -9, 14, 8, sabates, 93));
  const brac = (costat, direccio, objecte = "") => {
    const x = 20 * direccio;
    return articulacio(`braç-${costat}`, x, -128, objecte +
      retall(`M ${x} -133 L ${37 * direccio} -113 L ${43 * direccio} -89 L ${31 * direccio} -87 L ${27 * direccio} -107 L ${13 * direccio} -123 Z`, maniga, 3) +
      tros(37 * direccio, -85, 7, 8, pell, 95));
  };
  return cama("e", -12) + cama("d", 12) + brac("e", -1) + capa(cos) + brac("d", 1, ma) +
    articulacio("cap", 0, -140, tros(2, -180, 38, 38, pell, 97) + cabell +
      tros(-15, -165, 7, 4, P.rosa, 99, false) + tros(29, -165, 7, 4, P.rosa, 101, false) +
      ull(-3, -180) + ull(19, -180) + boques(9, -159) + barret);
};

const nen = () => persona({
  pell: "#905B42", maniga: P.tealFosc, mitges: P.marina, sabates: P.coral,
  cos: retall("M -23 -134 L 23 -134 L 32 -77 L -32 -77 Z", P.teal) +
    retall("M -30 -96 L 30 -96 L 32 -85 L -32 -85 Z", P.mostassa, 3),
  cabell: retall("M -36 -183 L -38 -206 L -27 -217 L -11 -215 L 0 -224 L 15 -220 L 28 -222 L 40 -209 L 41 -185 L 27 -197 L 13 -192 L 2 -201 L -15 -193 L -23 -200 Z", CABELL, 4),
});

const princesa = () => persona({
  pell: "#E8B28D", maniga: P.coral, sabates: P.porpra,
  cos: retall("M -21 -135 L 21 -135 L 30 -96 L 57 -25 Q 0 -12 -57 -25 L -30 -96 Z", P.rosa) +
    retall("M -30 -97 L 30 -97 L 34 -86 L -34 -86 Z", P.coral, 3) +
    retall("M -54 -33 Q 0 -18 54 -33 L 57 -25 Q 0 -12 -57 -25 Z", P.porpra, 3),
  cabell: retall("M -43 -147 L -48 -182 Q -46 -221 1 -220 Q 49 -224 47 -181 L 45 -146 L 32 -147 L 35 -187 Q 16 -191 6 -207 Q -7 -192 -33 -185 L -30 -148 Z", "#A45D36", 4),
  barret: retall("M -23 -211 L -27 -238 L -12 -226 L 1 -247 L 14 -226 L 28 -238 L 24 -211 Z", P.mostassa, 4) +
    retall("M 1 -232 L 7 -225 L 1 -218 L -5 -225 Z", P.coral, 2),
});

const ARMADURA = "#A5BAC5";
const cavaller = () => persona({
  pell: "#BB8060", maniga: ARMADURA, mitges: ARMADURA, sabates: P.marina,
  cos: retall("M -21 -134 L 21 -134 L 35 -72 L 0 -60 L -35 -72 Z", ARMADURA) +
    retall("M -18 -124 L 18 -124 L 17 -91 Q 10 -78 0 -75 Q -10 -78 -17 -91 Z", P.coral, 4) +
    retall("M 0 -116 L 4 -104 L 14 -103 L 6 -96 L 8 -86 L 0 -92 L -8 -86 L -6 -96 L -14 -103 L -4 -104 Z", P.mostassa, 2),
  barret: retall("M -42 -184 L -40 -212 Q 0 -235 43 -213 L 45 -177 L 33 -172 L 31 -196 L -27 -196 L -29 -174 L -40 -177 Z", ARMADURA, 4) +
    retall("M -2 -218 Q -6 -245 27 -255 L 37 -247 Q 17 -238 12 -219 Z", P.coral, 4),
});

const bruixa = () => persona({
  pell: "#B47B55", maniga: P.porpra, sabates: P.marina,
  cos: retall("M -22 -135 L 22 -135 L 53 -24 L 25 -17 L 10 -23 L -16 -18 L -53 -25 Z", P.porpra) +
    retall("M 4 -110 A 16 16 0 1 0 19 -87 A 13 13 0 0 1 4 -110 Z", P.mostassa, 3),
  cabell: retall("M -35 -205 L -46 -172 L -53 -144 L -30 -151 L -25 -189 L 33 -190 L 35 -147 L 53 -144 L 44 -193 L 30 -207 Z", "#AC552F", 3),
  barret: retall("M -61 -200 L -27 -211 L -14 -248 L 33 -283 L 24 -252 L 37 -211 L 64 -200 L 35 -191 L -30 -191 Z", P.porpra) +
    retall("M -27 -211 L 36 -211 L 40 -201 L -31 -201 Z", P.mostassa, 3),
  ma: retall("M 28 -33 L 48 -157 L 54 -156 L 35 -32 Z", "#996241", 3) +
    retall("M 27 -44 L 38 -42 L 44 -9 L 13 -14 Z", P.mostassa, 4),
});

const morro = (x, y, nasX, nasY, color = P.marina) =>
  ull(x, y) + ull(x + 20, y) + tros(x + 1, y + 15, 7, 4, P.rosa, 105, false) +
  tros(nasX, nasY, 6, 4.5, color, 107, false) + boques(nasX - 2, nasY + 9, 0.8);
const pota = (x, y, color) =>
  retall(`M ${x - 6} ${y - 3} L ${x + 7} ${y - 3} L ${x + 5} -14 L ${x + 13} -9 L ${x + 13} -2 L ${x - 8} -2 Z`, color, 3);
const quatrePotes = (costat, x, y, clar, fosc) =>
  articulacio(`pota-${costat}`, x, y, pota(x + 9, y, fosc) + pota(x - 4, y, clar));

const GAT = "#DC9250", GAT_FOSC = "#AE633D";
const gat = () =>
  articulacio("cua", -44, -62, retall("M -44 -55 Q -91 -58 -91 -102 Q -91 -120 -79 -137 L -67 -130 Q -87 -85 -43 -70 Z", GAT_FOSC)) +
  quatrePotes("e", -28, -48, GAT, GAT_FOSC) + quatrePotes("d", 28, -48, GAT, GAT_FOSC) +
  capa(tros(0, -62, 50, 28, GAT, 109) + retall("M -32 -82 L -19 -88 L -20 -69 Z M -11 -88 L 2 -90 L -2 -69 Z", GAT_FOSC, 0)) +
  articulacio("cap", 38, -82,
    retall("M 23 -112 L 25 -148 L 47 -126 L 61 -126 L 81 -148 L 88 -111 Z", GAT) +
    retall("M 30 -124 L 31 -136 L 42 -125 Z M 67 -125 L 77 -136 L 80 -124 Z", P.rosa, 0) +
    tros(54, -100, 34, 30, GAT, 111) +
    retall("M 39 -127 L 48 -130 L 49 -116 Z M 54 -130 L 63 -128 L 58 -116 Z", GAT_FOSC, 0) +
    retall("M 82 -95 L 103 -102 L 103 -98 L 84 -91 Z M 84 -87 L 105 -86 L 103 -82 L 83 -84 Z", GAT_FOSC, 0) +
    morro(52, -104, 72, -91, "#A05265"));

const GOS = "#AA764E", GOS_FOSC = "#704B39";
const gos = () =>
  articulacio("cua", -54, -80, retall("M -45 -75 Q -75 -76 -81 -117 Q -78 -136 -65 -124 Q -70 -99 -50 -88 Z", GOS_FOSC)) +
  quatrePotes("e", -32, -54, GOS, GOS_FOSC) + quatrePotes("d", 30, -54, GOS, GOS_FOSC) +
  capa(tros(0, -72, 60, 30, GOS, 113) + tros(-22, -74, 20, 17, P.mur, 115, false)) +
  articulacio("cap", 44, -92,
    retall("M 29 -104 L 76 -98 L 72 -85 L 30 -92 Z", P.coral, 3) +
    tros(60, -116, 35, 31, GOS, 117) + tros(89, -102, 24, 17, P.mur, 119) +
    morro(56, -122, 102, -107) +
    retall("M 47 -139 Q 32 -150 22 -129 L 20 -101 Q 29 -85 40 -97 L 51 -125 Z", GOS_FOSC, 4));

const LLOP = "#8797A5", LLOP_FOSC = "#566777";
const llop = () =>
  articulacio("cua", -58, -78, retall("M -54 -87 Q -105 -98 -123 -56 L -101 -61 L -88 -44 L -80 -57 L -53 -72 Z", LLOP_FOSC)) +
  quatrePotes("e", -34, -60, LLOP, LLOP_FOSC) + quatrePotes("d", 32, -60, LLOP, LLOP_FOSC) +
  capa(tros(0, -80, 64, 32, LLOP, 121) + retall("M -20 -67 Q 18 -52 54 -76 L 38 -53 L 15 -47 L 0 -54 L -17 -51 Z", "#CDD7DC", 0)) +
  articulacio("cap", 46, -100,
    retall("M 33 -129 L 37 -166 L 60 -143 L 68 -143 L 88 -169 L 92 -128 Z", LLOP_FOSC) +
    tros(62, -122, 34, 30, LLOP, 123) +
    retall("M 53 -106 L 76 -121 L 121 -113 L 126 -105 L 116 -94 L 78 -91 Z", "#CDD7DC", 4) +
    morro(56, -128, 113, -109));

const CONILL = "#D2B994", CONILL_FOSC = "#A58770";
const conill = () =>
  articulacio("cua", -36, -56, tros(-43, -58, 14, 12, P.crema, 125)) +
  articulacio("pota-e", -14, -30, tros(-8, -9, 24, 9, CONILL_FOSC, 127) + tros(-17, -10, 23, 9, CONILL, 129)) +
  quatrePotes("d", 22, -40, CONILL, CONILL_FOSC) +
  capa(tros(0, -48, 38, 34, CONILL, 131) + tros(12, -43, 21, 21, P.crema, 133, false)) +
  articulacio("cap", 26, -78,
    retall("M 26 -108 Q 5 -155 20 -178 Q 36 -175 37 -111 Z", CONILL_FOSC) +
    retall("M 40 -110 Q 40 -169 59 -176 Q 74 -168 51 -109 Z", CONILL) +
    retall("M 46 -118 Q 47 -154 59 -164 Q 60 -148 46 -118 Z", P.rosa, 0) +
    tros(42, -94, 29, 26, CONILL, 135) + morro(36, -100, 62, -91, "#A05265"));

const ocell = () =>
  articulacio("cua", -26, -54, retall("M -24 -44 L -74 -51 L -61 -63 L -69 -78 L -23 -60 Z", P.porpra, 4)) +
  articulacio("pota-e", -6, -26, pota(-9, -26, P.mostassa)) +
  articulacio("pota-d", 8, -26, pota(8, -26, P.coral)) +
  capa(tros(0, -52, 34, 29, "#579BC1", 137) + tros(12, -43, 19, 16, P.crema, 139, false)) +
  articulacio("ala", -4, -62, retall("M -3 -59 Q -23 -94 -55 -94 L -46 -76 L -56 -76 L -44 -62 L -47 -58 Q -23 -43 -3 -59 Z", P.porpra)) +
  articulacio("cap", 16, -72,
    retall("M 21 -102 L 12 -119 L 27 -114 L 36 -121 L 38 -105 Z", P.porpra, 3) +
    tros(26, -88, 24, 22, "#579BC1", 141) + ull(34, -94, 4) +
    retall("M 45 -93 L 68 -87 L 45 -80 Z", P.mostassa, 3) +
    tros(29, -78, 6, 4, P.rosa, 143, false) + boques(44, -82, 0.55));

const peix = () =>
  articulacio("cua", -42, -46, retall("M -40 -46 L -85 -20 L -76 -47 L -85 -74 Z", P.coral)) +
  capa(retall("M -25 -67 L -10 -94 L 7 -90 L 23 -75 Z", P.tealFosc, 4) +
    tros(0, -46, 52, 32, P.teal, 145) +
    retall("M -24 -73 Q -11 -48 -24 -19 L -12 -16 Q 0 -49 -12 -77 Z", P.mostassa, 0)) +
  articulacio("ala", 10, -38, retall("M 11 -39 Q -7 -44 -26 -25 Q -7 -20 11 -34 Z", P.tealFosc, 3)) +
  articulacio("cap", 24, -46, ull(30, -54, 6) +
    tros(31, -36, 7, 4, P.rosa, 147, false) + boques(45, -37, 0.75));

const porta = (x, y, w, h, color) =>
  retall(`M ${x} ${y + h} V ${y + w / 2} Q ${x + w / 2} ${y - w / 2} ${x + w} ${y + w / 2} V ${y + h} Z`, color);
const finestra = (x, y) => tira(x, y, 34, 30, P.cel) +
  tira(x + 15, y, 4, 30, P.marina, 0) + tira(x, y + 13, 34, 4, P.marina, 0);

const casa = () => capa(
  tira(713, 378, 174, 116, P.mur) + tira(847, 304, 24, 72, P.coral) +
  retall("M 691 385 L 800 301 L 907 385 L 884 394 L 720 394 Z", P.coral) +
  porta(780, 414, 40, 80, "#996241") + tros(811, 456, 4, 4, P.mostassa, 151, false) +
  finestra(729, 414) + finestra(837, 414));

const escola = () => capa(
  tira(675, 359, 250, 133, P.mur) +
  retall("M 661 369 L 800 313 L 940 369 Z", P.tealFosc) +
  tira(770, 280, 60, 82, P.mur) +
  retall("M 755 287 L 800 240 L 845 287 Z", P.tealFosc) +
  tros(800, 315, 19, 19, P.crema, 153) +
  retall("M 798 303 L 802 303 L 802 314 L 811 320 L 808 323 L 798 317 Z", P.marina, 0) +
  [693, 734, 832, 873].map((x) => finestra(x, 392)).join("") +
  porta(774, 412, 52, 80, P.tealFosc) + tira(798, 435, 4, 57, P.mostassa, 0));

const ciutat = () => capa([
  [645, 362, P.rosa, P.porpra], [728, 311, P.mostassa, P.coral],
  [811, 266, P.teal, P.tealFosc], [894, 334, P.mur, P.marina],
].map(([x, y, paret, cornisa]) =>
  tira(x, y, 81, 492 - y, paret) + tira(x - 4, y - 4, 89, 15, cornisa) +
  Array.from({length: Math.floor((443 - y) / 37)}, (_, i) =>
    tira(x + 12, y + 24 + i * 37, 19, 23, P.cel, 3) + tira(x + 49, y + 24 + i * 37, 19, 23, P.cel, 3)).join("") +
  tira(x + 30, 452, 23, 40, cornisa)).join(""));

const cova = () => capa(
  retall("M 581 500 L 647 418 L 731 345 L 823 312 L 913 330 L 993 391 L 1071 500 Z", "#A49BA8") +
  retall("M 654 439 L 731 345 L 823 312 L 790 390 L 732 458 Z", "#C2B5B8", 3) +
  retall("M 886 349 L 993 391 L 1071 500 L 940 461 Z", "#7D7989", 3) +
  retall("M 743 500 L 754 451 L 785 420 L 823 410 L 864 424 L 890 454 L 897 500 Z", "#42374A") +
  retall("M 599 499 L 621 474 L 663 470 L 682 500 Z M 953 500 L 974 472 L 1001 478 L 1024 500 Z", "#C2B5B8", 4));

const AIGUA = "#70B6CB";
const ones = (y, dx = 0) => capa([0, 1, 2, 3, 4, 5].map((i) => {
  const x = 30 + dx + i * 200;
  return retall(`M ${x} ${y} q 21 -12 41 -3 t 39 2 q -17 13 -39 7 t -41 -6 Z`, P.cel, 0);
}).join(""));
const vaixell = () => capa(
  tira(808, 322, 8, 131, "#996241") +
  retall("M 815 320 L 854 333 L 815 344 Z", P.coral, 3) +
  retall("M 820 347 Q 864 384 881 440 L 820 440 Z", P.crema) +
  retall("M 803 361 L 803 436 L 757 436 Q 775 387 803 361 Z", P.mostassa) +
  retall("M 718 445 L 909 445 L 881 480 L 844 492 L 768 492 L 742 479 Z", P.coral) +
  retall("M 742 463 L 894 463 L 887 470 L 747 470 Z", P.marina, 0));

const paraSol = () => capa(
  retall("M 799 494 L 813 345 L 821 346 L 807 494 Z", "#996241", 3) +
  retall("M 722 374 Q 758 307 828 319 Q 879 322 910 374 L 871 368 L 835 375 L 796 369 L 758 376 Z", P.coral) +
  retall("M 758 374 Q 782 330 828 319 Q 803 342 796 369 Z M 835 374 Q 839 344 828 319 Q 861 332 871 368 Z", P.mostassa, 0) +
  retall("M 868 494 L 877 467 L 922 468 L 936 494 Z", P.teal) +
  retall("M 877 456 L 914 456 L 908 482 L 883 482 Z", P.porpra, 3));

const canyes = () => capa(retall("M 731 473 Q 744 429 719 411 Q 752 412 754 466 Q 752 425 770 394 Q 778 419 768 471 Z", P.verdFosc) +
  retall("M 855 470 Q 851 434 833 422 Q 860 411 869 467 Q 870 431 886 400 Q 902 430 885 471 Z", P.verdFosc) +
  tros(770, 409, 7, 19, "#996241", 155) + tros(886, 413, 7, 19, "#996241", 157));

const LLOCS = {
  castell, bosc: () => arbre(340, 0.9, 61) + arbre(980, 1.1, 67), muntanya,
  casa, escola, ciutat, cova, mar: vaixell, platja: paraSol, riu: canyes, cel: () => nuvol(820, 338, 1.3),
};
const TERRA = "M -30 490 C 300 478 700 500 1000 486 C 1100 482 1180 488 1240 486 L 1240 640 L -30 640 Z";
const MAR = "M -30 442 Q 270 428 580 441 T 1240 436 L 1240 640 L -30 640 Z";
const celDeFons = () => sol(1040, 110) + nuvol(260, 110, 0.9) + nuvol(640, 70, 0.7);
const turons = () =>
  capa(retall("M -30 500 C 120 360 330 350 520 450 C 600 410 680 410 740 470 C 780 488 820 506 870 524 L -30 524 Z", P.verd)) +
  capa(retall("M 770 524 C 820 510 850 496 880 488 C 960 400 1120 370 1240 410 L 1240 524 L 770 524 Z", P.verd));

const fons = (lloc) => {
  const cel = celDeFons();
  const objecte = `<g class="heroi">${LLOCS[lloc]?.() ?? ""}</g>`; // the engine scales it to the shared size
  if (lloc === "cel") {
    return cel + objecte + nuvol(150, 535, 1.9) + nuvol(440, 554, 2.2) +
      nuvol(740, 553, 1.9) + nuvol(1060, 537, 2) +
      capa(retall("M -30 568 Q 210 553 470 570 T 1240 560 L 1240 640 L -30 640 Z", P.crema));
  }
  if (lloc === "mar") return cel + capa(retall(MAR, AIGUA)) + ones(473) + objecte + ones(542, 60);
  if (lloc === "platja") return cel + capa(retall(MAR, AIGUA)) + ones(460) + objecte + capa(retall(TERRA, "#EBCD93"));

  const arbres = lloc === "ciutat" || lloc === "escola" ? "" : arbre(92, 1.05, 51) + arbre(1168, 0.8, 57);
  const terra = capa(retall(TERRA, lloc === "cova" ? "#B7A58C" : P.verdFosc));
  if (lloc === "riu") {
    const riu = retall("M -30 461 Q 260 453 520 465 T 1240 460 L 1240 549 Q 1000 537 700 551 T -30 540 Z", AIGUA);
    return cel + turons() + arbres + terra + capa(riu) + ones(493) + ones(522, 75) + objecte;
  }
  return cel + turons() + arbres + objecte + terra;
};

export default {
  id: "paper",
  nom: "Paper retallat",
  centre: 85,
  passos: 12, // stop-motion: the drawing updates 12 times a second, the simulation stays smooth
  molles: {cos: {f: 2.8, z: 0.42}, cua: {f: 2.4, z: 0.45}, ala: {f: 3, z: 0.5}, cap: {f: 2.6, z: 0.55}},
  css: `.estil-paper { position: relative; background: ${P.cel}; }
    .estil-paper::after { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; mix-blend-mode: multiply; opacity: .55;
      background-image: url("data:image/svg+xml;utf8,${encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><filter id="f"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" seed="9"/><feColorMatrix values="0 0 0 0 .55 0 0 0 0 .5 0 0 0 0 .42 0 0 0 .22 0"/></filter><rect width="300" height="300" filter="url(#f)"/></svg>',
      )}"); }`,
  defs: `<filter id="pap-ombra" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="3" dy="5" stdDeviation="2.2" flood-color="#2b1d10" flood-opacity=".28"/></filter>`,
  fons,
  espurna: (i) => tros(0, 0, 12, 7, [P.coral, P.mostassa, P.rosa, P.teal][i % 4], 60 + i, false),
  llocs: Object.keys(LLOCS),
  personatges: {drac, nena, nen, princesa, cavaller, bruixa, gat, gos, llop, conill, ocell, peix},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
};
