// 2D engine entry: plays one scene script (contracts/escena.md) on a stage and resolves when it is done.
// The stage persists between calls on the same element (same place, same characters where they stood), so a tale
// reads as one animated story. Motion: ./motor/motor.js; looks: ./motor/estils/*.js (skill animacio-escenes).
// Ids a style does not draw yet borrow the «Conte dibuixat» drawing (which covers the whole catalogue), moved by the
// same engine; the emoji in sprites.json is only the last resort.
import { Escena, MIDES, NS, TERRA, W, clamp, lerp } from "/static/comu/motor/motor.js";
import { AIRE, NUCLI, ampladaAdhesiu, aplega, lliure, mig, solapats } from "/static/comu/motor/escenografia.js";
import drac_pintat from "/static/comu/motor/estils/drac_pintat.js";
import dibuixat from "/static/comu/motor/estils/dibuixat.js";
import paper from "/static/comu/motor/estils/paper.js";
import plastilina from "/static/comu/motor/estils/plastilina.js";
import ombres from "/static/comu/motor/estils/ombres.js";
import { escenaSona, reprodueix, so, soAccio, sonsFets } from "/static/comu/so.js";
import vectorial from "/static/comu/motor/estils/vectorial.js";
const DIBUIX = dibuixat; // the style that draws every catalogue id: the look other styles borrow

export const ESTILS = { drac_pintat, dibuixat, paper, plastilina, ombres, vectorial };
const params = new URLSearchParams(location.search);
// ?estil= (gallery, demos) wins over the child's choice in the home profile
const desat = (() => {
  try {
    return localStorage.estil;
  } catch {
    return null;
  }
})();
let estilId = ESTILS[params.get("estil")] ? params.get("estil") : ESTILS[desat] ? desat : "vectorial";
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
/** «tres gats»: copies are `gat#2`, `gat#3`, drawn and moving as `gat` (#132). */
const baseId = (id) => id.split("#")[0];
const EMOJI_A_ESQUERRA = new Set(["drac", "gat", "gos", "conill", "ocell", "peix"]); // flipped to face right
// The hero object of a place: x, top (cim), door (porta) and width, shared by every style.
const PROPS = {
  castell: { x: 800, cim: 225, amplada: 180 }, muntanya: { x: 830, cim: 225, amplada: 260 },
  casa: { x: 800, cim: 300, amplada: 180 }, escola: { x: 800, cim: 240, amplada: 250 },
  ciutat: { x: 810, cim: 262, amplada: 330 }, cova: { x: 820, cim: 312, amplada: 160 },
  mar: { x: 815, cim: 318, amplada: 180 }, platja: { x: 815, cim: 318, amplada: 170 },
  riu: { x: 815, cim: 390, amplada: 160 }, cel: { x: 820, cim: 280, amplada: 260 },
};
const PROP_DEFECTE = { x: 820, cim: 290, amplada: 200 };
// Buildings are drawn at a puppet-theatre size (a castle barely taller than a princess). The engine scales every
// style's hero object (`<g class="heroi">`) about its base so a castle is ~2× a grown-up, a house ~1.5×, and the
// relations (cim, amplada) follow the scaled drawing. Styles keep drawing at their usual coordinates.
const ESCALA = { castell: 1.35, casa: 1.35, escola: 1.2 };
for (const [id, k] of Object.entries(ESCALA)) {
  const p = PROPS[id];
  p.escala = k;
  p.cim = Math.round(TERRA - (TERRA - p.cim) * k);
  p.amplada = Math.round(p.amplada * k);
}
function posaFons(e, id, prop) {
  e.lloc(id, prop);
  e.llocId = id;
  const p = PROPS[id];
  if (p?.escala) for (const g of e.capa("fons").querySelectorAll(".heroi, .prop"))
    g.setAttribute("transform", `translate(${p.x} ${TERRA}) scale(${p.escala}) translate(${-p.x} ${-TERRA})`);
}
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
    const n = clamp(ex.quants ?? 1, 1, 5); // «tres pomes»: a little row of them
    for (let i = 0; i < n; i++) {
      const t = document.createElementNS(NS, "text");
      t.textContent = ex.emoji;
      const x = (i - (n - 1) / 2) * 64;
      for (const [k, v] of Object.entries({ "font-size": n > 1 ? 70 : 92, "text-anchor": "middle", "dominant-baseline": "central", x, y: 4 + (i % 2) * 10 })) t.setAttribute(k, v);
      g.appendChild(t);
    }
    return g;
  }
  const amplada = ampladaAdhesiu({paraula: ex.paraula});
  g.innerHTML = `<rect x="${-amplada / 2}" y="-30" width="${amplada}" height="52" rx="12" fill="#FFF6DC" stroke="${tinta}" stroke-width="4"/>` +
    `<path d="M -6 22 L -6 48 M 6 22 L 6 48" stroke="${tinta}" stroke-width="5" stroke-linecap="round"/>`;
  const t = document.createElementNS(NS, "text");
  t.textContent = ex.paraula; // the child's word: text only, never markup
  for (const [k, v] of Object.entries({ "font-size": 26, "font-weight": 700, "text-anchor": "middle", y: 5, fill: tinta })) t.setAttribute(k, v);
  g.appendChild(t);
  return g;
}

