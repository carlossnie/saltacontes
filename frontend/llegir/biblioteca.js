// The library (docs/disseny-app.md §4, #289): the first screen is a gallery of framed paintings in a carousel (3 large
// in the middle, one on each side half seen, blurred and pale), moved with ←/→, the buttons at the screen edges, a
// swipe or a sideways wheel; the boy stands on the floor under it and pushes the paintings along himself. Quick chips
// choose which tales the carousel shows (Per a tu, Nous, Practicats, Preferits). Under it, a scroll away (the arrow at
// the bottom and «Mira tots els contes» glide there), the whole library on shelves with the filters (level, theme,
// length, order, in a sheet that fits without scrolling) and the unfolding search. Each painting's frame shows how far the child has gone
// with that tale (started, read to the end, then games played from it) with a few sparkles. Choosing the centre
// painting, the boy dives into it (salts.js), the canvas ripples and swallows him, the painting fills the screen,
// iris. Tales come sorted by the class school year (`nivell_recomanat`), the teacher's first.
// Every cover opens `/static/llegir/index.html?conte=<id>` (+ `&lliure=1` for Al meu aire).
import { $, api, perfil } from "/static/comu/api.js";
import { demanaNom } from "/static/comu/classroom.js";
import { ajust, desa, movimentReduit, ambPersonatge } from "/static/comu/ajustos.js";
import { muntaCapcalera } from "/static/comu/capcalera.js";
import { crearPersonatge } from "/static/comu/personatge.js";
import { arriba, enllacos, surt } from "/static/comu/transicio.js";
import { anuncia } from "/static/comu/anuncia.js";
import { empenyQuadre, saltaAlQuadre, triaSalt, LLEGENDARI } from "/static/llegir/salts.js";

demanaNom();
// back from a tale (or a reload): start on the carousel, not wherever the shelves were left
try { history.scrollRestoration = "manual"; } catch { /* old browsers */ }

const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const nou = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// ── what this browser remembers (minors' privacy: nothing of this goes to the server) ──
const CLAUS = { preferits: "saltacontes.preferits", vistos: "saltacontes.vistos", jocs: "saltacontes.jocs_contes",
  marcador: "saltacontes.marcador", on: "saltacontes.biblioteca.on" };
const llegeixLS = (k, def) => { try { return JSON.parse(localStorage.getItem(k)) ?? def; } catch { return def; } };
const desaLS = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
const preferits = new Set(llegeixLS(CLAUS.preferits, []));
const vistos = llegeixLS(CLAUS.vistos, {});
const jocsPerConte = llegeixLS(CLAUS.jocs, {}); // written by jocs/jocs.js when a game opened from a tale ends
const marcadors = llegeixLS(CLAUS.marcador, {}); // written by the reader where the child stopped

// ── state ──
let tots = [];
let catalegs = { generes: {}, nivells: {} };
let filtrats = [];
let nivellRecomanat = 1;
const buits = () => ({ nivells: new Set(), generes: new Set(), durades: new Set(), ordre: "tu" });
let filtres = buits();
let esborrany = buits(); // what the filter sheet shows until «Mostra'ls»
let coleccio = "mestra"; // «Per a tu»: what the teacher assigned
let cercaText = "";
let index = 0; // the tale in the centre
let pos = 0; // where the carousel is drawn (index while settled, fractional while it moves)
let mode = ajust("mode") === "lliure" ? "lliure" : "veu";
let personatge = null;
let triant = false;
const perId = new Map();

const durada = (c) => {
  const m = c.temps_lectura_min ?? Math.ceil((c.paraules || 300) / 90);
  return m <= 2 ? "curt" : m <= 5 ? "mitja" : "llarg";
};
const jocsDe = (c) => new Set(jocsPerConte[c.id] || []).size;
const acabat = (c) => c.pagines > 0 && (c.pagines_llegides || 0) >= c.pagines;
const practicat = (c) => (c.pagines_llegides || 0) > 0 || c.id in marcadors || c.id in vistos || jocsDe(c) > 0;

// ── mastery: the painting's frame (0 wood … 5 rainbow) ──
const MARCS = [
  { nom: "Marc de fusta", que: "encara per descobrir" },
  { nom: "Marc de coure", que: "l'has començat" },
  { nom: "Marc de plata", que: "l'has llegit sencer" },
  { nom: "Marc d'or", que: "l'has llegit i hi has jugat" },
  { nom: "Marc de maragda", que: "l'has llegit i has jugat a dos jocs" },
  { nom: "Marc d'arc de Sant Martí", que: "l'has llegit i has jugat a tots els jocs" },
];
function mestria(c) {
  const j = jocsDe(c);
  if (acabat(c)) return j >= 4 ? 5 : j >= 2 ? 4 : j >= 1 ? 3 : 2;
  return practicat(c) ? 1 : 0;
}

/** The reader's address in the right mode: assigned tales follow the teacher, the rest follow the toggle. */
function enllac(c) {
  const u = new URL("/static/llegir/index.html", location.origin);
  u.searchParams.set("conte", c.id);
  const m = c.assignat ? (c.mode_assignat === "lliure" ? "lliure" : "veu") : mode;
  if (m === "lliure") u.searchParams.set("lliure", "1");
  return u.pathname + u.search;
}

// ── the mode toggle (header centre; a bottom bar on phones), each mode explained on hover, focus or tap ──
const MODES = {
  veu: { ico: "🎤", text: "En veu alta", objecte: "micro",
    explica: "Llegeixes en veu alta amb el micròfon. Quan et sento, l'escena es mou." },
  lliure: { ico: "📖", text: "Al meu aire", objecte: "llibre",
    explica: "Llegeixes sense micròfon, al teu ritme, i passes les pàgines quan vulguis." },
};

