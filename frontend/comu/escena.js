// 2D engine entry: plays one scene script (contracts/escena.md) on a stage and resolves when it is done.
// The stage persists between calls on the same element (same place, same characters where they stood), so a tale
// reads as one animated story. Motion: ./motor/motor.js; looks: ./motor/estils/*.js (skill animacio-escenes).
// Ids a style does not draw yet borrow the «Conte dibuixat» drawing (which covers the whole catalogue), moved by the
// same engine; the emoji in sprites.json is only the last resort.
import { Escena, NS, TERRA, W, clamp, lerp } from "/static/comu/motor/motor.js";
import drac_pintat from "/static/comu/motor/estils/drac_pintat.js";
import dibuixat from "/static/comu/motor/estils/dibuixat.js";
import paper from "/static/comu/motor/estils/paper.js";
import plastilina from "/static/comu/motor/estils/plastilina.js";
import ombres from "/static/comu/motor/estils/ombres.js";
const DIBUIX = dibuixat; // the style that draws every catalogue id: the look other styles borrow

export const ESTILS = { drac_pintat, dibuixat, paper, plastilina, ombres };
const params = new URLSearchParams(location.search);
// ?estil= (gallery, demos) wins over the child's choice in the home profile
const desat = (() => {
  try {
    return localStorage.estil;
  } catch {
    return null;
  }
})();
let estilId = ESTILS[params.get("estil")] ? params.get("estil") : ESTILS[desat] ? desat : "drac_pintat";
/** Style for stages created from now on (a stage keeps its style until the page empties it). */
export function triaEstil(id) {
  if (ESTILS[id]) estilId = id;
}

let sprites = null;
async function carrega() {
  sprites = sprites || (await (await fetch("/static/comu/sprites.json")).json());
  return sprites;
}

// Size of each drawing (height at scale 1) and its scale on stage; fallback puppets are ~160 tall.
const MIDA = {
  drac: { s: 0.72, alcada: 250 }, nena: { s: 0.86, alcada: 230 }, nen: { s: 0.84, alcada: 230 },
  princesa: { s: 0.92, alcada: 245 }, cavaller: { s: 0.92, alcada: 255 }, bruixa: { s: 0.92, alcada: 290 },
  gat: { s: 0.8, alcada: 150 }, gos: { s: 0.85, alcada: 150 }, llop: { s: 0.9, alcada: 172 },
  conill: { s: 0.72, alcada: 178 }, ocell: { s: 0.85, alcada: 122 }, peix: { s: 0.9, alcada: 96 },
};
const TITELLA = { s: 1, alcada: 160 };
const VOLADORS = new Set(["drac", "ocell"]);
const EMOJI_A_ESQUERRA = new Set(["drac", "gat", "gos", "conill", "ocell", "peix"]); // flipped to face right
const SLOTS = [330, 560, 1020, 170];
// The hero object of a place: x, top (cim), door (porta) and width, shared by every style.
const PROPS = {
  castell: { x: 800, cim: 225, amplada: 180 }, muntanya: { x: 830, cim: 225, amplada: 260 },
  casa: { x: 800, cim: 300, amplada: 180 }, escola: { x: 800, cim: 240, amplada: 250 },
  ciutat: { x: 810, cim: 262, amplada: 330 }, cova: { x: 820, cim: 312, amplada: 160 },
  mar: { x: 815, cim: 318, amplada: 180 }, platja: { x: 815, cim: 318, amplada: 170 },
  riu: { x: 815, cim: 390, amplada: 160 }, cel: { x: 820, cim: 280, amplada: 260 },
};
const PROP_DEFECTE = { x: 820, cim: 290, amplada: 200 };
const VORA = [90, W - 90];

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

/** A character the active style does not draw: the «Conte dibuixat» rig, or (last resort) the emoji puppet. */
function titella(id, s) {
  if (DIBUIX.personatges[id]) return `<g class="generic">${DIBUIX.personatge(id)}</g>`;
  const flip = EMOJI_A_ESQUERRA.has(id) ? ' transform="scale(-1 1)"' : "";
  const insignies = Object.entries(s.emocions)
    .map(([k, v]) => `<g class="insignia insignia-${k}"><text x="62" y="-138" font-size="50" text-anchor="middle">${esc(v)}</text></g>`)
    .join("");
  return `<ellipse cx="0" cy="-2" rx="56" ry="9" fill="#000" opacity=".12"/>
    <g data-part="cap" data-pivot="0 -10"><g class="generic"${flip}><text x="0" y="-18" font-size="150" text-anchor="middle">${esc(s.personatges[id] ?? "❓")}</text></g></g>${insignies}`;
}

