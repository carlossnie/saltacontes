// Style pack «Ombres xineses»: a shadow-puppet theatre. Dark silhouettes on a glowing backlit screen, cut-out lace
// details the light shines through, visible control rods, pendulum-like limbs, a gentle candle flicker, and the light's
// colour carrying the emotion. Depth = blur: what is far from the screen is softer and lighter. Skill: .claude/skills/estil-ombres-xineses.
const OMBRA = "#1A120D";
const FORAT = "#FFD98E"; // the colour of the light seen through a cut-out hole
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;
const s = (d) => `<path d="${d}" fill="${OMBRA}"/>`;
const forat = (d) => `<path d="${d}" fill="${FORAT}" opacity=".9"/>`;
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

const castell = () => `<g filter="url(#omb-prop)">
  ${s("M 640 500 C 680 440 760 422 800 422 C 840 422 920 440 960 500 Z")}
  ${s("M 740 470 L 740 340 L 860 340 L 860 470 Z")}
  ${[748, 778, 808, 838].map((x) => s(`M ${x} 342 L ${x} 320 L ${x + 16} 320 L ${x + 16} 342 Z`)).join("")}
  ${s("M 712 470 L 712 292 L 766 292 L 766 470 Z")}${s("M 834 470 L 834 292 L 888 292 L 888 470 Z")}
  ${s("M 704 296 L 739 222 L 774 296 Z")}${s("M 826 296 L 861 222 L 896 296 Z")}
  ${s("M 737 224 L 741 224 L 741 188 L 737 188 Z M 741 188 L 770 196 L 741 205 Z")}
  ${s("M 859 224 L 863 224 L 863 188 L 859 188 Z M 863 188 L 892 196 L 863 205 Z")}
  ${forat("M 784 470 L 784 424 C 784 400 816 400 816 424 L 816 470 Z")}
  ${forat("M 733 330 h 12 v 22 h -12 Z")}${forat("M 855 330 h 12 v 22 h -12 Z")}
  ${forat(ell(800, 380, 9, 9))}</g>`;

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

export default {
  id: "ombres",
  nom: "Ombres xineses",
  centre: 85,
  passos: 0, // a shadow theatre is fluid; the charm is the swing, not the stepping
  // limbs hang and swing like real rod puppets: low damping on the parts, a softer body
  molles: {cos: {f: 2.2, z: 0.5}, cua: {f: 1.5, z: 0.2}, ala: {f: 2.2, z: 0.25}, cap: {f: 1.8, z: 0.28}, "pota-e": {f: 2, z: 0.22}, "pota-d": {f: 2, z: 0.22}},
  css: `.estil-ombres { background: radial-gradient(ellipse 70% 80% at 50% 42%, #FFF1C9 0%, #FFC873 32%, #F08A3C 62%, #9A3B1E 86%, #3B1810 100%); }
    .estil-ombres::after { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .5; mix-blend-mode: multiply;
      background: repeating-linear-gradient(0deg, rgba(90,40,10,.06) 0 1px, transparent 1px 3px), repeating-linear-gradient(90deg, rgba(90,40,10,.05) 0 1px, transparent 1px 3px); }
    .estil-ombres .llum { position: absolute; inset: 0; pointer-events: none; transition: background-color 1.2s ease; }
    .estil-ombres .flama { position: absolute; inset: 0; pointer-events: none; background: radial-gradient(ellipse at 50% 40%, rgba(255,240,200,.35), transparent 60%); }`,
  defs: `<filter id="omb-lluny" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5"/></filter>
    <filter id="omb-prop" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.2"/></filter>
    <filter id="omb-tela" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation=".7"/></filter>`,
  fons: (lloc) => `
    <g filter="url(#omb-lluny)" opacity=".38">${s("M -30 500 C 120 360 330 350 520 450 C 600 410 680 410 740 470 C 780 488 820 506 870 524 L -30 524 Z")}${s("M 770 524 C 820 510 850 496 880 488 C 960 400 1120 370 1240 410 L 1240 524 L 770 524 Z")}</g>
    <g filter="url(#omb-prop)" opacity=".92">
      ${arbre(92)}${lloc === "bosc" ? arbre(340, 0.85) + arbre(990, 1.05) : ""}${lloc === "muntanya" ? s("M 600 500 C 680 420 760 262 830 225 C 884 252 966 384 1080 500 Z") : ""}
    </g>
    ${lloc === "castell" ? castell() : ""}
    <g filter="url(#omb-prop)">${s("M -30 492 C 300 482 700 500 1000 488 C 1100 484 1180 490 1240 488 L 1240 640 L -30 640 Z")}</g>`,
  espurna: (i) => `<path d="M 0 -14 Q 2.5 -2.5 14 0 Q 2.5 2.5 0 14 Q -2.5 2.5 -14 0 Q -2.5 -2.5 0 -14 Z" fill="${i % 2 ? "#FFF6D8" : FORAT}"/>`,
  llocs: ["castell", "bosc", "muntanya"],
  personatges: {drac, nena},
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  prepara(e) {
    e.capa("actors").setAttribute("filter", "url(#omb-tela)");
    const rods = document.createElementNS("http://www.w3.org/2000/svg", "g");
    rods.classList.add("varetes");
    e.capa("actors").before(rods);
    this._rods = rods;
    for (const cls of ["llum", "flama"]) {
      const d = document.createElement("div");
      d.className = cls;
      e.el.appendChild(d);
    }
  },
  onEmocio(e, nom) {
    e.el.querySelector(".llum").style.backgroundColor = ESTATS[nom] ?? ESTATS.neutre;
  },
  // rods follow the puppet's control points; the candle flickers (opacity only: compositor-cheap)
  tick(e) {
    const lines = e.actors.filter((a) => !a.amagat).map((a) => {
      const h = a.y + a.alt;
      const k = a.alcada * a.s; // control points follow the puppet's size: body at 30 %, head at 62 % of its height
      const body = [a.x - 6 * a.dir * a.s, h - 0.3 * k];
      const head = [a.x + 0.32 * a.alcada * a.dir * a.s, h - 0.62 * k];
      return [body, head].map(([x, y], i) => `<line x1="${(x + (i ? 40 : -30) * a.dir).toFixed(1)}" y1="640" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="${OMBRA}" stroke-width="${i ? 2.5 : 3.5}" stroke-linecap="round" opacity=".85"/>`).join("");
    });
    this._rods.innerHTML = lines.join("");
    const fl = 0.75 + 0.25 * Math.sin(e.t * 7.3) * Math.sin(e.t * 3.1 + 1) + 0.1 * Math.sin(e.t * 17);
    e.el.querySelector(".flama").style.opacity = fl.toFixed(3);
  },
};