function selectorMode() {
  const grup = nou("div", "modes");
  grup.setAttribute("role", "radiogroup");
  grup.setAttribute("aria-label", "Com vols llegir?");
  grup.dataset.mode = mode;
  const polze = nou("span", "polze");
  polze.setAttribute("aria-hidden", "true");
  const consell = nou("span", "consell");
  consell.setAttribute("aria-hidden", "true");
  consell.hidden = true;
  grup.append(polze, consell);
  let rellotge = null;
  const mostra = (clau, ms = 0) => {
    clearTimeout(rellotge);
    consell.textContent = MODES[clau].explica;
    consell.dataset.mode = clau;
    consell.hidden = false;
    if (ms) rellotge = setTimeout(amaga, ms);
  };
  const amaga = () => { clearTimeout(rellotge); consell.hidden = true; };
  const botons = Object.entries(MODES).map(([clau, m]) => {
    const b = nou("button");
    b.type = "button";
    b.dataset.mode = clau;
    b.setAttribute("role", "radio");
    const ico = nou("span", "ico", m.ico);
    ico.setAttribute("aria-hidden", "true");
    const desc = nou("span", "visualment-amagat", m.explica);
    desc.id = `explica-${clau}`;
    b.setAttribute("aria-describedby", desc.id);
    b.append(ico, nou("span", null, m.text), desc);
    b.addEventListener("click", () => triaMode(clau));
    b.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") mostra(clau); });
    b.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") amaga(); });
    b.addEventListener("pointerup", (e) => { if (e.pointerType !== "mouse") mostra(clau, 3200); }); // touch: tap shows it
    b.addEventListener("focus", () => { if (b.matches(":focus-visible")) mostra(clau); });
    b.addEventListener("blur", amaga);
    grup.append(b);
    return b;
  });
  const pinta = () => {
    grup.dataset.mode = mode;
    for (const b of botons) {
      const si = b.dataset.mode === mode;
      b.setAttribute("aria-checked", String(si));
      b.tabIndex = si ? 0 : -1;
    }
  };
  grup.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { amaga(); return; }
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    e.stopPropagation(); // the arrows move the toggle here, not the carousel
    const seg = e.key === "Home" ? "veu" : e.key === "End" ? "lliure" : mode === "veu" ? "lliure" : "veu";
    triaMode(seg);
    const b = botons.find((x) => x.dataset.mode === seg);
    b.focus();
    mostra(seg);
  });
  pinta();
  grup.pinta = pinta;
  return grup;
}

function triaMode(m) {
  if (m === mode) return;
  mode = m;
  desa("mode", m);
  toggle.pinta();
  for (const li of vius.values()) {
    const c = filtrats[Number(li.dataset.i)];
    if (c) li.querySelector("a.tapa").href = enllac(c);
  }
  personatge?.sosté(MODES[m].objecte);
  anuncia(m === "veu" ? "En veu alta: llegiràs amb el micròfon." : "Al meu aire: llegiràs sense micròfon.");
}

const toggle = selectorMode();
muntaCapcalera(document.querySelector(".capcalera"), { tornar: "/", etiquetaTornar: "Torna a l'inici", centre: toggle });
// the first screen (chips, carousel, floor) fills what the header leaves; the whole library starts below it
const capcalera = document.querySelector(".capcalera");
new ResizeObserver(() => document.documentElement.style.setProperty("--h-cap", `${capcalera.offsetHeight}px`)).observe(capcalera);
enllacos();

// ── which tales: the quick chips ──
const COLECCIONS = [
  ["mestra", "Per a tu", "✨"], // the tales the teacher assigned; the whole library is under the line at the bottom
  ["nous", "Nous", "🌱"],
  ["practicats", "Practicats", "🔖"],
  ["preferits", "Preferits", "💛"],
];
const xipsColeccio = $("coleccions");
function muntaColeccions() {
  xipsColeccio.replaceChildren(...COLECCIONS.map(([k, text, ico]) => {
    const b = nou("button", "coleccio");
    b.type = "button";
    b.setAttribute("role", "radio");
    b.dataset.coleccio = k;
    const i = nou("span", "ico", ico);
    i.setAttribute("aria-hidden", "true");
    b.append(i, nou("span", "nom", text));
    if (k === "mestra") {
      const n = tots.filter((c) => c.assignat && !acabat(c)).length;
      if (n) { const t = nou("span", "compte", String(n)); t.setAttribute("aria-hidden", "true"); b.append(t); }
      b.setAttribute("aria-label", n ? `Per a tu, ${n} de la mestra per llegir` : "Per a tu: els contes de la mestra");
    }
    b.addEventListener("click", () => triaColeccio(k));
    return b;
  }));
  pintaColeccions();
}
function pintaColeccions() {
  for (const b of xipsColeccio.children) {
    const si = b.dataset.coleccio === coleccio;
    b.setAttribute("aria-checked", String(si));
    b.tabIndex = si ? 0 : -1;
  }
}
function triaColeccio(k, { enfoca = false } = {}) {
  if (k === coleccio) return;
  coleccio = k;
  pintaColeccions();
  if (enfoca) xipsColeccio.querySelector(`[data-coleccio="${k}"]`)?.focus();
  aplica({ anuncia: true, torna: true });
}
xipsColeccio.addEventListener("keydown", (e) => {
  const bs = [...xipsColeccio.children];
  const i = bs.findIndex((b) => b.dataset.coleccio === coleccio);
  const j = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: bs.length - 1 }[e.key];
  if (j == null) return;
  e.preventDefault();
  e.stopPropagation();
  triaColeccio(bs[(j + bs.length) % bs.length].dataset.coleccio, { enfoca: true });
});

// ── the filter sheet: level, theme, length, order; sized to fit without scrolling ──
const GENERES = { animals: ["🐾", "Animals"], fantasia: ["✨", "Fantasia"], aventura: ["🧭", "Aventura"], emocions_valors: ["💛", "Emocions"],
  humor: ["😄", "Humor"], natura: ["🍂", "Natura"], quotidia: ["🏠", "Dia a dia"], festes: ["🎄", "Festes"] };
const NIVELLS_CURTS = { 0: "P3–P5", 1: "1r–2n", 3: "3r–4t" }; // no 5è–6è in the child's library (#289)
const DURADES = [["curt", "Curt", 1], ["mitja", "Mitjà", 2], ["llarg", "Llarg", 3]];
const ORDRES = [["tu", "Per a tu", "✨"], ["az", "A–Z", "🔤"], ["curts", "Curts primer", "⏱️"]];