/** Sky words (lower case) and how each shows: `sol` and `estrelles` are the stage's own sky, `alt` a sticker up high. */
const CEL = { sol: "sol", estrelles: "estrelles", estrella: "estrelles", lluna: "alt", "núvol": "alt", "núvols": "alt",
  "arc de sant martí": "alt", "arc iris": "alt", "llum del sol": "sol" };
/** Scenery words: set back behind the cast (a tree, a bed, a window), never taking a character's ground. */
const DECORAT = new Set(["arbre", "arbres", "arbre de nadal", "llit", "llits", "finestra", "finestres", "cadira",
  "torre", "roca", "roques", "llar", "paret", "parets", "font", "parc", "illa", "tronc", "refugi", "forat", "forats",
  "herba", "casa", "cases", "porta", "tancat", "cova", "pont", "muntanya", "castell", "taula"]);
/** Stickers no longer named stay a while (the apple on the table), but at most this many, oldest out first. */
const RESTES = 2;

/** Put the scene's extres on stage; a sign is swapped for the model's drawing when `dibuixa` brings one. */
async function posaExtres(e, escena, s, dibuixa) {
  const nous = [];
  // things of the sky are in the sky: «quan el sol va sortir» lights the style's own sun (never a second one
  // hopping on the grass), stars come out, the moon or a cloud floats up there, clear of the cast
  const cel = (ex) => !ex.qui && CEL[ex.paraula.toLowerCase()];
  for (const ex of (escena.extres ?? []).filter(cel)) {
    const k = CEL[ex.paraula.toLowerCase()];
    if (k === "sol") e.temps({temps: "sol"});
    else if (k === "estrelles") e.estrelles(true);
    else if (!actor(e, `extra:${ex.paraula.toLowerCase()}`)) {
      const a = entra(e, `extra:${ex.paraula.toLowerCase()}`, s, false, adhesiu(ex, e.estil.tinta), {cel: true});
      nous.push(a.apareix());
    }
  }
  for (const ex of (escena.extres ?? []).filter((x) => !cel(x))) {
    const amo = ex.qui && actor(e, ex.qui);
    const el = adhesiu(ex, e.estil.tinta);
    let lloc;
    if (amo) {
      lloc = amo.porta(ex.paraula, el, ex.on)?.el;
      if (ex.color) amo.tenyeix(ex.color, el);
    } else {
      const id = `extra:${ex.paraula.toLowerCase()}`;
      const ja = actor(e, id);
      if (ja) {
        if (ex.color) ja.tenyeix(ex.color);
        if (ex.mida) nous.push(ja.mida(ex.mida));
        continue;
      }
      // a creature the style draws on a rig (a king, a fox) stands in the cast like a character; scenery stays
      // scenery even when the style draws it that way (a tree, a bed): behind the cast, no hop
      const paraula = ex.paraula.toLowerCase();
      const criatura = e.estil.criatures?.[paraula];
      const decorat = DECORAT.has(paraula);
      const a = entra(e, id, s, false, criatura ? null : el, {decorat, criatura, mida: ex.mida, amplada: ampladaAdhesiu(ex)});
      a.rotul = !criatura && !ex.emoji; // the child's word on a sign: its letters must stay readable
      if (ex.color) a.tenyeix(ex.color);
      if (ex.mida) a.mida(ex.mida);
      so("pop");
      nous.push(decorat || criatura ? a.apareix() : a.apareix().then(() => a.salta(70)));
      lloc = criatura ? null : a.g.querySelector(".generic");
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

async function juga(e, escena, { text = true, dibuixa = null, veu = null } = {}) {
  const s = await carrega();
  const sons0 = sonsFets();
  // the Matxa voice reads the sentence while it plays (#132); the next sentence waits for it to finish
  const parla = veu ? Promise.resolve(veu).then((a) => reprodueix(a)).catch(() => {}) : null;
  e.svg.setAttribute("aria-label", escena.text || "");
  e.actiu = new Set(); // who acted in this sentence (the others give way when two need to step apart)
  e.junts = []; // pairs this sentence puts on top of each other on purpose (in front of, behind, a hug, a ride)
  e.parelles = []; // who did something to whom: they end the sentence facing each other
  e.presa = 1; // pacing: once a sentence has played this long, the holds between moves get short
  e.apartats = []; // bystanders stepping aside to make room (the sentence waits for them before its last beat)
  const t0 = e.t, LLARG = 4.5;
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
  const ids = escena.personatges.flatMap((p) => [p.id, ...Array.from({ length: clamp(p.quants ?? 1, 1, 5) - 1 }, (_, i) => `${p.id}#${i + 2}`)]);
  const canvi = e.llocId === undefined || (escena.lloc && escena.lloc !== e.llocId);
  if (canvi) {
    e.enfoca(null); // a wide shot to leave and to discover the new place
    const surten = e.actors.filter((a) => !ids.includes(a.id));
    // a rider whose mount leaves gets off first; anyone up on the old place's things comes down
    await Promise.all(e.actors.filter((a) => !surten.includes(a) && (surten.includes(a.sobre) || (!a.sobre && a.y < TERRA - 2)))
      .map((a) => ((a.sobre = null), a.saltaA(a.x, TERRA, 30))));
    await Promise.all(surten.map((a) => surt(e, a)));
    await posaLloc(e, escena.lloc ?? null, s);
  }

  // extras the sentence no longer names (stickers and the creatures or scenery a style draws for them): a couple
  // stay (continuity), the oldest leave so the stage never fills up with things the text stopped talking about
  const nomenades = new Set([...(escena.extres ?? []).map((x) => `extra:${x.paraula.toLowerCase()}`),
    ...escena.accions.flatMap((x) => [x.qui, x.desti])]);
  // a fish the sentence stopped naming swims off (left on the shore it reads as stranded), and a thing in the sky
  // (a cloud, the moon) that is no longer named drifts away: the camera frames the cast and would cut it at the edge
  const fora = e.actors.filter((a) => !canvi && !ids.includes(a.id) && !nomenades.has(a.id) &&
    (baseId(a.id) === "peix" || (esExtra(a) && a.cel)));
  const velles = [...fora, ...e.actors.filter((a) => esExtra(a) && !nomenades.has(a.id) && !fora.includes(a))];
  await Promise.all(velles.slice(0, Math.max(fora.length, velles.length - RESTES)).map(async (a) => {
    await a.desapareix();
    e.treu(a);
  }));

  // who enters: walking in for «arribar», a pop otherwise
  const arriben = new Set(escena.accions.filter((a) => a.fa === "arribar").map((a) => a.qui));
  const pops = [];
  for (const id of ids) {
    let a = actor(e, id);
    if (!a) {
      a = entra(e, id, s, arriben.has(baseId(id)), null, {mida: escena.personatges.find((p) => p.id === baseId(id))?.mida});
      if (!arriben.has(baseId(id))) {
        so("pop");
        pops.push(a.apareix());
      }
    } else if (a.amagat) {
      a.amagat = false;
      a.opacitat = 1;
      a.sy.t = a.sx.t = 1;
    }
  }
  await Promise.all(pops);
  const looks = [];
  for (const p of escena.personatges) {
    for (const a of e.actors.filter((x) => baseId(x.id) === p.id && ids.includes(x.id))) {
      if (p.emocio) a.emocio(p.emocio);
      else if (!a.dormint) a.emocio("neutre");
      if (p.color) a.tenyeix(p.color);
      if (p.mida) looks.push(a.mida(p.mida));
    }
  }
  await Promise.all(looks);
  if (escena.ambient) e.temps(escena.ambient);
  await posaExtres(e, escena, s, dibuixa);
  // #283: a page with nobody new and no action that sounds still gets a soft page cue (never an unrelated sound)
  if (sonsFets() === sons0 && !escenaSona(escena, 0, (fa) => !!ICONES[fa])) so("pagina");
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
    if (e.t - t0 > LLARG) e.presa = 0.35;
    enfocaAccio(e, g);
    // copies («tres gats») do what the first one does, a beat apart
    const tots = g.flatMap((ac) => [ac, ...e.actors.filter((x) => x.id.startsWith(ac.qui + "#")).map((x) => ({ ...ac, qui: x.id }))]);
    await Promise.all(tots.map((ac, i) => e.espera(ac.qui.includes("#") ? 0.18 * i : 0).then(() => fes(e, ac)).catch((err) => console.error("escena:", ac, err))));
    if (e.estil.pausa) await e.espera(e.estil.pausa); // a beat between actions, so each one reads on its own
  }
  await relaxa(e);
  const aplegant = aplegaRepartits(e, e.t - t0 > LLARG); // a long sentence regroups at a brisk pace
  // after the sentence, whoever did something to someone faces them (and is faced back); the others turn to
  // their nearest neighbour instead of staring away
  encaraTots(e);
  e.estil.remat?.(e, nomenats.filter(Boolean)); // the style's payoff for the sentence (a pulse, a glow)
  e.enfoca(e.enquadra(nomenats, {zmax: 1.25})); // settle on the characters for the last beat
  if (e.t - t0 > LLARG) e.presa = 0.35;
  await Promise.all([e.espera(escena.accions.length ? 0.6 : 1.2), aplegant]);
  encaraTots(e); // whoever stepped in to regroup walked with their back to someone: turn them again
  e.presa = 1;
  if (parla) await parla;
}

/** Whoever did something to someone faces them (and is faced back); the others face their nearest neighbour. */
function encaraTots(e) {
  const encarats = new Set();
  for (const [a, b] of e.parelles) {
    if (!a.g.isConnected || !b.g.isConnected || a.amagat) continue;
    if (!a.dormint) encara(a, b), encarats.add(a); // even to someone hiding: it still talks to them
    if (b.amagat) continue;
    if (!b.dormint && !encarats.has(b) && !adhesiu_(b)) encara(b, a), encarats.add(b);
  }
  for (const a of e.actors) if (!a.dormint && !encarats.has(a)) encara(a, veiNet(e, a));
}

// Mood priority when a sentence names several emotions: the strongest feeling sets the light.
const PES = ["espantat", "trist", "enfadat", "cansat", "content", "sorpres"];
const VIATGE = new Set(["arribar", "caminar", "correr", "volar", "nedar", "saltar"]);
/** The place's hero object as a framing box, if the stage shows one. */
const heroi = (e) => (e.llocId && e.llocId !== "cel" && e.llocId !== "bosc" ? PROPS[e.llocId] ?? null : null);

/** Camera for one beat: the star(s) of the action and where they go; close for acting in place, wider for travel. */
function enfocaAccio(e, g) {
  const estrelles = g.map((ac) => actor(e, ac.qui)).filter(Boolean);
  estrelles.push(...e.actors.filter((x) => estrelles.includes(x.sobre))); // whoever rides along stays in frame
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
  if (e.llocId !== undefined && e.estil.transicio && !e.reduit) {
    // the style owns the change of set (an iris, a wipe…): the new place is drawn under the old one, never a blank frame
    await e.estil.transicio(e, () => posaFons(e, id, prop));
    return;
  }
  const capes = [e.capa("fons"), e.capa("davant")];
  const opacitat = (v) => capes.forEach((c) => c.setAttribute("opacity", v.toFixed(3)));
  if (e.llocId !== undefined) await e.anima(0.3, (k) => opacitat(1 - k)); // a soft change of set, never a cut
  posaFons(e, id, prop);
  await e.anima(0.35, (k) => opacitat(k));
}

function entra(e, id, s, arriba, adhesiuEl = null, {cel = false, decorat = false, criatura = null, mida = null, amplada = null} = {}) {
  const b = baseId(id);
  const dibuixat = !adhesiuEl && !!e.estil.personatges?.[b];
  const m = criatura ?? (adhesiuEl ? { s: 1.3, alcada: 120 } : dibuixat || DIBUIX.personatges[b] ? MIDA[b] ?? TITELLA : TITELLA);
  const m0 = criatura ? NUCLI * criatura.amplada / 2 : adhesiuEl && amplada ? NUCLI * amplada / 2 : mig(adhesiuEl ? "extra:" : b, 1, m.alcada, e.estil.id);
  // its ground is kept at the size the sentence gives it («un pot gran» grows right after it pops in)
  const lloc = cel ? clamp(W - 260 - 150 * e.actors.filter((x) => x.cel).length, 200, W - 200) : llocNou(e, m0 * m.s * (MIDES[mida] ?? 1));
  const dir = lloc < W / 2 ? 1 : -1;
  const x = arriba ? (lloc < W / 2 ? -140 : W + 140) : lloc;
  // a thing or creature beyond the catalogue: its sticker as a puppet (the springs still squash and hop it)
  const svg = criatura ? criatura.dibuix() : adhesiuEl ? `<ellipse cx="0" cy="-2" rx="40" ry="7" fill="#000" opacity=".12"/><g data-part="cap" data-pivot="0 -10"><g class="generic" transform="translate(0 -52)"></g></g>`
    : dibuixat ? (b === id ? undefined : e.estil.personatge(b)) : titella(b, s);
  const a = e.afegeix(id, { x, s: m.s, alcada: m.alcada, dir, svg });
  a.mig0 = m0;
  a.criatura = !!criatura;
  if (cel) {
    a.cel = true;
    a.y = 170; // up in the sky: no ground footprint, no hop
  }
  if (decorat) {
    a.decorat = true; // scenery: a step back and behind everyone, its ground stays free for the cast
    a.y = TERRA - 28;
    a.g.parentNode.prepend(a.g);
  }
  if (adhesiuEl) {
    a.g.querySelector(".generic").appendChild(adhesiuEl);
    a.dir = 1; // a sticker (and a sign's word) is never drawn mirrored
  }
  a.lloc = lloc;
  return a;
}

// ── staging: who stands where (motor/escenografia.js), so characters never end up on top of each other ──
/** Footprints on the ground now (where a move under way will end), except `fora`. */
function ocupants(e, ...fora) {
  return e.actors.filter((b) => !fora.includes(b) && !b.amagat && b.opacitat > 0.3 && !b.sobre && !b.decorat &&
    (b.fins != null || b.y + b.alt > TERRA - 0.4 * b.alcada * b.s)).map((b) => ({x: b.fins ?? b.x, mig: b.mig, b}));
}
/** The stage edges a footprint of half-width `m` may stand between. */
const vores = (m) => [Math.max(VORA[0], m + 10), Math.min(VORA[1], W - m - 10)];
/** The nearest free ground to `x` for `a` (its target and anyone in `fora` may be covered). */
const lliureA = (e, a, x, {costat = 0, fora = []} = {}) =>
  lliure(x, ocupants(e, a, ...fora), a.mig, {vora: vores(a.mig), costat, tous: tous(e, ...fora).filter((o) => o.b)});
/** Where someone new stands: next to whoever is already there (a compact cast reads as one scene), clear of
 * the place's hero object when it can. */
function llocNou(e, m) {
  const ocup = ocupants(e);
  const h = heroi(e);
  const centre = ocup.length ? ocup.reduce((t, o) => t + o.x, 0) / ocup.length : h ? (h.x > W / 2 ? 380 : W - 380) : 420;
  return lliure(centre, ocup, m, {vora: vores(m), tous: tous(e)});
}
/** The place's hero object and the scenery: soft obstacles, stood clear of when it is cheap, in front of when
 * the alternative is the far side of the stage (a cast split by a castle does not read as one scene). */
function tous(e, ...fora) {
  const h = heroi(e);
  const deco = e.actors.filter((b) => b.decorat && !b.amagat && !fora.includes(b)).map((b) => ({x: b.x, mig: 0.6 * b.mig, b}));
  return [...deco, ...(h ? [{x: h.x, mig: 0.35 * h.amplada}] : [])];
}
/** End of a sentence: two characters still standing on each other (nobody asked for it) step apart, a few
 * short steps, like an actor finding their mark. Sleepers and riders stay; the one that did not act moves. */
async function relaxa(e) {
  await Promise.all(e.apartats);
  const junts = (a, b) => e.junts.some(([x, y]) => (x === a && y === b) || (x === b && y === a));
  const peces = ocupants(e).filter((o) => o.b.fins == null);
  const moguts = new Set(), passos = [];
  for (const [p, q] of solapats(peces, 0.25)) {
    if (junts(p.b, q.b) || moguts.has(p.b) || moguts.has(q.b)) continue;
    const quiet = (a) => a.dormint || a.assegut || a.vola || e.reduit;
    const parella = [p.b, q.b].sort((x, y) => (quiet(x) - quiet(y)) || ((e.actiu.has(x)) - (e.actiu.has(y))) || (x.mig - y.mig));
    // the one that did not act steps aside; when it has no room near, the other one does
    for (const [a, b] of [parella, [parella[1], parella[0]]]) {
      if (quiet(a)) continue;
      const x = lliureA(e, a, a.x, {costat: Math.sign(a.x - b.x) || 1});
      if (Math.abs(x - a.x) < 4 || Math.abs(x - a.x) > 260) continue;
      moguts.add(a);
      passos.push((adhesiu_(a) ? a.salta(40, x - a.x) : a.caminaFins(x, {vel: 150})).then(() => encara(a, b)));
      break;
    }
  }
  await Promise.all(passos);
}
/** End of a sentence: a cast spread across the stage gathers (a picture reads as one scene). Idle characters
 * standing apart walk in a few steps (a thing hops) toward whoever the sentence placed; the ones the text moved,
 * or set beside someone, stay where it put them. Resolves when they have arrived. */
function aplegaRepartits(e, depressa = false) {
  const fix = new Set(e.parelles.flat());
  const peces = ocupants(e).map((o) => ({...o, fix: fix.has(o.b) || !aparta(e, o.b)}));
  const xs = aplega(peces, {vora: VORA});
  return Promise.all(peces.map((o, i) => {
    const b = o.b, x = xs[i];
    if (Math.abs(x - o.x) < 4) return null;
    return (adhesiu_(b) ? b.salta(60, x - b.x) : b.caminaFins(x, {vel: depressa ? 420 : 220})).then(() => encara(b, veiNet(e, b)));
  }));
}

async function surt(e, a) {
  if (a.amagat || e.reduit) {
    if (!a.amagat) await a.desapareix();
    return e.treu(a);
  }
  const x = a.x < W / 2 ? -160 : W + 160;
  if (VOLADORS.has(baseId(a.id))) await a.volaPer([(a.x + x) / 2, TERRA - 260], [x, TERRA - 120], 1.2);
  else await a.caminaFins(x, { vel: 420 });
  e.treu(a);
}

// ── relation planner: where an action goes, shared by every style (references/accions.md) ──
function objectiu(e, desti, jo) {
  if (!desti) return null;
  const b = actor(e, desti);
  if (b && b !== jo) return { x: b.x, cim: b.y + b.alt - b.alcada * b.s, amplada: 2 * b.mig, actor: b };
  if (desti === e.llocId) return { ...(PROPS[desti] ?? PROP_DEFECTE) };
  return null;
}

const costat = (a, t) => Math.sign(t.x - a.x) || 1;
/** The other character on stage closest to `a` (who it talks to, or turns to when idle); a sticker only when
 * no character is there to turn to. */
const veiNet = (e, a) => {
  const altres = e.actors.filter((b) => b !== a && !b.amagat && b.opacitat > 0.5 && !b.cel && !b.decorat);
  const gent = altres.filter((b) => !adhesiu_(b));
  return (gent.length ? gent : altres).reduce((m, b) => (!m || Math.abs(b.x - a.x) < Math.abs(m.x - a.x) ? b : m), null);
};
/** Turn `a` to face `b` and rest its gaze on it (eyes and head follow the springs). */
function encara(a, b, lluny = Infinity) {
  if (!b || a.rotul || a.camina || a.vola || Math.abs(b.x - a.x) > lluny) return; // a word sign never mirrors
  a.dir = Math.sign(b.x - a.x) || a.dir;
  a.mira.t = 0.35;
}
/** Ground point for a relation to `t` (character or place), on free ground: beside, in front of or towards
 * someone means next to them, never on top of them («cau davant de la princesa»: at her feet, in front). */
function punt(e, a, t, relacio) {
  const c = costat(a, t);
  if (relacio === "darrere" || relacio === "dins" || relacio === "sota" || relacio === "sobre") // covered on purpose
    return clamp({darrere: t.x + c * 30}[relacio] ?? t.x, ...vores(a.mig));
  const vora = t.actor ? t.actor.mig + a.mig + AIRE : t.amplada / 2 + 0.3 * a.alcada * a.s + 20;
  const x = relacio === "cap_a" ? lerp(a.x, t.x, 0.6) : t.x - c * (relacio === "davant" ? 0.8 : 1) * vora;
  // the near side of the target first; the far side only when the near one is full
  const fora = relacio === "davant" ? [t.actor] : [];
  const x1 = lliureA(e, a, x, {costat: -c, fora});
  if (relacio === "cap_a" || Math.abs(x1 - x) < 60) return x1;
  // both sides taken: a bystander on the spot next to the target makes room, rather than the actor ending
  // the sentence across the stage from what it went to (stage blocking: the extras step aside, not the star)
  return reserva(e, a, x, {costat: -c, fora: [...fora, t.actor].filter(Boolean), no: relacio === "davant" ? null : t.actor}) ?? x1;
}
/** Can `b` step aside to make room now? Only someone idle in this sentence, standing on its own feet. */
const aparta = (e, b) => !e.reduit && !e.actiu.has(b) && !b.dormint && !b.assegut && !b.vola && !b.camina &&
  b.fins == null && !b.sobre && !b.decorat && !e.actors.some((x) => x.sobre === b);
/**
 * Keep the ground spot near `x` for `a`: whoever idles on it steps aside to the nearest free spot (a short walk,
 * a hop for a thing). Returns the kept spot, or null when it cannot be freed (someone there is busy, asleep or
 * would have to cross the stage).
 */
function reserva(e, a, x, {costat = 0, fora = [], no = null} = {}) {
  const lloc = clamp(x, ...vores(a.mig));
  if (no && Math.min(lloc + a.mig, no.x + no.mig) - Math.max(lloc - a.mig, no.x - no.mig) > 2) return null; // never onto the target
  const tapen = ocupants(e, a, ...fora).filter((o) => Math.min(lloc + a.mig, o.x + o.mig) - Math.max(lloc - a.mig, o.x - o.mig) + AIRE > 2);
  if (!tapen.length || !tapen.every((o) => aparta(e, o.b))) return null;
  const f0 = a.fins;
  a.fins = lloc; // the spot counts as taken while the bystanders choose where to go
  const nous = [];
  for (const o of tapen) {
    const b = o.b;
    const bx = lliure(b.x, ocupants(e, b, ...nous.map((n) => n.b)).concat(nous.map((n) => ({x: n.x, mig: n.b.mig}))), b.mig,
      {vora: vores(b.mig), costat: Math.sign(b.x - lloc) || -costat || 1});
    if (Math.abs(bx - b.x) > 260 || Math.min(lloc + a.mig, bx + b.mig) - Math.max(lloc - a.mig, bx - b.mig) + AIRE > 2) {
      a.fins = f0;
      return null;
    }
    nous.push({b, x: bx});
  }
  a.fins = f0;
  for (const {b, x: bx} of nous) {
    const pas = adhesiu_(b) ? b.salta(40, bx - b.x) : b.caminaFins(bx, {vel: 160});
    e.apartats.push(pas.then(() => encara(b, a)));
  }
  return lloc;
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
    return a.caminaFins(lliureA(e, a, x, {costat: a.dir}), { vel, corre });
  }
  if (relacio === "sobre") return saltaSobre(e, a, t, { vel, corre });
  await a.caminaFins(punt(e, a, t, relacio), { vel, corre });
  await posa(a, t, relacio);
  if (relacio === "dins") await dins(e, a, t);
}

async function saltaSobre(e, a, t, { vel = 170, corre = false } = {}) {
  const c = costat(a, t);
  await a.caminaFins(clamp(t.x - c * (t.amplada / 2 + 70), ...VORA), { vel, corre });
  const h = clamp(TERRA - t.cim + 40, 90, 260);
  const fins = lliureA(e, a, clamp(t.x + c * (t.amplada / 2 + a.mig + 20), ...VORA), {costat: c, fora: [t.actor]});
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
    return arc([lliureA(e, a, x, {costat: a.dir}), TERRA], 140);
  }
  const c = costat(a, t);
  const enllà = lliureA(e, a, clamp(t.x + c * (t.amplada / 2 + 160), ...VORA), {costat: c});
  if (relacio === "sobre") return arc([enllà, TERRA], t.cim - 30);
  if (relacio === "sota") return arc([enllà, TERRA], TERRA - 40);
  await arc([punt(e, a, t, relacio), TERRA], Math.min(t.cim, a.y) - 120);
  await posa(a, t, relacio);
  if (relacio === "dins") await dins(e, a, t);
}

