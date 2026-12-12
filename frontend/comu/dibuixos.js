// Drawings of the vocabulary words (backend/app/data/vocabulari.json). Characters and the castle, house, school and
// mountain come from the scene engine's style pack itself (the child's chosen style, else the default `vectorial`),
// so a word looks the same in a game as in a tale; the forest, sea, beach and river are a framed piece of the pack's
// landscape; emotions and things are drawn here in the default style's ink and colours (dark ink slightly
// off-register from soft watercolour fills). All SVG strings are our own constants: no user text goes into them.
//   dibuix(paraula) -> SVGSVGElement | null   (role="img"; the caller sets the accessible name)
import { ESTILS } from "/static/comu/escena.js";

// DEFECTE: the full-catalogue pack whose palette the emotions and things below share; PER_DEFECTE: the default style
const DEFECTE = ESTILS.drac_pintat;
const PER_DEFECTE = ESTILS.vectorial;
const triat = (() => {
  try {
    return ESTILS[new URLSearchParams(location.search).get("estil")] ?? ESTILS[localStorage.estil] ?? PER_DEFECTE;
  } catch {
    return PER_DEFECTE;
  }
})();
// the chosen style when it draws the id, else the default one (which draws every catalogue id)
const pack = (id, grup) => (triat[grup]?.[id] || triat[grup]?.includes?.(id) ? triat : DEFECTE);

const NS = "http://www.w3.org/2000/svg";
const INK = "#231F1E";
const C = {
  tomaquet: "#E2434B", girasol: "#F2C14E", fulla: "#88BD70", cel: "#C5DAE4", rosa: "#F0A1AE", pedra: "#E6DDD0",
  blanc: "#FFFDF6", blau: "#7FB7D9", palla: "#F3D08A", fusta: "#A0703C", pell: "#F6C99B", fosc: "#5A4636",
};

// a watercolour wash under an ink line, the wash a little off-register like the pack's own shapes
const f = (d, color, sw = 3) =>
  `<path d="${d}" fill="${color}" fill-opacity=".9" transform="translate(1.4 1)"/>` +
  `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"/>`;
const tinta = (d, sw = 3) => `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"/>`;
const cercle = (cx, cy, r) => `M ${cx - r} ${cy} a ${r} ${r} 0 1 0 ${2 * r} 0 a ${r} ${r} 0 1 0 ${-2 * r} 0 Z`;
const punt = (cx, cy, r, color = INK) => `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${color}"/>`;
const poligon = (cx, cy, rFora, rDins, n, gir = -90) => {
  const pts = [];
  for (let i = 0; i < n * 2; i++) {
    const r = i % 2 ? rDins : rFora, a = ((gir + (i * 180) / n) * Math.PI) / 180;
    pts.push(`${(cx + r * Math.cos(a)).toFixed(1)} ${(cy + r * Math.sin(a)).toFixed(1)}`);
  }
  return `M ${pts.join(" L ")} Z`;
};
const galtes = (y = 58) => punt(30, y, 5, "#F2A7B5") + punt(70, y, 5, "#F2A7B5");