function passa(c, f, q, col = coleccio) {
  if (col === "nous" && practicat(c)) return false;
  if (col === "practicats" && !practicat(c)) return false;
  if (col === "preferits" && !preferits.has(c.id)) return false;
  if (col === "mestra" && !c.assignat) return false;
  if (f.nivells.size && !f.nivells.has(String(c.nivell))) return false;
  if (f.generes.size && !(c.generes || [c.genere]).some((g) => f.generes.has(g))) return false;
  if (f.durades.size && !f.durades.has(durada(c))) return false;
  if (q.length) {
    const blob = norm(`${c.titol} ${c.autor || ""}`);
    if (!q.every((t) => blob.includes(t))) return false;
  }
  return true;
}
const SENSE_FILTRES = Object.freeze({ nivells: new Set(), generes: new Set(), durades: new Set(), ordre: "tu" });
const termes = () => norm(cercaText).split(/\s+/).filter(Boolean);
const nFiltres = (f) => f.nivells.size + f.generes.size + f.durades.size + (f.ordre !== "tu" ? 1 : 0);
const copia = (f) => ({ nivells: new Set(f.nivells), generes: new Set(f.generes), durades: new Set(f.durades), ordre: f.ordre });

function ordena(llista, ordre) {
  const n = llista.map((c, i) => [c, i]);
  if (ordre === "az") n.sort((a, b) => a[0].titol.localeCompare(b[0].titol, "ca"));
  else if (ordre === "curts") n.sort((a, b) => (a[0].paraules || 0) - (b[0].paraules || 0) || a[1] - b[1]);
  return n.map(([c]) => c);
}

function fulles(n) {
  const NS = "http://www.w3.org/2000/svg";
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", `0 0 ${n * 15 + 3} 22`);
  s.setAttribute("class", "fulla-ico");
  s.setAttribute("aria-hidden", "true");
  for (let i = 0; i < n; i++) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", "M2 20 C2 9 8 3 14 2 C14 12 9 18 2 20 Z M2 20 L9 10");
    p.setAttribute("transform", `translate(${i * 15} 0) rotate(${(i % 2 ? 8 : -6)} 8 11)`);
    s.append(p);
  }
  return s;
}

function xip(grup, valor, text, ico) {
  const b = nou("button", "xip");
  b.type = "button";
  const i = nou("span", "ico");
  i.setAttribute("aria-hidden", "true");
  if (ico instanceof Node) i.append(ico); else i.textContent = ico;
  b.append(i, nou("span", null, text));
  b.dataset.grup = grup;
  b.dataset.valor = valor;
  b.addEventListener("click", () => {
    if (grup === "ordre") esborrany.ordre = valor;
    else { const s = esborrany[grup]; if (s.has(valor)) s.delete(valor); else s.add(valor); }
    pintaXips();
  });
  return b;
}

function muntaFiltres() {
  const presents = new Set(tots.map((c) => String(c.nivell)));
  $("nivells-botons").replaceChildren(...Object.keys(NIVELLS_CURTS).filter((k) => presents.has(k))
    .map((k) => {
      const b = xip("nivells", k, NIVELLS_CURTS[k] || catalegs.nivells[k], "🏫");
      b.setAttribute("aria-label", catalegs.nivells?.[k] || NIVELLS_CURTS[k]);
      return b;
    }));
  $("generes-botons").replaceChildren(...Object.keys(catalegs.generes || {}).map((k) => {
    const [ico, curt] = GENERES[k] || ["📚", catalegs.generes[k]];
    const b = xip("generes", k, curt, ico);
    b.setAttribute("aria-label", catalegs.generes[k]);
    return b;
  }));
  $("durades-botons").replaceChildren(...DURADES.map(([k, v, n]) => xip("durades", k, v, fulles(n))));
  $("ordres-botons").replaceChildren(...ORDRES.map(([k, v, i]) => xip("ordre", k, v, i)));
}

function pintaXips() {
  for (const b of $("filtres").querySelectorAll(".xip")) {
    const { grup, valor } = b.dataset;
    const si = grup === "ordre" ? esborrany.ordre === valor : esborrany[grup].has(valor);
    b.setAttribute("aria-pressed", String(si));
  }
  const n = tots.filter((c) => passa(c, esborrany, termes())).length;
  $("n-esborrany").textContent = n === 1 ? "1 conte" : n ? `${n} contes` : "Cap conte";
}

function pintaEmbut() {
  const n = nFiltres(filtres);
  $("n-filtres").hidden = !n;
  $("n-filtres").textContent = String(n);
  $("etiqueta-filtres").textContent = n ? `Més filtres, ${n} triats` : "Més filtres";
}

const dialeg = $("filtres");
$("obre-filtres").addEventListener("click", () => {
  esborrany = copia(filtres);
  pintaXips();
  dialeg.showModal();
  dialeg.querySelector(".xip")?.focus();
});
$("tanca-filtres").addEventListener("click", () => dialeg.close());
dialeg.addEventListener("click", (e) => { if (e.target === dialeg) dialeg.close(); }); // the backdrop
dialeg.addEventListener("close", () => $("obre-filtres").focus());
dialeg.addEventListener("keydown", (e) => { // keep Tab inside the sheet
  if (e.key !== "Tab") return;
  const f = [...dialeg.querySelectorAll("button:not([disabled])")];
  if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f.at(-1).focus(); }
  else if (!e.shiftKey && document.activeElement === f.at(-1)) { e.preventDefault(); f[0].focus(); }
});
$("treu-filtres").addEventListener("click", () => { esborrany = buits(); pintaXips(); });
$("mostra").addEventListener("click", () => {
  filtres = copia(esborrany);
  dialeg.close();
  aplicaTots({ anuncia: true });
});
for (const b of document.querySelectorAll("#tots-buit .treu-filtres")) {
  b.addEventListener("click", () => {
    filtres = buits();
    tancaCerca(false);
    aplicaTots({ anuncia: true });
    $("t-tots").focus();
  });
}

