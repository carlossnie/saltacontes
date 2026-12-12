// The character's wardrobe and the coins that buy it (#288). Browser only, like every setting of the child:
// localStorage["saltacontes.armari"] = { comprats: [id…], vist: {…} }; what the boy wears is the settings keys
// `avatar` (T-shirt colour) and `vestit` (comu/ajustos.js), drawn by comu/personatge.js.
//
// Coins are earned by reading and playing, never bought: a welcome gift, plus what the progress API already
// knows (GET /api/familia/informe: pages read, tales finished, quiz answers, games played). The server keeps
// progress in memory only, so the highest value ever seen per tale / game is kept here and a server restart
// never takes coins away. Spent coins = the sum of the prices of what was bought. No new data goes to the server.
//
// API: PARTS, GRUPS, PECES, peca(id), saldo() → estat, actualitza() → Promise<estat>, compra(id) → {ok, falten?, tancat?},
//      teLa(id), obert(id), preuDe(id), posa(id), posat(id), vestitDe(prova?) → {avatar, vestit}, escoltaArmari(fn),
//      COM_ES_GUANYEN. A set (part "conjunt") has `peces` (item ids), `conte` and `titol` (the tale that opens it).
import { ajust, desa } from "./ajustos.js";
import { AVATARS, OPCIONS_VESTIT } from "./personatge.js";

const CLAU = "saltacontes.armari";
export const BENVINGUDA = 10;
// what each thing done is worth (kid-friendly: one tale ≈ one cheap item)
export const VALOR = { pagina: 2, conte: 5, resposta: 1, partida: 3 };
export const COM_ES_GUANYEN = [
  ["pagina", `${VALOR.pagina} monedes per cada pàgina que llegeixes`],
  ["conte", `${VALOR.conte} monedes més quan acabes un conte`],
  ["resposta", `${VALOR.resposta} moneda per cada pregunta del conte que respons`],
  ["partida", `${VALOR.partida} monedes per cada joc que acabes`],
];

/** Body parts and kinds of clothing, in the order the wardrobe shows them. `clau` = key of the outfit
 *  (or "avatar" for the T-shirt colour). */
export const PARTS = [
  { clau: "pell", nom: "Pell", grup: "cos" },
  { clau: "cabell", nom: "Pentinat", grup: "cos" },
  { clau: "colorCabell", nom: "Color dels cabells", grup: "cos" },
  { clau: "barret", nom: "Al cap", grup: "cap" },
  { clau: "pigues", nom: "Pigues i galtes", grup: "cap" },
  { clau: "celles", nom: "Celles", grup: "cap" },
  { clau: "ulleres", nom: "A la cara", grup: "cap" },
  { clau: "avatar", nom: "Samarreta", grup: "roba" },
  { clau: "estampat", nom: "Dibuix de la samarreta", grup: "roba" },
  { clau: "pantalo", nom: "Pantalons", grup: "roba" },
  { clau: "colorPantalo", nom: "Color dels pantalons", grup: "roba" },
  { clau: "sabates", nom: "Sabates", grup: "peus" },
  { clau: "complement", nom: "Complements", grup: "peus" },
  { clau: "conjunt", nom: "Conjunts", grup: "contes" },
];
export const GRUPS = [["cos", "Cos"], ["cap", "Cap i cara"], ["roba", "Roba"], ["peus", "Peus i extres"], ["contes", "Dels contes"]];