// faces for the four emotions: the same round face, only the features change
const cara = (color, trets) => f(cercle(50, 52, 36), color) + trets;
const EMOCIONS = {
  content: () => cara(C.pell, galtes() +
    tinta("M 33 46 C 36 40 42 40 45 46") + tinta("M 55 46 C 58 40 64 40 67 46") +
    f("M 34 61 C 40 76 60 76 66 61 Z", C.tomaquet)),
  trist: () => cara(C.pell, galtes(60) + punt(40, 48, 3.5) + punt(60, 48, 3.5) +
    tinta("M 31 42 L 44 37") + tinta("M 56 37 L 69 42") + tinta("M 37 72 C 43 63 57 63 63 72") +
    f("M 64 53 C 68 59 69 63 66 66 C 63 68 60 66 60 62 C 61 59 62 57 64 53 Z", C.blau, 2.5)),
  enfadat: () => cara("#F2AE8E", punt(40, 51, 3.5) + punt(60, 51, 3.5) +
    tinta("M 31 38 L 45 45", 3.5) + tinta("M 69 38 L 55 45", 3.5) + tinta("M 37 71 C 43 64 57 64 63 71") +
    tinta("M 80 20 C 76 24 84 26 80 30 M 88 26 C 84 30 92 32 88 36", 2.5)),
  espantat: () => cara(C.pell, f(cercle(39, 46, 8), C.blanc, 2.5) + f(cercle(61, 46, 8), C.blanc, 2.5) +
    punt(39, 47, 3) + punt(61, 47, 3) +
    tinta("M 30 33 C 34 28 42 28 46 31") + tinta("M 54 31 C 58 28 66 28 70 33") +
    f("M 50 60 C 56 60 58 66 58 70 C 58 76 42 76 42 70 C 42 66 44 60 50 60 Z", "#7A3B32", 2.5) +
    f("M 84 34 C 88 40 89 44 86 47 C 83 49 80 47 80 43 C 81 40 82 38 84 34 Z", C.cel, 2.5)),
};