// Activities shown with an icon over the actor (#116).
const ICONES = { llegir: "📖", escriure: "✏️", pintar: "🎨", cuinar: "🍳", rentar: "🫧", construir: "🔨", estudiar: "📚",
  plantar: "🌱", pescar: "🎣", celebrar: "🎉", fotografiar: "📷", telefonar: "📞", cosir: "🧵", musica: "🎵", comprar: "🛍️" };
const VIATGES = new Set(["arribar", "caminar", "correr", "volar", "saltar", "nedar", "entrar", "sortir", "jugar", "buscar"]);
const esExtra = (a) => a?.id?.startsWith("extra:");
/** A sticker (a thing, or a creature the style has no drawing for), not a drawn creature. */
const adhesiu_ = (a) => esExtra(a) && !a.criatura;
const vola_ = (a) => VOLADORS.has(baseId(a.id)) || adhesiu_(a); // any sticker may fly: a plane, a balloon, a kite…

/** Up onto a character, a sticker or a place's hero object; on an actor it rides along. */
async function puja(e, a, t, rel) {
  if (!t) return a.salta(150);
  if (rel === "dins") return camina(e, a, t, "dins", false);
  const c = costat(a, t);
  await a.caminaFins(clamp(t.x - c * (t.amplada / 2 + 50), ...VORA), { vel: 200 });
  if (t.actor) {
    const b = t.actor;
    // a second rider sits behind the first one (two riders never share one spot)
    const davant = e.actors.filter((x) => x !== a && x.sobre === b).at(-1);
    const dx = davant ? (davant.sobreDx ?? 0) - (b.dir || 1) * 0.8 * (davant.mig + a.mig) : 0;
    await a.saltaA(b.x + dx, b.y + b.alt - b.alcada * b.s * 0.72);
    a.sobre = b;
    a.sobreDx = dx;
    e.espurnes(a.x, a.y - 40, 4);
    return;
  }
  await a.saltaA(t.x, Math.max(t.cim + 6, 60));
}

