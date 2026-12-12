// Style pack «Món vectorial»: Kurzgesagt-like flat vector. Lineless rounded solids lit from one side (crescent shadow
// clipped inside each shape + a rim light), subtle gradients, glow halos as radial gradients, saturated accents,
// layered places with parallax, and a pooled library of vector effects (speed lines, dust puffs, shockwave rings,
// bubbles, sparkles, ambient motes) driven from the actors' own motion. Night, sunset, rain, snow and wind appear
// only when the sentence says so (read from the stage's aria-label). The style changes HOW, never WHAT: every
// character keeps the traits a small child needs to name it. Skill: .claude/skills/estil-kurzgesagt.
import { NS, W, H, TERRA } from "/static/comu/motor/motor.js";

// [highlight, base, shadow]
const K = {
  verd: ["#7DDC8E", "#3FB866", "#23894A"], verdFosc: ["#4FB06A", "#2C8A4E", "#1A6236"], verdClar: ["#B8EC9A", "#8AD672", "#5DB04E"],
  sol: ["#FFE3A0", "#FFD166", "#E0A93A"], mandarina: ["#FFBF7D", "#FF9F43", "#D9771C"], coral: ["#FF8D97", "#FF5E6C", "#D63A4E"],
  rosa: ["#FFAED2", "#FF7EB6", "#D9558F"], violeta: ["#BFA0FF", "#9B6BFF", "#7445D9"], violetaFosc: ["#8F6BD9", "#6A45B8", "#4A2D8A"],
  cian: ["#7AD3F8", "#36B9F2", "#1A8CC7"], blau: ["#6FA8F0", "#3B7DD8", "#2A5CAB"], menta: ["#7DE8CD", "#3DD6B0", "#1EA886"],
  blanc: ["#FFFFFF", "#F4F6FF", "#C9D3F2"], boira: ["#E4EAFA", "#C9D3F2", "#9AA6D1"], pedra: ["#8A8FBF", "#5B5F8C", "#3E4170"],
  gris: ["#C3C9DA", "#9BA3B8", "#717A92"], grisFosc: ["#8E96AC", "#6B7389", "#4B5266"],
  marro: ["#C98E62", "#A06A42", "#754626"], marroFosc: ["#8C5E3E", "#6A4128", "#4A2A18"], beix: ["#F3E3C3", "#E3C99A", "#BFA272"],
  sorra: ["#FBE0AA", "#F5C97A", "#D9A552"], aigua: ["#7AD3F8", "#36B9F2", "#1676B8"], aiguaFosca: ["#3E9AD6", "#1676B8", "#0B4F8A"],
  roca: ["#A79BC9", "#7D70A8", "#574A80"], covaFosc: ["#3A2C66", "#2B1C52", "#1E1640"], teula: ["#FF8D6E", "#E5603F", "#B8432A"],
  pell1: ["#FBE3D0", "#F6D2B8", "#DDB093"], pell2: ["#EFC2A0", "#E3A982", "#C48862"], pell3: ["#D19A76", "#B97A56", "#93593A"],
  pell4: ["#9A6448", "#7A4A30", "#5A321F"], cabell: ["#5A3C2C", "#3A2416", "#22140C"], ros: ["#FFE29A", "#F2C25C", "#C9962E"],
  pelRoig: ["#F59A5A", "#D9692E", "#A84A1A"], negre: ["#4A4E72", "#2C3050", "#1A1D36"],
  // landscape (blue-shifted shadows, as in the reference look)
  prat: ["#7FE88E", "#25B877", "#0F7F67"], pratFosc: ["#46B98C", "#238F74", "#11615A"],
  turq: ["#7FE6DA", "#2FB9B0", "#167A86"], turqFosc: ["#35A7A6", "#1A7A84", "#0D4F62"], lavanda: ["#AFBBFF", "#7684E6", "#4A55BE"],
};
const TINTA = "#141A3A";
const ell = (cx, cy, rx, ry) => `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0 Z`;
const hs = (s) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return (h >>> 0).toString(36);
};
const rnd = (n) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

/**
 * A lit solid, Kurzgesagt-like: a diagonal gradient body (light top-left → base), a hard crescent shadow on the far
 * side, a rim light along the lit edge, all clipped inside the shape. No outline.
 */
const sol = (d, c, o = 6, rim = true) => {
  const s = K[c][2];
  const id = `vec-c${hs(d)}`;
  return `<clipPath id="${id}"><path d="${d}"/></clipPath><g clip-path="url(#${id})"><path d="${d}" fill="${s}"/>` +
    `<path d="${d}" fill="url(#vec-g-${c})" transform="translate(${-o} ${(-o * 0.8).toFixed(1)})"/>` +
    `</g>`;
};
/** A round solid with a soft specular spot (wet-looking highlight, top-left). */
const bol = (cx, cy, rx, ry, c, o) => {
  const hx = (cx - rx * 0.36).toFixed(1), hy = (cy - ry * 0.42).toFixed(1);
  return sol(ell(cx, cy, rx, ry), c, o ?? Math.max(2, Math.min(rx, ry) * 0.18)) + (Math.min(rx, ry) > 7
    ? `<ellipse cx="${hx}" cy="${hy}" rx="${(rx * 0.26).toFixed(1)}" ry="${(ry * 0.14).toFixed(1)}" fill="#fff" opacity=".38" transform="rotate(-32 ${hx} ${hy})"/>` : "");
};
const pla = (d, color, op = 1) => `<path d="${d}" fill="${color}"${op < 1 ? ` opacity="${op}"` : ""}/>`;
const rr = (x, y, w, h, r) => `M ${x + r} ${y} H ${x + w - r} Q ${x + w} ${y} ${x + w} ${y + r} V ${y + h - r} Q ${x + w} ${y + h} ${x + w - r} ${y + h} H ${x + r} Q ${x} ${y + h} ${x} ${y + h - r} V ${y + r} Q ${x} ${y} ${x + r} ${y} Z`;
/** Rounded triangle (spines, horns, claws, roofs): base centre (x, y), height h, half-width w, angle (deg, 0 = up). */
const pua = (x, y, h, w, a = 0) => {
  const r = (a * Math.PI) / 180, c = Math.cos(r), s = Math.sin(r);
  const p = (dx, dy) => `${(x + dx * c - dy * s).toFixed(1)} ${(y + dx * s + dy * c).toFixed(1)}`;
  return `M ${p(-w, 0)} Q ${p(-w * 0.3, -h * 0.55)} ${p(0, -h)} Q ${p(w * 0.3, -h * 0.55)} ${p(w, 0)} Q ${p(0, w * 0.4)} ${p(-w, 0)} Z`;
};
const linia = (d, color, w = 3, op = 1) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"${op < 1 ? ` opacity="${op}"` : ""}/>`;
const halo = (cx, cy, r, grad = "vec-halo", op = 1) => `<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#${grad})" opacity="${op}"/>`;
/** Faceted volume with a hard edge between a lit face (vertical gradient) and a shaded face. */
const cares = (dLit, dOmbra, c) => pla(dLit, `url(#vec-v-${c})`) + pla(dOmbra, K[c][2]);
/** A cylinder (tower, trunk, chimney): horizontal gradient light → base → shadow. */
const cil = (x, y, w, h, c, r = 4) => pla(rr(x, y, w, h, r), `url(#vec-cil-${c})`);
/** Atmospheric haze band: separates two depth planes (far = lighter, hazier). */
const boira = (y, h = 140, op = 1) => `<rect x="-400" y="${y - h}" width="2000" height="${h + 40}" fill="url(#vec-boira)" opacity="${op}"/>`;