// things, in a 100 × 100 box
const COSES = {
  poma: () => f("M 50 30 C 40 22 19 24 18 47 C 17 69 32 87 44 85 C 48 84 52 84 56 85 C 68 87 83 69 82 47 C 81 24 60 22 50 30 Z", C.tomaquet) +
    tinta("M 50 30 C 50 22 52 16 56 11") + f("M 53 22 C 60 12 72 12 77 16 C 71 24 60 27 53 22 Z", C.fulla, 2.5) +
    `<ellipse cx="34" cy="44" rx="4" ry="8" fill="${C.blanc}" opacity=".8" transform="rotate(20 34 44)"/>`,
  pilota: () => f(cercle(50, 52, 35), C.blanc) + f("M 50 41 L 60.5 48.6 L 56.5 60.9 L 43.5 60.9 L 39.5 48.6 Z", INK, 2.5) +
    tinta("M 50 41 L 50 18 M 60.5 48.6 L 83 42 M 56.5 60.9 L 69 80 M 43.5 60.9 L 31 80 M 39.5 48.6 L 17 42", 2.5) +
    f("M 44 18 L 50 17 L 56 18 L 54 24 L 46 24 Z", INK, 2) + f("M 80 34 L 85 44 L 79 47 L 77 40 Z", INK, 2) + f("M 20 34 L 15 44 L 21 47 L 23 40 Z", INK, 2),
  barret: () => f("M 10 63 C 10 52 90 52 90 63 C 90 74 10 74 10 63 Z", C.palla) + f("M 30 60 C 29 34 71 34 70 60 Z", C.girasol) +
    f("M 30.5 52 C 44 56 56 56 69.5 52 L 70 59 C 56 62 44 62 30 59 Z", C.tomaquet, 2.5) + f(cercle(66, 56, 5), C.rosa, 2),
  llibre: () => f("M 9 34 L 9 82 C 26 78 40 78 50 82 C 60 78 74 78 91 82 L 91 34 Z", C.fulla) +
    f("M 50 32 C 40 25 24 25 14 29 L 14 76 C 24 72 40 72 50 78 Z", C.blanc) + f("M 50 32 C 60 25 76 25 86 29 L 86 76 C 76 72 60 72 50 78 Z", C.blanc) +
    tinta("M 22 40 L 42 42 M 22 48 L 42 50 M 22 56 L 38 58 M 58 42 L 78 40 M 58 50 L 78 48 M 58 58 L 74 56", 2),
  flor: () => tinta("M 50 52 C 50 68 47 80 50 93") + f("M 50 80 C 59 70 70 71 73 74 C 67 83 57 84 50 80 Z", C.fulla, 2.5) +
    [0, 72, 144, 216, 288].map((a) => {
      const r = (a - 90) * Math.PI / 180;
      return f(cercle(50 + 15 * Math.cos(r), 38 + 15 * Math.sin(r), 11), C.rosa, 2.5);
    }).join("") + f(cercle(50, 38, 9), C.girasol, 2.5),
  sol: () => tinta([0, 45, 90, 135, 180, 225, 270, 315].map((a) => {
    const r = a * Math.PI / 180;
    return `M ${(50 + 31 * Math.cos(r)).toFixed(1)} ${(50 + 31 * Math.sin(r)).toFixed(1)} L ${(50 + 43 * Math.cos(r)).toFixed(1)} ${(50 + 43 * Math.sin(r)).toFixed(1)}`;
  }).join(" "), 3.5) + f(cercle(50, 50, 24), C.girasol) + punt(42, 46, 2.5) + punt(58, 46, 2.5) + tinta("M 41 56 C 46 62 54 62 59 56", 2.5),
  lluna: () => f("M 62 12 C 38 16 25 36 27 56 C 29 77 49 90 71 85 C 52 79 42 62 44 45 C 46 29 54 18 62 12 Z", "#F6CF5F"),
  arbre: () => f("M 44 93 L 46 62 L 54 62 L 56 93 Z", C.fusta) +
    f("M 50 9 C 34 9 24 21 26 33 C 14 37 12 55 24 61 C 30 71 46 71 50 65 C 56 71 72 71 78 61 C 90 55 88 37 76 33 C 78 21 66 9 50 9 Z", C.fulla) +
    punt(38, 40, 3.5, C.tomaquet) + punt(62, 30, 3.5, C.tomaquet) + punt(64, 52, 3.5, C.tomaquet),
  cotxe: () => f("M 9 67 L 11 51 C 13 47 19 45 26 45 L 34 31 C 36 28 40 27 44 27 L 64 27 C 68 27 72 29 74 33 L 80 45 C 86 46 91 49 91 55 L 91 67 Z", C.tomaquet) +
    f("M 38 32 L 32 45 L 48 45 L 48 32 Z", C.cel, 2.5) + f("M 54 32 L 54 45 L 74 45 L 68 34 Z", C.cel, 2.5) +
    f(cercle(28, 69, 9), INK, 2) + punt(28, 69, 3.5, C.pedra) + f(cercle(72, 69, 9), INK, 2) + punt(72, 69, 3.5, C.pedra) +
    punt(88, 55, 3, C.girasol),
  tren: () => punt(30, 22, 6, C.pedra) + punt(41, 13, 5, C.pedra) + punt(50, 7, 4, C.pedra) +
    f("M 22 47 L 20 31 L 33 31 L 31 47 Z", C.fosc) + f("M 12 47 L 56 47 L 56 74 L 12 74 Z", C.fulla) +
    f("M 54 31 L 86 31 L 86 74 L 54 74 Z", C.tomaquet) + f("M 50 31 L 90 31 L 90 24 L 50 24 Z", C.fosc) +
    f("M 62 37 L 78 37 L 78 51 L 62 51 Z", C.cel, 2.5) +
    [24, 48, 74].map((x) => f(cercle(x, 77, 9), INK, 2) + punt(x, 77, 3, C.pedra)).join("") + f("M 4 74 L 12 62 L 12 74 Z", C.girasol, 2.5),
  vaixell: () => pack("mar", "llocs").objecte("mar"),
  estrella: () => f(poligon(50, 53, 41, 17, 5), C.girasol) + punt(43, 52, 2.5) + punt(57, 52, 2.5) + tinta("M 44 61 C 47 64 53 64 56 61", 2.5),
  pastís: () => f("M 10 84 C 10 78 90 78 90 84 C 90 90 10 90 10 84 Z", C.pedra) +
    f("M 19 52 L 81 52 L 81 80 C 81 87 19 87 19 80 Z", C.rosa) +
    f("M 19 52 C 19 44 81 44 81 52 C 81 56 76 62 72 57 C 68 62 63 58 60 60 C 56 64 50 58 46 61 C 42 64 37 58 33 60 C 29 63 23 59 19 52 Z", C.blanc, 2.5) +
    [34, 50, 66].map((x) => f(`M ${x - 3} 47 L ${x - 3} 30 L ${x + 3} 30 L ${x + 3} 47 Z`, C.cel, 2) +
      f(`M ${x} 18 C ${x + 5} 24 ${x + 4} 28 ${x} 28 C ${x - 4} 28 ${x - 5} 24 ${x} 18 Z`, C.girasol, 2)).join(""),
  llapis: () => `<g transform="rotate(-40 50 50)">` + f("M 18 42 L 70 42 L 70 58 L 18 58 Z", C.girasol) +
    tinta("M 18 50 L 70 50", 1.5) + f("M 70 42 L 89 50 L 70 58 Z", C.pedra, 2.5) + f("M 83 47.5 L 89 50 L 83 52.5 Z", INK, 1.5) +
    f("M 9 42 L 18 42 L 18 58 L 9 58 Z", C.rosa, 2.5) + `</g>`,
  paraigua: () => tinta("M 50 50 L 50 82 C 50 91 39 91 39 82", 3.5) + tinta("M 50 14 L 50 7") +
    f("M 11 50 C 11 26 29 14 50 14 C 71 14 89 26 89 50 C 83 45 76 45 70 50 C 64 45 56 45 50 50 C 44 45 36 45 30 50 C 24 45 17 45 11 50 Z", C.blau) +
    tinta("M 50 14 C 42 26 40 38 40 48 M 50 14 C 58 26 60 38 60 48", 2),
  rellotge: () => f(cercle(27, 22, 9), C.girasol, 2.5) + f(cercle(73, 22, 9), C.girasol, 2.5) +
    tinta("M 30 84 L 23 93 M 70 84 L 77 93", 3.5) + f(cercle(50, 56, 32), C.tomaquet) + f(cercle(50, 56, 24), C.blanc, 2.5) +
    tinta("M 50 37 L 50 40 M 50 72 L 50 75 M 31 56 L 34 56 M 66 56 L 69 56", 2) + tinta("M 50 56 L 50 42 M 50 56 L 61 62", 3) + punt(50, 56, 2.5),
};