// [value, name, price, swatch colour?]; price 0 = free. Skin tones and clothing shapes are always free: nobody pays to look
// like themselves. The defaults (first of OPCIONS_VESTIT) are free too.
const CATALEG = {
  pell: [["groc", "Groga de conte", 0, "hsl(46 92% 74%)"], ["rosada", "Rosada", 0, "hsl(20 80% 85%)"], ["torrada", "Torrada", 0, "hsl(30 62% 68%)"],
    ["bruna", "Bruna", 0, "hsl(26 46% 50%)"], ["fosca", "Fosca", 0, "hsl(22 42% 34%)"]],
  cabell: [["punxes", "Punxes", 0], ["llis", "Llis", 0], ["rapat", "Curtet", 0], ["arrissat", "Arrissat", 0], ["cua", "Cua", 0],
    ["afro", "Afro", 0], ["monyo", "Monyo", 0], ["cresta", "Cresta", 0]],
  colorCabell: [["negre", "Negre", 0, "#1E1712"], ["castany", "Castany", 0, "hsl(22 48% 30%)"], ["ros", "Ros", 0, "hsl(44 82% 62%)"],
    ["pelroig", "Pèl-roig", 0, "hsl(16 76% 46%)"], ["platejat", "Platejat", 10, "hsl(210 12% 80%)"], ["rosa", "Rosa xiclet", 12, "hsl(330 68% 66%)"],
    ["lila", "Lila", 12, "hsl(272 46% 58%)"], ["blau", "Blau màgic", 15, "hsl(212 72% 52%)"], ["verd", "Verd de drac", 15, "hsl(150 48% 40%)"]],
  barret: [["cap", "Res", 0], ["gorra", "Gorra", 10], ["flor", "Diadema amb flor", 12], ["pirata", "Mocador de pirata", 15], ["conill", "Orelles de conill", 18],
    ["drac", "Banyes de drac", 22], ["corona", "Corona", 25], ["copa", "Barret de mag", 28], ["bruixa", "Barret de bruixa", 30], ["casc", "Casc d'astronauta", 40]],
  pigues: [["pigues", "Pigues", 0], ["galtes", "Galtes rosades", 0], ["totes", "Pigues i galtes", 0], ["cap", "Res", 0]],
  celles: [["cap", "Sense celles", 0], ["fines", "Fines", 0], ["gruixudes", "Gruixudes", 0]],
  ulleres: [["cap", "Res", 0], ["rodones", "Ulleres rodones", 8], ["sol", "Ulleres de sol", 10], ["cors", "Ulleres de cor", 12],
    ["estrelles", "Ulleres d'estrella", 15], ["antifac", "Antifaç d'heroi", 20]],
  avatar: [["taronja", "Taronja", 0], ["blau", "Blava", 0], ["verd", "Verda", 0], ["lila", "Lila", 0],
    ["groc", "Groga", 6], ["vermell", "Vermella", 6], ["rosa", "Rosa", 6], ["turquesa", "Turquesa", 6], ["gris", "Grisa", 6]],
  estampat: [["llisa", "Llisa", 0], ["ratlles", "Ratlles", 8], ["cor", "Cor", 10], ["lluna", "Lluna", 10], ["flor", "Flor", 10], ["estrella", "Estrella", 12],
    ["nota", "Nota musical", 12], ["llamp", "Llamp", 15]],
  pantalo: [["curt", "Curts", 0], ["llarg", "Llargs", 0], ["faldilla", "Faldilla", 0]],
  colorPantalo: [["fosc", "Foscos", 0, "#2A2420"], ["texans", "Texans", 5, "hsl(214 46% 42%)"], ["vermell", "Vermells", 6, "hsl(356 60% 44%)"],
    ["verd", "Verds", 6, "hsl(140 36% 34%)"], ["groc", "Grocs", 6, "hsl(44 78% 50%)"], ["lila", "Lila", 6, "hsl(272 32% 46%)"]],
  sabates: [["tomaquet", "Vermelles", 0, "var(--tomaquet)"], ["blaves", "Blaves", 5, "hsl(208 62% 48%)"], ["grogues", "Grogues", 5, "hsl(46 92% 58%)"],
    ["verdes", "Verdes", 5, "hsl(130 42% 40%)"], ["roses", "Roses", 5, "hsl(335 70% 64%)"], ["liles", "Liles", 5, "hsl(272 40% 52%)"],
    ["daurades", "Daurades", 30, "hsl(43 90% 54%)"]],
  complement: [["cap", "Res", 0], ["llacet", "Corbatí", 8], ["bufanda", "Bufanda", 12], ["motxilla", "Motxilla", 15], ["capa", "Capa d'heroi", 35],
    ["ales", "Ales", 40]],
};

// Themed sets, one per tale: they open once the child has read a page of that tale (the progress API says so), and cost
// 20% less than their pieces still missing. Buying one buys those pieces; wearing it puts them all on.
export const DESCOMPTE_CONJUNT = 0.8;
const CONJUNTS = [
  ["drac-petit", "Drac petit", "El drac petit", ["barret:drac", "avatar:verd", "estampat:llamp", "sabates:verdes", "colorCabell:verd"]],
  ["bruixa-de-la-muntanya", "Bruixa de la muntanya", "La bruixa del castell de la muntanya", ["barret:bruixa", "avatar:lila", "estampat:estrella", "complement:capa"]],
  ["el-conill-i-el-llop", "Conill", "El conill i el llop", ["barret:conill", "pigues:galtes", "avatar:rosa", "estampat:cor"]],
  ["la-princesa-i-el-pesol", "Princesa", "La princesa i el pèsol", ["barret:corona", "pantalo:faldilla", "colorPantalo:lila", "sabates:roses"]],
  ["viatge-del-cel", "Ocell del cel", "L'ocell que va travessar el cel", ["complement:ales", "avatar:turquesa", "estampat:lluna", "colorCabell:blau"]],
  ["el-peix-al-mar", "Pirata del mar", "El peix al mar", ["barret:pirata", "estampat:ratlles", "avatar:blau", "colorPantalo:vermell"]],
];