// ── shape tools for anatomy: smooth outlines through landmarks, tapered tubes for necks, tails and limbs ──
const f2 = (p) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`;
/** Closed smooth outline through landmark points (Catmull-Rom → cubic Bézier). A point [x, y, 0] is a sharp corner. */
const forma = (pts) => {
  const n = pts.length;
  let d = `M ${f2(pts[0])}`;
  for (let i = 0; i < n; i++) {
    const p0 = pts[(i - 1 + n) % n], p1 = pts[i], p2 = pts[(i + 1) % n], p3 = pts[(i + 2) % n];
    const t1 = p1[2] ?? 1, t2 = p2[2] ?? 1;
    const c1 = [p1[0] + ((p2[0] - p0[0]) / 6) * t1, p1[1] + ((p2[1] - p0[1]) / 6) * t1];
    const c2 = [p2[0] - ((p3[0] - p1[0]) / 6) * t2, p2[1] - ((p3[1] - p1[1]) / 6) * t2];
    d += ` C ${f2(c1)} ${f2(c2)} ${f2(p2)}`;
  }
  return d + " Z";
};
const spline = (pts, k = 8) => {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] ?? pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] ?? p2;
    for (let s = 0; s < k; s++) {
      const t = s / k, tt = t * t, ttt = tt * t;
      out.push([0, 1].map((j) => 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * tt + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * ttt)));
    }
  }
  out.push(pts.at(-1));
  return out;
};
/** A tapered tube along a smooth centre line (width w0 at the start, w1 at the end), with round (convex) ends, so
 * two tubes meeting at a knee or an elbow leave no notch. */
const tub = (pts, w0, w1) => {
  const P = spline(pts), n = P.length, L = [], R = [];
  P.forEach((p, i) => {
    const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)];
    const tx = b[0] - a[0], ty = b[1] - a[1], l = Math.hypot(tx, ty) || 1, w = (w0 + ((w1 - w0) * i) / (n - 1)) / 2;
    L.push([p[0] - (ty / l) * w, p[1] + (tx / l) * w]);
    R.push([p[0] + (ty / l) * w, p[1] - (tx / l) * w]);
  });
  return `M ${f2(L[0])} ${L.slice(1).map((p) => `L ${f2(p)}`).join(" ")} A ${w1 / 2} ${w1 / 2} 0 0 0 ${f2(R[n - 1])} ` +
    `${R.slice(0, -1).reverse().map((p) => `L ${f2(p)}`).join(" ")} A ${w0 / 2} ${w0 / 2} 0 0 0 ${f2(L[0])} Z`;
};
/** A thin filled stroke (whiskers, ribs, mouths, brows): a shape, never an outline. */
const fil = (pts, w = 2.6, c = TINTA, op = 1) => pla(tub(pts, w, w * 0.55), c, op);
/** Paint `svg` only inside the outline `d` (belly plates on a neck, a chest patch): no seams outside the body. */
const dins = (d, svg) => `<clipPath id="vec-d${hs(d)}"><path d="${d}"/></clipPath><g clip-path="url(#vec-d${hs(d)})">${svg}</g>`;
const urpes = (x, y, n = 3, c = "#F4F6FF", s = 1) => Array.from({ length: n }, (_, i) => pla(pua(x + i * 7 * s, y, 8 * s, 3 * s, 105), c)).join("");
/** Paw / foot: a flat rounded shape on the ground, toes pointing right. */
const peu = (x, c, w = 22, h = 10) => sol(forma([[x - w * 0.45, -h], [x + w * 0.25, -h * 1.05], [x + w * 0.55, -h * 0.4], [x + w * 0.5, 0], [x - w * 0.5, 0]]), c, 2, false);

// ── faces: minimal, Kurzgesagt-like. Dark oval eyes with a glint (pupils follow the gaze: .nina), no white sclera,
// no blush, no tongue; feelings read from brows (drawn inside the emotion groups) and posture ──
const ull = (cx, cy, rx = 9, ry = 10) => {
  const a = rx * 0.62, b = ry * 0.62;
  return `<g data-ull="${cx} ${cy}"><g class="nina">${pla(ell(cx, cy, a, b), TINTA)}${pla(ell(cx + a * 0.32, cy - b * 0.36, a * 0.34, b * 0.3), "#fff")}${pla(ell(cx - a * 0.3, cy + b * 0.4, a * 0.13, b * 0.11), "#fff", 0.6)}</g></g>`;
};
/** Brows for an emotion: `trist` (inner ends up), `sorpres` (high arcs). e1 = near-left eye, e2 = right eye. */
const celles = (e1, e2, r, tipus) => {
  if (tipus === "trist") return fil([[e1[0] - r, e1[1] - r * 1.5], [e1[0] + r * 0.8, e1[1] - r * 2.2]], r * 0.42) + fil([[e2[0] + r, e2[1] - r * 1.5], [e2[0] - r * 0.8, e2[1] - r * 2.2]], r * 0.42);
  return fil([[e1[0] - r, e1[1] - r * 1.9], [e1[0], e1[1] - r * 2.5], [e1[0] + r, e1[1] - r * 2.1]], r * 0.4) + fil([[e2[0] - r, e2[1] - r * 2.1], [e2[0], e2[1] - r * 2.5], [e2[0] + r, e2[1] - r * 1.9]], r * 0.4);
};
const bocas = (x, y, w, e1, e2, r) => `
  <g class="boca boca-neutre">${fil([[x, y], [x + w / 2, y + w * 0.16], [x + w, y]], w * 0.2)}</g>
  <g class="boca boca-content">${pla(`M ${x} ${y - 1} Q ${x + w / 2} ${y + w * 0.85} ${x + w} ${y - 1} Q ${x + w / 2} ${y + w * 0.2} ${x} ${y - 1} Z`, TINTA)}</g>
  <g class="boca boca-trist">${fil([[x, y + w * 0.3], [x + w / 2, y - w * 0.05], [x + w, y + w * 0.3]], w * 0.2)}${celles(e1, e2, r, "trist")}</g>
  <g class="boca boca-sorpres">${pla(ell(x + w / 2, y + w * 0.2, w * 0.24, w * 0.32), TINTA)}${celles(e1, e2, r, "sorpres")}</g>`;
/** Animal face in 3/4 view: two eyes (the far one smaller), nose, mouths and brows for every emotion. */
const cara = ({e1, e2, r = 8, nas, nasC = "negre", nasR = [6, 4.5], boca}) => {
  const [mx, my] = boca;
  return `${ull(e1[0], e1[1], r, r * 1.12)}${ull(e2[0], e2[1], r * 0.86, r)}${bol(nas[0], nas[1], nasR[0], nasR[1], nasC, 1.5)}${bocas(mx - 9, my, 18, e1, e2, r * 0.7)}`;
};

// ── characters (same rigs and pivots as every other style; identity sheets: skill references/subjectes.md) ──
// Drawn from anatomy, not from circles. Far legs are their own parts (pota-e2, pota-d2) so the engine trots them on
// diagonal pairs; lower legs (*-baix) bend at the knee.
const DRAC_COS = forma([[58, -108], [34, -138], [0, -138], [-40, -128], [-68, -104], [-68, -76], [-46, -58], [-6, -52], [30, -58], [54, -80]]);
const DRAC_COLL = tub([[38, -118], [46, -146], [62, -170], [82, -186]], 46, 32);
const potaDrac = (c, part, px, py) => `<g data-part="${part}" data-pivot="${px} ${py}">${sol(tub([[-38, -52], [-50, -26], [-38, -8]], 26, 20), c, 4)}${peu(-36, c, 36, 13)}${urpes(-26, -2)}</g>`;
const drac = () => `
  <g data-part="cua" data-pivot="-55 -75">
    ${sol(tub([[-48, -102], [-92, -98], [-130, -78], [-156, -48], [-174, -26]], 42, 10), "verd", 7)}
    ${[[-84, -116, -30, 16], [-114, -106, -50, 14], [-140, -86, -70, 12], [-158, -62, -90, 10]].map(([x, y, a, h]) => sol(pua(x, y, h, h * 0.45, a), "mandarina", 2)).join("")}
    ${sol(forma([[-170, -30], [-198, -42, 0], [-190, -20], [-206, 8, 0], [-180, -6], [-156, 0, 0], [-166, -18]]), "mandarina", 3)}
  </g>
  <g data-part="ala" data-pivot="-10 -128">
    ${sol(forma([[-4, -122], [-32, -176], [-66, -214, 0], [-110, -228], [-158, -224, 0], [-140, -198], [-144, -168, 0], [-118, -176], [-104, -144, 0], [-80, -154], [-62, -126, 0], [-38, -128], [-16, -106]]), "verdFosc", 7)}
    ${sol(tub([[-6, -122], [-34, -172], [-66, -214]], 11, 7), "verd", 2, false)}
    ${[[-156, -222], [-142, -170], [-104, -146], [-64, -130]].map((t) => fil([[-66, -214], t], 4.5, K.verd[1])).join("")}
    ${sol(pua(-66, -212, 14, 5, -20), "beix", 1.5)}
  </g>
  <g data-part="pota-e2" data-pivot="-42 -44"><g transform="translate(-12 -2)">${potaDrac("verdFosc", "pota-e2-baix", -38, -52)}${sol(forma([[-74, -92], [-44, -100], [-22, -76], [-30, -48], [-54, -44], [-74, -62]]), "verdFosc", 5)}</g></g>
  <g data-part="pota-d2" data-pivot="18 -44"><g transform="translate(-14 -2)"><g data-part="pota-d2-baix" data-pivot="36 -52">${sol(tub([[36, -52], [44, -24], [40, -6]], 20, 16), "verdFosc", 4)}${peu(42, "verdFosc", 30, 11)}</g>${sol(tub([[40, -84], [36, -52]], 24, 20), "verdFosc", 4)}</g></g>
  <g data-part="pota-e" data-pivot="-30 -42">
    ${potaDrac("verd", "pota-e-baix", -38, -52)}${sol(forma([[-74, -94], [-40, -104], [-16, -78], [-24, -46], [-52, -40], [-74, -60]]), "verd", 6)}
  </g>
  <g>
    ${[[34, -140, -8, 26], [8, -144, -16, 22], [-18, -140, -26, 24], [-42, -130, -38, 18]].map(([x, y, a, h]) => sol(pua(x, y + 6, h, h * 0.42, a), "mandarina", 3)).join("")}
    ${sol(DRAC_COS, "verd", 10)}
    ${dins(DRAC_COS, sol(forma([[66, -110], [64, -78], [38, -56], [0, -50], [-38, -56], [-26, -68], [6, -66], [34, -76], [46, -104]]), "sol", 4) +
      [[48, -92, 60], [34, -72, 72], [14, -62, 84], [-10, -58, 92]].map(([x, y, a]) => pla(rr(x - 10, y - 1.5, 20, 3, 1.5), K.sol[2], 0.55).replace("<path", `<path transform="rotate(${a - 90} ${x} ${y})"`)).join("") +
      [[-30, -112, 6], [-48, -92, 4.5], [-10, -122, 5], [-56, -110, 3.5], [10, -110, 4], [-38, -84, 3]].map(([x, y, r]) => pla(ell(x, y, r, r * 0.7), K.verd[2], 0.5)).join(""))}
  </g>
  <g data-part="pota-d" data-pivot="32 -42">
    <g data-part="pota-d-baix" data-pivot="36 -52">${sol(tub([[36, -52], [44, -24], [40, -6]], 22, 18), "verd", 4)}${peu(42, "verd", 34, 12)}${urpes(50, -2)}</g>
    ${sol(tub([[40, -84], [36, -52]], 28, 22), "verd", 5)}
  </g>
  <g data-part="cap" data-pivot="42 -128">
    ${[[30, -150, -64, 16], [42, -172, -54, 14], [58, -190, -40, 12]].map(([x, y, a, h]) => sol(pua(x, y, h, h * 0.45, a), "mandarina", 2)).join("")}
    ${sol(DRAC_COLL, "verd", 6)}${dins(DRAC_COLL, sol(tub([[60, -110], [68, -140], [82, -164], [100, -178]], 22, 16), "sol", 2))}
    ${sol(tub([[84, -212], [74, -234], [56, -248]], 14, 4), "beix", 2)}${sol(tub([[102, -216], [98, -242], [86, -260]], 14, 4), "beix", 2)}
    ${sol(forma([[62, -196], [74, -216], [98, -222], [122, -212], [148, -200], [166, -188], [168, -174], [152, -162], [124, -158], [100, -160], [78, -170]]), "verd", 7)}
    ${pla(ell(158, -188, 4.5, 2.8), TINTA)}
    ${ull(104, -194, 15, 17)}${fil([[90, -208], [104, -214], [118, -208]], 4, K.verd[2])}
    ${bocas(124, -170, 36, [104, -194], [120, -196], 6)}
  </g>`;

// the shin is painted under the thigh, so the knee never shows a seam
const pota = (part, piv, dalt, baix, c, w0, w1, peuW = 18) => `<g data-part="${part}" data-pivot="${piv}">` +
  `<g data-part="${part}-baix" data-pivot="${f2(baix[0])}">${sol(tub(baix, (w0 + w1) / 2, w1), c, 3)}${peu(baix.at(-1)[0] + 2, c, peuW, 8)}</g>${sol(tub(dalt, w0, (w0 + w1) / 2), c, 3)}</g>`;
const ratlles = (pts, c, s = 1) => pts.map(([x, y, h, a = 180], i) => pla(pua(x, y, h * s, h * 0.3 * s, a), c, 0.85)).join("");

const gat = () => `
  <g data-part="cua" data-pivot="-44 -62">
    ${sol(tub([[-48, -72], [-74, -82], [-90, -108], [-84, -136], [-70, -146]], 14, 11), "mandarina", 3)}
    ${[[-82, -94, 8], [-90, -116, 6.5], [-80, -138, 5]].map(([x, y, r]) => pla(ell(x, y, r, 2.6), K.mandarina[2], 0.8)).join("")}
  </g>
  <g transform="translate(-8 0)">${pota("pota-e2", "-30 -66", [[-30, -66], [-42, -42]], [[-42, -42], [-32, -18], [-36, -4]], "mandarina", 20, 10)}${pota("pota-d2", "30 -62", [[30, -62], [31, -34]], [[31, -34], [32, -4]], "mandarina", 12, 10, 16)}</g>
  <g data-part="pota-e" data-pivot="-28 -48"><g data-part="pota-e-baix" data-pivot="-30 -46">${sol(tub([[-30, -46], [-36, -24], [-26, -4]], 13, 10), "mandarina", 3)}${peu(-24, "mandarina", 18, 8)}</g>
    ${sol(forma([[-54, -76], [-24, -78], [-14, -56], [-26, -38], [-48, -44]]), "mandarina", 5)}</g>
  <g>
    ${sol(forma([[46, -76], [30, -92], [0, -86], [-30, -88], [-54, -80], [-60, -62], [-44, -48], [-10, -46], [26, -48], [44, -60]]), "mandarina", 7)}
    ${sol(forma([[42, -64], [24, -50], [-10, -48], [-34, -54], [-8, -58], [24, -60]]), "beix", 2)}
    ${ratlles([[-38, -86, 13], [-24, -88, 18], [-8, -87, 15], [8, -88, 19], [22, -90, 12]], K.mandarina[2])}
  </g>
  ${pota("pota-d", "28 -48", [[38, -64], [39, -34]], [[39, -34], [42, -4]], "mandarina", 14, 11)}
  <g data-part="cap" data-pivot="38 -82">
    ${sol(forma([[42, -116], [40, -152, 0], [62, -126]]), "mandarina", 3)}${pla(forma([[45, -122], [44, -144, 0], [57, -126]]), K.rosa[1])}
    ${sol(forma([[66, -128], [88, -150, 0], [88, -116]]), "mandarina", 3)}${pla(forma([[70, -126], [85, -142, 0], [84, -120]]), K.rosa[1])}
    ${sol(forma([[34, -98], [40, -120], [60, -130], [80, -126], [94, -110], [96, -94], [86, -80], [66, -74], [46, -78], [36, -86]]), "mandarina", 6)}
    ${ratlles([[64, -128, 14], [54, -126, 10, 190], [74, -126, 9, 170]], K.mandarina[2])}
    ${sol(forma([[70, -96], [86, -100], [98, -92], [92, -80], [74, -80]]), "beix", 2)}
    ${cara({e1: [64, -106], e2: [84, -106], r: 7.5, nas: [91, -95], nasC: "rosa", nasR: [4.5, 3.5], boca: [88, -86]})}
    ${[[[96, -90], [118, -96]], [[96, -86], [118, -84]], [[66, -88], [46, -92]], [[66, -84], [46, -82]]].map((p) => fil(p, 1.8, TINTA, 0.55)).join("")}
  </g>`;

const gos = () => `
  <g data-part="cua" data-pivot="-54 -80">${sol(tub([[-58, -94], [-76, -112], [-82, -136], [-74, -150]], 14, 8), "marro", 3)}</g>
  <g transform="translate(-10 0)">${pota("pota-e2", "-40 -74", [[-40, -74], [-50, -46]], [[-50, -46], [-40, -22], [-44, -4]], "marroFosc", 24, 12, 22)}${pota("pota-d2", "28 -70", [[28, -70], [26, -36]], [[26, -36], [30, -4]], "marroFosc", 16, 13, 22)}</g>
  <g data-part="pota-e" data-pivot="-32 -54"><g data-part="pota-e-baix" data-pivot="-34 -52">${sol(tub([[-34, -52], [-42, -26], [-30, -4]], 16, 12), "marro", 3)}${peu(-28, "marro", 22, 10)}</g>
    ${sol(forma([[-64, -90], [-30, -92], [-18, -64], [-30, -44], [-56, -50]]), "marro", 6)}</g>
  <g>
    ${sol(forma([[54, -96], [36, -110], [0, -106], [-40, -108], [-64, -96], [-66, -74], [-48, -58], [-10, -56], [30, -58], [52, -72]]), "marro", 8)}
    ${sol(forma([[-36, -106], [-6, -110], [10, -98], [-2, -86], [-24, -84], [-38, -92]]), "marroFosc", 3)}
    ${sol(forma([[56, -94], [58, -72], [40, -60], [24, -66], [36, -88]]), "beix", 3)}
    ${sol(forma([[30, -110], [48, -114], [58, -98], [44, -92]]), "coral", 2)}${bol(50, -88, 6, 6, "sol", 1.5)}
  </g>
  ${pota("pota-d", "30 -54", [[42, -72], [42, -38]], [[42, -38], [44, -4]], "marro", 18, 14, 24)}
  <g data-part="cap" data-pivot="44 -92">
    ${sol(forma([[38, -110], [46, -134], [68, -146], [92, -140], [104, -126], [124, -120], [136, -108], [134, -94], [116, -86], [92, -88], [66, -92], [48, -98]]), "marro", 7)}
    ${sol(forma([[98, -126], [124, -118], [136, -104], [128, -92], [102, -94], [94, -110]]), "beix", 3)}
    ${cara({e1: [78, -124], e2: [96, -122], r: 7.5, nas: [134, -112], nasR: [7, 5.5], boca: [118, -96]})}
    ${sol(forma([[56, -140], [42, -136], [30, -110], [32, -84], [44, -80], [56, -102], [68, -134]]), "marroFosc", 4)}
  </g>`;

const LLOP_COS = forma([[58, -110], [36, -128], [0, -122], [-40, -122], [-68, -108], [-72, -84], [-54, -66], [-10, -66], [30, -68], [54, -84]]);
const llop = () => `
  <g data-part="cua" data-pivot="-58 -78">
    ${sol(forma([[-60, -106], [-94, -104], [-120, -84], [-138, -52], [-134, -36, 0], [-118, -50], [-100, -68], [-78, -84], [-58, -88]]), "grisFosc", 6)}
    ${sol(forma([[-126, -64], [-138, -50], [-134, -36, 0], [-122, -46]]), "blanc", 2)}
  </g>
  <g transform="translate(-10 0)">${pota("pota-e2", "-44 -86", [[-44, -86], [-56, -52]], [[-56, -52], [-44, -24], [-48, -4]], "grisFosc", 24, 11, 22)}${pota("pota-d2", "30 -80", [[30, -80], [29, -40]], [[29, -40], [30, -4]], "grisFosc", 16, 12, 22)}</g>
  <g data-part="pota-e" data-pivot="-34 -60"><g data-part="pota-e-baix" data-pivot="-38 -62">${sol(tub([[-38, -62], [-48, -30], [-34, -4]], 15, 11), "grisFosc", 3)}${peu(-32, "gris", 22, 9)}</g>
    ${sol(forma([[-70, -104], [-34, -106], [-22, -76], [-34, -54], [-62, -62]]), "grisFosc", 6)}</g>
  <g>
    ${sol(LLOP_COS, "grisFosc", 9)}
    ${dins(LLOP_COS, pla(forma([[40, -132], [0, -124], [-40, -124], [-64, -114], [-30, -110], [10, -112]]), K.negre[1], 0.35))}
    ${sol(forma([[62, -112], [68, -90], [58, -70, 0], [50, -80], [44, -66, 0], [38, -80], [30, -70, 0], [34, -100]]), "blanc", 3)}
  </g>
  ${pota("pota-d", "32 -60", [[44, -84], [43, -42]], [[43, -42], [44, -4]], "grisFosc", 18, 13, 24)}
  <g data-part="cap" data-pivot="46 -100">
    ${sol(forma([[56, -138], [58, -180, 0], [80, -146]]), "grisFosc", 3)}${pla(forma([[60, -142], [61, -168, 0], [74, -146]]), K.rosa[1], 0.8)}
    ${sol(forma([[78, -146], [94, -180, 0], [100, -136]]), "grisFosc", 3)}${pla(forma([[82, -144], [93, -168, 0], [96, -138]]), K.rosa[1], 0.8)}
    ${sol(forma([[40, -118], [50, -142], [72, -150], [94, -140], [114, -126], [140, -116], [150, -106], [142, -96], [114, -94], [88, -94], [64, -98], [48, -104]]), "grisFosc", 7)}
    ${sol(forma([[96, -110], [146, -104], [140, -96], [112, -92], [90, -98]]), "blanc", 2)}
    ${sol(forma([[46, -120], [32, -112, 0], [42, -104], [30, -94, 0], [50, -96], [56, -108]]), "blanc", 2)}
    ${cara({e1: [84, -128], e2: [102, -126], r: 7, nas: [148, -110], nasR: [6.5, 5], boca: [126, -98]})}
  </g>`;

const conill = () => `
  <g data-part="cua" data-pivot="-36 -56">${bol(-46, -42, 14, 13, "blanc", 3)}</g>
  <g data-part="pota-e" data-pivot="-14 -30">
    ${sol(forma([[-46, -56], [-20, -64], [2, -42], [-2, -18], [-22, -10], [-44, -22]]), "beix", 6)}
    ${sol(forma([[-44, -12], [8, -12], [20, -5], [16, 0], [-46, 0]]), "beix", 3)}
  </g>
  <g>
    ${sol(forma([[32, -80], [22, -96], [2, -98], [-22, -88], [-42, -66], [-46, -40], [-34, -20], [-6, -14], [22, -22], [34, -46]]), "beix", 8)}
    ${sol(forma([[32, -62], [26, -36], [10, -20], [2, -32], [12, -56]]), "blanc", 3)}
  </g>
  <g data-part="pota-d" data-pivot="22 -40">${sol(tub([[22, -50], [26, -26], [30, -6]], 12, 10), "beix", 3)}${peu(32, "blanc", 18, 7)}</g>
  <g data-part="cap" data-pivot="26 -78">
    ${sol(tub([[30, -110], [22, -150], [18, -188]], 17, 13), "beix", 3)}${pla(tub([[30, -114], [23, -150], [20, -182]], 7, 6), K.rosa[1], 0.7)}
    ${sol(tub([[44, -112], [50, -152], [60, -188]], 18, 14), "beix", 3)}${pla(tub([[45, -116], [51, -152], [59, -182]], 8, 7), K.rosa[1])}
    ${sol(forma([[14, -96], [22, -114], [44, -118], [62, -110], [72, -94], [70, -80], [56, -72], [34, -72], [18, -82]]), "beix", 6)}
    ${sol(forma([[50, -92], [68, -92], [74, -80], [62, -72], [46, -78]]), "blanc", 2)}
    ${cara({e1: [42, -100], e2: [58, -100], r: 7.5, nas: [70, -91], nasC: "rosa", nasR: [4, 3], boca: [64, -80]})}
    ${[[[74, -86], [92, -90]], [[74, -82], [92, -80]]].map((p) => fil(p, 1.8, TINTA, 0.55)).join("")}
  </g>`;

const ocell = () => `
  <g data-part="cua" data-pivot="-26 -54">${sol(forma([[-24, -62], [-56, -78, 0], [-60, -66], [-72, -54, 0], [-60, -48], [-60, -38, 0], [-26, -46]]), "blau", 3)}</g>
  <g data-part="pota-e" data-pivot="-6 -26">${pla(tub([[-6, -36], [-8, -16], [-6, -3]], 4, 3), K.mandarina[2])}${[[4, -1], [2, -6], [-12, -1]].map((t) => fil([[-6, -2], t], 2.4, K.mandarina[2])).join("")}</g>
  <g data-part="pota-d" data-pivot="8 -26">${pla(tub([[8, -36], [8, -16], [10, -3]], 4, 3), K.mandarina[1])}${[[20, -1], [18, -6], [4, -1]].map((t) => fil([[10, -2], t], 2.4, K.mandarina[1])).join("")}</g>
  <g>
    ${sol(forma([[26, -70], [10, -82], [-14, -76], [-34, -60], [-30, -44], [-10, -32], [14, -34], [28, -48]]), "cian", 6)}
    ${sol(forma([[26, -58], [14, -38], [-6, -34], [4, -50]]), "sol", 3)}
  </g>
  <g data-part="ala" data-pivot="-4 -62">
    ${sol(forma([[-2, -66], [-22, -82], [-48, -86, 0], [-42, -76], [-54, -70, 0], [-42, -64], [-48, -54, 0], [-30, -54], [-8, -54]]), "blau", 4)}
    ${fil([[-10, -62], [-40, -76]], 2.2, K.blau[0], 0.7)}${fil([[-12, -58], [-40, -64]], 2.2, K.blau[0], 0.7)}
  </g>
  <g data-part="cap" data-pivot="16 -72">
    ${sol(tub([[18, -100], [12, -116], [4, -124]], 6, 3), "coral", 1)}${sol(tub([[24, -102], [24, -120], [18, -130]], 6, 3), "coral", 1)}
    ${sol(forma([[6, -84], [14, -100], [32, -106], [46, -98], [50, -84], [40, -72], [22, -70], [10, -74]]), "cian", 5)}
    ${ull(34, -92, 8, 9)}
    <g class="boca boca-neutre">${sol(forma([[46, -94], [70, -88, 0], [46, -82]]), "sol", 2)}</g>
    <g class="boca boca-content">${sol(forma([[46, -94], [70, -88, 0], [46, -82]]), "sol", 2)}</g>
    <g class="boca boca-trist">${sol(forma([[46, -94], [68, -84, 0], [46, -82]]), "sol", 2)}${fil([[28, -104], [40, -100]], 2.6)}</g>
    <g class="boca boca-sorpres">${sol(forma([[46, -96], [68, -96, 0], [50, -90]]), "sol", 2)}${sol(forma([[48, -84], [66, -78, 0], [46, -80]]), "mandarina", 1)}${fil([[28, -102], [34, -106], [40, -103]], 2.4)}</g>
  </g>`;

const PEIX_COS = forma([[60, -46], [52, -64], [28, -76], [-6, -76], [-34, -62], [-46, -48, 0], [-34, -34], [-6, -20], [28, -18], [52, -30]]);
const peix = () => `
  <g data-part="cua" data-pivot="-42 -46">${sol(forma([[-40, -48], [-62, -68], [-86, -80, 0], [-76, -56], [-82, -46], [-76, -36], [-86, -12, 0], [-62, -26]]), "sol", 4)}
    ${[[-76, -70], [-78, -46], [-76, -22]].map((t) => fil([[-48, -46], t], 2.2, K.sol[2], 0.7)).join("")}</g>
  <g>
    ${sol(forma([[-14, -74], [-2, -98, 0], [20, -92], [32, -76]]), "coral", 3)}${sol(forma([[0, -20], [10, -4, 0], [22, -20]]), "coral", 2)}
    ${sol(PEIX_COS, "mandarina", 7)}
    ${dins(PEIX_COS, pla(forma([[14, -80], [20, -48], [14, -16], [2, -16], [8, -48], [2, -80]]), "#fff", 0.92) + pla(forma([[-14, -76], [-9, -48], [-14, -20], [-24, -24], [-20, -48], [-24, -72]]), "#fff", 0.92))}
    ${fil([[30, -64], [24, -46], [30, -28]], 2.6, K.mandarina[2], 0.8)}
  </g>
  <g data-part="ala" data-pivot="10 -38">${sol(forma([[14, -42], [-2, -30], [-16, -24, 0], [-6, -40]]), "coral", 2)}</g>
  <g data-part="cap" data-pivot="24 -46">${ull(40, -54, 10, 11)}${bocas(48, -40, 11, [40, -54], [40, -54], 5)}</g>`;

// people: real proportions (egg head with jaw, ear, neck, tapered arms with hands, legs with knees and shoes)
const persona = (o) => {
  const cuixa = o.llarg ? -30 : o.cuixa ?? -66;
  const genoll = Math.round((cuixa - 12) / 2);
  const cama = (x, part) => `<g data-part="${part}" data-pivot="${x} ${cuixa}">` +
    `<g data-part="${part}-baix" data-pivot="${x + 1} ${genoll}">${sol(tub([[x + 1, genoll], [x, -12]], 12.5, 11), o.cames ?? o.pell, 3, false)}` +
    `${sol(forma([[x - 9, -14], [x + 6, -16], [x + 18, -8], [x + 17, 0], [x - 10, 0]]), o.sabata, 2)}</g>${sol(tub([[x, cuixa], [x + 1, genoll]], 14, 12.5), o.cames ?? o.pell, 3, false)}</g>`;
  const ma = (x) => sol(forma([[x - 6, -92], [x + 5, -92], [x + 7, -82], [x + 1, -76], [x - 7, -80]]), o.pell, 2);
  const potaE = cama(-12, "pota-e"), potaD = cama(12, "pota-d");
  const cap = forma([[2, -222], [28, -214], [40, -190], [38, -168], [24, -150], [4, -144], [-16, -148], [-30, -164], [-38, -188], [-28, -212]]);
  return `${potaE}${o.llarg ? potaD : ""}
  <g data-part="braç-e" data-pivot="-20 -128"><g data-part="braç-e-baix" data-pivot="-30 -112">${sol(tub([[-30, -112], [-37, -92]], 12, 10), o.maniga ?? o.pell, 3)}${ma(-37)}</g>${sol(tub([[-22, -130], [-30, -112]], 14, 12), o.maniga ?? o.pell, 3)}</g>
  <g>${cil(-7, -150, 14, 20, o.pell, 5)}${o.cos}</g>${o.llarg ? "" : potaD}
  <g data-part="braç-d" data-pivot="20 -128"><g data-part="braç-d-baix" data-pivot="30 -112">${o.ma ?? ""}${sol(tub([[30, -112], [37, -92]], 12, 10), o.maniga ?? o.pell, 3)}${ma(37)}</g>${sol(tub([[22, -130], [30, -112]], 14, 12), o.maniga ?? o.pell, 3)}</g>
  <g data-part="cap" data-pivot="0 -140">${o.darrere ?? ""}
    ${sol(cap, o.pell, 6)}${sol(forma([[-40, -186], [-32, -190], [-30, -170], [-38, -168]]), o.pell, 2)}${o.davant ?? ""}
    ${ull(-1, -182, 8, 10)}${ull(21, -182, 7.5, 9.5)}${fil([[12, -178], [16, -171], [11, -168]], 2.6, K[o.pell][2])}
    ${bocas(3, -159, 14, [-1, -182], [21, -182], 6)}${o.barret ?? ""}</g>`;
};
const VESTIT_CURT = forma([[-20, -136], [20, -136], [30, -120], [40, -84], [46, -64], [0, -58], [-46, -64], [-40, -84], [-30, -120]]);
const VESTIT_LLARG = forma([[-20, -136], [20, -136], [30, -116], [42, -70], [56, -24], [0, -16], [-56, -24], [-42, -70], [-30, -116]]);
/** Seeded, varied dots/stars on a garment (never a stamped grid). */
const motiu = (d, n, seed, fn) => dins(d, Array.from({ length: n }, (_, i) => fn(-44 + 88 * rnd(seed + i), -130 + 120 * rnd(seed + i * 7), 0.6 + 0.8 * rnd(seed + i * 3))).join(""));

const nena = () => persona({
  pell: "pell3", sabata: "coral", maniga: "pell3",
  cos: sol(VESTIT_CURT, "cian", 6) + pla(rr(-40, -78, 80, 8, 4), K.cian[2], 0.6) +
    motiu(VESTIT_CURT, 9, 11, (x, y, s) => pla(ell(x, y, 3.6 * s, 3.6 * s), "#fff", 0.85)),
  darrere: bol(-40, -176, 17, 19, "cabell") + bol(44, -176, 17, 19, "cabell"),
  davant: sol("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z", "cabell", 4) +
    bol(-42, -196, 9, 8, "coral") + bol(46, -196, 9, 8, "coral"),
});
const nen = () => persona({
  pell: "pell1", sabata: "mandarina", cuixa: -60, maniga: "coral",
  cos: sol("M -22 -134 C -28 -112 -30 -92 -30 -78 L 30 -78 C 30 -92 28 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "coral", 6) +
    pla(rr(-30, -112, 60, 8, 4), K.blanc[1], 0.85) + sol("M -31 -82 L 31 -82 L 33 -56 L 4 -56 L 0 -68 L -4 -56 L -33 -56 Z", "blau", 4),
  davant: sol("M -37 -182 C -44 -222 -2 -232 18 -224 C 42 -224 48 -200 41 -182 C 34 -196 20 -200 8 -196 C -6 -204 -24 -200 -37 -182 Z", "pelRoig", 4) +
    bol(-30, -206, 10, 10, "pelRoig") + bol(34, -208, 10, 10, "pelRoig") + bol(4, -224, 9, 8, "pelRoig"),
});
const princesa = () => persona({
  pell: "pell2", sabata: "rosa", llarg: true, maniga: "rosa",
  cos: sol(VESTIT_LLARG, "rosa", 7) + dins(VESTIT_LLARG, pla("M -60 -34 Q 0 -22 60 -34 L 60 -10 L -60 -10 Z", K.rosa[2], 0.6)) +
    bol(0, -114, 7, 7, "sol") + motiu(VESTIT_LLARG, 6, 23, (x, y, s) => bol(x, y + 40, 4.5 * s, 4.5 * s, "violeta", 1)),
  darrere: sol("M -38 -190 C -54 -160 -56 -140 -48 -128 C -24 -132 28 -132 52 -128 C 60 -140 58 -160 42 -190 Z", "negre", 4),
  davant: sol("M -37 -186 C -36 -226 40 -228 41 -186 C 28 -204 10 -208 -2 -200 C -14 -208 -28 -202 -37 -186 Z", "negre", 4),
  barret: sol("M -20 -212 L -16 -238 L -5 -222 L 3 -244 L 11 -222 L 22 -238 L 24 -212 Q 2 -206 -20 -212 Z", "sol", 3) +
    bol(3, -217, 4.5, 4.5, "coral") + bol(-16, -238, 3, 3, "cian") + bol(22, -238, 3, 3, "cian"),
});
const cavaller = () => persona({
  pell: "pell2", sabata: "marroFosc", cames: "grisFosc", maniga: "gris",
  cos: sol(VESTIT_CURT, "gris", 6) + sol("M -16 -132 L 16 -132 L 26 -62 L -26 -62 Z", "coral", 4) +
    sol("M -6 -116 L 6 -116 L 6 -104 L 18 -104 L 18 -92 L 6 -92 L 6 -78 L -6 -78 L -6 -92 L -18 -92 L -18 -104 L -6 -104 Z", "sol", 2) +
    [[-34, -70], [34, -70], [-30, -120], [30, -120]].map(([x, y]) => pla(ell(x, y, 2.5, 2.5), K.gris[0])).join(""),
  ma: sol("M 33 -90 L 37 -158 Q 41 -168 45 -158 L 47 -90 Z", "boira", 2) + bol(40, -92, 14, 4.5, "sol"),
  davant: sol("M -40 -180 C -42 -232 46 -232 44 -180 L 44 -166 L 32 -168 C 32 -184 30 -198 26 -200 L -22 -200 C -28 -196 -28 -184 -28 -168 L -40 -166 Z", "gris", 5),
  barret: sol("M 0 -214 C -8 -246 18 -260 36 -250 C 22 -246 14 -236 10 -214 Z", "coral", 3),
});
const bruixa = () => persona({
  pell: "pell4", sabata: "negre", llarg: true, maniga: "violetaFosc",
  cos: sol(VESTIT_LLARG, "violetaFosc", 7) + motiu(VESTIT_LLARG, 6, 41, (x, y, s) => sol(pua(x, y + 40, 10 * s, 5 * s), "sol", 1.5)),
  ma: sol("M 26 -40 L 48 -170 L 56 -168 L 34 -38 Z", "marro", 2) + sol("M 20 -42 L 40 -42 Q 46 -12 42 -6 L 14 -6 Q 12 -14 20 -42 Z", "sol", 3),
  darrere: sol("M -40 -188 C -56 -164 -54 -144 -46 -134 C -24 -138 28 -138 50 -134 C 58 -144 60 -164 44 -188 Z", "mandarina", 4),
  davant: sol("M -37 -188 C -30 -206 34 -206 41 -188 C 24 -196 -20 -196 -37 -188 Z", "mandarina", 3),
  barret: sol("M -60 -196 Q 2 -216 64 -196 Q 4 -184 -60 -196 Z", "violetaFosc", 4) +
    sol("M -28 -202 C -20 -242 2 -270 40 -290 C 24 -264 24 -236 34 -204 Q 2 -210 -28 -202 Z", "violetaFosc", 5) +
    sol(rr(-24, -214, 52, 9, 4), "sol", 2) + sol(pua(8, -238, 12, 6), "sol", 1.5),
});

// ── creatures the tales name often but the catalogue has no id for (22 % of «Món vectorial» pages showed them as
// emoji next to drawn characters): drawn on the same rigs, used in this style instead of the sticker. Keys are the
// words of the script's `extres` (lower case). ──
const corona = (y, c = "sol") => sol(`M -24 ${y} L -22 ${y - 24} L -11 ${y - 12} L 0 ${y - 30} L 11 ${y - 12} L 24 ${y - 26} L 28 ${y} Q 2 ${y + 6} -24 ${y} Z`, c, 3) +
  bol(2, y - 5, 4.5, 4.5, "coral") + bol(-14, y - 6, 3, 3, "cian") + bol(18, y - 6, 3, 3, "cian");
const ERMINI = (y) => pla(rr(-50, y, 100, 12, 6), K.blanc[1]) + [-36, -14, 8, 30].map((x) => pla(ell(x, y + 6, 2.2, 3), TINTA, 0.8)).join("");
const rei = () => persona({
  pell: "pell2", sabata: "marroFosc", llarg: true, maniga: "coral",
  cos: sol(VESTIT_LLARG, "coral", 7) + dins(VESTIT_LLARG, ERMINI(-30) + pla(rr(-6, -134, 12, 110, 4), K.blanc[1], 0.9)) +
    bol(0, -112, 5, 5, "sol") + bol(0, -92, 5, 5, "sol"),
  darrere: sol("M -38 -190 C -46 -170 -44 -156 -36 -150 L -30 -168 Z", "gris", 3),
  davant: sol("M -36 -186 C -34 -214 38 -216 40 -186 C 24 -198 -20 -198 -36 -186 Z", "gris", 3) +
    sol("M -22 -170 C -24 -140 -6 -124 8 -122 C 24 -124 38 -140 36 -170 C 26 -158 -12 -158 -22 -170 Z", "gris", 4) +
    sol("M -6 -166 C 2 -172 14 -172 22 -166 C 14 -162 2 -162 -6 -166 Z", "grisFosc", 1),
  barret: corona(-208),
});
const reina = () => persona({
  pell: "pell1", sabata: "violeta", llarg: true, maniga: "violeta",
  cos: sol(VESTIT_LLARG, "violeta", 7) + dins(VESTIT_LLARG, ERMINI(-30)) + sol("M -20 -136 L 20 -136 L 12 -112 L -12 -112 Z", "sol", 2) +
    motiu(VESTIT_LLARG, 5, 61, (x, y, s) => bol(x, y + 40, 4 * s, 4 * s, "sol", 1)),
  darrere: sol("M -40 -190 C -58 -160 -58 -136 -48 -124 C -24 -128 28 -128 52 -124 C 62 -136 60 -160 44 -190 Z", "marroFosc", 4),
  davant: sol("M -37 -186 C -36 -226 40 -228 41 -186 C 28 -202 10 -206 -2 -198 C -14 -206 -28 -200 -37 -186 Z", "marroFosc", 4),
  barret: corona(-210),
});
const princep = () => persona({
  pell: "pell2", sabata: "marroFosc", cames: "blau", maniga: "blau", cuixa: -60,
  cos: sol("M -22 -134 C -30 -112 -34 -86 -36 -62 L 36 -62 C 34 -86 30 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "blau", 6) +
    sol("M -26 -132 L -18 -136 L 34 -74 L 26 -68 Z", "sol", 2) + pla(rr(-34, -76, 68, 8, 4), K.blau[2], 0.7),
  davant: sol("M -37 -184 C -42 -222 40 -226 42 -184 C 30 -198 12 -202 0 -196 C -14 -202 -28 -198 -37 -184 Z", "ros", 4),
  barret: sol("M -24 -206 L -20 -222 L -8 -212 L 2 -226 L 12 -212 L 24 -222 L 26 -206 Q 2 -200 -24 -206 Z", "sol", 3) + bol(2, -210, 3.5, 3.5, "coral"),
});
const dona = () => persona({
  pell: "pell3", sabata: "marroFosc", llarg: true, maniga: "menta",
  cos: sol(VESTIT_LLARG, "menta", 7) + dins(VESTIT_LLARG, sol("M -26 -100 L 26 -100 L 32 -24 L -32 -24 Z", "blanc", 3)) +
    pla(rr(-30, -104, 60, 8, 4), K.menta[2], 0.8),
  darrere: bol(-30, -214, 16, 15, "negre"),
  davant: sol("M -37 -184 C -36 -226 40 -228 41 -184 C 28 -200 10 -204 -2 -196 C -14 -204 -28 -198 -37 -184 Z", "negre", 4),
});
const home = () => persona({
  pell: "pell2", sabata: "marroFosc", cames: "blau", maniga: "mandarina", cuixa: -60,
  cos: sol("M -22 -134 C -28 -112 -30 -92 -30 -76 L 30 -76 C 30 -92 28 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "mandarina", 6) +
    sol("M -31 -80 L 31 -80 L 33 -56 L 4 -56 L 0 -66 L -4 -56 L -33 -56 Z", "blau", 4) + bol(0, -116, 3, 3, "blanc") + bol(0, -100, 3, 3, "blanc"),
  davant: sol("M -38 -180 C -44 -218 -4 -226 16 -220 C 40 -220 46 -200 40 -180 C 30 -194 12 -198 0 -194 C -14 -198 -28 -194 -38 -180 Z", "cabell", 4) +
    sol("M -4 -166 C 4 -173 18 -173 26 -166 C 18 -161 4 -161 -4 -166 Z", "cabell", 1),
});
const avia = () => persona({
  pell: "pell1", sabata: "violetaFosc", llarg: true, maniga: "lavanda",
  cos: sol(VESTIT_LLARG, "lavanda", 7) + sol("M -30 -132 C -40 -112 -42 -96 -36 -88 L 36 -88 C 42 -96 40 -112 30 -132 C 12 -122 -12 -122 -30 -132 Z", "rosa", 4) +
    motiu(VESTIT_LLARG, 6, 77, (x, y, s) => pla(ell(x, y + 40, 3.2 * s, 3.2 * s), "#fff", 0.8)),
  darrere: bol(-28, -214, 16, 15, "blanc"),
  davant: sol("M -37 -184 C -36 -226 40 -228 41 -184 C 28 -200 10 -204 -2 -196 C -14 -204 -28 -198 -37 -184 Z", "blanc", 4),
  barret: `<circle cx="-1" cy="-182" r="11" fill="none" stroke="${K.violetaFosc[2]}" stroke-width="2.6"/>` +
    `<circle cx="21" cy="-182" r="10" fill="none" stroke="${K.violetaFosc[2]}" stroke-width="2.6"/>` + fil([[10, -183], [12, -184]], 2.4, K.violetaFosc[2]),
});

const guineu = () => `
  <g data-part="cua" data-pivot="-46 -66">
    ${sol(forma([[-46, -74], [-70, -96], [-104, -110], [-128, -104], [-118, -84], [-92, -70], [-62, -58]]), "mandarina", 5)}
    ${dins(forma([[-46, -74], [-70, -96], [-104, -110], [-128, -104], [-118, -84], [-92, -70], [-62, -58]]), pla(ell(-122, -98, 20, 16), K.blanc[1]))}
  </g>
  <g transform="translate(-8 0)">${pota("pota-e2", "-30 -66", [[-30, -66], [-42, -42]], [[-42, -42], [-32, -18], [-36, -4]], "marroFosc", 18, 9)}${pota("pota-d2", "30 -62", [[30, -62], [31, -34]], [[31, -34], [32, -4]], "marroFosc", 11, 9, 15)}</g>
  <g data-part="pota-e" data-pivot="-28 -48"><g data-part="pota-e-baix" data-pivot="-30 -46">${sol(tub([[-30, -46], [-36, -24], [-26, -4]], 12, 9), "marroFosc", 3)}${peu(-24, "negre", 17, 8)}</g>
    ${sol(forma([[-54, -76], [-24, -78], [-14, -56], [-26, -38], [-48, -44]]), "mandarina", 5)}</g>
  <g>
    ${sol(forma([[46, -78], [30, -94], [0, -88], [-30, -90], [-56, -80], [-60, -62], [-44, -50], [-10, -48], [26, -50], [44, -62]]), "mandarina", 7)}
    ${sol(forma([[48, -70], [40, -52], [22, -48], [10, -56], [30, -66]]), "blanc", 2)}
  </g>
  ${pota("pota-d", "28 -50", [[38, -64], [39, -34]], [[39, -34], [42, -4]], "marroFosc", 13, 10)}
  <g data-part="cap" data-pivot="38 -84">
    ${sol(forma([[40, -112], [36, -156, 0], [62, -124]]), "mandarina", 3)}${pla(forma([[40, -140], [37, -156, 0], [46, -136]]), K.negre[1])}
    ${sol(forma([[62, -126], [82, -160, 0], [86, -116]]), "mandarina", 3)}${pla(forma([[74, -142], [82, -160, 0], [84, -138]]), K.negre[1])}
    ${sol(forma([[34, -98], [42, -120], [64, -128], [84, -122], [100, -108], [122, -98], [128, -90], [116, -82], [88, -78], [62, -76], [44, -82]]), "mandarina", 6)}
    ${sol(forma([[84, -96], [108, -94], [128, -90], [116, -82], [88, -80], [70, -84]]), "blanc", 2)}
    ${cara({e1: [66, -108], e2: [86, -108], r: 7, nas: [128, -92], nasR: [5, 4], boca: [112, -84]})}
  </g>`;

const gall = () => `
  <g data-part="cua" data-pivot="-30 -72">
    ${sol(tub([[-30, -76], [-52, -108], [-50, -138], [-34, -150]], 16, 6), "verdFosc", 2)}
    ${sol(tub([[-32, -72], [-62, -96], [-72, -126], [-62, -144]], 14, 5), "violetaFosc", 2)}
    ${sol(tub([[-34, -66], [-70, -80], [-88, -104], [-86, -124]], 12, 4), "verdFosc", 2)}
  </g>
  <g data-part="pota-e" data-pivot="-8 -36">${pla(tub([[-8, -46], [-10, -20], [-8, -3]], 6, 4), K.sol[2])}${[[6, -1], [2, -8], [-18, -1]].map((t) => fil([[-8, -2], t], 3, K.sol[2])).join("")}</g>
  <g data-part="pota-d" data-pivot="10 -36">${pla(tub([[10, -46], [10, -20], [12, -3]], 6, 4), K.sol[1])}${[[26, -1], [22, -8], [4, -1]].map((t) => fil([[12, -2], t], 3, K.sol[1])).join("")}</g>
  <g>
    ${sol(forma([[34, -96], [16, -106], [-14, -98], [-38, -78], [-34, -56], [-10, -42], [18, -44], [36, -62]]), "mandarina", 7)}
    ${sol(forma([[36, -84], [28, -58], [10, -46], [4, -62], [20, -82]]), "coral", 3)}
  </g>
  <g data-part="ala" data-pivot="-4 -80">
    ${sol(forma([[2, -86], [-20, -96], [-44, -94, 0], [-38, -84], [-48, -74, 0], [-34, -70], [-40, -60, 0], [-20, -62], [0, -66]]), "teula", 4)}
  </g>
  <g data-part="cap" data-pivot="22 -98">
    ${sol(forma([[14, -126], [18, -142, 0], [26, -132], [32, -146, 0], [38, -132], [46, -142, 0], [48, -124], [30, -118]]), "coral", 2)}
    ${sol(forma([[12, -104], [18, -122], [36, -128], [50, -120], [54, -104], [44, -92], [26, -90], [14, -94]]), "mandarina", 5)}
    ${sol(forma([[46, -98], [54, -96], [56, -80], [48, -74], [42, -86]]), "coral", 2)}
    ${ull(38, -112, 7, 8)}
    <g class="boca boca-neutre">${sol(forma([[50, -114], [72, -106, 0], [50, -100]]), "sol", 2)}</g>
    <g class="boca boca-content">${sol(forma([[50, -114], [72, -106, 0], [50, -100]]), "sol", 2)}</g>
    <g class="boca boca-trist">${sol(forma([[50, -114], [70, -102, 0], [50, -100]]), "sol", 2)}${fil([[32, -124], [44, -120]], 2.6)}</g>
    <g class="boca boca-sorpres">${sol(forma([[50, -116], [70, -116, 0], [54, -110]]), "sol", 2)}${sol(forma([[52, -104], [68, -98, 0], [50, -100]]), "mandarina", 1)}${fil([[32, -122], [38, -126], [44, -123]], 2.4)}</g>
  </g>`;

const GRANOTA_COS = forma([[40, -66], [22, -80], [-12, -78], [-40, -60], [-48, -34], [-34, -14], [4, -10], [36, -22], [48, -42]]);
const granota = () => `
  <g data-part="pota-e" data-pivot="-30 -30">
    ${sol(forma([[-50, -50], [-22, -58], [-8, -36], [-14, -14], [-40, -10], [-56, -26]]), "verd", 5)}
    ${sol(forma([[-36, -12], [10, -12], [26, -6], [30, 0], [-38, 0]]), "verdFosc", 3)}
  </g>
  <g>
    ${sol(GRANOTA_COS, "verd", 7)}
    ${dins(GRANOTA_COS, sol(forma([[46, -40], [34, -18], [4, -12], [-10, -26], [18, -38]]), "verdClar", 2) +
      [[-20, -62, 6], [-32, -44, 4.5], [-4, -70, 4]].map(([x, y, r]) => pla(ell(x, y, r, r * 0.8), K.verd[2], 0.7)).join(""))}
  </g>
  <g data-part="pota-d" data-pivot="30 -30">${sol(tub([[30, -34], [34, -16], [36, -4]], 11, 8), "verd", 3)}${peu(40, "verdFosc", 22, 7)}</g>
  <g data-part="cap" data-pivot="30 -60">
    ${sol(forma([[18, -66], [26, -84], [52, -90], [80, -84], [90, -66], [80, -52], [52, -48], [28, -52]]), "verd", 6)}
    ${bol(42, -90, 13, 12, "verd", 3)}${bol(70, -92, 12, 11, "verd", 3)}
    ${ull(43, -92, 7.5, 8)}${ull(70, -94, 6.5, 7.5)}
    ${bocas(56, -64, 30, [43, -92], [70, -94], 6)}
    ${pla(ell(86, -74, 1.8, 1.4), TINTA, 0.6)}
  </g>`;

const CLOSCA = forma([[-60, -30], [-54, -66], [-26, -92], [14, -94], [46, -74], [58, -32]]);
const tortuga = () => `
  <g data-part="cua" data-pivot="-56 -26">${sol(forma([[-56, -30], [-78, -24, 0], [-56, -18]]), "verd", 2)}</g>
  <g transform="translate(-6 0)">${pota("pota-e2", "-34 -30", [[-34, -30], [-38, -16]], [[-38, -16], [-38, -2]], "verdFosc", 18, 15, 20)}${pota("pota-d2", "30 -30", [[30, -30], [32, -16]], [[32, -16], [34, -2]], "verdFosc", 18, 15, 20)}</g>
  <g data-part="pota-e" data-pivot="-26 -30"><g data-part="pota-e-baix" data-pivot="-28 -18">${sol(tub([[-28, -18], [-30, -2]], 18, 16), "verd", 3)}${peu(-28, "verd", 22, 7)}</g>${sol(tub([[-26, -32], [-28, -18]], 20, 18), "verd", 3)}</g>
  <g>
    ${sol(CLOSCA, "marro", 8)}
    ${dins(CLOSCA, [[-30, -60, 18, 14], [6, -70, 20, 15], [38, -54, 14, 12], [-8, -40, 16, 10]].map(([x, y, rx, ry]) => sol(forma([[x - rx, y], [x - rx * 0.5, y - ry], [x + rx * 0.5, y - ry], [x + rx, y], [x + rx * 0.5, y + ry], [x - rx * 0.5, y + ry]]), "marroFosc", 2)).join(""))}
    ${sol(forma([[-64, -30], [62, -30], [58, -20], [-60, -20]]), "beix", 2)}
  </g>
  ${pota("pota-d", "34 -30", [[36, -32], [38, -18]], [[38, -18], [40, -2]], "verd", 20, 16, 22)}
  <g data-part="cap" data-pivot="54 -40">
    ${sol(tub([[50, -34], [66, -46], [76, -58]], 18, 16), "verd", 3)}
    ${sol(forma([[64, -58], [74, -74], [96, -76], [110, -64], [108, -48], [92, -42], [72, -46]]), "verd", 5)}
    ${cara({e1: [86, -64], e2: [100, -64], r: 6.5, nas: [109, -58], nasC: "verdFosc", nasR: [2.5, 2], boca: [100, -50]})}
  </g>`;

// ── more creatures the tales name often (cavall, bou, ós, lleó, insects, a farmer, a fairy…) and static scenery
// (arbre, llit, finestra…) that the engine places behind the cast. Same anatomy tools and palette as above. ──
/** A long leg ending in a rounded hoof (horse, cow, deer, donkey); `extra` paints over it (a haunch). */
const potaU = (part, piv, dalt, baix, c, w0, w1, u = "negre", extra = "") => `<g data-part="${part}" data-pivot="${piv}">` +
  `<g data-part="${part}-baix" data-pivot="${f2(baix[0])}">${sol(tub(baix, (w0 + w1) / 2, w1), c, 3)}${sol(rr(baix.at(-1)[0] - w1 * 0.72, -11, w1 * 1.44, 11, 3.5), u, 2)}</g>` +
  `${sol(tub(dalt, w0, (w0 + w1) / 2), c, 3)}${extra}</g>`;

const EQUI_COS = forma([[64, -146], [44, -164], [4, -158], [-40, -162], [-74, -150], [-84, -124], [-66, -102], [-20, -100], [30, -102], [58, -118]]);
/** Horse-like body (cavall, ase, cérvol): long legs with hooves, neck and head on the `cap` part. */
const equi = (o) => `
  <g data-part="cua" data-pivot="-76 -142">${o.cua}</g>
  <g transform="translate(-12 0)">${potaU("pota-e2", "-50 -112", [[-50, -112], [-60, -66]], [[-60, -66], [-50, -34], [-53, -8]], o.cf, 24, 11, o.u)}${potaU("pota-d2", "40 -112", [[40, -112], [38, -62]], [[38, -62], [41, -8]], o.cf, 18, 11, o.u)}</g>
  ${potaU("pota-e", "-48 -110", [[-48, -110], [-60, -64]], [[-60, -64], [-48, -32], [-51, -8]], o.c, 26, 12, o.u,
    sol(forma([[-86, -150], [-48, -158], [-28, -128], [-38, -96], [-66, -94], [-86, -114]]), o.c, 6))}
  <g>${sol(EQUI_COS, o.c, 10)}${dins(EQUI_COS, (o.taques ?? "") + pla(forma([[60, -120], [30, -104], [-20, -102], [-64, -104], [-30, -96], [30, -96]]), K[o.c][2], 0.45))}</g>
  ${potaU("pota-d", "42 -110", [[44, -118], [44, -64]], [[44, -64], [46, -8]], o.c, 22, 12, o.u)}
  <g data-part="cap" data-pivot="50 -140">
    ${o.crin ? sol(tub([[26, -150], [42, -184], [58, -212], [74, -232]], 18, 10), o.crin, 3) : ""}
    ${sol(tub([[42, -126], [56, -168], [72, -200]], o.coll ?? 44, 30), o.c, 6)}
    ${o.orelles}
    ${sol(forma([[58, -214], [74, -234], [98, -232], [116, -216], [138, -198], [148, -182], [142, -166], [120, -164], [98, -174], [76, -182], [60, -196]]), o.c, 7)}
    ${sol(forma([[120, -202], [142, -194], [150, -180], [144, -166], [122, -164], [112, -180]]), o.musell, 3)}
    ${o.crin ? sol(forma([[66, -224], [84, -240], [96, -230], [86, -218]]), o.crin, 2) : ""}${o.banyes ?? ""}
    ${cara({e1: [94, -208], e2: [110, -208], r: 7, nas: [144, -182], nasC: o.cf, nasR: [3.2, 2.6], boca: [134, -172]})}
  </g>`;
const cavall = () => equi({c: "marro", cf: "marroFosc", u: "negre", musell: "beix", crin: "cabell",
  cua: sol(forma([[-74, -150], [-100, -138], [-118, -100], [-120, -58], [-108, -50, 0], [-100, -82], [-84, -120]]), "cabell", 5),
  orelles: sol(forma([[70, -226], [72, -256, 0], [88, -230]]), "marro", 2) + sol(forma([[84, -230], [92, -258, 0], [100, -228]]), "marroFosc", 2),
  taques: pla(forma([[40, -170], [70, -150], [66, -110], [46, -126]]), K.marro[0], 0.25)});
const ase = () => equi({c: "gris", cf: "grisFosc", u: "negre", musell: "blanc", crin: "grisFosc", coll: 48,
  cua: sol(tub([[-74, -146], [-94, -124], [-100, -92]], 7, 5), "gris", 2) + sol(forma([[-104, -102], [-92, -98], [-90, -70, 0], [-110, -74]]), "grisFosc", 2),
  orelles: sol(tub([[70, -222], [64, -260], [62, -292]], 16, 8), "gris", 3) + pla(tub([[70, -228], [65, -260], [63, -286]], 6, 4), K.rosa[1], 0.6) +
    sol(tub([[84, -226], [94, -264], [100, -294]], 16, 8), "grisFosc", 3),
  taques: pla(forma([[44, -102], [20, -98], [-30, -98], [-50, -110], [0, -112]]), K.blanc[1], 0.7)});
const BANYA = (x, y, s) => sol(tub([[x, y], [x - 6 * s, y - 30], [x - 2 * s, y - 56], [x + 10 * s, y - 76]], 9, 5), "beix", 2) +
  sol(tub([[x - 5 * s, y - 28], [x + 14 * s, y - 42]], 7, 4), "beix", 1.5) + sol(tub([[x - 3 * s, y - 52], [x - 20 * s, y - 70]], 6, 4), "beix", 1.5);
const cervol = () => equi({c: "mandarina", cf: "teula", u: "marroFosc", musell: "beix", coll: 40,
  cua: sol(forma([[-74, -156], [-92, -170, 0], [-88, -148]]), "mandarina", 2) + pla(forma([[-80, -152], [-92, -170, 0], [-90, -152]]), K.blanc[1]),
  orelles: sol(forma([[66, -222], [44, -248, 0], [76, -232]]), "mandarina", 2) + sol(forma([[92, -230], [112, -252, 0], [102, -226]]), "teula", 2),
  banyes: BANYA(78, -232, 1) + BANYA(92, -234, -1),
  taques: [[-40, -150], [-20, -144], [-58, -138], [0, -150], [-30, -132], [16, -140]].map(([x, y], i) => pla(ell(x, y, 4.5 - (i % 2), 3.5), "#fff", 0.75)).join("") +
    pla(forma([[60, -150], [64, -118], [50, -104], [38, -126]]), K.blanc[1], 0.8)});

/** Cattle (bou, vaca): a deep body on short legs, a big head held low with a pale muzzle, horns and side ears. */
const BOVI_COS = forma([[62, -128], [42, -150], [0, -146], [-44, -150], [-80, -138], [-88, -108], [-70, -84], [-20, -80], [30, -82], [58, -98]]);
const bovi = (vaca) => {
  const c = vaca ? "blanc" : "marro", cf = vaca ? "boira" : "marroFosc";
  return `
  <g data-part="cua" data-pivot="-80 -132"><g data-part="cua-punta" data-pivot="-96 -80">${sol(forma([[-100, -84], [-90, -82], [-88, -56, 0], [-104, -60]]), vaca ? "negre" : "cabell", 2)}</g>${sol(tub([[-80, -134], [-94, -112], [-96, -80]], 7, 5), c, 2)}</g>
  <g transform="translate(-10 0)">${potaU("pota-e2", "-54 -94", [[-54, -94], [-62, -54]], [[-62, -54], [-54, -8]], cf, 26, 15)}${potaU("pota-d2", "40 -92", [[40, -92], [40, -50]], [[40, -50], [42, -8]], cf, 22, 15)}</g>
  ${potaU("pota-e", "-52 -92", [[-52, -92], [-62, -52]], [[-62, -52], [-52, -8]], c, 28, 16, "negre",
    sol(forma([[-90, -136], [-50, -142], [-30, -112], [-40, -82], [-70, -80], [-90, -100]]), c, 6))}
  <g>${sol(BOVI_COS, c, 10)}${dins(BOVI_COS, vaca
    ? [[-30, -130, 22, 15], [-70, -104, 16, 18], [20, -120, 14, 11], [-10, -96, 12, 8]].map(([x, y, rx, ry], i) => pla(forma([[x - rx, y], [x - rx * 0.4, y - ry], [x + rx * 0.6, y - ry * 0.8], [x + rx, y + ry * 0.2], [x + rx * 0.3, y + ry], [x - rx * 0.7, y + ry * 0.7]]), K.negre[1 + (i % 2)])).join("")
    : pla(forma([[60, -132], [30, -150], [-10, -148], [20, -138], [52, -112]]), K.marro[0], 0.35))}
    ${vaca ? sol(forma([[-36, -86], [-10, -86], [-8, -72], [-16, -64], [-30, -64], [-38, -72]]), "rosa", 2) : ""}</g>
  ${potaU("pota-d", "44 -92", [[46, -98], [46, -50]], [[46, -50], [48, -8]], c, 24, 16)}
  <g data-part="cap" data-pivot="56 -124">
    ${sol(tub([[50, -110], [66, -130], [80, -140]], 46, 40), c, 5)}
    ${sol(tub([[78, -156], [62, -172], [54, -194]], vaca ? 9 : 12, 4), "beix", 2)}${sol(tub([[100, -160], [112, -178], [114, -200]], vaca ? 9 : 12, 4), "beix", 2)}
    ${sol(forma([[60, -140], [56, -158, 0], [38, -164], [46, -146]]), cf, 2)}
    ${sol(forma([[70, -150], [88, -164], [110, -160], [122, -140], [128, -110], [118, -96], [92, -96], [76, -110], [68, -128]]), c, 7)}
    ${vaca ? pla(forma([[76, -150], [92, -164], [102, -148], [88, -134]]), K.negre[1]) : pla(forma([[84, -162], [106, -160], [96, -148]]), K.marroFosc[1])}
    ${sol(forma([[100, -118], [128, -120], [138, -104], [130, -88], [104, -86], [94, -100]]), vaca ? "rosa" : "beix", 3)}
    ${sol(forma([[112, -158], [136, -150, 0], [118, -144]]), cf, 2)}
    ${cara({e1: [96, -138], e2: [114, -138], r: 6.5, nas: [126, -106], nasC: vaca ? "coral" : "marroFosc", nasR: [3, 2.6], boca: [118, -94]})}
  </g>`;
};
const bou = () => bovi(false), vaca = () => bovi(true);

/** Bear: heavy rounded body on four thick legs, small round ears, pale muzzle. */
const OS_COS = forma([[56, -124], [30, -150], [-10, -156], [-50, -148], [-78, -124], [-82, -92], [-62, -70], [-14, -66], [30, -70], [54, -92]]);
const os = () => `
  <g data-part="cua" data-pivot="-78 -112">${bol(-84, -116, 10, 9, "marroFosc", 2)}</g>
  <g transform="translate(-10 0)">${pota("pota-e2", "-50 -86", [[-50, -86], [-56, -44]], [[-56, -44], [-50, -6]], "marroFosc", 34, 24, 30)}${pota("pota-d2", "34 -84", [[34, -84], [34, -44]], [[34, -44], [36, -6]], "marroFosc", 30, 24, 30)}</g>
  ${pota("pota-e", "-50 -84", [[-50, -84], [-56, -44]], [[-56, -44], [-48, -6]], "marro", 36, 26, 32)}
  <g>${sol(OS_COS, "marro", 12)}${dins(OS_COS, pla(forma([[50, -128], [20, -152], [-30, -156], [0, -140], [40, -112]]), K.marro[0], 0.3) +
    sol(forma([[-96, -130], [-56, -136], [-36, -106], [-50, -70], [-90, -76]]), "marro", 6))}</g>
  ${pota("pota-d", "38 -84", [[40, -96], [40, -44]], [[40, -44], [42, -6]], "marro", 34, 26, 32)}
  <g data-part="cap" data-pivot="46 -118">
    ${bol(52, -170, 14, 13, "marro", 3)}${pla(ell(52, -170, 7, 6.5), K.marroFosc[2])}${bol(88, -174, 13, 12, "marroFosc", 3)}
    ${sol(forma([[38, -130], [44, -158], [70, -172], [98, -164], [112, -146], [132, -136], [136, -120], [122, -108], [96, -104], [64, -106], [44, -114]]), "marro", 8)}
    ${sol(forma([[104, -142], [130, -136], [138, -120], [126, -108], [102, -110], [96, -126]]), "beix", 3)}
    ${cara({e1: [80, -144], e2: [98, -144], r: 7, nas: [134, -130], nasR: [7, 5], boca: [122, -112]})}
  </g>`;

/** Lion: a cat body in sun gold, a big mane ringing the face, a tail with a dark tuft. */
const lleo = () => `
  <g data-part="cua" data-pivot="-62 -96">${sol(tub([[-62, -100], [-92, -104], [-112, -128], [-108, -150]], 12, 8), "sol", 3)}
    <g data-part="cua-punta" data-pivot="-108 -150">${sol(forma([[-116, -146], [-104, -172, 0], [-96, -150], [-104, -140]]), "pelRoig", 2)}</g></g>
  <g transform="translate(-10 0)">${pota("pota-e2", "-44 -84", [[-44, -84], [-54, -48]], [[-54, -48], [-44, -6]], "sol", 26, 16, 24)}${pota("pota-d2", "34 -84", [[34, -84], [34, -44]], [[34, -44], [36, -6]], "sol", 22, 16, 24)}</g>
  ${pota("pota-e", "-42 -80", [[-42, -80], [-54, -46]], [[-54, -46], [-42, -6]], "sol", 28, 18, 26)}
  <g>${sol(forma([[58, -112], [34, -130], [0, -124], [-40, -126], [-70, -112], [-74, -86], [-56, -68], [-10, -66], [30, -68], [54, -86]]), "sol", 10)}
    ${sol(forma([[-78, -116], [-44, -122], [-26, -94], [-40, -66], [-70, -72]]), "sol", 6)}</g>
  ${pota("pota-d", "40 -82", [[42, -94], [42, -44]], [[42, -44], [44, -6]], "sol", 26, 18, 26)}
  <g data-part="cap" data-pivot="44 -112">
    ${sol(forma([[30, -100], [24, -140, 0], [40, -170], [62, -192, 0], [90, -190], [116, -176, 0], [124, -146], [128, -116, 0], [112, -94], [86, -80, 0], [56, -84]]), "pelRoig", 9)}
    ${[[46, -170], [96, -182], [118, -128], [48, -100]].map(([x, y]) => pla(ell(x, y, 10, 6), K.pelRoig[0], 0.35)).join("")}
    ${bol(62, -160, 9, 9, "sol", 2)}${bol(100, -162, 8, 8, "sol", 2)}
    ${sol(forma([[52, -132], [60, -156], [84, -164], [104, -152], [114, -134], [120, -118], [110, -104], [84, -100], [62, -108]]), "sol", 6)}
    ${sol(forma([[92, -128], [114, -128], [122, -116], [110, -104], [88, -106]]), "beix", 2)}
    ${cara({e1: [80, -138], e2: [98, -138], r: 6.5, nas: [116, -126], nasC: "teula", nasR: [5, 4], boca: [106, -108]})}
  </g>`;

/** Squirrel: sits up on big hind feet, small forepaws, a huge bushy tail curled over its back. */
const esquirol = () => `
  <g data-part="cua" data-pivot="-22 -24">
    ${sol(forma([[-18, -20], [-50, -30], [-74, -64], [-80, -110], [-66, -146], [-36, -160], [-14, -150], [-22, -132], [-44, -128], [-50, -100], [-40, -66], [-20, -46]]), "teula", 8)}
    ${pla(forma([[-60, -70], [-68, -110], [-56, -140], [-40, -150], [-58, -124], [-58, -96]]), K.teula[0], 0.5)}
  </g>
  <g data-part="pota-e" data-pivot="-6 -24">${sol(forma([[-30, -50], [-4, -56], [10, -32], [4, -12], [-20, -8], [-34, -24]]), "teula", 5)}${sol(forma([[-18, -10], [22, -10], [30, -4], [26, 0], [-20, 0]]), "teula", 2)}</g>
  <g>${sol(forma([[24, -86], [14, -100], [-6, -98], [-24, -78], [-28, -46], [-16, -22], [8, -18], [24, -36], [30, -62]]), "teula", 7)}
    ${sol(forma([[26, -76], [28, -48], [16, -26], [8, -40], [14, -68]]), "beix", 2)}</g>
  <g data-part="pota-d" data-pivot="18 -66">${sol(tub([[18, -66], [30, -56], [36, -60]], 8, 7), "teula", 2)}${bol(37, -60, 5, 4.5, "teula", 1)}</g>
  <g data-part="cap" data-pivot="14 -92">
    ${sol(forma([[8, -116], [8, -136, 0], [22, -120]]), "teula", 2)}${pla(forma([[8, -132], [6, -142, 0], [12, -132]]), K.teula[2])}
    ${sol(forma([[2, -104], [10, -120], [30, -124], [46, -114], [56, -100], [52, -90], [36, -86], [16, -88], [4, -94]]), "teula", 5)}
    ${sol(forma([[36, -102], [54, -100], [56, -90], [42, -86], [32, -92]]), "beix", 2)}
    ${cara({e1: [28, -108], e2: [42, -108], r: 6, nas: [55, -99], nasR: [3, 2.4], boca: [48, -88]})}
  </g>`;

/** Snake: an S-shaped body lying on the ground, head raised (cua + cua-punta sway), diamond pattern. */
const serp = () => {
  const cos = tub([[34, -60], [26, -30], [2, -16], [-34, -18], [-60, -12]], 22, 18);
  return `
  <g data-part="cua" data-pivot="-40 -14">
    ${sol(tub([[-56, -12], [-90, -10], [-112, -18], [-118, -34]], 18, 8), "verd", 3)}
    <g data-part="cua-punta" data-pivot="-116 -32">${sol(tub([[-118, -34], [-112, -50], [-98, -54]], 8, 3), "verd", 2)}</g>
  </g>
  <g>${sol(cos, "verd", 5)}${dins(cos, [[22, -38], [10, -22], [-14, -16], [-40, -16]].map(([x, y]) => pla(forma([[x - 8, y], [x, y - 7, 0], [x + 8, y], [x, y + 7, 0]]), K.sol[1], 0.9)).join("") +
    pla(tub([[40, -60], [36, -30], [14, -8], [-30, -8], [-62, -4]], 8, 6), K.verdClar[1], 0.9))}</g>
  <g data-part="cap" data-pivot="34 -62">
    ${sol(tub([[36, -56], [42, -84], [56, -98]], 20, 18), "verd", 3)}
    ${sol(forma([[46, -98], [56, -114], [78, -116], [96, -106], [100, -94], [88, -86], [64, -86], [50, -90]]), "verd", 5)}
    ${pla(forma([[60, -112], [72, -116], [82, -112], [72, -106]]), K.verd[2], 0.6)}
    ${ull(74, -104, 6.5, 7.5)}${ull(88, -104, 5.5, 6.5)}${pla(ell(98, -98, 1.6, 1.2), TINTA, 0.6)}
    ${bocas(78, -90, 16, [74, -104], [88, -104], 4.5)}
  </g>`;
};

/** A bird on two legs (gallina, mussol) built like the rooster: body, wing, head on parts. */
const gallina = () => `
  <g data-part="cua" data-pivot="-30 -66">${sol(forma([[-30, -76], [-54, -102, 0], [-50, -84], [-66, -86, 0], [-46, -66], [-30, -58]]), "marro", 3)}</g>
  <g data-part="pota-e" data-pivot="-6 -36">${pla(tub([[-6, -44], [-8, -20], [-6, -3]], 5, 4), K.sol[2])}${[[6, -1], [2, -8], [-16, -1]].map((t) => fil([[-6, -2], t], 2.8, K.sol[2])).join("")}</g>
  <g data-part="pota-d" data-pivot="10 -36">${pla(tub([[10, -44], [10, -20], [12, -3]], 5, 4), K.sol[1])}${[[24, -1], [20, -8], [4, -1]].map((t) => fil([[12, -2], t], 2.8, K.sol[1])).join("")}</g>
  <g>${sol(forma([[32, -88], [14, -96], [-16, -90], [-38, -72], [-34, -50], [-10, -38], [18, -40], [34, -56]]), "marro", 7)}
    ${sol(forma([[34, -78], [28, -52], [12, -42], [6, -58], [20, -76]]), "beix", 3)}</g>
  <g data-part="ala" data-pivot="-4 -74">${sol(forma([[2, -80], [-20, -88], [-40, -84, 0], [-36, -74], [-44, -66, 0], [-30, -62], [-34, -54, 0], [-16, -56], [0, -60]]), "marroFosc", 4)}</g>
  <g data-part="cap" data-pivot="20 -86">
    ${sol(forma([[18, -110], [22, -120, 0], [28, -112], [34, -122, 0], [38, -110]]), "coral", 2)}
    ${sol(forma([[12, -94], [18, -110], [34, -114], [46, -106], [50, -94], [40, -84], [24, -82], [14, -86]]), "marro", 5)}
    ${sol(forma([[44, -90], [50, -88], [50, -78], [44, -76]]), "coral", 1.5)}
    ${ull(36, -100, 6.5, 7.5)}
    <g class="boca boca-neutre">${sol(forma([[47, -102], [64, -96, 0], [47, -90]]), "sol", 2)}</g>
    <g class="boca boca-content">${sol(forma([[47, -102], [64, -96, 0], [47, -90]]), "sol", 2)}</g>
    <g class="boca boca-trist">${sol(forma([[47, -102], [62, -92, 0], [47, -90]]), "sol", 2)}${fil([[30, -110], [40, -107]], 2.4)}</g>
    <g class="boca boca-sorpres">${sol(forma([[47, -104], [62, -104, 0], [50, -98]]), "sol", 2)}${sol(forma([[49, -94], [62, -88, 0], [47, -90]]), "mandarina", 1)}${fil([[30, -110], [35, -113], [40, -110]], 2.2)}</g>
  </g>`;

/** Owl: upright egg body, ear tufts, a pale facial disc with big eyes, wings folded at the sides. */
const mussol = () => `
  <g data-part="pota-e" data-pivot="-8 -10">${[[-18, -1], [-10, 0], [-2, -1]].map(([x, y]) => bol(x, y - 3, 4, 4, "sol", 1)).join("")}</g>
  <g data-part="pota-d" data-pivot="12 -10">${[[6, -1], [14, 0], [22, -1]].map(([x, y]) => bol(x, y - 3, 4, 4, "sol", 1)).join("")}</g>
  <g>${sol(forma([[34, -80], [28, -102], [6, -112], [-18, -106], [-34, -80], [-36, -40], [-24, -12], [4, -6], [28, -14], [38, -40]]), "marro", 8)}
    ${sol(forma([[26, -76], [30, -40], [16, -14], [-8, -14], [-18, -40], [-10, -72]]), "beix", 3)}
    ${[[8, -62], [-2, -48], [16, -46], [4, -32], [20, -30], [-6, -22]].map(([x, y]) => fil([[x - 4, y - 2], [x, y + 2], [x + 4, y - 2]], 2.2, K.marro[1], 0.7)).join("")}</g>
  <g data-part="ala" data-pivot="-26 -84">${sol(forma([[-24, -90], [-42, -76], [-48, -44], [-40, -18], [-30, -28], [-26, -60]]), "marroFosc", 3)}</g>
  <g data-part="cap" data-pivot="4 -100">
    ${sol(forma([[-20, -120], [-30, -154, 0], [-4, -134]]), "marroFosc", 2)}${sol(forma([[22, -134], [40, -154, 0], [36, -118]]), "marroFosc", 2)}
    ${sol(forma([[-24, -106], [-20, -130], [4, -142], [28, -136], [40, -116], [38, -98], [20, -88], [-6, -88], [-20, -94]]), "marro", 6)}
    ${bol(0, -116, 14, 14, "beix", 2)}${bol(26, -116, 12, 13, "beix", 2)}
    ${ull(1, -116, 9, 10)}${ull(26, -116, 8, 9)}
    <g class="boca boca-neutre">${sol(forma([[10, -108], [18, -108], [14, -94, 0]]), "sol", 1.5)}</g>
    <g class="boca boca-content">${sol(forma([[10, -108], [18, -108], [14, -94, 0]]), "sol", 1.5)}</g>
    <g class="boca boca-trist">${sol(forma([[10, -108], [18, -108], [14, -96, 0]]), "sol", 1.5)}${celles([1, -116], [26, -116], 5, "trist")}</g>
    <g class="boca boca-sorpres">${sol(forma([[10, -110], [18, -110], [14, -98, 0]]), "sol", 1.5)}${celles([1, -116], [26, -116], 5, "sorpres")}</g>
  </g>`;

/** Crocodile: long and low, four short legs, ridged back and tail, a long flat snout. */
const COCO_COS = forma([[56, -46], [36, -62], [0, -64], [-40, -60], [-64, -48], [-66, -30], [-40, -20], [0, -18], [36, -22], [54, -32]]);
const cocodril = () => `
  <g data-part="cua" data-pivot="-60 -40">${sol(tub([[-58, -42], [-100, -36], [-140, -22], [-170, -14]], 34, 8), "verdFosc", 4)}
    ${[[-80, -56], [-104, -50], [-128, -40], [-150, -30]].map(([x, y], i) => sol(pua(x, y + 6, 10 - i, 5 - i * 0.6), "verdFosc", 1.5)).join("")}</g>
  <g transform="translate(-8 0)">${pota("pota-e2", "-40 -30", [[-40, -30], [-46, -18]], [[-46, -18], [-44, -4]], "verdFosc", 16, 12, 20)}${pota("pota-d2", "30 -30", [[30, -30], [32, -18]], [[32, -18], [34, -4]], "verdFosc", 16, 12, 20)}</g>
  ${pota("pota-e", "-40 -30", [[-40, -32], [-46, -18]], [[-46, -18], [-42, -4]], "verd", 18, 13, 22)}
  <g>${sol(COCO_COS, "verd", 7)}${dins(COCO_COS, pla(forma([[56, -36], [20, -22], [-30, -22], [-64, -30], [-40, -16], [30, -16]]), K.verdClar[1], 0.9) +
    [[-40, -54], [-18, -58], [4, -58], [26, -54], [-28, -44], [-6, -46], [16, -44]].map(([x, y]) => sol(rr(x - 8, y - 4, 16, 8, 4), "verdFosc", 1.5)).join(""))}
    ${[[-44, -60], [-22, -64], [0, -66], [22, -64]].map(([x, y]) => sol(pua(x, y + 4, 9, 5), "verdFosc", 1.5)).join("")}</g>
  ${pota("pota-d", "36 -30", [[38, -32], [40, -18]], [[40, -18], [42, -4]], "verd", 18, 13, 22)}
  <g data-part="cap" data-pivot="50 -44">
    ${sol(forma([[44, -58], [60, -72], [84, -72], [100, -64], [150, -56], [164, -48], [160, -40], [140, -38], [100, -38], [70, -34], [48, -36]]), "verd", 5)}
    ${sol(forma([[60, -38], [100, -40], [150, -38], [160, -40], [150, -28], [100, -26], [64, -28]]), "verdClar", 3)}
    ${[110, 124, 138, 150].map((x) => pla(pua(x, -38, 5, 2.5, 180), "#fff")).join("")}
    ${bol(76, -74, 10, 9, "verd", 2)}${bol(96, -72, 8, 8, "verd", 2)}${ull(76, -76, 6, 7)}${ull(96, -74, 5, 6)}
    ${pla(ell(156, -54, 2, 1.5), TINTA, 0.7)}
    ${bocas(110, -42, 22, [76, -76], [96, -74], 4)}
  </g>`;

// insects: three body parts, six legs (four on the rig, two fixed), antennae; big enough to act in a scene
const insecte = (o) => {
  const pt = (x) => [[x, -26], [x + 6, -14], [x + 2, -2]];
  const cama = (part, x, c) => `<g data-part="${part}" data-pivot="${x} -26">${pla(tub(pt(x), 4.5, 3.5), c)}</g>`;
  return `${cama("pota-e2", -18, K[o.cf][2])}${cama("pota-d2", 16, K[o.cf][2])}${pla(tub(pt(-2), 4.5, 3.5), K[o.cf][2])}
  ${o.cos}${cama("pota-e", -12, K[o.cf][1])}${cama("pota-d", 22, K[o.cf][1])}${pla(tub(pt(6), 4.5, 3.5), K[o.cf][1])}${o.ales ?? ""}
  <g data-part="cap" data-pivot="${o.cap[0] - 8} ${o.cap[1]}">
    ${fil([[o.cap[0] + 2, o.cap[1] - 10], [o.cap[0] + 4, o.cap[1] - 30], [o.cap[0] + 14, o.cap[1] - 40]], 2.4, K[o.cf][2])}${bol(o.cap[0] + 14, o.cap[1] - 40, 3.5, 3.5, o.cf, 1)}
    ${fil([[o.cap[0] + 10, o.cap[1] - 10], [o.cap[0] + 18, o.cap[1] - 28], [o.cap[0] + 28, o.cap[1] - 34]], 2.4, K[o.cf][2])}${bol(o.cap[0] + 28, o.cap[1] - 34, 3.5, 3.5, o.cf, 1)}
    ${bol(o.cap[0], o.cap[1], o.r, o.r * 0.92, o.cc, 3)}
    ${ull(o.cap[0] + o.r * 0.2, o.cap[1] - o.r * 0.15, o.r * 0.42, o.r * 0.48)}${ull(o.cap[0] + o.r * 0.72, o.cap[1] - o.r * 0.15, o.r * 0.36, o.r * 0.42)}
    ${bocas(o.cap[0] + o.r * 0.18, o.cap[1] + o.r * 0.38, o.r * 0.6, [o.cap[0] + o.r * 0.2, o.cap[1] - o.r * 0.15], [o.cap[0] + o.r * 0.72, o.cap[1] - o.r * 0.15], o.r * 0.3)}
  </g>`;
};
const formiga = () => insecte({cf: "negre", cc: "teula", cap: [42, -48], r: 17,
  cos: sol(forma([[-10, -40], [-34, -56], [-62, -52], [-72, -34], [-60, -18], [-30, -18], [-12, -26]]), "teula", 6) +
    sol(forma([[-12, -36], [4, -44], [20, -40], [26, -30], [10, -22], [-8, -24]]), "teula", 3) + pla(tub([[22, -36], [30, -44]], 6, 6), K.teula[2])});
const marieta = () => insecte({cf: "negre", cc: "negre", cap: [40, -30], r: 15,
  cos: (() => {
    const d = forma([[34, -30], [24, -54], [-4, -66], [-34, -60], [-50, -38], [-46, -18], [-10, -12], [26, -16]]);
    return sol(d, "coral", 8) + dins(d, fil([[30, -46], [-4, -64]], 2.6) + [[-24, -46, 7], [4, -40, 6.5], [-36, -28, 5], [-8, -24, 5.5], [16, -26, 4.5], [-16, -60, 4]].map(([x, y, r]) => pla(ell(x, y, r, r * 0.9), TINTA)).join(""));
  })()});
const abella = () => insecte({cf: "negre", cc: "sol", cap: [38, -50], r: 15,
  ales: `<g data-part="ala" data-pivot="-6 -62">${pla(forma([[-6, -62], [-30, -98], [-52, -104], [-58, -90], [-34, -66]]), "#E4F4FF", 0.8)}</g>` +
    `<g data-part="ala-d" data-pivot="2 -62">${pla(forma([[2, -62], [0, -100], [-14, -112], [-26, -104], [-16, -72]]), "#F4FBFF", 0.85)}${fil([[0, -66], [-14, -104]], 1.6, "#9FC8E8", 0.7)}</g>`,
  cos: (() => {
    const d = forma([[22, -46], [8, -64], [-22, -66], [-50, -54], [-62, -38], [-50, -22], [-20, -18], [10, -26]]);
    return sol(d, "sol", 8) + dins(d, [-34, -14, 6].map((x) => pla(rr(x, -80, 11, 70, 5), TINTA, 0.9)).join("")) + sol(pua(-62, -38, 12, 3.5, -90), "negre", 1);
  })()});
const papallona = () => `
  <g data-part="ala" data-pivot="0 -60">
    ${sol(forma([[2, -64], [-18, -112], [-46, -128], [-62, -112], [-50, -84], [-14, -62]]), "violetaFosc", 5)}
    ${sol(forma([[0, -58], [-30, -50], [-42, -30], [-28, -20], [-6, -38]]), "violetaFosc", 3)}
  </g>
  <g>${pla(tub([[-2, -16], [6, -40], [14, -66]], 9, 11), K.negre[1])}
    ${pla(tub([[0, -6], [-2, -16]], 3, 2.5), K.negre[2])}${pla(tub([[6, -6], [4, -16]], 3, 2.5), K.negre[2])}</g>
  <g data-part="ala-d" data-pivot="6 -60">
    ${sol(forma([[8, -62], [-6, -110], [10, -136], [44, -132], [60, -106], [44, -82], [16, -60]]), "violeta", 6)}
    ${sol(forma([[8, -56], [30, -46], [44, -22], [26, -12], [10, -30]]), "violeta", 4)}
    ${bol(28, -108, 10, 9, "sol", 2)}${bol(24, -32, 6, 6, "rosa", 1.5)}${pla(ell(44, -98, 4, 4), "#fff", 0.8)}
  </g>
  <g data-part="cap" data-pivot="14 -66">
    ${fil([[16, -76], [20, -100], [30, -112]], 2.2, K.negre[2])}${bol(30, -112, 3, 3, "negre", 1)}${fil([[20, -74], [30, -94], [42, -102]], 2.2, K.negre[2])}${bol(42, -102, 3, 3, "negre", 1)}
    ${bol(20, -70, 10, 9.5, "negre", 2)}${ull(20, -72, 3.6, 4.2)}${ull(27, -72, 3.2, 3.8)}
    ${bocas(18, -65, 9, [20, -72], [27, -72], 2.5)}
  </g>`;

// people on the same rig as the king and the queen
const senyora = () => persona({
  pell: "pell2", sabata: "coral", llarg: true, maniga: "coral",
  cos: sol(VESTIT_LLARG, "coral", 7) + dins(VESTIT_LLARG, pla(rr(-60, -60, 120, 8, 4), K.coral[2], 0.6)) + bol(0, -126, 5, 5, "blanc") + bol(-10, -130, 4, 4, "blanc") + bol(10, -130, 4, 4, "blanc"),
  ma: sol(forma([[34, -92], [52, -92], [54, -70], [32, -70]]), "violetaFosc", 2) + fil([[36, -92], [43, -104], [50, -92]], 2.4, K.violetaFosc[2]),
  darrere: bol(-32, -210, 15, 14, "cabell"),
  davant: sol("M -37 -184 C -36 -226 40 -228 41 -184 C 28 -200 10 -204 -2 -196 C -14 -204 -28 -198 -37 -184 Z", "cabell", 4),
  barret: sol("M -46 -206 Q 2 -222 50 -206 Q 2 -196 -46 -206 Z", "violeta", 3) + sol("M -28 -208 C -26 -236 30 -238 32 -208 Q 2 -214 -28 -208 Z", "violeta", 4) +
    bol(26, -216, 6, 6, "rosa", 1.5),
});
const avi = () => persona({
  pell: "pell1", sabata: "marroFosc", cames: "grisFosc", maniga: "verdFosc", cuixa: -60,
  cos: sol("M -22 -134 C -30 -112 -32 -86 -32 -70 L 32 -70 C 32 -86 30 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "verdFosc", 6) +
    sol("M -8 -136 L 8 -136 L 4 -74 L -4 -74 Z", "beix", 2) + [-116, -100, -84].map((y) => bol(-8, y, 2.5, 2.5, "beix", 1)).join(""),
  ma: sol("M 38 -92 L 42 -4 L 48 -4 L 44 -92 Z", "marroFosc", 2) + sol(tub([[42, -96], [42, -108], [30, -110]], 7, 6), "marroFosc", 2),
  darrere: bol(-36, -176, 9, 12, "blanc", 2),
  davant: sol("M -38 -172 C -40 -186 -36 -196 -30 -198 C -28 -186 -30 -176 -32 -166 Z", "blanc", 2) +
    sol("M -6 -166 C 2 -174 20 -174 28 -164 C 20 -160 12 -162 10 -164 C 6 -160 -2 -160 -6 -166 Z", "blanc", 1),
  barret: `<circle cx="-1" cy="-182" r="10" fill="none" stroke="${TINTA}" stroke-width="2.4"/><circle cx="21" cy="-182" r="9" fill="none" stroke="${TINTA}" stroke-width="2.4"/>` + fil([[9, -183], [12, -184]], 2.2),
});
// a fairy: her wings are a rig part (they flutter when she flies), drawn behind the body
const fada = () => `<g data-part="ala" data-pivot="-10 -128">
    ${pla(forma([[-8, -128], [-40, -188], [-72, -196], [-80, -170], [-50, -130]]), "#CDEBFF", 0.75)}${pla(forma([[-8, -120], [-50, -110], [-66, -84], [-44, -76], [-14, -104]]), "#E6D9FF", 0.75)}
    ${pla(forma([[-14, -132], [-44, -178], [-66, -184], [-46, -142]]), "#fff", 0.4)}</g>` + persona({
  pell: "pell1", sabata: "rosa", llarg: true, maniga: "lavanda",
  cos: sol(VESTIT_LLARG, "lavanda", 7) + dins(VESTIT_LLARG, pla("M -60 -40 Q -30 -52 0 -40 Q 30 -52 60 -40 L 60 -10 L -60 -10 Z", K.rosa[1], 0.7)) +
    motiu(VESTIT_LLARG, 7, 91, (x, y, s) => pla(ell(x, y + 40, 2.6 * s, 2.6 * s), "#fff", 0.9)),
  ma: sol("M 36 -90 L 52 -160 L 56 -159 L 41 -88 Z", "blanc", 1) + sol("M 54 -178 L 58 -166 L 70 -165 L 60 -158 L 64 -146 L 54 -153 L 44 -146 L 48 -158 L 38 -165 L 50 -166 Z", "sol", 2),
  darrere: sol("M -38 -190 C -54 -160 -56 -140 -48 -128 C -24 -132 28 -132 52 -128 C 60 -140 58 -160 42 -190 Z", "ros", 4),
  davant: sol("M -37 -186 C -36 -226 40 -228 41 -186 C 28 -204 10 -208 -2 -200 C -14 -208 -28 -202 -37 -186 Z", "ros", 4),
  barret: [[-22, -212, "rosa"], [-4, -220, "sol"], [16, -218, "rosa"], [32, -206, "menta"]].map(([x, y, c]) => bol(x, y, 6, 6, c, 1.5)).join(""),
});
const granger = () => persona({
  pell: "pell3", sabata: "marroFosc", cames: "blau", maniga: "coral", cuixa: -60,
  cos: sol("M -22 -134 C -28 -112 -30 -92 -30 -76 L 30 -76 C 30 -92 28 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "coral", 6) +
    [-24, -8, 8].map((x) => pla(rr(x, -136, 6, 60, 3), K.coral[2], 0.5)).join("") +
    sol("M -20 -112 L 20 -112 L 24 -76 L 32 -56 L 4 -56 L 0 -66 L -4 -56 L -32 -56 L -24 -76 Z", "blau", 4) +
    pla(rr(-24, -134, 6, 24, 3), K.blau[1]) + pla(rr(18, -134, 6, 24, 3), K.blau[1]) + bol(-21, -112, 3, 3, "sol", 1) + bol(21, -112, 3, 3, "sol", 1),
  davant: sol("M -38 -180 C -44 -212 -4 -218 16 -214 C 40 -214 46 -198 40 -180 C 30 -192 12 -196 0 -192 C -14 -196 -28 -192 -38 -180 Z", "cabell", 4),
  barret: sol("M -56 -200 Q 2 -220 62 -200 Q 2 -186 -56 -200 Z", "sol", 3) + sol("M -30 -204 C -28 -236 34 -238 36 -204 Q 2 -210 -30 -204 Z", "sol", 4) +
    pla(rr(-30, -214, 66, 7, 3), K.coral[1]) + fil([[-40, -202], [0, -208], [40, -202]], 1.6, K.sol[2], 0.6),
});
const mestra = () => persona({
  pell: "pell2", sabata: "marroFosc", llarg: true, maniga: "mandarina",
  cos: sol(VESTIT_LLARG, "blau", 7) + sol("M -30 -134 C -38 -110 -40 -94 -40 -82 L 40 -82 C 40 -94 38 -110 30 -134 C 12 -126 -12 -126 -30 -134 Z", "mandarina", 5) +
    pla("M -6 -134 L 6 -134 L 2 -84 L -2 -84 Z", K.mandarina[2], 0.7),
  ma: sol(rr(30, -110, 26, 32, 3), "coral", 2) + pla(rr(34, -106, 22, 26, 2), "#fff", 0.9) + pla(rr(42, -110, 2.5, 32, 1), K.coral[2]),
  darrere: sol("M -38 -192 C -50 -170 -50 -150 -44 -142 L -18 -146 L -24 -170 Z", "pelRoig", 4),
  davant: sol("M -38 -180 C -40 -224 42 -228 42 -184 C 30 -200 16 -204 2 -198 C -12 -206 -28 -198 -38 -180 Z", "pelRoig", 4),
  barret: `<circle cx="-1" cy="-182" r="10" fill="none" stroke="${K.violetaFosc[2]}" stroke-width="2.4"/><circle cx="21" cy="-182" r="9" fill="none" stroke="${K.violetaFosc[2]}" stroke-width="2.4"/>` + fil([[9, -183], [12, -184]], 2.2, K.violetaFosc[2]),
});
const filla = () => persona({
  pell: "pell2", sabata: "violeta", maniga: "sol",
  cos: sol(VESTIT_CURT, "sol", 6) + pla(rr(-40, -78, 80, 8, 4), K.mandarina[1], 0.7) +
    motiu(VESTIT_CURT, 7, 53, (x, y, s) => bol(x, y, 3.2 * s, 3.2 * s, "coral", 1)),
  darrere: sol(tub([[-30, -204], [-52, -196], [-58, -166], [-50, -146]], 18, 12), "cabell", 4),
  davant: sol("M -36 -186 C -34 -224 38 -228 40 -186 C 26 -200 8 -204 -6 -196 C -16 -204 -28 -200 -36 -186 Z", "cabell", 4) + bol(-34, -204, 7, 7, "violeta", 1.5),
});
const flautista = () => persona({
  pell: "pell2", sabata: "marroFosc", cames: "sol", maniga: "coral", cuixa: -60,
  cos: sol("M -22 -134 C -30 -112 -34 -86 -36 -62 L 36 -62 C 34 -86 30 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "coral", 6) +
    dins("M -22 -134 C -30 -112 -34 -86 -36 -62 L 36 -62 C 34 -86 30 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", pla("M 0 -150 L 40 -150 L 40 -50 L 0 -50 Z", K.sol[1])) +
    [[-24, -76], [-8, -76], [8, -76], [24, -76]].map(([x, y], i) => sol(pua(x, y + 16, 16, 8, 180), i % 2 ? "coral" : "sol", 2)).join(""),
  ma: sol("M 30 -96 L 62 -150 L 67 -147 L 35 -93 Z", "marro", 1.5) + [0.3, 0.5, 0.7].map((k) => pla(ell(30 + 34 * k + 1, -96 - 54 * k, 1.8, 1.8), TINTA)).join(""),
  davant: sol("M -37 -184 C -42 -222 40 -226 42 -184 C 30 -198 12 -202 0 -196 C -14 -202 -28 -198 -37 -184 Z", "pelRoig", 4),
  barret: sol("M -40 -204 Q 4 -230 46 -206 Q 6 -196 -40 -204 Z", "verdFosc", 4) + sol(tub([[20, -214], [-10, -238], [-40, -246]], 9, 4), "coral", 2),
});
const bomber = () => persona({
  pell: "pell2", sabata: "negre", cames: "negre", maniga: "negre", cuixa: -60,
  cos: sol("M -22 -134 C -30 -112 -34 -86 -36 -60 L 36 -60 C 34 -86 30 -112 22 -134 C 10 -140 -10 -140 -22 -134 Z", "negre", 6) +
    pla(rr(-36, -86, 72, 7, 3), K.sol[1]) + pla(rr(-34, -112, 68, 6, 3), K.sol[1]) + pla(rr(-3, -134, 6, 72, 3), K.grisFosc[1], 0.8),
  davant: sol("M -36 -176 C -36 -196 36 -198 40 -176 C 24 -186 -20 -186 -36 -176 Z", "cabell", 3),
  barret: sol("M -52 -192 Q 4 -206 60 -190 Q 66 -184 56 -182 Q 4 -192 -50 -184 Z", "coral", 3) +
    sol("M -38 -190 C -38 -232 42 -236 44 -190 Q 2 -198 -38 -190 Z", "coral", 5) + sol(forma([[-2, -204], [12, -224], [26, -204], [12, -196]]), "sol", 2),
});
/** A friendly monster: round furry biped in violet, two little horns, big belly, a wide smile (never scary). */
const MONSTRE_COS = forma([[44, -120], [30, -164], [0, -176], [-34, -166], [-52, -122], [-54, -70], [-40, -40], [0, -30], [40, -40], [54, -76]]);
const monstre = () => `
  <g data-part="pota-e" data-pivot="-20 -40">${sol(tub([[-20, -44], [-22, -14]], 22, 20), "violetaFosc", 3)}${peu(-18, "violetaFosc", 30, 10)}</g>
  <g data-part="braç-e" data-pivot="-40 -120">${sol(tub([[-40, -122], [-62, -96], [-66, -76]], 18, 14), "violetaFosc", 3)}${bol(-66, -72, 9, 8, "violetaFosc", 2)}</g>
  <g>${sol(MONSTRE_COS, "violeta", 10)}
    ${dins(MONSTRE_COS, sol(forma([[34, -110], [36, -64], [10, -40], [-18, -48], [-20, -90], [0, -114]]), "menta", 4) +
      [[-40, -150], [-46, -110], [-44, -80], [30, -156]].map(([x, y]) => sol(pua(x, y, 12, 6, -60), "violetaFosc", 1.5)).join(""))}</g>
  <g data-part="pota-d" data-pivot="20 -40">${sol(tub([[20, -44], [22, -14]], 22, 20), "violeta", 3)}${peu(24, "violeta", 30, 10)}</g>
  <g data-part="braç-d" data-pivot="40 -118">${sol(tub([[40, -120], [60, -94], [64, -74]], 18, 14), "violeta", 3)}${bol(64, -70, 9, 8, "violeta", 2)}</g>
  <g data-part="cap" data-pivot="6 -150">
    ${sol(tub([[-14, -166], [-20, -188], [-12, -204]], 12, 4), "sol", 2)}${sol(tub([[24, -168], [32, -190], [26, -206]], 12, 4), "sol", 2)}
    ${ull(-2, -144, 11, 13)}${ull(26, -144, 10, 12)}
    ${bocas(-2, -116, 30, [-2, -144], [26, -144], 7)}
  </g>`;

// scenery: one static drawing on the ground, no limbs (a root group is enough)
const decorat = (svg, w) => `<g>${pla(ell(0, -2, w, 8), "#0B3A4A", 0.22)}${svg}</g>`;
const copa = (x, y, s, c) => bol(x - 38 * s, y + 34 * s, 46 * s, 40 * s, `${c}Fosc`, 7) + bol(x + 36 * s, y + 28 * s, 48 * s, 42 * s, `${c}Fosc`, 7) +
  bol(x, y, 62 * s, 54 * s, c, 9) + bol(x - 24 * s, y + 30 * s, 36 * s, 30 * s, c, 6) +
  [[-28, -18, 10], [14, -32, 8], [-44, 14, 7], [40, 0, 7]].map(([fx, fy, r]) => pla(ell(x + fx * s, y + fy * s, r * s, r * s * 0.7), K[c][0], 0.7)).join("");
const arbreD = () => decorat(cil(-12, -150, 24, 152, "marro", 8) + linia("M -2 -70 L -20 -100 M 4 -96 L 22 -118", K.marro[2], 5, 0.8) + copa(0, -196, 1.15, "prat") +
  pla(ell(6, -150, 52, 10), K.pratFosc[2], 0.35), 62);
const arbresD = () => decorat(`<g transform="translate(-84 -6) scale(.8)">${cil(-11, -150, 22, 152, "marro", 7)}${copa(0, -196, 1.1, "turq")}</g>` +
  `<g transform="translate(80 -4) scale(.88)">${cil(-11, -150, 22, 152, "marro", 7)}${copa(0, -196, 1.1, "prat")}</g>` +
  cil(-11, -150, 22, 152, "marro", 7) + linia("M -2 -70 L -18 -96", K.marro[2], 4, 0.8) + copa(0, -200, 1.05, "prat"), 150);
const llit = () => decorat(cil(-112, -120, 18, 120, "marroFosc", 5) + bol(-103, -122, 11, 8, "marro", 2) + cil(96, -64, 14, 64, "marroFosc", 4) +
  sol(rr(-100, -58, 200, 28, 8), "marro", 4) + sol(rr(-98, -78, 196, 24, 10), "blanc", 3) +
  sol(forma([[-98, -84], [-72, -90], [-58, -78], [-74, -66], [-98, -66]]), "boira", 2) +
  sol(forma([[-46, -90], [60, -92], [100, -84], [104, -50], [96, -38], [-50, -38], [-56, -60]]), "blau", 5) +
  dins(forma([[-46, -90], [60, -92], [100, -84], [104, -50], [96, -38], [-50, -38], [-56, -60]]), [-30, 0, 30, 60, 90].map((x) => pla(rr(x, -96, 10, 64, 4), K.cian[1], 0.5)).join("")) +
  sol(rr(-104, -12, 8, 12, 3), "marroFosc", 1) + sol(rr(96, -12, 8, 12, 3), "marroFosc", 1), 110);
const finestraD = () => decorat(sol(rr(-84, -230, 168, 230, 6), "beix", 8) + dins(rr(-84, -230, 168, 230, 6),
  [-206, -170, -134, -98, -62, -26].map((y, i) => pla(rr(-84 + (i % 2) * 24 - 30, y, 56, 26, 6), K.beix[2], 0.35) + pla(rr(-84 + (i % 2) * 24 + 34, y, 56, 26, 6), K.beix[2], 0.35)).join("")) +
  sol(rr(-58, -196, 116, 116, 8), "marro", 4) + pla(rr(-50, -188, 100, 100, 5), "url(#vec-v-cian)") +
  pla("M -40 -100 L -18 -188 L 0 -188 L -22 -100 Z", "#fff", 0.25) + pla(rr(-3, -188, 6, 100, 2), K.marro[1]) + pla(rr(-50, -141, 100, 6, 2), K.marro[1]) +
  sol(forma([[-58, -196], [-92, -196], [-92, -80], [-58, -80]]), "verd", 3) + sol(forma([[58, -196], [92, -196], [92, -80], [58, -80]]), "verd", 3) +
  [-176, -150, -124, -98].map((y) => pla(rr(-88, y, 26, 4, 2), K.verd[2], 0.7) + pla(rr(62, y, 26, 4, 2), K.verd[2], 0.7)).join("") +
  sol(rr(-70, -82, 140, 12, 4), "marroFosc", 2) + sol(rr(-62, -72, 124, 22, 6), "teula", 3) +
  [[-44, "coral"], [-18, "sol"], [8, "rosa"], [34, "coral"]].map(([x, c]) => flor(x + 4, -72, c)).join(""), 96);
const cadira = () => decorat(cil(-30, -150, 9, 150, "marroFosc", 4) + cil(20, -150, 9, 150, "marroFosc", 4) +
  [-144, -124, -104].map((y) => sol(rr(-28, y, 54, 11, 4), "marro", 2)).join("") +
  cil(14, -60, 9, 60, "marroFosc", 4) + cil(-30, -60, 10, 60, "marro", 4) + cil(26, -60, 10, 60, "marro", 4) +
  sol(rr(-36, -70, 76, 14, 5), "marro", 3) + sol(rr(-30, -84, 66, 16, 8), "coral", 3), 42);
const florD = () => decorat(sol(tub([[0, 0], [-4, -40], [2, -86]], 7, 6), "verdFosc", 2) +
  sol(forma([[-2, -30], [-30, -44], [-40, -62, 0], [-16, -56]]), "verd", 3) + sol(forma([[0, -48], [26, -62], [38, -84, 0], [14, -74]]), "verd", 3) +
  [0, 60, 120, 180, 240, 300].map((a) => {
    const r = (a * Math.PI) / 180;
    return bol(2 + 20 * Math.cos(r), -100 + 20 * Math.sin(r), 15, 13, "rosa", 3);
  }).join("") + bol(2, -100, 12, 12, "sol", 3), 34);
const foc = () => decorat(halo(0, -56, 90, "vec-halo-sol", 0.8) + [-62, -40, 40, 62].map((x) => pedra(x, 2, 0.55, "roca")).join("") +
  `<g data-part="cap" data-pivot="0 -16">` + sol("M -44 -16 C -56 -54 -30 -78 -24 -112 C -8 -86 -6 -76 0 -124 C 16 -94 30 -82 30 -64 C 40 -78 44 -90 42 -96 C 60 -64 54 -30 44 -16 Z", "coral", 6) +
  sol("M -30 -16 C -38 -42 -18 -58 -12 -82 C -2 -64 4 -60 8 -86 C 22 -62 32 -46 30 -16 Z", "mandarina", 4) +
  sol("M -16 -16 C -20 -32 -8 -42 -2 -58 C 6 -44 16 -34 14 -16 Z", "sol", 3) + "</g>" +
  [[-10, 1], [10, -1]].map(([a, k]) => `<g transform="rotate(${a} 0 -10)">${cil(-50, -18, 100, 15, "marro", 7)}${pla(ell(46 * k, -10.5, 4.5, 6.5), K.beix[1])}</g>`).join(""), 70);

// ── places: Kurzgesagt-like layered landscapes. Sky with bloom and god rays → far mountains → haze → far hills with
// tiny trees on the ridge → haze → mid hills → ground (gradient, path, detail) → hero object with contact shadow.
// Faceted forms (mountains, pines, roofs) have a lit and a shaded face; cylinders (towers, trunks) a horizontal
// gradient. Positions of the hero objects match escena.js PROPS (relations aim at them). ──
const capa = (p, svg) => `<g class="vec-p" data-p="${p}">${svg}</g>`;
const nuvolD = (x, y, s = 1, op = 1) => {
  const bumps = [[-62, 4, 34], [-22, -14, 42], [26, -24, 48], [70, 0, 32], [0, 8, 40], [44, 8, 34], [-44, 12, 28]];
  const cs = bumps.map(([cx, cy, r]) => `<circle cx="${cx}" cy="${cy}" r="${r}"/>`).join("");
  return `<g transform="translate(${x} ${y}) scale(${s})" opacity="${op}"><g fill="#fff">${cs}</g>` +
    `<g fill="#D3DCF7" clip-path="url(#vec-nuvol-base)">${cs}</g><g fill="#fff" opacity=".9"><circle cx="18" cy="-46" r="16"/><circle cx="-30" cy="-34" r="12"/></g></g>`;
};
/** A smooth ridge silhouette with a light rim and optional tiny trees standing on it. */
const serra = (y0, amp, seed, color, {arbres = null, ac = null, vora = null, f = 1} = {}) => {
  const Y = (x) => y0 - amp * (0.55 * Math.sin(x * 0.0042 * f + seed) + 0.3 * Math.sin(x * 0.011 * f + seed * 2.1) + 0.15 * Math.sin(x * 0.027 * f + seed * 3.7));
  let top = `M -320 ${Y(-320).toFixed(1)}`;
  for (let x = -300; x <= 1520; x += 20) top += ` L ${x} ${Y(x).toFixed(1)}`;
  let t = "";
  if (arbres) for (let x = -300; x <= 1500; x += 22) {
    if (rnd(x * 0.37 + seed) < 0.5) continue;
    const y = Y(x) + 4, r = 5 + 6 * rnd(x + seed);
    t += arbres === "pi" ? `<path d="M ${x - r} ${y} L ${x} ${y - r * 3.2} L ${x + r} ${y} Z"/>` : `<rect x="${x - 1.5}" y="${y - r}" width="3" height="${r}"/><circle cx="${x}" cy="${y - r - r * 0.7}" r="${r}"/>`;
  }
  return (t ? `<g fill="${ac ?? color}">${t}</g>` : "") + pla(`${top} L 1520 900 L -320 900 Z`, color) + (vora ? linia(top, vora, 3, 0.55) : "");
};
const pic = (x, y, w, yb, c, neu = true) => {
  const dL = `M ${x - w} ${yb} Q ${x - w * 0.5} ${y + (yb - y) * 0.3} ${x - 8} ${y + 6} Q ${x} ${y - 4} ${x + 8} ${y + 6} L ${x + w * 0.1} ${yb} Z`;
  const dR = `M ${x + 8} ${y + 6} Q ${x + w * 0.55} ${y + (yb - y) * 0.35} ${x + w} ${yb} L ${x + w * 0.1} ${yb} Z`;
  if (!neu) return cares(dL, dR, c);
  const h = (yb - y) * 0.26, id = `vec-neu${hs(dL)}`;
  const tall = `M ${x - w} ${y - 40} L ${x + w} ${y - 40} L ${x + w} ${y + h * 0.8} L ${x + w * 0.3} ${y + h * 1.1} L ${x + w * 0.12} ${y + h * 0.75} L ${x - w * 0.05} ${y + h * 1.2} L ${x - w * 0.18} ${y + h * 0.8} L ${x - w * 0.32} ${y + h * 1.05} L ${x - w} ${y + h * 0.7} Z`;
  return cares(dL, dR, c) + `<clipPath id="${id}"><path d="${tall}"/></clipPath><g clip-path="url(#${id})">${pla(dL, "#F4F6FF")}${pla(dR, "#B9C6EE")}</g>`;
};
const pi = (x, y, s = 1, c = "turqFosc") => {
  const [l, b, d] = K[c];
  let out = `<g transform="translate(${x} ${y}) scale(${s})"><g class="vec-balanc" data-f="${x}">${cil(-5, -22, 10, 24, "marroFosc", 3)}`;
  [[0, 40, 46], [-34, 32, 38], [-64, 24, 32]].forEach(([ty, w, h]) => {
    const yb = ty - 10, ya = yb - h;
    out += pla(`M 0 ${ya} Q -${w * 0.4} ${yb - h * 0.4} -${w} ${yb} Q -${w * 0.5} ${yb + 6} 0 ${yb + 4} Z`, b) + pla(`M 0 ${ya} Q ${w * 0.4} ${yb - h * 0.4} ${w} ${yb} Q ${w * 0.5} ${yb + 6} 0 ${yb + 4} Z`, d) +
      linia(`M -${w * 0.85} ${yb - 2} Q -${w * 0.4} ${yb - h * 0.45} 0 ${ya + 3}`, l, 3, 0.6);
  });
  return out + "</g></g>";
};
const arbre = (x, y, s = 1, c = "prat") => `<g transform="translate(${x} ${y}) scale(${s})">
  ${pla(ell(0, 0, 54, 9), "#0B3A4A", 0.22)}<g class="vec-balanc" data-f="${x}">
  ${cil(-9, -98, 18, 100, "marro", 6)}${linia("M -2 -44 L -16 -66 M 2 -62 L 16 -80", K.marro[2], 4, 0.8)}
  ${bol(-30, -116, 40, 34, `${c}Fosc`, 7)}${bol(30, -122, 42, 36, `${c}Fosc`, 7)}${bol(0, -156, 52, 44, c, 9)}${bol(-20, -128, 30, 24, c, 6)}
  ${[[-24, -170, 9], [10, -182, 7], [-38, -136, 6], [34, -150, 6]].map(([fx, fy, r]) => pla(ell(fx, fy, r, r * 0.7), K[c][0], 0.7)).join("")}
  ${pla(ell(4, -110, 40, 9), K[`${c}Fosc`][2], 0.35)}</g></g>`;
const tuf = (x, y, c = "prat", s = 1) => `<g class="vec-herba" data-x="${x.toFixed(0)}" data-y="${y.toFixed(0)}">` + pla(`M ${x - 12 * s} ${y} Q ${x - 10 * s} ${y - 14 * s} ${x - 4 * s} ${y - 20 * s} Q ${x - 2 * s} ${y - 8 * s} ${x} ${y - 4 * s} Q ${x + 2 * s} ${y - 18 * s} ${x + 6 * s} ${y - 22 * s} Q ${x + 8 * s} ${y - 8 * s} ${x + 12 * s} ${y} Z`, K[c][2]) + "</g>";
const flor = (x, y, c) => `${pla(rr(x - 1.5, y - 16, 3, 16, 1.5), K.pratFosc[2])}${[0, 72, 144, 216, 288].map((a) => pla(ell(x + 5 * Math.cos((a * Math.PI) / 180), y - 18 + 5 * Math.sin((a * Math.PI) / 180), 4, 4), K[c][1])).join("")}${pla(ell(x, y - 18, 3, 3), K.sol[0])}`;
const bolet = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})">${pla(ell(0, 0, 18, 4), "#0B3A4A", 0.25)}${cil(-5, -16, 10, 16, "beix", 4)}${cares("M -18 -14 Q -12 -38 0 -40 L 0 -14 Z", "M 0 -40 Q 12 -38 18 -14 L 0 -14 Z", "coral")}${pla(ell(-6, -24, 3, 2.5), "#fff")}${pla(ell(6, -22, 2.5, 2), "#fff", 0.8)}</g>`;
const pedra = (x, y, s = 1, c = "roca") => `<g transform="translate(${x} ${y}) scale(${s})">${pla(ell(4, 1, 22, 4), "#0B3A4A", 0.25)}${cares("M -20 0 Q -18 -18 -4 -22 L 4 -10 L 2 0 Z", "M -4 -22 Q 14 -22 20 0 L 2 0 L 4 -10 Z", c)}</g>`;
const finestra = (x, y, w = 22, h = 28, c = "cian") => `${pla(rr(x - w / 2 - 4, y - h / 2 - 4, w + 8, h + 8, 6), K.beix[2])}${pla(rr(x - w / 2, y - h / 2, w, h, 5), `url(#vec-v-${c})`)}` +
  `${pla(`M ${x - w / 2 + 3} ${y + h / 2 - 3} L ${x + w / 2 - 3} ${y - h / 2 + 3} L ${x + w / 2 - 3} ${y - h / 2 + 10} L ${x - w / 2 + 10} ${y + h / 2 - 3} Z`, "#fff", 0.35)}` +
  `${pla(rr(x - 1.5, y - h / 2, 3, h, 1), K.beix[1])}<g class="vec-llum" opacity="0">${halo(x, y, w * 1.8, "vec-halo-sol", 0.9)}${pla(rr(x - w / 2, y - h / 2, w, h, 5), K.sol[1])}</g>`;
const bandera = (x, y, c = "coral") => `${cil(x - 2.5, y, 5, 46, "marroFosc", 2)}<g class="vec-bandera" data-x="${x}" data-y="${y}">${sol(`M ${x + 2} ${y + 2} Q ${x + 22} ${y - 4} ${x + 40} ${y + 6} Q ${x + 24} ${y + 14} ${x + 40} ${y + 24} Q ${x + 20} ${y + 22} ${x + 2} ${y + 24} Z`, c, 3)}</g>`;
const fum = (x, y) => `<g class="vec-fum" data-x="${x}" data-y="${y}"></g>`;
const ombra = (x, y, w, h = 10) => pla(ell(x, y, w, h), "#0B3A4A", 0.28);
/** A block with depth: lit front (vertical gradient) and a darker side face to the right. */
const bloc = (x, y, w, h, c, dx = 16) => pla(`M ${x + w} ${y + 4} L ${x + w + dx} ${y - 8} L ${x + w + dx} ${y + h - 10} L ${x + w} ${y + h} Z`, K[c][2]) + pla(rr(x, y, w, h, 6), `url(#vec-v-${c})`);

const torre = (x, y, w, h, c = "boira", sostre = "violeta") => {
  const merlets = Array.from({ length: Math.floor(w / 14) }, (_, i) => rr(x + 1 + i * 14, y - 13, 9, 15, 2.5)).join(" ");
  const blocs = Array.from({ length: Math.floor(h / 24) }, (_, r) => Array.from({ length: Math.floor(w / 26) }, (_, k) =>
    pla(rr(x + 4 + k * 26 + (r % 2) * 12, y + 12 + r * 24, 16, 7, 3.5), "#fff", 0.18)).join("")).join("");
  const cx = x + w / 2;
  return `${pla(merlets, `url(#vec-cil-${c})`)}${cil(x - 4, y, w + 8, 12, c, 4)}${cil(x, y + 8, w, h - 8, c, 6)}${blocs}
    ${cares(`M ${x - 8} ${y - 12} Q ${cx - w * 0.3} ${y - 50} ${cx} ${y - 96} L ${cx} ${y - 10} Z`, `M ${cx} ${y - 96} Q ${cx + w * 0.3} ${y - 50} ${x + w + 8} ${y - 12} L ${cx} ${y - 10} Z`, sostre)}
    ${pla(`M ${x - 8} ${y - 12} Q ${cx} ${y - 2} ${x + w + 8} ${y - 12} L ${x + w + 8} ${y - 8} Q ${cx} ${y + 4} ${x - 8} ${y - 8} Z`, K[sostre][2])}`;
};
const castell = () => `
  ${ombra(800, 478, 190, 14)}
  ${pla("M 650 500 C 690 452 760 444 800 444 C 840 444 910 452 950 500 Z", K.pratFosc[1])}
  ${cil(740, 340, 120, 140, "boira", 8)}
  ${Array.from({ length: 5 }, (_, r) => Array.from({ length: 4 }, (_, k) => pla(rr(746 + k * 28 + (r % 2) * 12, 352 + r * 24, 18, 7, 3.5), "#fff", 0.18)).join("")).join("")}
  ${pla(Array.from({ length: 8 }, (_, i) => rr(742 + i * 15, 326, 10, 16, 2.5)).join(" "), "url(#vec-cil-boira)")}
  ${torre(700, 300, 64, 180, "boira", "violeta")}${torre(836, 300, 64, 180, "boira", "violeta")}
  ${bandera(732, 158, "coral")}${bandera(868, 158, "sol")}
  ${[[756, 380, "coral"], [844, 380, "coral"]].map(([x, y, c]) => sol(`M ${x - 12} ${y} L ${x + 12} ${y} L ${x + 12} ${y + 44} L ${x} ${y + 36} L ${x - 12} ${y + 44} Z`, c, 3) + pla(ell(x, y + 14, 5, 5), K.sol[1])).join("")}
  ${finestra(732, 350, 14, 26)}${finestra(868, 350, 14, 26)}${finestra(732, 412, 14, 26)}${finestra(868, 412, 14, 26)}${finestra(800, 372, 18, 22)}
  ${pla("M 772 480 L 772 436 Q 800 400 828 436 L 828 480 Z", K.covaFosc[2])}
  ${sol("M 778 480 L 778 438 Q 800 410 822 438 L 822 480 Z", "marroFosc", 4)}
  ${linia("M 789 432 L 789 480 M 800 422 L 800 480 M 811 432 L 811 480", K.marroFosc[0], 2, 0.6)}
  ${pla("M 786 496 L 814 496 L 900 640 L 700 640 Z", K.sorra[1])}${pla("M 796 496 L 804 496 L 828 640 L 772 640 Z", K.sorra[0], 0.7)}`;
const muntanya = () => `
  ${pic(830, 225, 300, 500, "lavanda")}
  ${linia("M 830 500 Q 790 466 836 436 Q 884 406 846 372 Q 816 346 850 316", K.sorra[0], 6, 0.7)}
  ${pi(600, 500, 0.9)}${pi(650, 504, 0.7)}${pi(1060, 500, 1)}${pi(1010, 506, 0.75)}${pi(1110, 508, 0.8)}
  ${pedra(720, 500, 1.2)}${pedra(950, 502, 0.9)}`;
const casa = () => `
  ${ombra(806, 494, 130, 10)}
  ${cil(844, 300, 26, 70, "teula", 5)}${pla(rr(840, 296, 34, 10, 4), K.teula[2])}${fum(857, 292)}
  ${bloc(712, 386, 176, 108, "beix", 18)}
  ${Array.from({ length: 4 }, (_, r) => pla(rr(716, 400 + r * 24, 168, 3, 1.5), K.beix[2], 0.35)).join("")}
  ${cares("M 692 394 L 800 296 L 800 400 Q 740 402 692 394 Z", "M 800 296 L 924 386 Q 860 404 800 400 Z", "teula")}
  ${Array.from({ length: 4 }, (_, r) => linia(`M ${712 + r * 20} ${388 - r * 22} L ${800} ${388 - r * 22}`, K.teula[0], 3, 0.45)).join("")}
  ${sol("M 780 494 L 780 436 Q 800 412 820 436 L 820 494 Z", "marro", 4)}${bol(811, 464, 4, 4, "sol", 1)}
  ${pla(rr(772, 492, 56, 8, 3), K.gris[1])}
  ${finestra(746, 432, 30, 30)}${finestra(854, 432, 30, 30)}
  ${bol(698, 486, 22, 16, "prat", 4)}${bol(906, 486, 24, 17, "prat", 4)}
  ${flor(684, 498, "rosa")}${flor(716, 498, "sol")}${flor(922, 498, "coral")}`;
const escola = () => `
  ${ombra(806, 494, 170, 12)}
  ${bloc(676, 360, 248, 134, "sorra", 20)}
  ${cares("M 656 368 L 800 318 L 800 372 Q 720 374 656 368 Z", "M 800 318 L 964 360 Q 880 374 800 372 Z", "coral")}
  ${bloc(772, 268, 56, 60, "sorra", 10)}${cares("M 764 274 L 800 232 L 800 278 Z", "M 800 232 L 846 268 L 800 278 Z", "coral")}
  ${cil(797, 192, 6, 46, "marroFosc", 3)}${sol("M 802 196 Q 820 202 836 194 Q 820 186 802 184 Z", "prat", 2)}
  ${bol(800, 298, 14, 14, "blanc", 2)}${linia("M 800 298 L 800 290 M 800 298 L 806 301", TINTA, 2.5)}
  ${bol(800, 340, 18, 18, "blanc", 3)}${linia("M 800 340 L 800 329 M 800 340 L 808 344", TINTA, 3)}
  ${[710, 756, 844, 890].map((x) => finestra(x, 404, 26, 30)).join("")}
  ${sol("M 778 494 L 778 430 Q 800 414 822 430 L 822 494 Z", "blau", 4)}
  ${pla(rr(686, 452, 60, 4, 2), K.sorra[2], 0.5)}${pla(rr(854, 452, 60, 4, 2), K.sorra[2], 0.5)}`;
const ciutat = () => [
  [640, 380, 90, "rosa"], [726, 330, 80, "cian"], [802, 296, 92, "violeta"], [890, 352, 84, "menta"], [970, 392, 70, "sol"],
].map(([x, y, w, paret]) => `
  ${bloc(x, y, w, 494 - y, paret, 12)}${pla(rr(x - 4, y - 8, w + 16, 12, 5), K[paret][2])}
  ${Array.from({ length: Math.floor((494 - y - 50) / 40) }, (_, i) => finestra(x + 22, y + 26 + i * 40, 14, 20) + finestra(x + w - 22, y + 26 + i * 40, 14, 20)).join("")}
  ${sol(rr(x + w / 2 - 12, 466, 24, 28, 6), "marro", 2)}`).join("") +
  `${cil(812, 262, 4, 34, "gris", 2)}${bol(814, 258, 5, 5, "coral", 1)}${cil(980, 368, 26, 24, "gris", 4)}${fum(990, 360)}
  ${[620, 1070].map((x) => `${cil(x - 3, 420, 6, 76, "negre", 3)}${halo(x, 420, 40, "vec-halo-sol", 0.8)}${bol(x, 420, 9, 9, "sol", 1)}`).join("")}`;
const cova = () => `
  ${ombra(830, 498, 250, 12)}
  ${cares("M 570 500 Q 620 360 760 314 Q 800 300 830 304 L 820 500 Z", "M 830 304 Q 960 316 1030 400 Q 1070 450 1090 500 L 820 500 Z", "roca")}
  ${[[660, 420], [720, 370], [930, 380], [1000, 440]].map(([x, y]) => pla(rr(x, y, 50, 7, 3.5), K.roca[0], 0.45)).join("")}
  ${pla("M 730 500 C 726 400 914 400 910 500 Z", "url(#vec-cova)")}
  ${[[770, 470, "cian"], [866, 476, "violeta"], [812, 488, "menta"]].map(([x, y, c]) => `<g class="vec-cristall">${halo(x, y - 14, 60, "vec-halo", 0.75)}</g>${cares(pua(x - 4, y, 32, 5), pua(x + 4, y, 32, 5), c)}${cares(pua(x + 10, y + 2, 22, 4, 18), pua(x + 14, y + 2, 22, 4, 18), c)}`).join("")}
  ${[[760, 418, 30], [800, 410, 22], [846, 414, 28], [884, 426, 18]].map(([x, y, h]) => cares(`M ${x - 7} ${y} L ${x} ${y + h} L ${x} ${y} Z`, `M ${x} ${y} L ${x} ${y + h} L ${x + 7} ${y} Z`, "roca")).join("")}
  ${pedra(640, 500, 1.3)}${pedra(1040, 502, 1.1)}`;
const vaixell = () => `
  ${cil(806, 314, 8, 146, "marroFosc", 3)}
  ${cares("M 818 324 C 852 352 878 404 882 446 L 818 446 Z", "M 818 324 C 834 352 840 404 838 446 L 818 446 Z", "blanc")}
  ${cares("M 804 340 C 776 380 766 420 766 446 L 804 446 Z", "M 804 340 C 794 380 790 420 790 446 L 804 446 Z", "sol")}
  ${sol("M 814 314 Q 834 316 848 322 Q 834 330 814 330 Z", "coral", 2)}
  ${cares("M 720 446 L 906 446 L 900 460 L 726 460 Z", "M 726 460 L 900 460 C 890 484 868 494 838 496 L 784 496 C 752 492 734 478 726 460 Z", "coral")}
  ${pla(rr(744, 462, 140, 5, 2.5), "#fff", 0.8)}${[776, 812, 848].map((x) => bol(x, 478, 6, 6, "blanc", 1)).join("")}`;
const paraSol = () => `
  ${ombra(830, 520, 90, 10)}
  ${cil(810, 352, 9, 160, "marroFosc", 3)}
  ${cares("M 728 376 C 740 330 790 312 815 312 L 815 372 Q 770 378 728 376 Z", "M 815 312 C 850 312 892 330 902 362 Q 860 372 815 372 Z", "coral")}
  ${pla("M 772 370 C 776 340 800 318 815 314 L 815 371 Z", "#fff", 0.85)}${pla("M 852 368 C 856 344 858 330 856 322 C 874 332 886 344 892 358 Z", "#fff", 0.6)}
  ${bol(814, 312, 8, 8, "sol", 2)}${bloc(900, 476, 40, 26, "cian", 8)}${bol(920, 476, 18, 4, "blau", 1)}
  ${pla(rr(640, 520, 120, 26, 6), K.rosa[1])}${pla(rr(640, 528, 120, 5, 2), "#fff", 0.7)}${pla(rr(640, 538, 120, 5, 2), "#fff", 0.7)}`;
const riuAigua = () => `
  ${pla("M -320 470 C 240 456 420 486 640 474 C 860 462 1040 484 1520 468 L 1520 560 C 1040 572 860 544 640 560 C 420 574 240 542 -320 560 Z", "url(#vec-aigua)")}
  ${pla("M -320 470 C 240 456 420 486 640 474 C 860 462 1040 484 1520 468 L 1520 478 C 1040 494 860 472 640 484 C 420 496 240 466 -320 480 Z", "#fff", 0.55)}
  <g class="vec-flux">${ones(494, 12, -200, 140, "aigua", 0.6)}</g><g class="vec-flux">${ones(526, 12, -130, 140, "aigua", 0.6)}</g>
  ${[740, 770, 860, 890].map((x, i) => `<g class="vec-herba" data-x="${x}" data-y="476">` + pla(`M ${x - 3} 476 Q ${x + (i % 2 ? 6 : -4)} 432 ${x + (i % 2 ? 10 : -6)} ${392 + (i % 2) * 14} L ${x + (i % 2 ? 15 : -1)} ${392 + (i % 2) * 14} Q ${x + (i % 2 ? 11 : 1)} 432 ${x + 3} 476 Z`, K.pratFosc[2]) + "</g>").join("")}
  ${[748, 878].map((x) => bol(x + 6, 420, 7, 16, "marro", 2)).join("")}${pedra(700, 478, 0.8, "gris")}${pedra(930, 476, 1, "gris")}${pedra(980, 480, 0.7, "gris")}`;
const ones = (y0, n = 10, x0 = -100, pas = 150, c = "aigua", op = 0.75, s = 1) =>
  Array.from({ length: n }, (_, i) => pla(rr(x0 + i * pas + 30 * rnd(i + y0), y0 + (i % 2) * 10 * s, (50 + 30 * rnd(i)) * s, 6 * s, 3 * s), K[c][0], op)).join("");

// Hand-drawn assets: standalone SVG files next to this module (editable in Inkscape, Illustrator or Figma), drawn on
// the same rig and stage coordinates. The code-drawn versions stay as the fallback if a file cannot be read.
const ACTIU = Object.fromEntries(await Promise.all(["drac", "nena", "castell", "bosc"].map(async (n) => {
  try {
    const r = await fetch(new URL(`./vectorial/${n}.svg`, import.meta.url));
    if (!r.ok) return [n, null];
    const t = await r.text();
    return [n, t.replace(/<!--[\s\S]*?-->/g, "").replace(/^[\s\S]*?<svg[^>]*>/, "").replace(/<\/svg>\s*$/, "").trim()];
  } catch {
    return [n, null];
  }
})));

const OBJECTES = {
  castell: () => ACTIU.castell ?? castell(), casa, escola, ciutat, cova, muntanya,
  bosc: () => ACTIU.bosc ?? arbre(340, 500, 1) + pi(500, 500, 1.1) + arbre(990, 500, 1.2) + arbre(660, 500, 0.95, "turq") + pi(1110, 504, 1.3) + bolet(420, 502) + bolet(1040, 506, 0.8) + pedra(580, 502),
  mar: vaixell, platja: paraSol, riu: () => "", cel: () => nuvolD(820, 330, 1.5),
};

/** The one light of every outdoor scene: top-left, where every crescent shadow and highlight says it is. */
const SOL = [180, 100];
const cel = (lloc) => `<rect x="-400" y="-400" width="2000" height="1100" fill="url(#vec-cel-${PAL[lloc] ? lloc : "prat"})"/>
  ${halo(600, 520, 760, "vec-horitzo", 1)}
  <g class="vec-posta" opacity="0"><rect x="-400" y="-400" width="2000" height="1100" fill="url(#vec-posta)"/></g>
  <g class="vec-nit" opacity="0"><rect x="-400" y="-400" width="2000" height="1100" fill="url(#vec-nit)"/>
    ${Array.from({ length: 80 }, (_, i) => {
      const x = -200 + 1600 * rnd(i + 3), y = -100 + 520 * rnd(i + 11), r = [1.2, 1.8, 2.6][i % 3];
      return i % 9 === 0 ? `<g class="vec-estel" data-f="${rnd(i)}">${pla(pua(x, y + 5, 10, 2.4), "#fff")}${pla(pua(x, y - 5, 10, 2.4, 180), "#fff")}${pla(pua(x - 5, y, 10, 2.4, -90), "#fff")}${pla(pua(x + 5, y, 10, 2.4, 90), "#fff")}</g>`
        : `<circle class="${i % 5 === 0 ? "vec-estel" : ""}" data-f="${rnd(i)}" cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${r}" fill="#fff"/>`;
    }).join("")}
    ${halo(980, 120, 200, "vec-halo", 0.8)}${bol(980, 120, 44, 44, "boira", 8)}${pla(ell(966, 110, 8, 7), K.boira[2], 0.6)}${pla(ell(994, 134, 6, 5), K.boira[2], 0.6)}</g>
  <g class="vec-sol"${lloc === "cova" ? ' display="none"' : ""}>${halo(SOL[0], SOL[1], 340, "vec-bloom", 1)}
    <g class="vec-raigsol">${Array.from({ length: 7 }, (_, i) => { const a = 0.15 + i * 0.22, b = a + 0.07 + 0.05 * rnd(i);
      return `<path d="M ${SOL[0]} ${SOL[1]} L ${SOL[0] + 1100 * Math.cos(a)} ${SOL[1] + 1100 * Math.sin(a)} L ${SOL[0] + 1100 * Math.cos(b)} ${SOL[1] + 1100 * Math.sin(b)} Z" fill="url(#vec-raig)" opacity="${(0.5 + 0.5 * rnd(i + 5)).toFixed(2)}"/>`; }).join("")}</g>
    ${halo(SOL[0], SOL[1], 110, "vec-halo-sol", 1)}<circle cx="${SOL[0]}" cy="${SOL[1]}" r="50" fill="url(#vec-g-sol)"/><circle cx="${SOL[0]}" cy="${SOL[1]}" r="36" fill="#FFF0BE" opacity=".6"/></g>`;
const nuvolsLluny = () => capa(0.15, `<g class="vec-deriva">` + nuvolD(470, 175, 0.85, 0.95) + nuvolD(620, 92, 0.6, 0.9) + nuvolD(1240, 190, 0.7, 0.85) + nuvolD(-60, 70, 0.55, 0.85) + "</g>");
const terra = (c = "prat", y = 498) => pla(`M -320 ${y} C 200 ${y - 10} 700 ${y + 8} 1520 ${y - 4} L 1520 900 L -320 900 Z`, `url(#vec-terra-${c})`) +
  pla(`M -320 ${y} C 200 ${y - 10} 700 ${y + 8} 1520 ${y - 4} L 1520 ${y + 6} C 700 ${y + 16} 200 ${y} -320 ${y + 8} Z`, K[c][0], 0.8) +
  pla(`M -320 ${y + 48} C 300 ${y + 36} 800 ${y + 62} 1520 ${y + 44} L 1520 ${y + 56} C 800 ${y + 74} 300 ${y + 48} -320 ${y + 60} Z`, K[c][2], 0.35);
/** Ground detail in clusters (a tuft family, a flower, a stone), never a stamped grid. Flowers keep to the warm accent. */
const gespaDetall = (seed) => {
  let out = "";
  for (let c = 0; c < 6; c++) {
    const cx = -40 + 1280 * ((c + 0.2 + 0.6 * rnd(seed + c)) / 6), cy = 522 + 54 * rnd(seed + c * 5);
    const n = 2 + Math.floor(5 * rnd(seed * 3 + c));
    for (let i = 0; i < n; i++) out += tuf(cx + (i - n / 2) * 12 + 8 * rnd(c * 11 + i), cy + 12 * rnd(c + i * 3), i % 2 ? "prat" : "pratFosc", 0.6 + 0.8 * rnd(c * 7 + i));
    if (rnd(seed + c * 13) < 0.55) out += flor(cx + 18, cy + 8, ["sol", "coral", "blanc"][c % 3]) + (rnd(c + seed) < 0.5 ? flor(cx + 30, cy + 14, "sol") : "");
  }
  return out + pedra(70, 560, 0.9) + pedra(1150, 548, 0.8);
};

// ── colour per place: one dominant hue, one secondary, one warm accent. Sky stops go top → horizon; every far plane
// is its colour mixed toward the horizon with distance (aerial perspective), never a haze sheet laid on top ──
const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const mix = (a, b, k) => "#" + hex(a).map((v, i) => Math.round(v + (hex(b)[i] - v) * k).toString(16).padStart(2, "0")).join("");
const PAL = {
  prat: { cel: ["#1B3C96", "#3373D2", "#7EC6F0", "#DDF3FA"], lluny: "#5C6FD0", mig: "#2B93B4", prop: "#178F7A" },
  bosc: { cel: ["#0F3566", "#1C6E92", "#6FC2BE", "#E4F3CF"], lluny: "#3C7E9C", mig: "#1B6A72", prop: "#0E5458" },
  muntanya: { cel: ["#17287A", "#3656C2", "#86ACEE", "#E8EEFF"], lluny: "#7C89E0", mig: "#4F5CC0", prop: "#2A7F98" },
  riu: { cel: ["#173F8E", "#2D7BC8", "#7FD0EC", "#E6F7F2"], lluny: "#5A78CC", mig: "#2A98A8", prop: "#16897A" },
  ciutat: { cel: ["#232A7E", "#4656C8", "#9AA8F0", "#FFE6D2"], lluny: "#8E98E2", mig: "#6670C8", prop: "#4B54A8" },
  cova: { cel: ["#1E1650", "#3A2C88", "#7A6AC8", "#C9B8F0"], lluny: "#6E5EB8", mig: "#4E3F98", prop: "#33296E" },
  mar: { cel: ["#123A8E", "#2482D2", "#74D2F2", "#E2F8FF"], lluny: "#4FA6C8", mig: "#2A8FB0", prop: "#14707E" },
  castell: { cel: ["#1F3290", "#3B66CC", "#8CC2F0", "#FFEED8"], lluny: "#6A72D4", mig: "#3A88B8", prop: "#1E8C78" },
};
PAL.casa = PAL.escola = PAL.cel = PAL.prat;
PAL.platja = PAL.mar;
const pal = (l) => PAL[l] ?? PAL.prat;
const llum = (c, k = 0.2) => mix(c, "#FFFFFF", k), fosc = (c, k = 0.25) => mix(c, "#0A0E30", k);
/** A mountain in two faces (lit left, shade right), a gully, optional snow cap; colours given, already distance-mixed. */
const muntA = (x, y, w, yb, c, neu = true) => {
  const dL = `M ${x - w} ${yb} Q ${x - w * 0.5} ${y + (yb - y) * 0.3} ${x - 8} ${y + 6} Q ${x} ${y - 4} ${x + 8} ${y + 6} L ${x + w * 0.1} ${yb} Z`;
  const dR = `M ${x + 8} ${y + 6} Q ${x + w * 0.55} ${y + (yb - y) * 0.35} ${x + w} ${yb} L ${x + w * 0.1} ${yb} Z`;
  const solc = `M ${x - w * 0.32} ${yb} Q ${x - w * 0.22} ${y + (yb - y) * 0.62} ${x - w * 0.04} ${y + (yb - y) * 0.34} L ${x + w * 0.02} ${y + (yb - y) * 0.5} Q ${x - w * 0.06} ${y + (yb - y) * 0.74} ${x - w * 0.1} ${yb} Z`;
  let out = pla(dL, llum(c, 0.12)) + pla(dR, fosc(c, 0.2)) + pla(solc, fosc(c, 0.12), 0.7);
  if (neu) {
    const h = (yb - y) * 0.26, id = `vec-neu${hs(dL)}`;
    const tall = `M ${x - w} ${y - 40} L ${x + w} ${y - 40} L ${x + w} ${y + h * 0.8} L ${x + w * 0.3} ${y + h * 1.1} L ${x + w * 0.12} ${y + h * 0.75} L ${x - w * 0.05} ${y + h * 1.2} L ${x - w * 0.18} ${y + h * 0.8} L ${x - w * 0.32} ${y + h * 1.05} L ${x - w} ${y + h * 0.7} Z`;
    out += `<clipPath id="${id}"><path d="${tall}"/></clipPath><g clip-path="url(#${id})">${pla(dL, mix(c, "#FFFFFF", 0.85))}${pla(dR, mix(c, "#FFFFFF", 0.55))}</g>`;
  }
  return out;
};
/** A pine forest seen from afar: one jagged silhouette (tips of varied height), lighter along the sunny left flanks. */
const boscLinia = (y0, h, seed, c, pas = 26) => {
  let d = `M -340 900 L -340 ${y0}`, llums = "";
  for (let x = -340; x <= 1560; x += pas) {
    const hh = h * (0.5 + 0.5 * rnd(x * 0.13 + seed)), w = pas * 0.64, xx = x + pas * 0.3 * (rnd(x + seed) - 0.5);
    d += ` L ${xx - w} ${y0} L ${xx} ${y0 - hh} L ${xx + w} ${y0}`;
    llums += `M ${xx} ${y0 - hh} L ${xx - w * 0.7} ${y0 - hh * 0.3} L ${xx - w * 0.2} ${y0 - hh * 0.3} Z `;
  }
  return pla(d + " L 1560 900 Z", c) + pla(llums, llum(c, 0.14), 0.8);
};
/** Round-topped trees and hedges far away: overlapping crowns merged in one colour, a lit cap on each. */
const copesLinia = (y0, r, seed, c, pas = 1.3) => {
  let d = `M -340 900 L -340 ${y0} L 1560 ${y0} L 1560 900 Z`, caps = "";
  for (let x = -340; x <= 1560; x += r * pas) {
    const rr2 = r * (0.65 + 0.6 * rnd(x * 0.21 + seed)), yy = y0 - rr2 * 0.5;
    d += " " + ell(x, yy, rr2, rr2 * 0.92);
    caps += " " + ell(x - rr2 * 0.25, yy - rr2 * 0.3, rr2 * 0.55, rr2 * 0.42);
  }
  return pla(d, c) + pla(caps, llum(c, 0.12), 0.75);
};
/** Rolling hill with patchwork fields (stripes inside the hill only) and a tiny farm. */
const camps = (y0, amp, seed, c) => {
  const Y = (x) => y0 - amp * (0.6 * Math.sin(x * 0.004 + seed) + 0.4 * Math.sin(x * 0.009 + seed * 2));
  let top = `M -340 ${Y(-340).toFixed(1)}`;
  for (let x = -320; x <= 1560; x += 20) top += ` L ${x} ${Y(x).toFixed(1)}`;
  const d = `${top} L 1560 900 L -340 900 Z`;
  const ratlles = Array.from({ length: 9 }, (_, i) => {
    const x = -300 + i * 210 + 60 * rnd(i + seed);
    return pla(`M ${x} 900 L ${x + 90} ${y0 - 80} L ${x + 150} ${y0 - 80} L ${x + 110 + 40 * rnd(i)} 900 Z`, i % 2 ? llum(c, 0.12) : fosc(c, 0.08), 0.85);
  }).join("");
  return pla(d, c) + dins(d, ratlles) + linia(top, llum(c, 0.35), 3, 0.5);
};
/** A far village: little blocks with lit walls and dark roofs, one colour family. */
const poble = (x0, y0, n, seed, c) => Array.from({ length: n }, (_, i) => {
  const x = x0 + i * 34 + 10 * rnd(i + seed), w = 22 + 10 * rnd(i * 3 + seed), h = 14 + 12 * rnd(i * 5 + seed);
  return pla(rr(x, y0 - h, w, h + 6, 2), llum(c, 0.3)) + pla(`M ${x - 4} ${y0 - h + 1} L ${x + w / 2} ${y0 - h - 12} L ${x + w + 4} ${y0 - h + 1} Z`, fosc(c, 0.15));
}).join("");
/** Each place has its own composition (not the same three mountains with a different prop). */
const paisatge = (lloc) => {
  const P = pal(lloc), lluny = (c, k) => mix(c, P.cel[3], k);
  if (lloc === "ciutat") return capa(0.15, [[-200, 250], [-40, 210], [120, 270], [300, 230], [460, 280], [1000, 240], [1140, 200], [1300, 260]].map(([x, y], i) => pla(rr(x, y, 110 + 30 * rnd(i), 400, 8), lluny(P.lluny, 0.45))).join("")) +
    capa(0.35, [[-120, 330], [60, 300], [220, 350], [400, 320], [1080, 310], [1230, 340]].map(([x, y], i) => bloc(x, y, 100 + 20 * rnd(i), 300, "lavanda", 10)).join(""));
  if (lloc === "cova") return capa(0.15, muntA(260, 220, 360, 520, lluny(P.lluny, 0.3), false) + muntA(1160, 200, 380, 520, lluny(P.lluny, 0.3), false)) +
    capa(0.35, serra(440, 40, 2.2, lluny(P.mig, 0.1), { arbres: "pi", ac: fosc(P.mig, 0.1) }));
  if (lloc === "bosc") return capa(0.1, boscLinia(392, 110, 1, lluny(P.lluny, 0.55), 20)) +
    capa(0.22, boscLinia(436, 150, 2, lluny(P.lluny, 0.3), 28)) + capa(0.4, boscLinia(478, 200, 3, lluny(P.mig, 0.12), 38));
  if (lloc === "muntanya") return capa(0.08, [[60, 190, 240], [330, 140, 280], [560, 210, 220], [1000, 160, 300], [1260, 200, 240]].map(([x, y, w]) => muntA(x, y, w, 470, lluny(P.lluny, 0.5))).join("")) +
    capa(0.2, muntA(200, 270, 260, 480, lluny(P.mig, 0.3)) + muntA(1140, 250, 280, 480, lluny(P.mig, 0.3))) +
    capa(0.4, serra(470, 30, 4.1, lluny(P.prop, 0.12), { arbres: "pi", ac: fosc(P.prop, 0.05) }));
  if (lloc === "riu") return capa(0.1, muntA(640, 170, 340, 460, lluny(P.lluny, 0.5)) + muntA(330, 260, 200, 460, lluny(P.lluny, 0.55), false) + muntA(960, 250, 220, 460, lluny(P.lluny, 0.55), false)) +
    capa(0.25, boscLinia(458, 90, 5, lluny(P.mig, 0.3), 24)) + capa(0.45, copesLinia(480, 34, 6, lluny(P.prop, 0.1)));
  if (lloc === "castell") return capa(0.08, muntA(90, 200, 260, 450, lluny(P.lluny, 0.5)) + muntA(360, 250, 220, 450, lluny(P.lluny, 0.55))) +
    capa(0.22, camps(440, 22, 1.7, lluny(P.mig, 0.32)) + poble(1040, 430, 5, 3, lluny(P.mig, 0.3))) +
    capa(0.42, copesLinia(486, 30, 7, lluny(P.prop, 0.14)));
  if (lloc === "escola") return capa(0.1, camps(420, 18, 0.4, lluny(P.lluny, 0.45)) + poble(120, 412, 8, 9, lluny(P.lluny, 0.4)) + poble(940, 416, 7, 4, lluny(P.lluny, 0.4))) +
    capa(0.35, copesLinia(484, 32, 2, lluny(P.prop, 0.12)));
  // prat, casa and any other open place: patchwork farmland rolling into the distance, a hedge row in front
  return capa(0.08, camps(400, 26, 2.6, lluny(P.lluny, 0.5)) + poble(980, 392, 4, 1, lluny(P.lluny, 0.45))) +
    capa(0.22, camps(446, 30, 5.2, lluny(P.mig, 0.25))) + capa(0.42, copesLinia(488, 26, 3, lluny(P.prop, 0.1)));
};
const fonsLloc = (lloc) => {
  if (lloc === "cel") {
    return capa(0.08, cel(lloc)) + nuvolsLluny() + capa(0.3, nuvolD(160, 470, 1.6, 0.9) + nuvolD(640, 500, 1.9, 0.9) + nuvolD(1120, 480, 1.7, 0.9) + boira(560, 160, 0.7)) +
      nuvolD(120, 570, 1.8) + nuvolD(460, 590, 2.1) + nuvolD(820, 580, 1.9) + nuvolD(1140, 576, 1.8) + OBJECTES.cel();
  }
  if (lloc === "mar" || lloc === "platja") {
    const mar = pla("M -320 400 L 1520 400 L 1520 900 L -320 900 Z", "url(#vec-mar)") + pla(rr(-320, 398, 1840, 6, 3), "#E9FBFF", 0.9) +
      `<g opacity=".7">${Array.from({ length: 10 }, (_, i) => pla(rr(SOL[0] - (30 - i * 2) * (1 + i * 0.25), 410 + i * 14, (60 - i * 4) * (1 + i * 0.25), 4 + i * 0.5, 2), "#FFF3C9", 0.8 - i * 0.06)).join("")}</g>` +
      `<g class="vec-flux">${ones(420, 14, -260, 130, "aigua", 0.55, 0.6)}</g><g class="vec-flux">${ones(446, 12, -200, 150, "aigua", 0.6, 0.85)}</g><g class="vec-flux">${ones(486, 10, -150, 170, "aiguaFosca", 0.6, 1.2)}</g><g class="vec-flux">${ones(540, 9, -100, 190, "aiguaFosca", 0.6, 1.6)}</g>` +
      `<g class="vec-brillen">${Array.from({ length: 12 }, (_, i) => `<g data-f="${rnd(i + 40)}">${pla(pua(100 * i + 60 * rnd(i), 430 + 60 * rnd(i + 2), 8, 2), "#fff")}${pla(pua(100 * i + 60 * rnd(i), 430 + 60 * rnd(i + 2), 8, 2, 180), "#fff")}</g>`).join("")}</g>`;
    const sorra = lloc === "platja"
      ? pla("M -320 470 C 200 456 700 470 1520 460 L 1520 900 L -320 900 Z", "url(#vec-terra-sorra)") +
        pla("M -320 470 C 200 456 700 470 1520 460 L 1520 486 C 700 496 200 482 -320 498 Z", K.sorra[2], 0.45) +
        pla("M -320 470 C 200 456 700 470 1520 460 L 1520 468 C 700 478 200 466 -320 480 Z", "#fff", 0.85) +
        Array.from({ length: 10 }, (_, i) => linia(`M ${40 + i * 120} ${540 + 30 * rnd(i)} q 20 -6 40 0`, K.sorra[2], 3, 0.5)).join("") +
        [[700, 548], [980, 560], [1080, 530], [300, 556]].map(([x, y]) => cares(`M ${x - 10} ${y} Q ${x - 6} ${y - 14} ${x} ${y - 16} L ${x} ${y} Z`, `M ${x} ${y - 16} Q ${x + 6} ${y - 14} ${x + 10} ${y} L ${x} ${y} Z`, "rosa")).join("")
      : "";
    return capa(0.08, cel(lloc)) + nuvolsLluny() + capa(0.2, lloc === "mar" ? "" : pic(1140, 330, 150, 404, "turq", false) + boira(404, 60, 0.6)) + mar + sorra + OBJECTES[lloc]();
  }
  const ground = lloc === "ciutat" || lloc === "escola" ? "gris" : lloc === "cova" ? "roca" : "prat";
  const prop = lloc === "bosc" ? capa(0.7, [60, 180, 260, 760, 860, 1180, 1280].map((x, i) => (i % 2 ? pi(x, 492, 0.9 + 0.3 * rnd(i)) : arbre(x, 492, 0.7 + 0.2 * rnd(i), "turq"))).join("")) +
      `<g class="vec-raigs">${[300, 560, 900].map((x) => pla(`M ${x} -40 L ${x + 70} -40 L ${x + 220} 500 L ${x + 60} 500 Z`, "url(#vec-raig)", 0.55)).join("")}</g>`
    : lloc === "castell" || lloc === "casa" ? capa(0.7, arbre(80, 494, 0.85, "turq") + pi(160, 494, 0.8) + arbre(1150, 494, 0.9, "turq") + pi(1060, 496, 0.7))
    : "";
  return capa(0.08, cel(lloc)) + nuvolsLluny() + paisatge(lloc) + prop + terra(ground) + (lloc === "riu" ? riuAigua() : "") +
    `<g class="heroi">${OBJECTES[lloc]?.() ?? ""}</g>` + (ground === "prat" ? gespaDetall((lloc ?? "").length) : ground === "gris" ? pla(rr(-320, 524, 1840, 10, 5), "#fff", 0.35) + pedra(90, 560, 1, "gris") : pedra(120, 556, 1.2) + pedra(1090, 548));
};
/** Dark foreground framing (big leaves and bushes at the corners): the depth cue of the style, never over the action. */
const fulla = (x, y, s, a, c = "#0E4656", v = "#1D6C78") => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${s})">${pla("M 0 0 C -34 -40 -24 -120 0 -160 C 24 -120 34 -40 0 0 Z", c)}${pla("M 0 0 C 6 -40 5 -110 0 -154 C 2 -110 -2 -40 0 0 Z", v, 0.9)}</g>`;
const davantLloc = (lloc) => {
  if (lloc === "cel") return nuvolD(-40, 640, 2.2, 1) + nuvolD(1260, 640, 2.2, 1);
  if (lloc === "mar") return `<g class="vec-flux">${ones(590, 10, -160, 150, "aiguaFosca", 0.7, 2)}</g>`;
  const fosc = lloc === "cova" ? ["#2B1C52", "#4A3A7A"] : lloc === "platja" ? ["#14605E", "#22877F"] : ["#0E4656", "#1D6C78"];
  const canto = (x, dir) => [[-34, 1.5], [-12, 1.75], [10, 1.4], [32, 1.1], [56, 0.8]].map(([a, s], i) => fulla(x + dir * i * 20, 650, s, a * dir, ...fosc)).join("") +
    pla(ell(x + dir * 30, 640, 110, 56), fosc[0]) + pla(ell(x + dir * 70, 610, 40, 30), fosc[1]);
  return canto(-30, 1) + canto(1230, -1);
};

// ── effects: a pool of nodes, only transform/opacity per frame, deterministic ──
const FX = {
  linia: (c = "#fff") => `<path d="${rr(-30, -3, 60, 6, 3)}" fill="${c}"/>`,
  pols: () => `${pla(ell(0, 0, 9, 8), "#F4F6FF")}${pla(ell(9, 2, 6, 5), "#E4EAFA")}${pla(ell(-8, 3, 5, 4), "#E4EAFA")}`,
  anell: () => `<circle r="20" fill="none" stroke="#fff" stroke-width="5"/>`,
  espurna: (c = "#FFD166") => `${pla(pua(0, 0, 11, 3), c)}${pla(pua(0, 0, 11, 3, 180), c)}${pla(pua(0, 0, 11, 3, 90), c)}${pla(pua(0, 0, 11, 3, -90), c)}`,
  bombolla: () => `<circle r="6" fill="#BFEFFF" opacity=".55"/><circle cx="-2" cy="-2" r="1.8" fill="#fff"/>`,
  floc: () => `<circle r="4" fill="#fff"/>`,
  gota: () => `<path d="${rr(-1.6, -10, 3.2, 20, 1.6)}" fill="#BFE3FF" opacity=".75"/>`,
  mota: () => `<circle r="2.4" fill="#FFF6C8" opacity=".8"/>`,
  fulla: () => `<path d="M 0 -7 Q 7 0 0 7 Q -7 0 0 -7 Z" fill="${K.verd[1]}"/>`,
  fum: () => `<circle r="10" fill="#E4EAFA" opacity=".8"/>`,
  vapor: () => `<circle r="7" fill="#fff" opacity=".85"/>`,
  // living things of the place (ambient life): wings flap by scaling, never by redrawing
  ocell: () => `<path d="M -10 0 Q -5 -6 0 -0.5 Q 5 -6 10 0 Q 5 -2.4 0 2 Q -5 -2.4 -10 0 Z" fill="#22305E"/>`,
  papallona: (c = "#FFB347") => `<path d="M 0 0 C -4 -10 -13 -10 -11 -2 C -10 3 -4 3 0 0 Z M 0 0 C 4 -10 13 -10 11 -2 C 10 3 4 3 0 0 Z" fill="${c}"/>` +
    `<path d="M 0 1 C -3 7 -8 8 -7 3 Z M 0 1 C 3 7 8 8 7 3 Z" fill="${c}" opacity=".85"/><path d="${rr(-0.9, -4, 1.8, 9, 0.9)}" fill="#2A2450"/>`,
  cuquet: () => `<circle r="10" fill="#FFF59A" opacity=".22"/><circle r="5" fill="#FFF59A" opacity=".35"/><circle r="2.4" fill="#FFFCE0"/>`,
  peixet: () => `<path d="M -9 0 Q -2 -6 6 -2 L 11 -6 L 9.5 0 L 11 6 L 6 2 Q -2 6 -9 0 Z" fill="#FF9F43"/><circle cx="-4" cy="-1.4" r="1.2" fill="#22305E"/>`,
};
const COLORS = ["#FFD166", "#FFF3C9", "#FFB347", "#FFE08A", "#FFFFFF", "#FFC24D"];
const NIT = /\b(nit|nits|lluna|estels?|estrelles?|estrella|fosc|fosca|mitjanit)\b/i;
const POSTA = /\b(vespre|posta|capvespre)\b/i;
const DIA = /\b(dia|matí|migdia|sortida del sol)\b/i;
const NEU = /\b(neu|neva|nevava|nevada)\b/i;
const PLUJA = /\b(pluja|plou|plovia|tempesta)\b/i;
const VENT = /\b(vent|ventada)\b/i;

function estat(e) {
  if (e._vec) return e._vec;
  const fx = document.createElementNS(NS, "g");
  fx.classList.add("vec-fx");
  e.capa("fx").appendChild(fx);
  const amb = document.createElementNS(NS, "g");
  amb.classList.add("vec-amb");
  e.capa("cel").appendChild(amb);
  const davant = document.createElementNS(NS, "g");
  davant.classList.add("vec-temps");
  e.capa("pluja").appendChild(davant);
  e._vec = { fx, amb, davant, pool: [], vius: [], t: 0, act: new Map(), lloc: undefined, label: "", nit: 0, posta: 0, temps: null, n: 0 };
  return e._vec;
}
/** Spawn one particle: kind, layer, position, velocity, life, scale from/to, gravity, drag, spin. */
function part(st, tipus, o) {
  if (st.vius.length > 120) return;
  let p = st.pool.find((q) => q.tipus === tipus && !q.viu);
  if (!p) {
    const el = document.createElementNS(NS, "g");
    el.innerHTML = FX[tipus](o.color);
    p = { el, tipus, color: o.color };
    st.pool.push(p);
  }
  if (o.color && p.color !== o.color) {
    p.el.innerHTML = FX[tipus](o.color);
    p.color = o.color;
  }
  p.el.setAttribute("opacity", "0");
  (o.capa ?? st.fx).appendChild(p.el);
  Object.assign(p, { viu: true, x: 0, y: 0, vx: 0, vy: 0, g: 0, drag: 0, s0: 1, s1: 1, o0: 1, o1: 0, rot: 0, vr: 0, dur: 0.6, t: 0, sx: 1, onda: 0, f: 0, ondaY: 0, alet: 0, aletX: 0, segueix: false, mira: 1, pic: 0 }, o);
  st.vius.push(p);
}

function fxActors(e, st, dt) {
  const capa = e.capa("actors");
  if (st.ombres?.parentNode !== capa) {
    st.ombres ??= document.createElementNS(NS, "g");
    capa.prepend(st.ombres); // under every character
  }
  for (const a of e.actors) {
    let m = st.act.get(a);
    if (!m) st.act.set(a, (m = { vola: a.vola, alt: a.alt, fase: a.fase, linia: 0, bomb: 0, vy: 0 }));
    const v = Math.hypot(a.vx, a.vy);
    const [hx, hy] = a.cap;
    if (!m.ombra) {
      m.ombra = document.createElementNS(NS, "ellipse");
      m.ombra.setAttribute("fill", "url(#vec-ombra)");
    }
    if (m.ombra.parentNode !== st.ombres) st.ombres.appendChild(m.ombra);
    const flota = e.llocId === "cel" || a.id === "peix" || a.amagat;
    const alt = Math.max(0, -a.alt), k = 1 / (1 + alt / 160);
    const rx = a.alcada * a.s * (["drac", "gos", "llop", "gat", "peix"].includes(a.id) ? 0.34 : 0.2);
    m.ombra.setAttribute("cx", a.x.toFixed(1));
    m.ombra.setAttribute("cy", (a.y + 2).toFixed(1));
    m.ombra.setAttribute("rx", (rx * k).toFixed(1));
    m.ombra.setAttribute("ry", (rx * k * 0.16).toFixed(1));
    m.ombra.setAttribute("opacity", flota ? "0" : ((a.opacitat ?? 1) * k).toFixed(2));
    const midY = a.y + a.alt - a.alcada * a.s * 0.45;
    // speed lines behind anything fast (flight, run, jump, fall)
    if (v > 230 && e.t > m.linia) {
      m.linia = e.t + 0.045;
      const ang = Math.atan2(a.vy, a.vx);
      const k = (st.n++ % 5) / 4 - 0.5;
      const r = a.alcada * a.s * 0.4;
      part(st, "linia", { x: a.x - Math.cos(ang) * r * 0.9 - Math.sin(ang) * k * r * 1.4, y: midY - Math.sin(ang) * r * 0.9 + Math.cos(ang) * k * r * 1.4,
        vx: -a.vx * 0.15, vy: -a.vy * 0.15, rot: (ang * 180) / Math.PI, dur: 0.28, s0: 1.2, s1: 0.3, o0: 0.95, o1: 0, color: e.llocId === "cel" ? "#7FA8E8" : "#fff" });
    }
    // take-off: puffs + swirl; landing from a flight: ring + dust crown
    if (a.vola && !m.vola) {
      for (let i = 0; i < 5; i++) part(st, "pols", { x: a.x + (i - 2) * 16, y: a.y, vx: (i - 2) * 40, vy: -20 - 15 * (i % 2), dur: 0.55, s0: 0.5, s1: 1.4, o0: 0.9 });
    }
    const aterra = (!a.vola && m.vola) || (m.alt < -25 && a.alt > -2);
    if (aterra) {
      part(st, "anell", { x: a.x, y: a.y, dur: 0.45, s0: 0.3, s1: 2.6, o0: 0.85, sx: 0.32 });
      for (let i = 0; i < 6; i++) part(st, "pols", { x: a.x + (i - 2.5) * 14, y: a.y - 4, vx: (i - 2.5) * 55, vy: -40 - 20 * (i % 2), g: 120, dur: 0.6, s0: 0.5, s1: 1.3, o0: 0.9 });
      if (Math.abs(m.vy) > 300 || m.alt < -90) e.sacseja?.(3);
    }
    // footfall puffs: one per step (the walk phase crosses a multiple of π)
    if (a.camina && Math.floor(a.fase / Math.PI) !== Math.floor(m.fase / Math.PI) && e.llocId !== "cel") {
      part(st, "pols", { x: a.x - 18 * a.dir, y: a.y - 3, vx: -30 * a.dir, vy: -18, dur: a.corre ? 0.5 : 0.4, s0: 0.35, s1: a.corre ? 1.2 : 0.8, o0: 0.8 });
    }
    // underwater life: bubbles from swimmers and from anyone in the sea
    if ((e.llocId === "mar" || e.llocId === "riu" || a.id === "peix") && e.t > m.bomb) {
      m.bomb = e.t + 0.35 + 0.3 * rnd(e.t);
      part(st, "bombolla", { x: hx + 10 * a.dir, y: hy + 20, vy: -45, dur: 1.4, s0: 0.6, s1: 1.1, o0: 0.9, o1: 0, onda: 6, f: rnd(st.n++) * 6 });
    }
    m.vola = a.vola;
    m.alt = a.alt;
    m.fase = a.fase;
    m.vy = a.vy;
  }
  for (const [a, m] of st.act) if (!e.actors.includes(a)) {
    m.ombra?.remove();
    st.act.delete(a);
  }
}

function ambient(e, st, dt) {
  const L = e.llocId;
  st.ambT = (st.ambT ?? 0) + dt;
  if (st.ambT < 0.12) return;
  st.ambT = 0;
  const r = rnd(e.t * 3.1);
  if (L === "bosc" && r < 0.35) part(st, "fulla", { capa: st.amb, x: 100 + 1000 * rnd(e.t), y: -10, vx: 25, vy: 50, dur: 7, o0: 0.9, o1: 0.9, vr: 90, onda: 30, f: r * 9 });
  if (L && L !== "cova" && L !== "mar" && r < 0.25) part(st, "mota", { capa: st.amb, x: 1200 * rnd(e.t + 1), y: 300 + 200 * rnd(e.t + 2), vx: 8, vy: -6, dur: 5, o0: 0, o1: 0, pic: 0.8, onda: 10, f: r * 9 });
  if (L === "cova" && r < 0.3) part(st, "mota", { capa: st.amb, x: 740 + 160 * rnd(e.t), y: 440 + 50 * rnd(e.t + 1), vy: -10, dur: 3, o0: 0, o1: 0, pic: 1, onda: 8, f: r * 9 });
  if (st.temps === "neu") for (let i = 0; i < 2; i++) part(st, "floc", { capa: st.davant, x: -100 + 1400 * rnd(e.t + i), y: -10, vx: -15, vy: 70, dur: 8, o0: 0.95, o1: 0.95, onda: 18, f: rnd(e.t * 7 + i) * 9, s0: 0.6 + rnd(i + e.t) });
  if (st.temps === "pluja") for (let i = 0; i < 4; i++) part(st, "gota", { capa: st.davant, x: -100 + 1400 * rnd(e.t + i), y: -20, vx: -120, vy: 760, rot: 9, dur: 0.9, o0: 0.8, o1: 0.8 });
  if (st.temps === "vent" && r < 0.5) part(st, "linia", { capa: st.davant, x: -60, y: 80 + 360 * rnd(e.t), vx: 900, dur: 1.6, o0: 0.45, o1: 0.45, s0: 1.6, s1: 1.6 });
  // life of the place: birds by day, butterflies over meadows, fireflies at night, fish leaping out of the water
  const dia = 1 - st.nit, obert = L && L !== "cova" && L !== "ciutat";
  st.vida = (st.vida ?? 0) - 0.12;
  if (st.vida <= 0 && obert && !e.reduit) {
    const q = rnd(e.t * 1.7 + 3);
    if (dia > 0.5 && q < 0.4 && L !== "mar") { // a small flock crossing the sky
      st.vida = 6 + 6 * rnd(e.t);
      const esq = rnd(e.t + 9) < 0.5, y = 90 + 120 * rnd(e.t + 4), v = 70 + 30 * rnd(e.t + 5);
      for (let i = 0; i < 3 + (q < 0.2 ? 2 : 0); i++) part(st, "ocell", { capa: st.amb, x: esq ? -60 - i * 26 : 1260 + i * 26, y: y + (i % 2) * 14 + i * 4,
        vx: esq ? v : -v, vy: -4, dur: 18, o0: 0.85, o1: 0.85, alet: 9 + i, f: i * 1.3, ondaY: 4, s0: 0.8 + 0.2 * rnd(i + e.t), s1: 0.8 });
    } else if (dia > 0.5 && ["prat", "castell", "casa", "escola", "bosc", "riu", "muntanya"].includes(L)) { // butterflies
      st.vida = 3 + 4 * rnd(e.t + 2);
      const esq = rnd(e.t + 6) < 0.5;
      part(st, "papallona", { capa: st.amb, color: ["#FFB347", "#FFE08A", "#FF8FB1", "#8FD3FF"][Math.floor(4 * rnd(e.t + 8))], x: esq ? -20 : 1220,
        y: 430 + 60 * rnd(e.t + 1), vx: esq ? 45 : -45, vy: -6, dur: 26, o0: 1, o1: 1, aletX: 16, onda: 26, ondaY: 18, f: q * 9, s0: 1.1, s1: 1.1, mira: esq ? 1 : -1 });
    } else if (st.nit > 0.5 && ["bosc", "prat", "castell", "casa", "riu"].includes(L)) { // fireflies
      st.vida = 0.4;
      part(st, "cuquet", { capa: st.amb, x: 100 + 1000 * rnd(e.t + 2), y: 380 + 130 * rnd(e.t + 3), vx: 6 * (q - 0.5), vy: -8, dur: 3.2, o0: 0, o1: 0, pic: 1, onda: 14, ondaY: 8, f: q * 9 });
    } else st.vida = 1;
    if ((L === "mar" || L === "riu") && rnd(e.t + 13) < 0.35) { // a fish leaps: arc, nose along the path, splashes in and out
      const x = 200 + 800 * rnd(e.t + 14), y0 = L === "mar" ? 470 : 500, vx = (rnd(e.t + 15) < 0.5 ? -1 : 1) * 95, vy = -300, g = 640, T = (2 * -vy) / g;
      part(st, "peixet", { capa: st.amb, x, y: y0, vx, vy, g, dur: T, o0: 1, o1: 1, segueix: true, s0: 1.3, s1: 1.3 });
      for (const [px, tt] of [[x, 0], [x + vx * T, -T]]) {
        part(st, "anell", { capa: st.amb, x: px, y: y0 + 2, dur: 0.6, s0: 0.2, s1: 1.1, o0: 0.8, sx: 0.3, t: tt });
        for (let i = 0; i < 3; i++) part(st, "bombolla", { capa: st.amb, x: px + (i - 1) * 6, y: y0, vx: (i - 1) * 50, vy: -120 - 30 * (i % 2), g: 500, dur: 0.5, s0: 0.6, s1: 0.4, o0: 0.9, t: tt });
      }
    }
  }
  for (const f of st.fums ?? []) if (r < 0.6) part(st, "fum", { capa: st.amb, x: f.x, y: f.y, vx: 10, vy: -34, dur: 2.4, s0: 0.5, s1: 1.8, o0: 0.75, o1: 0 });
}

function situacio(e, st, dt) {
  const label = e.svg.getAttribute("aria-label") ?? "";
  if (label !== st.label) {
    st.label = label;
    if (NIT.test(label)) st.objNit = 1, st.objPosta = 0;
    else if (POSTA.test(label)) st.objNit = 0, st.objPosta = 1;
    else if (DIA.test(label)) st.objNit = 0, st.objPosta = 0;
    st.temps = NEU.test(label) ? "neu" : PLUJA.test(label) ? "pluja" : VENT.test(label) ? "vent" : st.temps;
  }
  const k = Math.min(1, dt * 1.2);
  st.nit += ((st.objNit ?? 0) - st.nit) * k;
  st.posta += ((st.objPosta ?? 0) - st.posta) * k;
  if (Math.abs(st.nit - (st.nitPintat ?? -1)) > 0.004 || Math.abs(st.posta - (st.postaPintat ?? -1)) > 0.004 || st.nou) {
    st.nitPintat = st.nit;
    st.postaPintat = st.posta;
    for (const g of st.q.nit) g.setAttribute("opacity", st.nit.toFixed(3));
    for (const g of st.q.posta) g.setAttribute("opacity", (st.posta * (1 - st.nit)).toFixed(3));
    for (const g of st.q.sol) g.setAttribute("opacity", (1 - st.nit).toFixed(3));
    for (const g of st.q.llum) g.setAttribute("opacity", Math.max(st.nit, st.posta * 0.6).toFixed(3));
    st.tint.setAttribute("opacity", (st.nit * 0.42 + st.posta * 0.12).toFixed(3));
    for (const n of e.nuvols ?? []) n.g.setAttribute("opacity", (1 - 0.65 * st.nit).toFixed(3)); // clouds dim at night
    st.tint.setAttribute("fill", st.nit > st.posta ? "#1B1F5C" : "#C2477A");
    const n = st.nit, w = st.posta * (1 - n), act = e.capa("actors");
    if (n + w > 0.02) {
      // night: darker, cooler, less saturated; sunset: warmer. Linear in both, so it fades with the sky.
      const m = [1 - 0.42 * n + 0.06 * w, 0.06 * n, 0, 0, 0.02 * w, 0.02 * n, 1 - 0.36 * n - 0.04 * w, 0.04 * n, 0, 0,
        0.04 * n, 0.08 * n, 1 - 0.18 * n - 0.16 * w, 0, 0.04 * n, 0, 0, 0, 1, 0];
      st.matriu ??= e.svg.querySelector("#vec-ambient feColorMatrix");
      st.matriu?.setAttribute("values", m.map((v) => v.toFixed(3)).join(" "));
      act.setAttribute("filter", "url(#vec-ambient)");
    } else act.removeAttribute("filter");
  }
}

export default {
  id: "vectorial",
  nom: "Món vectorial",
  centre: 86,
  passos: 0, // smooth vector motion at the display rate
  molles: { cos: { f: 2.8, z: 0.45 }, cap: { f: 2.6, z: 0.5 }, cua: { f: 2.2, z: 0.32 }, ala: { f: 2.2, z: 0.32 }, orella: { f: 2.4, z: 0.3 },
    testa: { f: 3, z: 0.5 }, "cua-punta": { f: 1.7, z: 0.28 }, cabell: { f: 2.2, z: 0.22 }, cabell2: { f: 2.4, z: 0.22 },
    "braç-e-baix": { f: 3.2, z: 0.5 }, "braç-d-baix": { f: 3.2, z: 0.5 } },
  tinta: TINTA,
  css: `.estil-vectorial { background: linear-gradient(#16307A, #2B63C6 35%, #5CB5EE 70%, #B8E6F5); }
    .estil-vectorial::after { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .07; mix-blend-mode: overlay;
      background-image: url("data:image/svg+xml;utf8,${encodeURIComponent(
        '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160"><filter id="f"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="5"/></filter><rect width="160" height="160" filter="url(#f)"/></svg>',
      )}"); }
    .estil-vectorial .text { font-family: Poppins, system-ui, sans-serif; font-weight: 600; }`,
  defs: Object.entries(K).map(([n, [l, b, s]]) =>
    `<linearGradient id="vec-g-${n}" x1="0" y1="0" x2=".75" y2="1"><stop offset="0" stop-color="${l}"/><stop offset=".55" stop-color="${b}"/><stop offset="1" stop-color="${b}"/></linearGradient>` +
    `<linearGradient id="vec-v-${n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${l}"/><stop offset="1" stop-color="${b}"/></linearGradient>` +
    `<linearGradient id="vec-cil-${n}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="${b}"/><stop offset=".26" stop-color="${l}"/><stop offset=".6" stop-color="${b}"/><stop offset="1" stop-color="${s}"/></linearGradient>` +
    `<linearGradient id="vec-terra-${n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${b}"/><stop offset=".35" stop-color="${s}"/><stop offset="1" stop-color="${s}"/></linearGradient>`).join("") +
    Object.entries(PAL).map(([n, { cel: c }]) => `<linearGradient id="vec-cel-${n}" x1="0" x2="0" gradientUnits="userSpaceOnUse" y1="-100" y2="520"><stop offset="0" stop-color="${c[0]}"/><stop offset=".38" stop-color="${c[1]}"/><stop offset=".75" stop-color="${c[2]}"/><stop offset="1" stop-color="${c[3]}"/></linearGradient>`).join("") +
    `<linearGradient id="vec-cel" x1="0" x2="0" gradientUnits="userSpaceOnUse" y1="-100" y2="520"><stop offset="0" stop-color="#16307A"/><stop offset=".35" stop-color="#2B63C6"/><stop offset=".7" stop-color="#5CB5EE"/><stop offset=".9" stop-color="#B8E6F5"/><stop offset="1" stop-color="#FFE6C2"/></linearGradient>
    <linearGradient id="vec-posta" x1="0" x2="0" gradientUnits="userSpaceOnUse" y1="-100" y2="520"><stop offset="0" stop-color="#22205E"/><stop offset=".45" stop-color="#8A3B8E"/><stop offset=".75" stop-color="#E0527A"/><stop offset="1" stop-color="#FFB25A"/></linearGradient>
    <linearGradient id="vec-nit" x1="0" x2="0" gradientUnits="userSpaceOnUse" y1="-100" y2="520"><stop offset="0" stop-color="#080C2A"/><stop offset=".5" stop-color="#1A1850"/><stop offset="1" stop-color="#3A2468"/></linearGradient>
    <linearGradient id="vec-boira" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E6F6FF" stop-opacity="0"/><stop offset=".8" stop-color="#DDF2FF" stop-opacity=".38"/><stop offset="1" stop-color="#DDF2FF" stop-opacity=".12"/></linearGradient>
    <linearGradient id="vec-mar" x1="0" x2="0" gradientUnits="userSpaceOnUse" y1="400" y2="620"><stop offset="0" stop-color="#5FD0F2"/><stop offset=".35" stop-color="#1E8FD0"/><stop offset="1" stop-color="#0B3F7A"/></linearGradient>
    <linearGradient id="vec-aigua" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6FD6F6"/><stop offset="1" stop-color="#1676B8"/></linearGradient>
    <radialGradient id="vec-cova" cx=".5" cy=".9" r=".8"><stop offset="0" stop-color="#4A3A8A"/><stop offset="1" stop-color="#140E30"/></radialGradient>
    <radialGradient id="vec-halo"><stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset=".45" stop-color="#fff" stop-opacity=".18"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
    <radialGradient id="vec-halo-sol"><stop offset="0" stop-color="#FFF1C4" stop-opacity=".9"/><stop offset=".45" stop-color="#FFD166" stop-opacity=".3"/><stop offset="1" stop-color="#FFD166" stop-opacity="0"/></radialGradient>
    <radialGradient id="vec-bloom"><stop offset="0" stop-color="#FFF6D8" stop-opacity=".55"/><stop offset=".3" stop-color="#FFE3A0" stop-opacity=".18"/><stop offset="1" stop-color="#FFE3A0" stop-opacity="0"/></radialGradient>
    <radialGradient id="vec-horitzo" cy=".5" r=".5"><stop offset="0" stop-color="#FFE9C8" stop-opacity=".55"/><stop offset="1" stop-color="#FFE9C8" stop-opacity="0"/></radialGradient>
    <filter id="vec-ambient" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 1 0"/></filter>
    <linearGradient id="vec-raig" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF3C9" stop-opacity=".16"/><stop offset=".5" stop-color="#FFF3C9" stop-opacity=".05"/><stop offset="1" stop-color="#FFF3C9" stop-opacity="0"/></linearGradient>
    <radialGradient id="vec-ombra"><stop offset="0" stop-color="#0B2A4A" stop-opacity=".42"/><stop offset=".6" stop-color="#0B2A4A" stop-opacity=".25"/><stop offset="1" stop-color="#0B2A4A" stop-opacity="0"/></radialGradient>
    <radialGradient id="vec-vinyeta" cx=".5" cy=".45" r=".75"><stop offset=".5" stop-color="#0A1238" stop-opacity="0"/><stop offset="1" stop-color="#0A1238" stop-opacity=".55"/></radialGradient>
    <clipPath id="vec-nuvol-base"><rect x="-200" y="6" width="400" height="80"/></clipPath>`,
  nuvol: (s) => nuvolD(0, 0, s * 0.9, 0.95),
  fons: (lloc) => fonsLloc(lloc) + `<rect class="vec-tint" x="-400" y="-400" width="2000" height="1400" fill="#1B1F5C" opacity="0" pointer-events="none"/>`,
  davant: davantLloc,
  objecte: (lloc) => OBJECTES[lloc]?.() ?? "",
  espurna: (i) => (i % 3 === 2 ? `<circle r="6" fill="${COLORS[i % 6]}"/>` : FX.espurna(COLORS[i % 6])),
  llocs: Object.keys(OBJECTES),
  personatges: { drac: () => ACTIU.drac ?? drac(), nena: () => ACTIU.nena ?? nena(), nen, princesa, cavaller, bruixa, gat, gos, llop, conill, ocell, peix },
  personatge(id) {
    return this.personatges[id]?.() ?? "";
  },
  /** Creatures drawn on a rig instead of their emoji sticker: drawing, size (s, height) and measured width. */
  criatures: {
    rei: {dibuix: rei, s: 0.9, alcada: 250, amplada: 120}, reina: {dibuix: reina, s: 0.9, alcada: 250, amplada: 120},
    "príncep": {dibuix: princep, s: 0.88, alcada: 240, amplada: 100}, dona: {dibuix: dona, s: 0.9, alcada: 235, amplada: 118},
    home: {dibuix: home, s: 0.92, alcada: 235, amplada: 100}, "àvia": {dibuix: avia, s: 0.86, alcada: 235, amplada: 118},
    guineu: {dibuix: guineu, s: 0.78, alcada: 150, amplada: 250}, gall: {dibuix: gall, s: 0.9, alcada: 150, amplada: 150},
    granota: {dibuix: granota, s: 0.75, alcada: 100, amplada: 140}, tortuga: {dibuix: tortuga, s: 0.8, alcada: 100, amplada: 175},
    cavall: {dibuix: cavall, s: 0.74, alcada: 255, amplada: 260}, bou: {dibuix: bou, s: 0.72, alcada: 200, amplada: 240},
    vaca: {dibuix: vaca, s: 0.72, alcada: 200, amplada: 240}, "ós": {dibuix: os, s: 0.76, alcada: 180, amplada: 240},
    "cérvol": {dibuix: cervol, s: 0.7, alcada: 300, amplada: 240}, "lleó": {dibuix: lleo, s: 0.76, alcada: 190, amplada: 240},
    esquirol: {dibuix: esquirol, s: 0.62, alcada: 160, amplada: 130}, ase: {dibuix: ase, s: 0.64, alcada: 290, amplada: 250},
    serp: {dibuix: serp, s: 0.8, alcada: 116, amplada: 220}, gallina: {dibuix: gallina, s: 0.85, alcada: 120, amplada: 120},
    mussol: {dibuix: mussol, s: 0.8, alcada: 154, amplada: 90}, cocodril: {dibuix: cocodril, s: 0.66, alcada: 90, amplada: 330},
    formiga: {dibuix: formiga, s: 0.75, alcada: 90, amplada: 120}, marieta: {dibuix: marieta, s: 0.75, alcada: 76, amplada: 100},
    papallona: {dibuix: papallona, s: 0.7, alcada: 136, amplada: 110}, abella: {dibuix: abella, s: 0.75, alcada: 112, amplada: 110},
    senyora: {dibuix: senyora, s: 0.9, alcada: 240, amplada: 118}, avi: {dibuix: avi, s: 0.9, alcada: 230, amplada: 100},
    fada: {dibuix: fada, s: 0.85, alcada: 235, amplada: 140}, granger: {dibuix: granger, s: 0.92, alcada: 238, amplada: 120},
    "pagès": {dibuix: granger, s: 0.92, alcada: 238, amplada: 120}, mestra: {dibuix: mestra, s: 0.9, alcada: 235, amplada: 118},
    filla: {dibuix: filla, s: 0.8, alcada: 232, amplada: 100}, flautista: {dibuix: flautista, s: 0.9, alcada: 250, amplada: 110},
    bomber: {dibuix: bomber, s: 0.92, alcada: 240, amplada: 120}, monstre: {dibuix: monstre, s: 0.9, alcada: 210, amplada: 140},
    arbre: {dibuix: arbreD, s: 1, alcada: 300, amplada: 150}, arbres: {dibuix: arbresD, s: 1, alcada: 300, amplada: 300},
    llit: {dibuix: llit, s: 0.9, alcada: 125, amplada: 220}, finestra: {dibuix: finestraD, s: 0.8, alcada: 232, amplada: 190},
    cadira: {dibuix: cadira, s: 0.8, alcada: 150, amplada: 80}, flor: {dibuix: florD, s: 0.8, alcada: 124, amplada: 74},
    foc: {dibuix: foc, s: 0.8, alcada: 124, amplada: 150},
  },
  pausa: 0.25, // a held beat after each action, so it reads on its own
  /** Payoff of the sentence: a soft ring of light and a few warm motes rising around each named character. */
  remat(e, actors) {
    const st = estat(e);
    if (e.reduit) return;
    for (const a of actors) {
      part(st, "anell", { x: a.x, y: a.y + a.alt, dur: 0.6, s0: 0.4, s1: 3, o0: 0.5, sx: 0.3 });
      for (let i = 0; i < 5; i++) part(st, "mota", { x: a.x + (i - 2) * 22, y: a.y + a.alt - 20, vy: -50 - 20 * (i % 2), dur: 1.1, o0: 0, o1: 0, pic: 0.9, onda: 6, f: i, t: -i * 0.06 });
    }
  },
  /** Change of set: an iris closes on the centre, the new place is drawn while it is shut, and it opens on it. */
  async transicio(e, canvia) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("fill", "#0A1238");
    p.setAttribute("fill-rule", "evenodd");
    p.setAttribute("pointer-events", "none");
    e.svg.appendChild(p);
    const iris = (k) => {
      const r = Math.max(0, 780 * k), cx = W / 2, cy = H * 0.52;
      p.setAttribute("d", `M -20 -20 H ${W + 20} V ${H + 20} H -20 Z M ${cx - r} ${cy} a ${r} ${r} 0 1 0 ${2 * r} 0 a ${r} ${r} 0 1 0 ${-2 * r} 0 Z`);
    };
    await e.anima(0.42, (_, k) => iris(1 - k * k * (2 - k)));
    canvia();
    await e.espera(0.08);
    await e.anima(0.55, (_, k) => iris(1 - (1 - k) ** 3));
    p.remove();
  },
  prepara(e) {
    estat(e);
    const v = document.createElementNS(NS, "rect"); // screen-space vignette: the frame darkens toward the edges
    for (const [k, val] of Object.entries({ x: -10, y: -10, width: W + 20, height: H + 20, fill: "url(#vec-vinyeta)", "pointer-events": "none" })) v.setAttribute(k, val);
    e.svg.appendChild(v);
  },
  onEmocio(e, nom) {
    const st = estat(e);
    if (e.reduit) return;
    for (const a of e.actors.filter((x) => x.emo === nom)) {
      const [hx, hy] = a.cap;
      if (nom === "content") for (let i = 0; i < 8; i++) {
        const ang = (i / 8) * Math.PI * 2;
        part(st, "espurna", { color: COLORS[i % 6], x: hx, y: hy - 10, vx: Math.cos(ang) * 160, vy: Math.sin(ang) * 160 - 40, drag: 3, vr: 200, dur: 0.8, s0: 0.4, s1: 1, o0: 1 });
      }
      if (nom === "sorpres") part(st, "anell", { x: hx, y: hy - 20, dur: 0.45, s0: 0.3, s1: 2.2, o0: 0.9 });
      if (nom === "enfadat") for (let i = 0; i < 4; i++) part(st, "vapor", { x: hx + (i % 2 ? 18 : -18), y: hy, vx: (i % 2 ? 30 : -30), vy: -60, dur: 0.8, s0: 0.4, s1: 1.6, o0: 0.9, t: -i * 0.15 });
      if (nom === "espantat") e.gota?.(hx + 26 * a.dir, hy + 16, "#9FD8FF");
    }
  },
  tick(e) {
    const st = estat(e);
    const dt = Math.min(0.05, Math.max(0, e.t - st.t));
    st.t = e.t;
    // a new place: cache the nodes the tick animates
    if (e.llocId !== st.lloc || !st.q) {
      st.lloc = e.llocId;
      st.nou = true;
      // ambient life belongs to its place: leaves of the forest never fall on the castle
      for (const p of st.vius) if (p.el.parentNode === st.amb) p.t = p.dur;
      const f = e.capa("fons");
      const q = (s) => [...e.svg.querySelectorAll(s)];
      st.q = { p: q(".vec-p").map((g) => ({ g, p: +g.dataset.p })), nit: q(".vec-nit"), posta: q(".vec-posta"), sol: q(".vec-sol"), llum: q(".vec-llum"),
        estels: q(".vec-estel").map((g) => ({ g, f: +g.dataset.f })), banderes: q(".vec-bandera").map((g) => ({ g, x: +g.dataset.x, y: +g.dataset.y })),
        flux: q(".vec-flux"), raigsol: q(".vec-raigsol"), brillen: q(".vec-brillen > g").map((g) => ({ g, f: +g.dataset.f })), cristalls: q(".vec-cristall"), raigs: q(".vec-raigs"),
        deriva: q(".vec-deriva"), balanc: q(".vec-balanc").map((g) => ({ g, f: +g.dataset.f })), herba: q(".vec-herba").map((g) => ({ g, x: +g.dataset.x, y: +g.dataset.y })) };
      st.fums = q(".vec-fum").map((g) => ({ x: +g.dataset.x, y: +g.dataset.y }));
      st.tint = f.querySelector(".vec-tint") ?? document.createElementNS(NS, "rect");
    }
    situacio(e, st, dt);
    st.nou = false;
    if (e.reduit) return;
    const t = e.t;
    // parallax: far layers lag behind the camera (offset grows with distance from the stage centre)
    const z = e.cam.z.x, cx = e.cam.x.x, cy = e.cam.y.x;
    for (const { g, p } of st.q.p) g.setAttribute("transform", `translate(${((cx - W / 2) * (1 - p) * 0.9).toFixed(1)} ${((cy - H / 2) * (1 - p) * 0.6).toFixed(1)})`);
    // ambient life of the place
    if (st.nit > 0.05) for (const s of st.q.estels) s.g.setAttribute("opacity", (0.55 + 0.45 * Math.sin(t * (2 + 3 * s.f) + s.f * 20)).toFixed(2));
    for (const b of st.q.banderes) b.g.setAttribute("transform", `translate(${b.x} ${b.y}) skewY(${(6 * Math.sin(t * 5 + b.x)).toFixed(2)}) scale(1 ${(1 + 0.08 * Math.sin(t * 7 + b.x)).toFixed(3)}) translate(${-b.x} ${-b.y})`);
    st.q.flux.forEach((g, i) => g.setAttribute("transform", `translate(${((18 + 8 * i) * Math.sin(t * (0.6 + 0.12 * i) + i * 1.7)).toFixed(1)} ${((2 + i) * Math.sin(t * 1.3 + i)).toFixed(1)})`));
    for (const g of st.q.deriva) g.setAttribute("transform", `translate(${(60 * Math.sin(t * 0.045)).toFixed(1)} 0)`);
    if (st.nit > 0.3) st.q.llum.forEach((g, i) => g.setAttribute("opacity", (st.nit * (0.82 + 0.18 * Math.sin(t * (5 + i) + i * 2.1) * Math.sin(t * 1.3 + i))).toFixed(2)));
    for (const b of st.q.balanc) b.g.setAttribute("transform", `skewX(${(2.2 * Math.sin(t * 1.1 + b.f * 0.013) + 1.2 * Math.sin(t * 2.3 + b.f)).toFixed(2)})`);
    for (const h of st.q.herba) h.g.setAttribute("transform", `translate(${h.x} ${h.y}) skewX(${(9 * Math.sin(t * 1.8 + h.x * 0.02)).toFixed(1)}) translate(${-h.x} ${-h.y})`);
    for (const s of st.q.brillen) s.g.setAttribute("opacity", Math.max(0, Math.sin(t * 2.4 + s.f * 30)).toFixed(2));
    for (const g of st.q.cristalls) g.setAttribute("opacity", (0.7 + 0.3 * Math.sin(t * 1.6)).toFixed(2));
    for (const g of st.q.raigs) g.setAttribute("opacity", ((0.7 + 0.3 * Math.sin(t * 0.6)) * (1 - st.nit)).toFixed(2));
    for (const g of st.q.raigsol) g.setAttribute("transform", `rotate(${(4 * Math.sin(t * 0.25)).toFixed(2)} ${SOL[0]} ${SOL[1]})`);
    fxActors(e, st, dt);
    ambient(e, st, dt);
    // advance particles
    for (const p of [...st.vius]) {
      p.t += dt;
      if (p.t < 0) continue;
      const k = p.t / p.dur;
      if (k >= 1) {
        p.viu = false;
        p.el.setAttribute("opacity", "0");
        st.vius.splice(st.vius.indexOf(p), 1);
        continue;
      }
      p.vx *= Math.exp(-p.drag * dt);
      p.vy = p.vy * Math.exp(-p.drag * dt) + p.g * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.rot += p.vr * dt;
      const s = p.s0 + (p.s1 - p.s0) * (1 - (1 - k) ** 3);
      const o = p.pic ? p.pic * Math.sin(Math.PI * k) : p.o0 + (p.o1 - p.o0) * k;
      const ox = p.onda ? p.onda * Math.sin(p.t * 2.2 + p.f) : 0;
      const oy = p.ondaY ? p.ondaY * Math.sin(p.t * 3.1 + p.f * 1.7) : 0;
      if (p.segueix) p.rot = (Math.atan2(p.vy, p.vx) * 180) / Math.PI; // nose along the flight path
      const flap = (fr) => 0.3 + 0.7 * Math.abs(Math.sin(p.t * fr + p.f));
      const sx = s * (p.aletX ? flap(p.aletX) : 1) * (p.mira ?? 1), sy = s * p.sx * (p.alet ? flap(p.alet) : 1);
      p.el.setAttribute("transform", `translate(${(p.x + ox).toFixed(1)} ${(p.y + oy).toFixed(1)}) rotate(${p.rot.toFixed(1)}) scale(${sx.toFixed(3)} ${sy.toFixed(3)})`);
      p.el.setAttribute("opacity", Math.max(0, o).toFixed(3));
    }
  },
};