async function baixa(e, a) {
  a.sobre = null;
  if (a.y < TERRA - 2) return a.saltaA(clamp(a.x + 90 * a.dir, ...VORA), TERRA, 40);
  return a.salta(50);
}

/** Take a sticker in the hand (it leaves the ground and goes with the actor). */
async function agafa(e, a, t) {
  if (!t?.actor || !adhesiu_(t.actor)) { // a character (or nothing) to catch: up to it, and a hop
    if (t?.actor) await a.caminaFins(punt(e, a, t, "al_costat"), { vel: 200 });
    return a.salta(50);
  }
  const b = t.actor;
  await a.caminaFins(punt(e, a, t, "al_costat"), { vel: 200 });
  const dibuix = b.g.querySelector(".generic > *");
  const paraula = b.id.slice(6);
  await b.desapareix();
  e.treu(b);
  if (dibuix) a.porta(paraula, dibuix, "ma");
  e.espurnes(a.x + 30 * a.dir, a.y - 60, 4);
}

/** Hand over what it holds to someone («La nena dona la pilota al gat»). */
async function dona(e, a, t) {
  const b = t?.actor;
  if (b) await a.caminaFins(punt(e, a, t, "al_costat"), { vel: 180 }); // right next to them, on free ground
  const h = [...a.adorns].reverse().find((x) => x.on === "ma") ?? a.adorns.at(-1);
  if (h && b && !adhesiu_(b)) {
    a.adorns.splice(a.adorns.indexOf(h), 1);
    const dibuix = h.el.firstElementChild;
    h.el.remove();
    if (dibuix) b.porta(h.paraula, dibuix, "ma");
    const [hx, hy] = b.cap;
    e.marca(hx, hy - 10, "♥", { color: "#E06F8C", mida: 44, dur: 1.2 });
    return e.espera(0.6);
  }
  const [hx, hy] = a.cap;
  return e.marca(hx, hy, "🎁", { mida: 44, dur: 1.2 });
}