// places the default pack spreads over its landscape, drawn here as one picture
const GESPA = "#A9CF8E";
const LLOCS = {
  bosc: () => f("M 3 84 C 30 78 70 78 97 84 L 97 95 L 3 95 Z", GESPA) +
    f("M 26 86 L 28 60 L 34 60 L 36 86 Z", C.fusta) +
    f("M 31 18 C 18 18 10 30 13 42 C 6 50 12 64 24 64 C 30 68 40 66 44 60 C 54 56 54 42 48 36 C 50 26 42 18 31 18 Z", C.fulla) +
    f("M 68 88 L 68 72 L 74 72 L 74 88 Z", C.fusta) +
    f("M 71 10 L 86 34 L 78 34 L 92 56 L 82 56 L 94 74 L 48 74 L 60 56 L 50 56 L 64 34 L 56 34 Z", "#5D8F4B") +
    f("M 36 87 C 31 77 43 71 49 77 C 55 71 66 79 60 87 Z", C.fulla, 2.5),
  riu: () => f("M 4 18 L 96 18 L 96 92 L 4 92 Z", GESPA) +
    f("M 42 18 C 30 34 64 44 54 60 C 46 72 58 82 68 92 L 38 92 C 30 82 20 72 28 58 C 38 44 12 34 22 18 Z", C.blau) +
    tinta("M 30 30 C 33 28 36 32 39 30 M 38 52 C 41 50 44 54 47 52 M 40 76 C 43 74 46 78 49 76", 2) +
    f(cercle(72, 40, 5), C.pedra, 2.5) + f(cercle(16, 70, 4), C.pedra, 2.5) +
    tinta("M 80 70 L 78 56 M 84 70 L 86 58 M 88 70 L 92 60", 2.5),
  casa: () => punt(76, 12, 4, C.pedra) + punt(82, 5, 3, C.pedra) +
    f("M 64 36 L 64 14 L 73 14 L 73 42 Z", "#8F7771") + f("M 22 50 L 78 50 L 78 90 L 22 90 Z", "#F6E3B4") +
    f("M 13 53 L 50 18 L 87 53 Z", C.tomaquet) + f("M 44 90 L 44 69 C 44 62 56 62 56 69 L 56 90 Z", C.fusta, 2.5) +
    f("M 27 60 L 38 60 L 38 71 L 27 71 Z", C.cel, 2.5) + f("M 62 60 L 73 60 L 73 71 L 62 71 Z", C.cel, 2.5) +
    tinta("M 4 90 L 96 90"),
  muntanya: () => f("M 48 90 L 72 42 L 97 90 Z", "#B9C7CF") + f("M 3 90 L 40 14 L 77 90 Z", "#9FB3BF") +
    f("M 30 35 L 40 14 L 50 35 L 45 31 L 40 37 L 35 31 Z", C.blanc, 2.5) + f("M 67 51 L 72 42 L 77 51 L 72 49 Z", C.blanc, 2) +
    f("M 1 86 C 30 80 70 82 99 86 L 99 95 L 1 95 Z", GESPA),
};