// ── search: the magnifier unfolds into a field ──
const cerca = $("cerca"), q = $("q"), lupa = $("obre-cerca");
let rellotgeCerca = null;
function obreCerca() {
  cerca.classList.add("oberta");
  lupa.setAttribute("aria-expanded", "true");
  q.tabIndex = 0;
  q.focus();
}
function tancaCerca(enfoca = true) {
  const havia = cercaText;
  cerca.classList.remove("oberta");
  lupa.setAttribute("aria-expanded", "false");
  q.tabIndex = -1;
  q.value = "";
  cercaText = "";
  if (enfoca) lupa.focus();
  if (havia) aplicaTots({ anuncia: true });
}
lupa.addEventListener("click", () => (cerca.classList.contains("oberta") ? (q.value ? q.focus() : tancaCerca()) : obreCerca()));
q.addEventListener("input", () => {
  clearTimeout(rellotgeCerca);
  rellotgeCerca = setTimeout(() => { cercaText = q.value; aplicaTots({ anuncia: true }); }, 180);
});
q.addEventListener("keydown", (e) => {
  if (e.key === "Escape") { e.preventDefault(); tancaCerca(); }
  if (e.key === "Enter") { e.preventDefault(); graella.querySelector("a.tapa")?.focus(); }
});
q.addEventListener("blur", () => { setTimeout(() => { if (!q.value && document.activeElement !== lupa) tancaCerca(false); }, 120); });

function aplica({ anuncia: diu = false, torna = false } = {}) {
  const abans = filtrats[index]?.id;
  filtrats = tots.filter((c) => passa(c, SENSE_FILTRES, [])); // the carousel: only the chosen chip
  let i = torna ? 0 : Math.max(0, filtrats.findIndex((c) => c.id === abans));
  if (!torna && abans == null) i = 0;
  index = pos = clamp(i, 0, Math.max(0, filtrats.length - 1));
  for (const li of vius.values()) li.remove();
  vius.clear();
  // «Per a tu» with nothing assigned is its own empty state: the boy wonders, then gets bored
  const senseAssignats = coleccio === "mestra" && !tots.some((c) => c.assignat);
  $("sense-assignats").hidden = !senseAssignats || !tots.length;
  $("buit").hidden = filtrats.length > 0 || !tots.length || senseAssignats;
  esperant(senseAssignats && tots.length > 0);
  pinta();
  const n = filtrats.length;
  if (diu) anuncia(n ? (n === 1 ? "1 conte" : `${n} contes`) : senseAssignats ? "Encara no tens contes assignats." : "No trobo cap conte així.");
}

// ── the carousel: only the paintings near the centre exist in the page ──
const sala = $("sala"), pista = $("pista");
const vius = new Map(); // index -> <li>
let geo = { w: 200, pas: 220, centre: 300, estret: false };

function mesura() {
  const r = pista.getBoundingClientRect();
  const estret = r.width < 600;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
  const text = 3.6 * rem; // title + author under the painting
  // wide: 3 large paintings and half of the next on each side; phone: one large in the middle, its neighbours peeking
  const perAmple = estret ? r.width * 0.64 : (r.width - 4 * rem) / 3.4;
  const w = Math.max(84, Math.min(perAmple, (r.height - text) * 0.92, 27 * rem));
  geo = { w, pas: estret ? w * 0.97 : w * 1.08, centre: r.width / 2, estret };
  pista.style.setProperty("--w", `${w.toFixed(1)}px`);
}

function marc(c, i) {
  const li = nou("li", "quadre");
  li.dataset.i = String(i);
  const nivell = mestria(c);
  li.dataset.mestria = String(nivell);
  const a = nou("a", "tapa");
  a.href = enllac(c);
  a.dataset.id = c.id;
  a.tabIndex = -1;
  const m = nou("span", `marc m${nivell}`);
  const llenc = nou("span", "llenc");
  const img = document.createElement("img");
  img.alt = "";
  img.width = 400;
  img.height = 400;
  img.decoding = "async";
  img.draggable = false;
  img.addEventListener("load", () => img.classList.add("carregada"), { once: true });
  img.addEventListener("error", () => img.remove(), { once: true }); // the blank paper canvas stays
  img.src = c.portada || `/static/comu/portades/${c.id}.webp`;
  if (img.complete && img.naturalWidth) img.classList.add("carregada");
  llenc.append(img);
  m.append(llenc);
  if (nivell >= 2) { // sparkles around the frame, more as the mastery grows
    const p = nou("span", "particules");
    p.setAttribute("aria-hidden", "true");
    for (let k = 0; k < (nivell - 1) * 2; k++) {
      const e = nou("i");
      e.style.setProperty("--k", String(k));
      e.style.setProperty("--a", `${(k * 137.5) % 360}deg`);
      p.append(e);
    }
    m.append(p);
  }
  const fet = Math.min(c.pagines_llegides || 0, c.pagines || 0);
  if (fet && !acabat(c)) {
    const cinta = nou("span", "cinta");
    cinta.style.setProperty("--fet", (fet / c.pagines).toFixed(2));
    cinta.setAttribute("aria-hidden", "true");
    m.append(cinta);
  }
  a.append(m);
  if (c.assignat) {
    const md = c.mode_assignat === "lliure" ? "lliure" : "veu";
    const segell = nou("span", "segell", MODES[md].ico);
    segell.setAttribute("aria-hidden", "true");
    a.append(segell);
  }
  const text = nou("span", "text-tapa");
  text.append(nou("span", "titol-tapa", c.titol));
  const data = c.data_lliurament && !acabat(c)
    ? new Date(`${c.data_lliurament}T12:00`).toLocaleDateString("ca", { day: "numeric", month: "short" }) : "";
  if (data) text.append(nou("span", "data-tapa", `📅 Per al ${data}`));
  else text.append(nou("span", "autor-tapa", nivell ? MARCS[nivell].nom : c.autor || ""));
  a.append(text);
  const parts = [c.titol];
  if (c.assignat) parts.push(c.mode_assignat === "lliure" ? "la mestra te'l proposa al teu aire" : "la mestra te'l proposa en veu alta");
  if (data) parts.push(`per al ${data}`);
  parts.push(`${MARCS[nivell].nom}: ${MARCS[nivell].que}`);
  if (fet && !acabat(c)) parts.push(`vas per la pàgina ${fet + 1} de ${c.pagines}`);
  a.setAttribute("aria-label", parts.join(". "));

  const cor = nou("button", "cor");
  cor.type = "button";
  cor.tabIndex = -1;
  cor.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5 C5 15.5 2.5 12 2.5 8.6 C2.5 5.6 4.8 3.5 7.5 3.5 C9.4 3.5 11 4.6 12 6.2 C13 4.6 14.6 3.5 16.5 3.5 C19.2 3.5 21.5 5.6 21.5 8.6 C21.5 12 19 15.5 12 20.5 Z"/></svg>'; // fixed markup
  const pintaCor = () => {
    const si = preferits.has(c.id);
    cor.setAttribute("aria-pressed", String(si));
    cor.setAttribute("aria-label", si ? `Treu «${c.titol}» dels preferits` : `Afegeix «${c.titol}» als preferits`);
  };
  pintaCor();
  cor.addEventListener("click", (e) => {
    e.stopPropagation();
    if (preferits.has(c.id)) preferits.delete(c.id); else preferits.add(c.id);
    desaLS(CLAUS.preferits, [...preferits]);
    pintaCor();
    if (!movimentReduit()) { cor.classList.remove("bat"); void cor.offsetWidth; cor.classList.add("bat"); }
    anuncia(preferits.has(c.id) ? "Afegit als preferits" : "Tret dels preferits");
  });
  li.append(a, cor);
  return li;
}