/** Every item: { id: "part:valor", part, valor, nom, preu, color? }. Only ids the rig can draw. */
export const PECES = PARTS.filter(({ clau }) => CATALEG[clau]).flatMap(({ clau }) => CATALEG[clau]
  .filter(([v]) => (clau === "avatar" ? v in AVATARS : OPCIONS_VESTIT[clau]?.includes(v)))
  .map(([valor, nom, preu, color]) => ({ id: `${clau}:${valor}`, part: clau, valor, nom, preu,
    color: clau === "avatar" ? AVATARS[valor].samarreta : color })));
const PER_ID = new Map(PECES.map((p) => [p.id, p]));
// a piece named out of its tab («Verdes» → «sabates verdes»), for set lists and announcements
const DIT = { avatar: (n) => `samarreta ${n}`, colorCabell: (n) => `cabells ${n}`, sabates: (n) => `sabates ${n}`,
  colorPantalo: (n) => `pantalons ${n}`, estampat: (n) => `${n} a la samarreta` };
for (const p of PECES) p.nomLlarg = (DIT[p.part] || ((n) => n))(p.nom.toLowerCase());
for (const [conte, nom, titol, ids] of CONJUNTS) {
  const peces = ids.filter((id) => PER_ID.has(id));
  const p = { id: `conjunt:${conte}`, part: "conjunt", valor: conte, nom, titol, conte, peces,
    preu: Math.round(peces.reduce((s, id) => s + PER_ID.get(id).preu, 0) * DESCOMPTE_CONJUNT) };
  PECES.push(p);
  PER_ID.set(p.id, p);
}
export const peca = (id) => PER_ID.get(id);

// ── the ledger ──
function llegeix() {
  try {
    const g = JSON.parse(localStorage.getItem(CLAU) || "{}") || {};
    return { comprats: Array.isArray(g.comprats) ? g.comprats.filter((id) => PER_ID.has(id)) : [],
      vist: { contes: {}, respostes: 0, jocs: {}, ...(g.vist || {}) }, mostrades: Number(g.mostrades) || 0,
      descomptes: Math.max(0, Number(g.descomptes) || 0) };
  } catch { return { comprats: [], vist: { contes: {}, respostes: 0, jocs: {} }, mostrades: 0, descomptes: 0 }; }
}
function guarda(g) {
  try { localStorage.setItem(CLAU, JSON.stringify(g)); } catch { /* private mode: lasts this page */ }
  for (const f of oients) f(saldo());
}
const oients = new Set();
/** Call fn(estat) after every purchase or new coins. Returns a function that stops it. */
export function escoltaArmari(fn) { oients.add(fn); return () => oients.delete(fn); }
addEventListener("storage", (e) => { if (e.key === CLAU) for (const f of oients) f(saldo()); });

/** The coins: { saldo, guanyades, gastades, comprats: Set, desglos: {benvinguda, pagina, conte, resposta, partida},
 *  noves: coins earned since the child last saw the wallet }. */
export function saldo(g = llegeix()) {
  const contes = Object.values(g.vist.contes);
  const desglos = {
    benvinguda: BENVINGUDA,
    pagina: contes.reduce((s, c) => s + (c.p || 0), 0) * VALOR.pagina,
    conte: contes.filter((c) => c.t && c.p >= c.t).length * VALOR.conte,
    resposta: (g.vist.respostes || 0) * VALOR.resposta,
    partida: Object.values(g.vist.jocs).reduce((s, n) => s + (n || 0), 0) * VALOR.partida,
  };
  const guanyades = Object.values(desglos).reduce((a, b) => a + b, 0);
  const comprats = new Set(g.comprats);
  const gastades = Math.max(0, g.comprats.reduce((s, id) => s + (PER_ID.get(id)?.preu || 0), 0) - (g.descomptes || 0));
  return { saldo: Math.max(0, guanyades - gastades), guanyades, gastades, comprats, desglos, llegits: llegits(g),
    noves: Math.max(0, guanyades - (g.mostrades || guanyades)) };
}

/** Ask the progress API what the child has done and keep the best value seen. Never fails: offline, the ledger
 *  stays as it was. */