async function jugaAmb(e, a, t) {
  if (t) await camina(e, a, t, "al_costat", false);
  for (let i = 0; i < 3; i++) {
    const jo = a.salta(55);
    if (t?.actor && !t.actor.dormint) t.actor.salta(40);
    await jo;
  }
  e.espurnes(a.x, a.y - 80, 5);
}

async function busca(e, a, t) {
  await a.caminaFins(lliureA(e, a, a.x + 160 * a.dir, {costat: a.dir}), { vel: 150 });
  await a.miraA(a.x - 100);
  await a.miraA(a.x + 100);
  const [hx, hy] = a.cap;
  if (!t) return e.marca(hx, hy, "?", { mida: 48, dur: 1 });
  await camina(e, a, t, "al_costat", false);
  return e.marca(hx, hy, "!", { mida: 52, dur: 0.9 });
}

async function empeny(e, a, t) {
  if (!t?.actor) return a.salta(40);
  const b = t.actor;
  await a.caminaFins(punt(e, a, t, "al_costat"), { vel: 180 });
  const c = Math.sign(b.x - a.x) || 1; // away from the one pushing
  a.sx.v += 4;
  b.sx.v -= 3;
  const x0 = b.x;
  // pushed a step, onto free ground only (never onto a bystander): with no room it only rocks on its feet
  const x1 = lliureA(e, b, x0 + 70 * c, {costat: c, fora: [a]});
  const dx = Math.sign(x1 - x0) === c && Math.abs(x1 - x0) <= 110 ? x1 - x0 : 0;
  await e.anima(0.5, (k) => (b.x = x0 + dx * k));
}