/** Draw the carousel at `pos`: create the paintings near the centre, drop the far ones, place them all. */
function pinta() {
  const n = filtrats.length;
  const des = Math.floor(pos) - 3, fins = Math.ceil(pos) + 3;
  for (const [i, li] of vius) if (i < des || i > fins || i >= n) { li.remove(); vius.delete(i); }
  for (let i = Math.max(0, des); i <= Math.min(n - 1, fins); i++) {
    if (!vius.has(i)) { const li = marc(filtrats[i], i); vius.set(i, li); pista.append(li); }
    const li = vius.get(i);
    const o = i - pos;
    const ao = Math.abs(o);
    const escala = ao <= 1 ? 1 - ao * (geo.estret ? 0.16 : 0.06) : (geo.estret ? 0.84 : 0.94) - (ao - 1) * 0.12;
    // past the first neighbours the paintings tuck in behind them, so half of the next one shows at each edge
    const x = geo.centre + Math.sign(o) * geo.pas * (ao <= 1 ? ao : 1 + (ao - 1) * 0.78) - geo.w / 2;
    li.style.transform = `translate3d(${x.toFixed(1)}px, ${(ao * (geo.estret ? 6 : 10)).toFixed(1)}px, 0) scale(${escala.toFixed(3)})`;
    li.style.zIndex = String(10 - Math.round(ao * 2));
    const lluny = ao > 1.5;
    li.classList.toggle("lluny", lluny);
    li.classList.toggle("costat", geo.estret ? ao > 0.5 : lluny); // blurred and pale: the half-seen ones
    li.classList.toggle("actiu", Math.round(pos) === i && ao < 0.5);
    li.setAttribute("aria-hidden", lluny ? "true" : "false");
    const a = li.querySelector("a.tapa");
    a.tabIndex = i === index ? 0 : -1;
    li.querySelector(".cor").tabIndex = i === index ? 0 : -1;
  }
  $("anterior").disabled = index <= 0;
  $("seguent").disabled = index >= n - 1;
}

/** How far he must jump for his raised hands to reach the bottom of the centre painting's frame (px). */
function alcadaFins() {
  const m = vius.get(index)?.querySelector(".marc");
  if (!m || !personatge) return 0;
  const baix = m.getBoundingClientRect().bottom, terraBaix = terra.getBoundingClientRect().bottom - 4;
  return Math.max(0, terraBaix - baix - personatge.mida * 0.98);
}
let animacio = null;
let rellotgeEmpenta = null;
let rellotgeDiu = null;
/** Move to tale `i` (the boy hops, the carousel glides). */
function va(i, { diu = true, salta = true, retard = true } = {}) {
  const n = filtrats.length;
  if (!n || triant) return;
  i = clamp(i, 0, n - 1);
  const dir = Math.sign(i - index) || Math.sign(i - pos);
  const tenia = sala.contains(document.activeElement) && document.activeElement.closest?.(".quadre");
  index = i;
  try { sessionStorage.setItem(CLAUS.on, filtrats[i].id); } catch { /* private mode */ }
  cancelAnimationFrame(animacio);
  clearTimeout(rellotgeEmpenta);
  const llisca = () => {
    const p0 = pos, t0 = performance.now(), ms = 460;
    const pas = (ara) => {
      const u = Math.min(1, (ara - t0) / ms);
      const e = 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2; // ease out with a small overshoot
      pos = p0 + (i - p0) * e;
      pinta();
      if (u < 1) animacio = requestAnimationFrame(pas);
      else { pos = i; pinta(); }
    };
    animacio = requestAnimationFrame(pas);
  };
  if (movimentReduit()) { pos = i; pinta(); }
  else if (salta && dir && personatge && ambPersonatge()) {
    // he moves it himself: the painting starts to slide when his hands reach the frame (a short wait for the
    // anticipation; a safety timer in case he is busy or paused)
    let fet = false;
    const comença = () => { if (!fet) { fet = true; clearTimeout(rellotgeEmpenta); llisca(); } };
    if (retard) rellotgeEmpenta = setTimeout(comença, 400); else comença();
    empenyQuadre(personatge, dir, terra.clientWidth / 2, comença, alcadaFins());
  } else llisca();
  if (tenia) requestAnimationFrame(() => vius.get(i)?.querySelector("a.tapa")?.focus({ preventScroll: true }));
  if (diu) {
    clearTimeout(rellotgeDiu);
    rellotgeDiu = setTimeout(() => { const c = filtrats[index]; if (c) anuncia(c.titol); }, 450);
  }
  miraCentre();
}

$("anterior").addEventListener("click", () => va(index - 1));
$("seguent").addEventListener("click", () => va(index + 1));

// keys: ←/→ anywhere (not while typing or inside a menu), Home/End, Enter opens the centre one
const escrivint = (el) => el?.matches?.("input, textarea, select, [contenteditable], [role=menu] *, [role=menu]");
addEventListener("keydown", (e) => {
  if (triant || dialeg.open || e.altKey || e.ctrlKey || e.metaKey || escrivint(e.target)) return;
  if (seccioTots.contains(e.target) || sala.getBoundingClientRect().bottom < 80) return; // down in the whole library
  const j = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: filtrats.length - 1 }[e.key];
  if (j != null) {
    if ((e.key === "Home" || e.key === "End") && !sala.contains(e.target)) return;
    e.preventDefault();
    va(j);
  } else if (e.key === "Enter" && e.target === sala) {
    const a = vius.get(index)?.querySelector("a.tapa");
    if (a) { e.preventDefault(); obre(a); }
  }
});