export async function actualitza() {
  const alumne = (ajust("alumne") || "").trim(), classe = (ajust("classe") || "").trim();
  const g = llegeix();
  if (!g.mostrades) g.mostrades = saldo(g).guanyades; // first visit: nothing is «new» yet
  if (alumne && classe) {
    try {
      const r = await fetch(`/api/familia/informe?alumne=${encodeURIComponent(alumne)}&classe=${encodeURIComponent(classe)}`);
      if (r.ok) {
        const d = await r.json();
        for (const c of d.contes || []) {
          const v = g.vist.contes[c.id] || { p: 0, t: 0 };
          g.vist.contes[c.id] = { p: Math.max(v.p, c.pagines_llegides || 0), t: Math.max(v.t, c.pagines || 0) };
        }
        g.vist.respostes = Math.max(g.vist.respostes || 0, Number(d.respostes) || 0);
        for (const [joc, x] of Object.entries(d.jocs || {})) g.vist.jocs[joc] = Math.max(g.vist.jocs[joc] || 0, Number(x?.partides) || 0);
      } else {
        await r.body?.cancel();
      }
    } catch { /* offline: keep what we had */ }
  }
  const estat = saldo(g);
  guarda(g);
  return estat;
}

/** The «+N» has been shown: from now on those coins are not new. */
export function vistes() {
  const g = llegeix();
  g.mostrades = saldo(g).guanyades;
  try { localStorage.setItem(CLAU, JSON.stringify(g)); } catch { /* private mode */ }
}

const llegits = (g) => new Set(Object.entries(g.vist.contes).filter(([, c]) => (c.p || 0) > 0).map(([id]) => id));

/** Does the child own it? A set: every piece of it. */
export function teLa(id, estat = saldo()) {
  const p = PER_ID.get(id);
  if (p?.peces) return p.peces.every((x) => teLa(x, estat));
  return (p?.preu || 0) === 0 || estat.comprats.has(id);
}
/** A set opens once its tale has been started; everything else is always in the shop. */
export const obert = (id, estat = saldo()) => { const p = PER_ID.get(id); return !p?.conte || estat.llegits.has(p.conte); };
/** What it costs now: 0 when owned; a set only charges (with its discount) for the pieces still missing. */
export function preuDe(id, estat = saldo()) {
  const p = PER_ID.get(id);
  if (!p || teLa(id, estat)) return 0;
  if (!p.peces) return p.preu;
  return Math.round(p.peces.filter((x) => !teLa(x, estat)).reduce((s, x) => s + PER_ID.get(x).preu, 0) * DESCOMPTE_CONJUNT);
}

/** Buy one item or set (it is put on too). { ok: true } or { ok: false, falten: n } or { ok: false, tancat: true }. */
export function compra(id) {
  const p = PER_ID.get(id);
  if (!p) return { ok: false, falten: 0 };
  const g = llegeix();
  const e = saldo(g);
  if (teLa(id, e)) { posa(id); return { ok: true }; }
  if (!obert(id, e)) return { ok: false, tancat: true };
  const preu = preuDe(id, e);
  if (e.saldo < preu) return { ok: false, falten: preu - e.saldo };
  if (p.peces) {
    const falten = p.peces.filter((x) => !teLa(x, e));
    g.comprats.push(...falten);
    g.descomptes = (g.descomptes || 0) + falten.reduce((s, x) => s + PER_ID.get(x).preu, 0) - preu;
  } else g.comprats.push(id);
  guarda(g);
  posa(id);
  return { ok: true };
}

/** What the boy wears now, optionally with one item tried on (not saved). */
export function vestitDe(prova) {
  const vestit = { ...(ajust("vestit") || {}) };
  let avatar = ajust("avatar") || "taronja";
  const p = prova && PER_ID.get(prova);
  for (const x of p ? (p.peces || [p.id]).map((id) => PER_ID.get(id)) : []) {
    if (x.part === "avatar") avatar = x.valor; else vestit[x.part] = x.valor;
  }
  return { avatar, vestit };
}

/** Wear an item the child owns (saved in the settings: every page's boy follows). */
export function posa(id) {
  const p = PER_ID.get(id);
  if (!p || !teLa(id)) return false;
  const { avatar, vestit } = vestitDe(id);
  if (avatar !== (ajust("avatar") || "taronja")) desa("avatar", avatar);
  if (p.part !== "avatar") desa("vestit", vestit);
  return true;
}

/** Is the item worn now? */
export function posat(id) {
  const p = PER_ID.get(id);
  if (!p) return false;
  if (p.peces) return p.peces.every(posat);
  if (p.part === "avatar") return (ajust("avatar") || "taronja") === p.valor;
  const v = (ajust("vestit") || {})[p.part];
  return v ? v === p.valor : OPCIONS_VESTIT[p.part]?.[0] === p.valor;
}