const escenes = new WeakMap();
/** The engine behind a stage (review tools step it by hand: escena.atura(), then escena.pas(1 / 240), escena.pinta()). */
export const escenaDe = (el) => escenes.get(el);

/** Play `escena` on `el`; resolves when it has played. Calls on the same stage queue up. */
export function pinta(el, escena, opts = {}) {
  let e = escenes.get(el);
  if (!e || !el.contains(e.svg)) {
    e?.atura();
    e = new Escena(el, ESTILS[estilId], { moviment: params.get("moviment") ?? "auto" });
    e.engega();
    escenes.set(el, e);
  }
  const torn = (e.cua ?? Promise.resolve()).then(() => juga(e, escena, opts));
  e.cua = torn.catch(() => {});
  return torn;
}

// ── extres: things the sentence names beyond the catalogue (contracts/escena.md) ──
const SVG_OK = new Set(["g", "path", "circle", "ellipse", "rect", "polygon", "polyline", "line"]);
const ATTR_OK = new Set(["d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "points",
  "transform", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "opacity", "fill-opacity", "stroke-opacity"]);
/** A model drawing (already reduced to shapes by the backend) rebuilt here from allowed tags and attributes only. */
function dibuixNet(frag) {
  const doc = new DOMParser().parseFromString(`<svg xmlns="${NS}">${frag}</svg>`, "image/svg+xml");
  if (doc.querySelector("parsererror")) return null;
  const copia = (el) => {
    if (!SVG_OK.has(el.localName)) return null;
    const c = document.createElementNS(NS, el.localName);
    for (const at of el.attributes) if (ATTR_OK.has(at.name) && !/url|[<>"']/i.test(at.value)) c.setAttribute(at.name, at.value);
    for (const f of el.children) { const x = copia(f); if (x) c.appendChild(x); }
    return c;
  };
  const g = document.createElementNS(NS, "g");
  g.setAttribute("transform", "translate(-50 -50)"); // drawn in a 0-100 box, centred here
  for (const f of doc.documentElement.children) { const x = copia(f); if (x) g.appendChild(x); }
  return g.childNodes.length ? g : null;
}

/** A sticker 100 units wide centred on 0 0: the emoji, else a small sign with the word (until a drawing arrives). */
function adhesiu(ex, tinta = "#2B2118") {
  const g = document.createElementNS(NS, "g");
  if (ex.emoji) {
    const t = document.createElementNS(NS, "text");
    t.textContent = ex.emoji;
    for (const [k, v] of Object.entries({ "font-size": 92, "text-anchor": "middle", "dominant-baseline": "central", y: 4 })) t.setAttribute(k, v);
    g.appendChild(t);
    return g;
  }
  const amplada = clamp(ex.paraula.length * 15 + 34, 80, 220);
  g.innerHTML = `<rect x="${-amplada / 2}" y="-30" width="${amplada}" height="52" rx="12" fill="#FFF6DC" stroke="${tinta}" stroke-width="4"/>` +
    `<path d="M -6 22 L -6 48 M 6 22 L 6 48" stroke="${tinta}" stroke-width="5" stroke-linecap="round"/>`;
  const t = document.createElementNS(NS, "text");
  t.textContent = ex.paraula; // the child's word: text only, never markup
  for (const [k, v] of Object.entries({ "font-size": 26, "font-weight": 700, "text-anchor": "middle", y: 5, fill: tinta })) t.setAttribute(k, v);
  g.appendChild(t);
  return g;
}

/** Put the scene's extres on stage; a sign is swapped for the model's drawing when `dibuixa` brings one. */
async function posaExtres(e, escena, s, dibuixa) {
  const nous = [];
  for (const ex of escena.extres ?? []) {
    const amo = ex.qui && actor(e, ex.qui);
    const el = adhesiu(ex, e.estil.tinta);
    let lloc;
    if (amo) lloc = amo.porta(ex.paraula, el, ex.on)?.el;
    else {
      const id = `extra:${ex.paraula.toLowerCase()}`;
      if (actor(e, id)) continue;
      const a = entra(e, id, s, false, el);
      nous.push(a.apareix().then(() => a.salta(70)));
      lloc = a.g.querySelector(".generic");
    }
    if (lloc && !ex.emoji && dibuixa) {
      dibuixa(ex.paraula).then((frag) => {
        const d = frag && dibuixNet(frag);
        if (!d) return;
        const vell = lloc.querySelector("g") ?? lloc.firstElementChild;
        vell?.replaceWith(d);
      }).catch(() => {});
    }
  }
  await Promise.all(nous);
}

async function juga(e, escena, { text = true, dibuixa = null } = {}) {
  const s = await carrega();
  e.svg.setAttribute("aria-label", escena.text || "");
  let t = e.el.querySelector(":scope > .text");
  if (text && escena.text) {
    if (!t) {
      t = document.createElement("div");
      t.className = "text";
      e.el.appendChild(t);
    }
    t.textContent = escena.text;
  } else t?.remove();

  // who leaves: in the same place, characters already there stay quietly (continuity, like a picture book);
  // a new place starts with only the characters the sentence names
  const ids = escena.personatges.map((p) => p.id);
  const canvi = e.llocId === undefined || (escena.lloc && escena.lloc !== e.llocId);
  if (canvi) {
    e.enfoca(null); // a wide shot to leave and to discover the new place
    await Promise.all(e.actors.filter((a) => !ids.includes(a.id)).map((a) => surt(e, a)));
    await posaLloc(e, escena.lloc ?? null, s);
  }

  // who enters: walking in for «arribar», a pop otherwise
  const arriben = new Set(escena.accions.filter((a) => a.fa === "arribar").map((a) => a.qui));
  const pops = [];
  for (const id of ids) {
    let a = actor(e, id);
    if (!a) {
      a = entra(e, id, s, arriben.has(id));
      if (!arriben.has(id)) pops.push(a.apareix());
    } else if (a.amagat) {
      a.amagat = false;
      a.opacitat = 1;
      a.sy.t = a.sx.t = 1;
    }
  }
  await Promise.all(pops);
  for (const p of escena.personatges) {
    const a = actor(e, p.id);
    if (p.emocio) a.emocio(p.emocio);
    else if (!a.dormint) a.emocio("neutre");
  }
  await posaExtres(e, escena, s, dibuixa);
  // the light and the sky follow the strongest emotion the sentence names
  const emos = escena.personatges.map((p) => p.emocio).filter(Boolean);
  e.ambient(PES.find((m) => emos.includes(m)) ?? "neutre");
  // establishing shot: everyone the sentence names, and the place's hero object
  const nomenats = [...ids, ...(escena.extres ?? []).filter((x) => !x.qui).map((x) => `extra:${x.paraula.toLowerCase()}`)].map((id) => actor(e, id));
  e.enfoca(e.enquadra(nomenats, {caixa: heroi(e), zmax: 1.3}));
  await e.espera(0.3);

  // actions in order; consecutive same verb without a target play together («van ballar junts»)
  const grups = [];
  for (const ac of escena.accions) {
    const g = grups.at(-1);
    if (g && g[0].fa === ac.fa && !ac.desti && !g[0].desti) g.push(ac);
    else grups.push([ac]);
  }
  // one action failing must never stop the tale: log it and go on
  for (const g of grups) {
    enfocaAccio(e, g);
    await Promise.all(g.map((ac) => fes(e, ac).catch((err) => console.error("escena:", ac, err))));
  }
  e.enfoca(e.enquadra(nomenats, {zmax: 1.25})); // settle on the characters for the last beat
  await e.espera(escena.accions.length ? 0.6 : 1.2);
}

// Mood priority when a sentence names several emotions: the strongest feeling sets the light.
const PES = ["espantat", "trist", "enfadat", "cansat", "content", "sorpres"];
const VIATGE = new Set(["arribar", "caminar", "correr", "volar", "nedar", "saltar"]);
/** The place's hero object as a framing box, if the stage shows one. */
const heroi = (e) => (e.llocId && e.llocId !== "cel" && e.llocId !== "bosc" ? PROPS[e.llocId] ?? null : null);

/** Camera for one beat: the star(s) of the action and where they go; close for acting in place, wider for travel. */
function enfocaAccio(e, g) {
  const estrelles = g.map((ac) => actor(e, ac.qui)).filter(Boolean);
  const ac = g[0];
  const t = objectiu(e, ac.desti, estrelles[0]);
  if (t?.actor) estrelles.push(t.actor);
  const caixa = t && !t.actor ? t : null;
  e.enfoca(e.enquadra(estrelles, {caixa, zmax: ac.fa === "volar" ? 1.1 : VIATGE.has(ac.fa) ? 1.2 : 1.5}));
}

const actor = (e, id) => e.actors.find((a) => a.id === id);

async function posaLloc(e, id, s) {
  const prop = !id || e.estil.llocs?.includes(id) ? ""
    : DIBUIX.llocs.includes(id) ? `<g class="prop">${DIBUIX.objecte(id)}</g>`
    : `<text class="prop" x="${PROP_DEFECTE.x}" y="495" font-size="230" text-anchor="middle">${esc(s.llocs[id] ?? "")}</text>`;
  const capes = [e.capa("fons"), e.capa("davant")];
  const opacitat = (v) => capes.forEach((c) => c.setAttribute("opacity", v.toFixed(3)));
  if (e.llocId !== undefined) await e.anima(0.3, (k) => opacitat(1 - k)); // a soft change of set, never a cut
  e.lloc(id, prop);
  e.llocId = id;
  await e.anima(0.35, (k) => opacitat(k));
}

function entra(e, id, s, arriba, adhesiuEl = null) {
  const lliure = SLOTS.find((x) => !e.actors.some((a) => Math.abs(a.x - x) < 120)) ?? 600;
  const dibuixat = !adhesiuEl && !!e.estil.personatges?.[id];
  const m = adhesiuEl ? { s: 1.3, alcada: 120 } : dibuixat || DIBUIX.personatges[id] ? MIDA[id] ?? TITELLA : TITELLA;
  const dir = lliure < W / 2 ? 1 : -1;
  const x = arriba ? (lliure < W / 2 ? -140 : W + 140) : lliure;
  // a thing or creature beyond the catalogue: its sticker as a puppet (the springs still squash and hop it)
  const svg = adhesiuEl ? `<ellipse cx="0" cy="-2" rx="40" ry="7" fill="#000" opacity=".12"/><g data-part="cap" data-pivot="0 -10"><g class="generic" transform="translate(0 -52)"></g></g>`
    : dibuixat ? undefined : titella(id, s);
  const a = e.afegeix(id, { x, s: m.s, alcada: m.alcada, dir, svg });
  if (adhesiuEl) {
    a.g.querySelector(".generic").appendChild(adhesiuEl);
    a.dir = 1; // a sticker (and a sign's word) is never drawn mirrored
  }
  a.lloc = lliure;
  return a;
}

async function surt(e, a) {
  if (a.amagat || e.reduit) {
    if (!a.amagat) await a.desapareix();
    return e.treu(a);
  }
  const x = a.x < W / 2 ? -160 : W + 160;
  if (VOLADORS.has(a.id)) await a.volaPer([(a.x + x) / 2, TERRA - 260], [x, TERRA - 120], 1.2);
  else await a.caminaFins(x, { vel: 420 });
  e.treu(a);
}

// ── relation planner: where an action goes, shared by every style (references/accions.md) ──
function objectiu(e, desti, jo) {
  if (!desti) return null;
  const b = actor(e, desti);
  if (b && b !== jo) return { x: b.x, cim: b.y + b.alt - b.alcada * b.s, amplada: b.alcada * b.s * 0.8, actor: b };
  if (desti === e.llocId) return { ...(PROPS[desti] ?? PROP_DEFECTE) };
  return null;
}

const costat = (a, t) => Math.sign(t.x - a.x) || 1;
/** Ground point for a relation to `t` (character or place). */
function punt(a, t, relacio) {
  const vora = t.amplada / 2 + 0.3 * a.alcada * a.s + 20;
  const x = {
    cap_a: lerp(a.x, t.x, 0.6),
    davant: t.x - costat(a, t) * 20,
    darrere: t.x + costat(a, t) * 30,
    dins: t.x,
    sota: t.x,
    sobre: t.x,
  }[relacio] ?? t.x - costat(a, t) * vora; // al_costat, or no relation: beside it, on the near side
  return clamp(x, ...VORA);
}

async function dins(e, a, t) {
  a.sy.t = a.sx.t = 0.6;
  await e.anima(0.45, (k) => (a.opacitat = +(1 - k).toFixed(2)));
  a.amagat = true;
  e.espurnes(t.x, TERRA - 60, 4);
}

async function posa(a, t, relacio) {
  if (relacio === "davant") a.g.parentNode.appendChild(a.g);
  if (relacio === "darrere") {
    a.g.parentNode.prepend(a.g);
    a.sy.t = a.sx.t = 0.9;
  }
}

async function camina(e, a, t, relacio, corre) {
  const vel = corre ? 320 : 170;
  if (!t) {
    let x = a.x + 300 * a.dir;
    if (x < VORA[0] || x > VORA[1]) x = a.x - 300 * a.dir;
    return a.caminaFins(clamp(x, ...VORA), { vel, corre });
  }
  if (relacio === "sobre") return saltaSobre(a, t, { vel, corre });
  await a.caminaFins(punt(a, t, relacio), { vel, corre });
  await posa(a, t, relacio);
  if (relacio === "dins") await dins(e, a, t);
}

async function saltaSobre(a, t, { vel = 170, corre = false } = {}) {
  const c = costat(a, t);
  await a.caminaFins(clamp(t.x - c * (t.amplada / 2 + 70), ...VORA), { vel, corre });
  const h = clamp(TERRA - t.cim + 40, 90, 260);
  const fins = clamp(t.x + c * (t.amplada / 2 + 70), ...VORA);
  await a.salta(h, fins - a.x);
}

async function vola(e, a, t, relacio) {
  const minim = a.alcada * a.s + 15; // the whole actor stays inside the stage
  const arc = (fins, apex) => {
    const y = Math.max(apex, minim);
    const cy = (y - 0.25 * (a.y + fins[1])) / 0.5;
    return a.volaPer([(a.x + fins[0]) / 2, cy], fins, clamp(Math.abs(fins[0] - a.x) / 260 + 1, 1.6, 2.8));
  };
  if (!t) {
    let x = a.x + 380 * a.dir;
    if (x < VORA[0] || x > VORA[1]) x = a.x - 380 * a.dir;
    return arc([clamp(x, ...VORA), TERRA], 140);
  }
  const c = costat(a, t);
  const enllà = clamp(t.x + c * (t.amplada / 2 + 160), ...VORA);
  if (relacio === "sobre") return arc([enllà, TERRA], t.cim - 30);
  if (relacio === "sota") return arc([enllà, TERRA], TERRA - 40);
  await arc([punt(a, t, relacio), TERRA], Math.min(t.cim, a.y) - 120);
  await posa(a, t, relacio);
  if (relacio === "dins") await dins(e, a, t);
}

async function fes(e, ac) {
  const a = actor(e, ac.qui);
  if (!a) return;
  if (ac.fa !== "dormir") a.desperta();
  const t = objectiu(e, ac.desti, a);
  const rel = ac.relacio;
  switch (ac.fa) {
    case "arribar": {
      const x = t ? punt(a, t, rel) : a.lloc;
      if (VOLADORS.has(a.id)) {
        a.y = TERRA - 160;
        return a.volaPer([(a.x + x) / 2, TERRA - 240], [x, TERRA], 1.8);
      }
      return a.caminaFins(x, { vel: 220 });
    }
    case "caminar":
    case "correr":
      return camina(e, a, t, rel, ac.fa === "correr");
    case "volar":
      return VOLADORS.has(a.id) ? vola(e, a, t, rel) : t && rel === "sobre" ? saltaSobre(a, t) : a.salta(150);
    case "saltar":
      if (t && rel === "sobre") return saltaSobre(a, t);
      if (t) return a.salta(110, punt(a, t, rel) - a.x);
      return a.salta(130);
    case "nedar":
      return a.nedaFins(t ? punt(a, t, rel) : clamp(a.x + 260 * a.dir, ...VORA));
    case "amagar":
      if (t?.actor) t.actor.g.before(a.g); // behind the one it hides behind
      return a.amaga(t ? punt(a, t, "darrere") : null);
    case "mirar":
      return a.miraA(t ? t.x : a.x + a.dir);
    case "abracar":
      if (t?.actor) return a.abraca(t.actor);
      a.emocio("content");
      return e.espera(0.8);
    default: {
      // verbs that happen in place: move first if the sentence says where
      if (t) await camina(e, a, t, rel === "sobre" ? "al_costat" : rel, false);
      const verb = { dormir: "dorm", menjar: "menja", parlar: "parla", cantar: "canta", ballar: "balla", riure: "riu", plorar: "plora", caure: "cau" }[ac.fa];
      if (verb) return a[verb]();
    }
  }
}