// swipe (touch) or drag (mouse); a drag never opens a tale
let arr = null, arrossegat = false;
pista.addEventListener("pointerdown", (e) => {
  if (triant || e.button !== 0 || e.target.closest(".cor")) return;
  arr = { x: e.clientX, y: e.clientY, p: pos, id: e.pointerId, t: performance.now(), mostres: [[performance.now(), e.clientX]] };
  arrossegat = false;
});
pista.addEventListener("pointermove", (e) => {
  if (!arr || e.pointerId !== arr.id) return;
  const dx = e.clientX - arr.x;
  if (!arrossegat) {
    if (Math.abs(dx) < 8 || Math.abs(dx) < Math.abs(e.clientY - arr.y)) return;
    arrossegat = true;
    cancelAnimationFrame(animacio);
    pista.classList.add("arrossega");
    pista.setPointerCapture(arr.id);
  }
  const n = filtrats.length;
  let p = arr.p - dx / geo.pas;
  if (p < 0) p = p / 3; else if (p > n - 1) p = n - 1 + (p - (n - 1)) / 3; // rubber band at the ends
  pos = p;
  arr.mostres.push([performance.now(), e.clientX]);
  if (arr.mostres.length > 6) arr.mostres.shift();
  pinta();
});
const deixa = (e) => {
  if (!arr || (e && e.pointerId !== arr.id)) return;
  const fet = arr;
  arr = null;
  pista.classList.remove("arrossega");
  if (!arrossegat) return;
  const [t0, x0] = fet.mostres[0], [t1, x1] = fet.mostres.at(-1);
  const v = t1 > t0 ? (x1 - x0) / (t1 - t0) : 0; // px/ms
  const desti = Math.round(pos - v * 180 / geo.pas);
  const desdeIndex = index;
  index = Math.round(pos); // the hop goes the way the finger went
  va(desti === desdeIndex && Math.abs(v) > 0.35 ? desdeIndex - Math.sign(v) : desti, { retard: false });
  setTimeout(() => { arrossegat = false; }, 0);
};
pista.addEventListener("pointerup", deixa);
pista.addEventListener("pointercancel", deixa);
pista.addEventListener("click", (e) => { if (arrossegat) { e.preventDefault(); e.stopPropagation(); } }, true);