async function sortDe(e, a, t) {
  if (a.amagat) {
    a.amagat = false;
    a.opacitat = 1;
    await a.apareix();
  }
  const lluny = t ? t.x + costat(t, a) * (t.amplada / 2 + 120) : a.x + 220 * a.dir;
  return a.caminaFins(lliureA(e, a, clamp(lluny, ...VORA), {costat: t ? costat(t, a) : a.dir}), { vel: 190 });
}

async function fes(e, ac) {
  const a = actor(e, ac.qui);
  if (!a) return;
  if (ac.fa !== "dormir") a.desperta();
  if (ac.fa !== "seure") a.aixeca?.();
  // leaving a mount or a high place before travelling (pujar and volar leave it themselves)
  if (VIATGES.has(ac.fa) && ac.fa !== "volar") {
    a.sobre = null;
    if (a.y < TERRA - 2) await a.saltaA(clamp(a.x + 80 * a.dir, ...VORA), TERRA, 40);
  }
  if (ac.fa === "volar") a.sobre = null;
  const t = objectiu(e, ac.desti, a);
  const rel = ac.relacio;
  e.actiu.add(a);
  if (t?.actor) {
    e.parelles.push([a, t.actor]);
    if (["davant", "darrere", "dins", "sobre", "sota"].includes(rel) || ["abracar", "amagar", "pujar", "donar", "empenyer", "agafar"].includes(ac.fa))
      e.junts.push([a, t.actor]);
  }
  if (ac.no) { // «el drac no vola»: it does not; it shakes its head
    if (t) await a.miraA(t.x);
    so(soAccio(ac));
    return a.nega();
  }
  so(soAccio(ac, !!ICONES[ac.fa]));
  if (ICONES[ac.fa]) {
    if (t) await camina(e, a, t, "al_costat", false);
    return a.activitat(ICONES[ac.fa]);
  }
  switch (ac.fa) {
    case "pujar":
      return puja(e, a, t, rel);
    case "baixar":
      return baixa(e, a);
    case "entrar":
      return t ? camina(e, a, t, "dins", false) : a.caminaFins(lliureA(e, a, a.x + 200 * a.dir, {costat: a.dir}));
    case "sortir":
      return sortDe(e, a, t);
    case "seure":
      if (t) await camina(e, a, t, rel === "sobre" ? "al_costat" : rel || "al_costat", false);
      return a.seu();
    case "saludar":
      if (t) await a.miraA(t.x);
      return a.saluda();
    case "agafar":
      return agafa(e, a, t);
    case "donar":
      return dona(e, a, t);
    case "jugar":
      return jugaAmb(e, a, t);
    case "buscar":
      return busca(e, a, t);
    case "pensar":
      return a.pensa();
    case "esperar":
      return a.esperaQuiet();
    case "empenyer":
      return empeny(e, a, t);
    case "arribar": {
      // walking in: to the spot kept for it; already on stage («la fada que acabava d'arribar», said of
      // someone standing there), it stays where it is instead of walking back to where it first came in
      const fora = a.x < 0 || a.x > W;
      const x = t ? punt(e, a, t, rel) : lliureA(e, a, fora ? a.lloc : a.x);
      if (VOLADORS.has(baseId(a.id))) {
        if (fora) a.y = TERRA - 160; // flies in from off stage (one already standing there takes off from the ground)
        return a.volaPer([(a.x + x) / 2, TERRA - 240], [x, TERRA], 1.8);
      }
      return a.caminaFins(x, { vel: 220 });
    }
    case "caminar":
    case "correr":
      return camina(e, a, t, rel, ac.fa === "correr");
    case "volar":
      if (vola_(a)) return vola(e, a, t, rel);
      if (t && rel === "sobre") return saltaSobre(e, a, t);
      // no wings: a big jump; off a mount or a high place, it lands on the ground (never left standing in the air)
      return a.y < TERRA - 2 ? a.saltaA(lliureA(e, a, a.x + 90 * a.dir, {costat: a.dir}), TERRA, 120) : a.salta(150);
    case "saltar":
      if (t && rel === "sobre") return saltaSobre(e, a, t);
      if (t) return a.salta(110, punt(e, a, t, rel) - a.x);
      return a.salta(130);
    case "nedar":
      return a.nedaFins(t ? punt(e, a, t, rel) : lliureA(e, a, a.x + 260 * a.dir, {costat: a.dir}));
    case "amagar":
      if (t?.actor) t.actor.g.before(a.g); // behind the one it hides behind
      return a.amaga(t ? punt(e, a, t, "darrere") : null);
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
      if (ac.fa === "parlar") { // a conversation: speaker and listener look at each other while it lasts
        const b = t?.actor ?? veiNet(e, a);
        encara(a, b);
        if (b && !b.dormint) encara(b, a);
      }
      if (verb) await a[verb]();
      if (ac.fa === "menjar" && adhesiu_(t?.actor)) { // eaten: the cake is gone
        await t.actor.desapareix();
        e.treu(t.actor);
      }
    }
  }
}