// the castle and the school: the pack's own object; the sea and the beach: a framed piece of its landscape (x, y, width, height in the 1200 × 600 scene)
const OBJECTE = new Set(["castell", "escola"]);
const PAISATGE = {
  mar: [450, 190, 560, 400], platja: [420, 190, 560, 400],
};

const caixa = new Map(); // drawing -> its bounding box, measured once
function mesura(contingut) {
  if (caixa.has(contingut)) return caixa.get(contingut);
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("style", "position:absolute;left:-9999px;top:0;width:10px;height:10px;visibility:hidden");
  s.innerHTML = contingut;
  document.body.append(s);
  const b = s.getBBox();
  s.remove();
  const m = Math.max(b.width, b.height) * 0.05;
  const vb = [b.x - m, b.y - m, b.width + 2 * m, b.height + 2 * m].map((n) => n.toFixed(1)).join(" ");
  caixa.set(contingut, vb);
  return vb;
}

/** The drawing of a vocabulary word, or null when there is none. */
export function dibuix(paraula) {
  let contingut, vb = "0 0 100 100";
  if (EMOCIONS[paraula]) contingut = EMOCIONS[paraula]();
  else if (LLOCS[paraula]) contingut = LLOCS[paraula]();
  else if (COSES[paraula]) {
    contingut = COSES[paraula]();
    if (paraula === "vaixell") vb = mesura(contingut);
  } else if (DEFECTE.personatges[paraula]) {
    contingut = pack(paraula, "personatges").personatge(paraula);
    vb = mesura(contingut);
  } else if (OBJECTE.has(paraula)) {
    contingut = pack(paraula, "llocs").objecte(paraula);
    vb = mesura(contingut);
  } else if (PAISATGE[paraula]) {
    // the boil filter lives in the stage's defs; a still card does without it
    contingut = DEFECTE.fons(paraula).replace(/ filter="url\(#[a-z]+-boil-\d\)"/g, "");
    vb = PAISATGE[paraula].join(" ");
  } else return null;
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", vb);
  s.setAttribute("preserveAspectRatio", "xMidYMid meet");
  s.setAttribute("role", "img");
  s.classList.add("dibuix");
  s.innerHTML = contingut;
  return s;
}