// the wheel or a trackpad's sideways swipe: one tale per notch
let roda = 0, rellotgeRoda = null;
sala.addEventListener("wheel", (e) => {
  if (triant || Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return; // up/down: the page scrolls
  e.preventDefault();
  roda += e.deltaX;
  clearTimeout(rellotgeRoda);
  rellotgeRoda = setTimeout(() => { roda = 0; }, 160);
  if (Math.abs(roda) >= 60) { va(index + Math.sign(roda)); roda = 0; }
}, { passive: false });

// a click on a side painting brings it to the centre; on the centre one the boy jumps in
pista.addEventListener("click", (e) => {
  const a = e.target.closest("a.tapa");
  if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  const i = Number(a.closest(".quadre").dataset.i);
  if (i !== index) va(i); else obre(a);
});

// ── the boy on the floor ──
const terra = $("terra");
function midaPersonatge() { return Math.round(clamp(terra.clientHeight * 0.92, 70, 190)); }
function colocaPersonatge() {
  if (!personatge || triant) return;
  personatge.mesura(midaPersonatge());
  personatge.posa({ x: terra.clientWidth / 2, y: 4 });
}
function muntaPersonatge() {
  personatge = crearPersonatge(terra, { mida: midaPersonatge(), x: terra.clientWidth / 2, y: 4, mirant: "front" });
  personatge.sosté(MODES[mode].objecte);
}
// he looks at the painting under the pointer, else at the centre one
function miraTapa(a) {
  if (!personatge || triant || !a) return;
  const r = a.querySelector(".marc").getBoundingClientRect();
  personatge.mira(r.left + r.width / 2, r.top + r.height / 2);
}
function miraCentre() { requestAnimationFrame(() => miraTapa(vius.get(index)?.querySelector("a.tapa"))); }
pista.addEventListener("pointerover", (e) => { if (e.pointerType === "mouse") miraTapa(e.target.closest("a.tapa")); });
pista.addEventListener("pointerleave", () => miraCentre());

new ResizeObserver(() => { mesura(); pinta(); colocaPersonatge(); }).observe(sala);
new ResizeObserver(() => colocaPersonatge()).observe(terra);

// ── nothing assigned yet: the boy wonders (a question mark, hand on his chin), then gets bored (slumps, sighs) ──
let rellotgeEspera = null, fase = 0;
const bombolla = nou("span", "bombolla-espera");
bombolla.setAttribute("aria-hidden", "true");
bombolla.hidden = true;
terra.append(bombolla);
function poseEspera() {
  if (!personatge || triant) return;
  const dubte = fase % 2 === 0;
  bombolla.textContent = dubte ? "?" : "…";
  bombolla.dataset.fase = dubte ? "dubte" : "avorrit";
  bombolla.hidden = false;
  bombolla.style.bottom = `${Math.round(personatge.mida * 1.02)}px`;
  if (dubte) { // head tilted, hand to the chin, looking up and around
    personatge.cara = "sorpres";
    personatge.objectiu({ cap: -14, incl: -3, sy: 1, bN: personatge.objecte ? [52, 82] : [118, 138], bL: [-12, 16], cN: [3, 4], cL: [-3, 4] }, { freq: 5, zeta: 0.6 });
    personatge.mira(terra.getBoundingClientRect().left + terra.clientWidth * (fase % 4 === 0 ? 0.2 : 0.8), 0);
  } else { // bored: slumps, arms hang, head drops, a slow sway
    personatge.cara = "neutre";
    personatge.miraEndavant?.();
    personatge.objectiu({ cap: 16, incl: 7, sy: 0.94, bN: personatge.objecte ? [40, 60] : [4, 6], bL: [-4, 6], cN: [5, 4], cL: [-5, 4] }, { freq: 3, zeta: 0.5 });
  }
  fase++;
}
function esperant(si) {
  clearInterval(rellotgeEspera);
  rellotgeEspera = null;
  if (!si) {
    bombolla.hidden = true;
    if (personatge && !triant) { personatge.cara = "neutre"; personatge.repos?.(); }
    return;
  }
  fase = 0;
  poseEspera();
  if (!movimentReduit()) rellotgeEspera = setInterval(poseEspera, 2600); // reduced motion: one still pose
}

// ── choosing a tale: the dive, the ripple, the painting swallows him and fills the screen, iris ──
function onada(img, ms = 900) {
  const desp = $("onada-desp"), turb = $("onada-turb");
  img.style.filter = "url(#onada)";
  const t0 = performance.now();
  return new Promise((fet) => {
    const pas = (ara) => {
      const u = Math.min(1, (ara - t0) / ms);
      desp.setAttribute("scale", (26 * Math.sin(Math.PI * Math.min(1, u * 1.15)) * (1 - u * 0.4)).toFixed(2));
      turb.setAttribute("baseFrequency", `${(0.012 + 0.012 * u).toFixed(4)} ${(0.03 + 0.03 * u).toFixed(4)}`);
      if (u < 1) requestAnimationFrame(pas);
      else { desp.setAttribute("scale", "0"); fet(); }
    };
    requestAnimationFrame(pas);
  });
}

/** Rings spreading from where he touched the canvas, and the surface gulps. */
function ones(llenc, x, y) {
  for (let k = 0; k < 3; k++) {
    const o = nou("span", "ona");
    o.style.left = `${x}px`;
    o.style.top = `${y}px`;
    o.style.animationDelay = `${k * 120}ms`;
    llenc.append(o);
  }
  llenc.closest(".marc")?.classList.add("engoleix");
}

function creix(marcEl, r) {
  const img = marcEl.querySelector("img");
  const clon = nou("div", "tapa-creix");
  Object.assign(clon.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px` });
  if (img) { const i = img.cloneNode(); i.style.filter = ""; clon.append(i); } else clon.style.background = "var(--full-2)";
  document.body.append(clon);
  marcEl.style.visibility = "hidden";
  const s = Math.max(innerWidth / r.width, innerHeight / r.height) * 1.04;
  const dx = innerWidth / 2 - (r.width * s) / 2 - r.left, dy = innerHeight / 2 - (r.height * s) / 2 - r.top;
  return clon.animate([
    { transform: "none", borderRadius: ".4rem" },
    { transform: `translate(${r.width * 0.03}px, ${r.height * 0.03}px) scale(.94)`, offset: 0.16 },
    { transform: `translate(${dx}px, ${dy}px) scale(${s})`, borderRadius: "0" },
  ], { duration: 560, easing: "cubic-bezier(.6,0,.25,1)", fill: "forwards" }).finished;
}

function estel(capa, x, y) { // the legendary jump leaves a trail of little stars
  const e = nou("span", "estel");
  e.style.left = `${x}px`;
  e.style.bottom = `${y}px`;
  capa.append(e);
  setTimeout(() => e.remove(), 700);
}

async function obre(a) {
  if (triant) return;
  const c = perId.get(a.dataset.id);
  if (!c) return;
  const url = enllac(c);
  const llenc = a.querySelector(".llenc");
  const marcEl = a.querySelector(".marc");
  const r = llenc.getBoundingClientRect();
  const img = llenc.querySelector("img");
  vistos[c.id] = Date.now();
  desaLS(CLAUS.vistos, vistos);
  try { // the reader starts its closed book from this cover
    sessionStorage.setItem("saltacontes.portada", JSON.stringify({ id: c.id, src: img?.currentSrc || img?.src || c.portada || "",
      rect: { x: r.left, y: r.top, w: r.width, h: r.height }, vw: innerWidth, vh: innerHeight, t: Date.now() }));
  } catch { /* private mode: the reader opens its book from the centre */ }
  const centre = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  if (movimentReduit()) { surt(url, centre); return; }
  triant = true;
  document.documentElement.classList.add("triant");
  try {
    if (personatge && ambPersonatge()) {
      // the boy moves to a layer over the page, from where he stands now
      const e = personatge.estat();
      const capa = nou("div", "capa-salt");
      capa.setAttribute("aria-hidden", "true");
      document.body.append(capa);
      const mida = Math.max(80, Math.min(personatge.mida, r.width * 0.9));
      const x = e.vx * innerWidth, y = innerHeight - e.vy * innerHeight;
      const objecte = personatge.objecte;
      personatge.destrueix();
      personatge = crearPersonatge(capa, { mida, x, y, mirant: x > centre.x ? "esquerra" : "dreta" });
      personatge.sosté(objecte);
      const tipus = triaSalt();
      if (tipus === LLEGENDARI) { marcEl.classList.add("llegendari"); anuncia("Salt llegendari!"); }
      let ona = Promise.resolve(), darrer = 0;
      // he aims a little above the middle, as Mario does, so the rings start where his hands go in
      const impacte = { x: centre.x, y: innerHeight - (r.top + r.height * 0.42) };
      await saltaAlQuadre(personatge, { ...impacte, w: r.width, h: r.height, sostre: innerHeight }, tipus, {
        onImpacte: () => { ones(llenc, r.width / 2, r.height * 0.42); ona = onada(img || llenc, 800); },
        onPas: tipus === LLEGENDARI ? (px, py, u) => { if (u - darrer > 0.05) { darrer = u; estel(capa, px, py + personatge.mida * 0.4); } } : null,
      });
      await ona;
    } else {
      await onada(img || llenc, 700);
    }
    await creix(llenc, r);
  } catch { /* any hiccup in the show: still open the tale */ }
  surt(url, centre);
}

// ── under the carousel: the whole library on shelves, 20 at a time, more as you scroll; filters and search here ──
const seccioTots = $("tots"), graella = $("graella"), sentinella = $("tots-mes");
let llistaTots = [], mostrats = 0;
const PAS_TOTS = 20;
function mesTots() {
  const fins = Math.min(llistaTots.length, mostrats + PAS_TOTS);
  const nous = [];
  for (let i = mostrats; i < fins; i++) {
    const li = marc(llistaTots[i], i);
    li.classList.add("actiu");
    const a = li.querySelector("a.tapa");
    a.tabIndex = 0;
    li.querySelector(".cor").tabIndex = 0;
    li.querySelector("img")?.setAttribute("loading", "lazy");
    li.style.setProperty("--n", String(i - mostrats));
    nous.push(li);
  }
  graella.append(...nous);
  mostrats = fins;
  const acabat = mostrats >= llistaTots.length;
  sentinella.textContent = acabat ? (llistaTots.length ? "Ja els has vist tots! 📚" : "") : "Carregant més contes…";
  sentinella.classList.toggle("final", acabat);
}
const observa = new IntersectionObserver((es) => {
  if (es.some((e) => e.isIntersecting) && mostrats < llistaTots.length) mesTots();
}, { rootMargin: "0px 0px 400px 0px" });
observa.observe(sentinella);
/** Fill the shelves again with the filters and the search (the carousel keeps its own chip). */
function aplicaTots({ anuncia: diu = false } = {}) {
  llistaTots = ordena(tots.filter((c) => passa(c, filtres, termes(), "tots")), filtres.ordre);
  mostrats = 0;
  graella.replaceChildren();
  pintaEmbut();
  const n = llistaTots.length;
  $("n-tots").textContent = n === 1 ? "1 conte" : `${n} contes`;
  $("tots-buit").hidden = n > 0 || !tots.length;
  mesTots();
  if (diu) anuncia(n ? (n === 1 ? "1 conte" : `${n} contes`) : "No trobo cap conte així.");
}
/** The arrow at the bottom and «Mira tots els contes»: glide down to the whole library. */
function baixaATots() {
  seccioTots.scrollIntoView({ behavior: movimentReduit() ? "auto" : "smooth", block: "start" });
  $("t-tots").focus({ preventScroll: true });
}
$("obre-tots").addEventListener("click", baixaATots);
for (const b of document.querySelectorAll("[data-obre-tots]")) b.addEventListener("click", baixaATots);
// a swipe up from the line goes down too
let iniciLinia = null;
$("obre-tots").addEventListener("pointerdown", (e) => { iniciLinia = e.clientY; });
addEventListener("pointerup", (e) => { if (iniciLinia != null && iniciLinia - e.clientY > 40) baixaATots(); iniciLinia = null; });
graella.addEventListener("click", (e) => {
  const a = e.target.closest("a.tapa");
  if (!a || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  const c = perId.get(a.dataset.id);
  if (!c) return;
  vistos[c.id] = Date.now();
  desaLS(CLAUS.vistos, vistos);
  const r = a.querySelector(".llenc").getBoundingClientRect();
  const img = a.querySelector("img");
  try {
    sessionStorage.setItem("saltacontes.portada", JSON.stringify({ id: c.id, src: img?.currentSrc || img?.src || "",
      rect: { x: r.left, y: r.top, w: r.width, h: r.height }, vw: innerWidth, vh: innerHeight, t: Date.now() }));
  } catch { /* private mode */ }
  surt(enllac(c), { x: r.left + r.width / 2, y: r.top + r.height / 2 });
});

// back from the reader with the browser's back button: the page is restored mid-show, so start again clean
addEventListener("pageshow", (e) => { if (e.persisted && document.documentElement.classList.contains("triant")) location.reload(); });

// ── load ──
function esquelets() {
  pista.replaceChildren(...Array.from({ length: 5 }, (_, k) => {
    const li = nou("li", "quadre esquelet");
    li.setAttribute("aria-hidden", "true");
    const o = k - 2;
    li.style.transform = `translate3d(${(geo.centre + o * geo.pas - geo.w / 2).toFixed(1)}px, ${Math.abs(o) * 8}px, 0)`;
    if (Math.abs(o) > 1) li.classList.add("lluny");
    const m = nou("span", "marc m0");
    m.append(nou("span", "llenc"));
    li.append(m);
    return li;
  }));
}

/** Without a school year, the level the child reads most is the best guess of «for you». */
function nivellPerHistoria(data) {
  if (data?.curs) return data.nivell_recomanat ?? 1;
  const n = {};
  for (const c of tots) if (practicat(c)) n[c.nivell] = (n[c.nivell] || 0) + 1;
  const millor = Object.entries(n).sort((a, b) => b[1] - a[1])[0];
  return millor ? Number(millor[0]) : data?.nivell_recomanat ?? 1;
}

mesura();
esquelets();
muntaPersonatge();
arriba(null);

async function carrega() {
  $("error").hidden = true;
  const p = perfil();
  const r = await api(`/api/llegir/biblioteca?${new URLSearchParams({ alumne: p.alumne, classe: p.classe })}`, { timeout: 20000 })
    .catch(() => ({ ok: false }));
  if (!r.ok) {
    $("error").hidden = false;
    pista.replaceChildren();
    return;
  }
  tots = r.data?.contes || [];
  catalegs = { ...catalegs, ...(r.data?.catalegs || {}) };
  perId.clear();
  for (const c of tots) perId.set(c.id, c);
  // «for you»: the teacher's first (server order), then by distance from the child's level, curated first
  nivellRecomanat = nivellPerHistoria(r.data);
  const ordre = new Map(tots.map((c, i) => [c.id, i]));
  tots.sort((a, b) => (a.assignat || b.assignat ? ordre.get(a.id) - ordre.get(b.id) : 0)
    || Math.abs(a.nivell - nivellRecomanat) - Math.abs(b.nivell - nivellRecomanat)
    || Number(!!b.destacat) - Number(!!a.destacat) || ordre.get(a.id) - ordre.get(b.id));
  // a level group's link from Classroom (`?nivell=`) opens the library on that level
  const nivellURL = new URLSearchParams(location.search).get("nivell");
  const perNivell = Boolean(nivellURL && nivellURL in NIVELLS_CURTS);
  if (perNivell) filtres.nivells.add(nivellURL); // the shelves below open on that level
  muntaColeccions();
  muntaFiltres();
  pista.replaceChildren();
  aplica();
  aplicaTots();
  // back from a tale: the same painting in the centre
  let on = null;
  try { on = sessionStorage.getItem(CLAUS.on); } catch { /* private mode */ }
  const i = on ? filtrats.findIndex((c) => c.id === on) : -1;
  if (i > 0) { index = pos = i; pinta(); }
  miraCentre();
  if (perNivell) requestAnimationFrame(baixaATots);
}
$("reintenta").addEventListener("click", carrega);
await carrega();
