// The library (docs/disseny-app.md §4): the teacher's tales in a carousel (each opens in the teacher's mode,
// `mode_assignat`), every other tale on shelves of 12 per page (`?pagina=`), a filter sheet, a search that unfolds,
// and the reading-mode toggle (🎤 En veu alta | 📖 Al meu aire, saved in ajustos `mode`). The boy stands on a ledge at
// the end of the shelves, holds the icon of the mode and looks at the cover under the pointer; choosing a tale he
// jumps onto it, the cover ripples, he dives in and the cover grows to fill the screen before the iris.
// Every cover opens `/static/llegir/index.html?conte=<id>` (+ `&lliure=1` for Al meu aire).
import { $, api, perfil } from "/static/comu/api.js";
import { demanaNom } from "/static/comu/classroom.js";
import { ajust, desa, movimentReduit, ambPersonatge } from "/static/comu/ajustos.js";
import { muntaCapcalera } from "/static/comu/capcalera.js";
import { crearPersonatge } from "/static/comu/personatge.js";
import { arriba, enllacos, surt } from "/static/comu/transicio.js";
import { anuncia } from "/static/comu/anuncia.js";

demanaNom();

const PER_PAGINA = 12;
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const nou = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};

// ── state ──
let tots = [];
let lliures = [];
let catalegs = { generes: {}, nivells: {} };
let filtrats = [];
const buits = () => ({ edats: new Set(), generes: new Set(), durades: new Set(), llegits: new Set(), nivell: "" });
let filtres = buits();
let esborrany = buits(); // what the filter sheet shows until «Mostra'ls»
let cercaText = "";
let pagina = paginaURL();
let mode = ajust("mode") === "lliure" ? "lliure" : "veu";
let personatge = null;
let triant = false;

function paginaURL() {
  const n = parseInt(new URLSearchParams(location.search).get("pagina") || "1", 10);
  return Number.isFinite(n) && n > 0 ? n : 1;
}

const durada = (c) => {
  const m = c.temps_lectura_min ?? Math.ceil((c.paraules || 300) / 90);
  return m <= 2 ? "curt" : m <= 5 ? "mitja" : "llarg";
};

/** The reader's address in the right mode: assigned tales follow the teacher, the rest follow the toggle. */
function enllac(c) {
  const u = new URL("/static/llegir/index.html", location.origin);
  u.searchParams.set("conte", c.id);
  const m = c.assignat ? (c.mode_assignat === "lliure" ? "lliure" : "veu") : mode;
  if (m === "lliure") u.searchParams.set("lliure", "1");
  return u.pathname + u.search;
}

// ── the mode toggle (header centre; a bottom bar on phones) ──
const MODES = { veu: { ico: "🎤", text: "En veu alta", objecte: "micro" }, lliure: { ico: "📖", text: "Al meu aire", objecte: "llibre" } };

function selectorMode() {
  const grup = nou("div", "modes");
  grup.setAttribute("role", "radiogroup");
  grup.setAttribute("aria-label", "Com vols llegir?");
  grup.dataset.mode = mode;
  const polze = nou("span", "polze");
  polze.setAttribute("aria-hidden", "true");
  grup.append(polze);
  const botons = Object.entries(MODES).map(([clau, m]) => {
    const b = nou("button");
    b.type = "button";
    b.dataset.mode = clau;
    b.setAttribute("role", "radio");
    const ico = nou("span", "ico", m.ico);
    ico.setAttribute("aria-hidden", "true");
    b.append(ico, nou("span", null, m.text));
    b.addEventListener("click", () => triaMode(clau));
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
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    const seg = e.key === "Home" ? "veu" : e.key === "End" ? "lliure" : mode === "veu" ? "lliure" : "veu";
    triaMode(seg);
    botons.find((b) => b.dataset.mode === seg).focus();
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
  for (const a of document.querySelectorAll("#graella a.tapa")) {
    const c = perId.get(a.dataset.id);
    if (c) a.href = enllac(c);
  }
  personatge?.sosté(MODES[m].objecte);
  anuncia(m === "veu" ? "En veu alta: llegiràs amb el micròfon." : "Al meu aire: llegiràs sense micròfon.");
}

const toggle = selectorMode();
muntaCapcalera(document.querySelector(".capcalera"), { tornar: "/", etiquetaTornar: "Torna a l'inici", centre: toggle });
enllacos();

// ── a cover ──
const perId = new Map();

function tapa(c, { lloc = "graella", n = 0 } = {}) {
  const li = nou("li");
  li.style.setProperty("--n", String(n));
  const a = nou("a", "tapa");
  a.href = enllac(c);
  a.dataset.id = c.id;
  const marc = nou("span", "marc");
  const img = document.createElement("img");
  img.alt = "";
  img.width = 400;
  img.height = 400;
  img.loading = lloc === "graella" && n < 4 ? "eager" : "lazy";
  img.decoding = "async";
  img.addEventListener("load", () => img.classList.add("carregada"), { once: true });
  img.addEventListener("error", () => img.remove(), { once: true }); // the blank paper cover stays
  img.src = c.portada || `/static/comu/portades/${c.id}.webp`;
  if (img.complete && img.naturalWidth) img.classList.add("carregada");
  marc.append(img);

  const fet = Math.min(c.pagines_llegides || 0, c.pagines || 0);
  let estat = "";
  if (c.pagines && fet >= c.pagines) {
    const s = nou("span", "estrella", "★");
    s.setAttribute("aria-hidden", "true");
    marc.append(s);
    estat = "Ja l'has acabat";
  } else if (fet) {
    const cinta = nou("span", "cinta");
    cinta.style.setProperty("--fet", (fet / c.pagines).toFixed(2));
    cinta.setAttribute("aria-hidden", "true");
    marc.append(cinta);
    estat = `Vas per la pàgina ${fet + 1} de ${c.pagines}`;
  }
  a.append(marc);
  if (c.assignat) {
    const m = c.mode_assignat === "lliure" ? "lliure" : "veu";
    const segell = nou("span", "segell", MODES[m].ico);
    segell.setAttribute("aria-hidden", "true");
    a.append(segell);
  }
  if (lloc === "graella") {
    const fusta = nou("span", "fusta");
    fusta.setAttribute("aria-hidden", "true");
    a.append(fusta);
  }
  const text = nou("span", "text-tapa");
  text.append(nou("span", "titol-tapa", c.titol));
  if (c.autor) text.append(nou("span", "autor-tapa", c.autor));
  // homework due date from the teacher (only while the tale is unfinished)
  const data = c.data_lliurament && !(c.pagines && fet >= c.pagines)
    ? new Date(`${c.data_lliurament}T12:00`).toLocaleDateString("ca", { day: "numeric", month: "short" }) : "";
  if (data) text.append(nou("span", "data-tapa", `📅 Per al ${data}`));
  a.append(text);
  const parts = [c.titol];
  if (c.assignat) parts.push(c.mode_assignat === "lliure" ? "la mestra te'l proposa al teu aire" : "la mestra te'l proposa en veu alta");
  if (data) parts.push(`per al ${data}`);
  if (estat) parts.push(estat);
  a.setAttribute("aria-label", parts.join(". "));
  li.append(a);
  return li;
}

function esquelets(n = PER_PAGINA) {
  return Array.from({ length: n }, () => {
    const li = nou("li", "esquelet");
    li.setAttribute("aria-hidden", "true");
    const t = nou("span", "tapa");
    const text = nou("span", "text-tapa");
    text.append(nou("span", "titol-tapa"));
    t.append(nou("span", "marc"), nou("span", "fusta"), text);
    li.append(t);
    return li;
  });
}

// ── the teacher's carousel ──
function muntaCarrusel(llista) {
  const sec = $("del-mestre");
  sec.hidden = !llista.length;
  if (!llista.length) return;
  const tira = $("assignats");
  tira.replaceChildren(...llista.map((c, i) => tapa(c, { lloc: "tira", n: i })));
  const ant = sec.querySelector(".anterior"), seg = sec.querySelector(".seguent");
  const vores = () => {
    const max = tira.scrollWidth - tira.clientWidth - 2;
    tira.classList.toggle("inici", tira.scrollLeft <= 2);
    tira.classList.toggle("final", tira.scrollLeft >= max);
    ant.disabled = tira.scrollLeft <= 2;
    seg.disabled = tira.scrollLeft >= max;
  };
  let pendent = false;
  tira.addEventListener("scroll", () => {
    if (pendent) return;
    pendent = true;
    requestAnimationFrame(() => { pendent = false; vores(); });
  }, { passive: true });
  addEventListener("resize", vores);
  vores();
  const comportament = () => (movimentReduit() ? "auto" : "smooth");
  ant.addEventListener("click", () => tira.scrollBy({ left: -tira.clientWidth * 0.8, behavior: comportament() }));
  seg.addEventListener("click", () => tira.scrollBy({ left: tira.clientWidth * 0.8, behavior: comportament() }));

  // the drop: covers leaving the strip shrink, covers coming in stretch and land with an overshoot
  const vistos = new WeakSet();
  const io = new IntersectionObserver((entrades) => {
    for (const e of entrades) {
      const li = e.target;
      const dins = e.intersectionRatio >= 0.55;
      if (!vistos.has(li)) { vistos.add(li); li.classList.toggle("fora", !dins); continue; } // no motion on arrival
      if (!dins) { li.classList.add("fora"); li.classList.remove("cau"); }
      else if (li.classList.contains("fora")) {
        li.classList.remove("fora");
        if (!movimentReduit()) {
          li.classList.add("cau");
          li.addEventListener("animationend", () => li.classList.remove("cau"), { once: true });
        }
      }
    }
  }, { root: tira, threshold: [0, 0.55, 1] });
  for (const li of tira.children) io.observe(li);

  // drag with the mouse (touch scrolls natively); a drag never opens a tale
  let arr = null, arrossegat = false;
  tira.addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "mouse" || e.button !== 0) return;
    arr = { x: e.clientX, s: tira.scrollLeft, id: e.pointerId };
    arrossegat = false;
  });
  tira.addEventListener("pointermove", (e) => {
    if (!arr) return;
    const dx = e.clientX - arr.x;
    if (!arrossegat && Math.abs(dx) > 6) { arrossegat = true; tira.classList.add("arrossega"); tira.setPointerCapture(arr.id); }
    if (arrossegat) tira.scrollLeft = arr.s - dx;
  });
  const deixa = () => {
    if (!arr) return;
    arr = null;
    if (!arrossegat) return;
    tira.classList.remove("arrossega");
    // settle on the nearest cover, as the snap would
    const x = tira.scrollLeft;
    let millor = 0, dist = Infinity;
    for (const li of tira.children) {
      const d = Math.abs(li.offsetLeft - tira.firstElementChild.offsetLeft - x);
      if (d < dist) { dist = d; millor = li.offsetLeft - tira.firstElementChild.offsetLeft; }
    }
    tira.scrollTo({ left: millor, behavior: comportament() });
    setTimeout(() => { arrossegat = false; }, 0);
  };
  tira.addEventListener("pointerup", deixa);
  tira.addEventListener("pointercancel", deixa);
  tira.addEventListener("click", (e) => { if (arrossegat) { e.preventDefault(); e.stopPropagation(); } }, true);

  // keyboard: arrows move between covers
  tira.addEventListener("keydown", (e) => {
    const a = e.target.closest?.("a.tapa");
    if (!a) return;
    const tapes = [...tira.querySelectorAll("a.tapa")];
    const i = tapes.indexOf(a);
    const j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tapes.length - 1 }[e.key];
    if (j == null || !tapes[j]) return;
    e.preventDefault();
    tapes[j].focus({ preventScroll: true });
    tapes[j].scrollIntoView({ inline: "nearest", block: "nearest", behavior: comportament() });
  });
}

// ── filters ──
const GENERES = { animals: "🐾", fantasia: "✨", aventura: "🧭", emocions_valors: "💛", humor: "😄", natura: "🍂", quotidia: "🏠", festes: "🎄" };
const DURADES = [["curt", "Curt", 1], ["mitja", "Mitjà", 2], ["llarg", "Llarg", 3]];
const LLEGITS = [["nous", "Nous", "🌱"], ["llegits", "Ja llegits", "🔖"]];

function passa(c, f, q) {
  if (f.nivell !== "" && String(c.nivell) !== f.nivell) return false;
  if (f.edats.size && ![...f.edats].some((a) => c.edat_min <= a && a <= c.edat_max)) return false;
  if (f.generes.size && !(c.generes || [c.genere]).some((g) => f.generes.has(g))) return false;
  if (f.durades.size && !f.durades.has(durada(c))) return false;
  if (f.llegits.size && !f.llegits.has((c.pagines_llegides || 0) > 0 ? "llegits" : "nous")) return false;
  if (q.length) {
    const blob = norm(`${c.titol} ${c.autor || ""}`);
    if (!q.every((t) => blob.includes(t))) return false;
  }
  return true;
}

const termes = () => norm(cercaText).split(/\s+/).filter(Boolean);
const nFiltres = (f) => f.edats.size + f.generes.size + f.durades.size + f.llegits.size + (f.nivell !== "" ? 1 : 0);
const copia = (f) => ({ edats: new Set(f.edats), generes: new Set(f.generes), durades: new Set(f.durades), llegits: new Set(f.llegits), nivell: f.nivell });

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
    if (grup === "nivell") esborrany.nivell = esborrany.nivell === valor ? "" : valor;
    else {
      const s = esborrany[grup], v = grup === "edats" ? Number(valor) : valor;
      if (s.has(v)) s.delete(v); else s.add(v);
    }
    pintaXips();
  });
  return b;
}

function muntaFiltres(edats) {
  const ed = $("edats-botons");
  ed.replaceChildren();
  if (filtres.nivell !== "") ed.append(xip("nivell", filtres.nivell, catalegs.nivells[filtres.nivell] || filtres.nivell, "🏫"));
  for (const a of edats) {
    const b = xip("edats", String(a), "anys", "");
    b.querySelector(".ico").replaceChildren(Object.assign(nou("span", "edat", String(a))));
    b.setAttribute("aria-label", `${a} anys`);
    ed.append(b);
  }
  $("generes-botons").replaceChildren(...Object.entries(catalegs.generes || {}).map(([k, v]) => xip("generes", k, v, GENERES[k] || "📚")));
  $("durades-botons").replaceChildren(...DURADES.map(([k, v, n]) => xip("durades", k, v, fulles(n))));
  $("llegits-botons").replaceChildren(...LLEGITS.map(([k, v, i]) => xip("llegits", k, v, i)));
}

function pintaXips() {
  for (const b of $("filtres").querySelectorAll(".xip")) {
    const { grup, valor } = b.dataset;
    const si = grup === "nivell" ? esborrany.nivell === valor : esborrany[grup].has(grup === "edats" ? Number(valor) : valor);
    b.setAttribute("aria-pressed", String(si));
  }
  const n = lliures.filter((c) => passa(c, esborrany, termes())).length;
  $("n-esborrany").textContent = n === 1 ? "1 conte" : n ? `${n} contes` : "Cap conte";
  $("mostra").disabled = false;
}

function pintaEmbut() {
  const n = nFiltres(filtres);
  $("n-filtres").hidden = !n;
  $("n-filtres").textContent = String(n);
  $("etiqueta-filtres").textContent = n ? `Filtres, ${n} triats` : "Filtres";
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
  canviaPagina(1, { historial: "replace" });
  aplica({ anuncia: true });
});
for (const b of document.querySelectorAll("#buit .treu-filtres")) {
  b.addEventListener("click", () => {
    filtres = buits();
    tancaCerca(false);
    canviaPagina(1, { historial: "replace" });
    aplica({ anuncia: true });
    $("t-contes").focus();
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
  if (havia) { canviaPagina(1, { historial: "replace" }); aplica({ anuncia: true }); }
}
lupa.addEventListener("click", () => (cerca.classList.contains("oberta") ? (q.value ? q.focus() : tancaCerca()) : obreCerca()));
q.addEventListener("input", () => {
  clearTimeout(rellotgeCerca);
  rellotgeCerca = setTimeout(() => {
    cercaText = q.value;
    canviaPagina(1, { historial: "replace" });
    aplica({ anuncia: true });
  }, 180);
});
q.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); tancaCerca(); } });
q.addEventListener("blur", () => { setTimeout(() => { if (!q.value && document.activeElement !== lupa) tancaCerca(false); }, 120); });

// ── the shelves and their pages ──
const graella = $("graella");

function pagines() { return Math.max(1, Math.ceil(filtrats.length / PER_PAGINA)); }

function aplica({ anuncia: diu = false } = {}) {
  filtrats = lliures.filter((c) => passa(c, filtres, termes()));
  pintaEmbut();
  if (pagina > pagines()) pagina = pagines();
  pintaGraella();
  const n = filtrats.length;
  $("comptador").textContent = n === 1 ? "1 conte" : `${n} contes`;
  if (diu) anuncia(n ? (n === 1 ? "1 conte" : `${n} contes`) : "No trobo cap conte així.");
}

function pintaGraella() {
  const tros = filtrats.slice((pagina - 1) * PER_PAGINA, pagina * PER_PAGINA);
  graella.replaceChildren(...tros.map((c, i) => tapa(c, { n: i })));
  $("buit").hidden = filtrats.length > 0 || !tots.length;
  pintaPaginacio();
  requestAnimationFrame(colocaPersonatge);
}

const FLETXES = { ant: "M15 5 L8 12 L15 19", seg: "M9 5 L16 12 L9 19" };
function fletxa(cap) {
  const b = nou("button", "fletxeta");
  b.type = "button";
  b.dataset.accio = cap;
  b.setAttribute("aria-label", cap === "ant" ? "Pàgina anterior" : "Pàgina següent");
  b.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${FLETXES[cap]}"/></svg>`; // fixed markup
  b.disabled = cap === "ant" ? pagina <= 1 : pagina >= pagines();
  b.addEventListener("click", () => passaPagina(pagina + (cap === "ant" ? -1 : 1), b));
  return b;
}

let estretAbans = null;
function pintaPaginacio() {
  const nav = $("paginacio");
  const focus = nav.contains(document.activeElement) ? document.activeElement.dataset.accio : null;
  const n = pagines();
  nav.hidden = n <= 1;
  if (n <= 1) { nav.replaceChildren(); return; }
  const estret = graella.clientWidth < 34 * parseFloat(getComputedStyle(document.documentElement).fontSize);
  const fills = [fletxa("ant")];
  if (estret) {
    const on = nou("span", "on", `${pagina} de ${n}`);
    on.setAttribute("aria-current", "page");
    on.setAttribute("aria-label", `Pàgina ${pagina} de ${n}`);
    fills.push(on);
  } else {
    const nums = new Set([1, n, pagina, pagina - 1, pagina + 1].filter((x) => x >= 1 && x <= n));
    if (pagina <= 3) [2, 3, 4].forEach((x) => x < n && nums.add(x));
    if (pagina >= n - 2) [n - 1, n - 2, n - 3].forEach((x) => x > 1 && nums.add(x));
    let darrer = 0;
    for (const x of [...nums].sort((a, b) => a - b)) {
      if (x - darrer > 1) { const p = nou("span", "punts", "…"); p.setAttribute("aria-hidden", "true"); fills.push(p); }
      const b = nou("button", null, String(x));
      b.type = "button";
      b.dataset.accio = String(x);
      b.setAttribute("aria-label", `Pàgina ${x}`);
      if (x === pagina) b.setAttribute("aria-current", "page");
      else b.addEventListener("click", () => passaPagina(x, b));
      fills.push(b);
      darrer = x;
    }
  }
  fills.push(fletxa("seg"));
  nav.replaceChildren(...fills);
  estretAbans = estret;
  if (focus) { // the same control keeps the focus across re-renders
    const b = nav.querySelector(`[data-accio="${focus}"]:not([disabled])`) || nav.querySelector("[aria-current]");
    if (b && b.tagName === "SPAN") b.tabIndex = -1;
    b?.focus({ preventScroll: true });
  }
}

function canviaPagina(p, { historial = "push" } = {}) {
  pagina = p;
  const u = new URL(location.href);
  if (p > 1) u.searchParams.set("pagina", String(p)); else u.searchParams.delete("pagina");
  if (u.href !== location.href) history[historial === "push" ? "pushState" : "replaceState"]({ pagina: p }, "", u);
}

let passant = false;
async function passaPagina(p, boto, { historial = "push" } = {}) {
  if (passant || p < 1 || p > pagines() || p === pagina) return;
  passant = true;
  const cap = p > pagina ? 1 : -1;
  const accio = boto?.dataset.accio;
  const teniaFocus = boto && boto === document.activeElement;
  canviaPagina(p, { historial });
  graella.style.minHeight = `${graella.offsetHeight}px`; // the page keeps its scroll while the shelves change
  graella.style.setProperty("--cap", String(cap));
  if (!movimentReduit()) {
    graella.classList.add("passa-surt");
    await espera(130);
  }
  graella.classList.remove("passa-surt");
  pintaGraella();
  if (!movimentReduit()) {
    graella.classList.add("passa-entra");
    setTimeout(() => graella.classList.remove("passa-entra"), 600);
  }
  requestAnimationFrame(() => { graella.style.minHeight = ""; });
  if (teniaFocus) {
    const nav = $("paginacio");
    const b = nav.querySelector(`[data-accio="${accio === "ant" || accio === "seg" ? accio : p}"]:not([disabled])`)
      || nav.querySelector("[aria-current]");
    if (b && b.tagName === "SPAN") b.tabIndex = -1;
    b?.focus({ preventScroll: true });
  }
  anuncia(`Pàgina ${p} de ${pagines()}`);
  passant = false;
}
addEventListener("popstate", () => {
  const p = paginaURL();
  if (p !== pagina) {
    const cap = p > pagina ? 1 : -1;
    pagina = Math.min(p, pagines());
    graella.style.setProperty("--cap", String(cap));
    pintaGraella();
  }
});
new ResizeObserver(() => {
  const estret = graella.clientWidth < 34 * parseFloat(getComputedStyle(document.documentElement).fontSize);
  if (estret !== estretAbans && tots.length) pintaPaginacio();
  colocaPersonatge();
}).observe(document.querySelector(".contes"));

// ── the boy on his ledge ──
const repisa = $("repisa");
function midaPersonatge() { return Math.round(repisa.clientHeight * 0.86); }
function colocaPersonatge() {
  if (!personatge || triant) return;
  personatge.mesura(midaPersonatge());
  personatge.posa({ x: repisa.clientWidth * 0.46, y: 9 });
}
function muntaPersonatge() {
  personatge = crearPersonatge(repisa, { mida: midaPersonatge(), x: repisa.clientWidth * 0.46, y: 9, mirant: "esquerra" });
  personatge.sosté(MODES[mode].objecte);
}

// he looks at the cover under the pointer or the focus
function miraTapa(a) {
  if (!personatge || triant) return;
  const r = a.querySelector(".marc").getBoundingClientRect();
  personatge.mira(r.left + r.width / 2, r.top + r.height / 2);
}
for (const zona of [graella, $("assignats")]) {
  zona.addEventListener("pointerover", (e) => { const a = e.target.closest("a.tapa"); if (a) miraTapa(a); });
  zona.addEventListener("pointerleave", () => { if (!triant) personatge?.miraEndavant(); });
  zona.addEventListener("focusin", (e) => { const a = e.target.closest("a.tapa"); if (a) miraTapa(a); });
  zona.addEventListener("focusout", () => { if (!triant) personatge?.miraEndavant(); });
  // a tap bounces the cover
  zona.addEventListener("pointerdown", (e) => {
    const a = e.target.closest("a.tapa");
    if (!a || e.pointerType === "mouse") return;
    a.classList.remove("toc");
    void a.offsetWidth;
    a.classList.add("toc");
    a.addEventListener("animationend", () => a.classList.remove("toc"), { once: true });
  });
  zona.addEventListener("click", (e) => {
    const a = e.target.closest("a.tapa");
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    obre(a);
  });
}

// ── choosing a tale: jump, ripple, dive, the cover fills the screen, iris ──
function onada(img, ms = 900) {
  const desp = $("onada-desp"), turb = $("onada-turb");
  img.style.filter = "url(#onada)";
  const t0 = performance.now();
  return new Promise((fet) => {
    const pas = (ara) => {
      const u = Math.min(1, (ara - t0) / ms);
      desp.setAttribute("scale", (30 * Math.sin(Math.PI * Math.min(1, u * 1.15)) * (1 - u * 0.4)).toFixed(2));
      turb.setAttribute("baseFrequency", `${(0.012 + 0.012 * u).toFixed(4)} ${(0.03 + 0.03 * u).toFixed(4)}`);
      if (u < 1) requestAnimationFrame(pas);
      else { desp.setAttribute("scale", "0"); fet(); }
    };
    requestAnimationFrame(pas);
  });
}

function creix(marc, r) {
  const img = marc.querySelector("img");
  const clon = nou("div", "tapa-creix");
  Object.assign(clon.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px` });
  if (img) { const i = img.cloneNode(); i.style.filter = ""; clon.append(i); } else clon.style.background = "var(--full-2)";
  document.body.append(clon);
  marc.style.visibility = "hidden";
  const s = Math.max(innerWidth / r.width, innerHeight / r.height) * 1.04;
  const dx = innerWidth / 2 - (r.width * s) / 2 - r.left, dy = innerHeight / 2 - (r.height * s) / 2 - r.top;
  // anticipation: a small squeeze before it swells over the screen
  return clon.animate([
    { transform: "none", borderRadius: ".7rem" },
    { transform: `translate(${r.width * 0.03}px, ${r.height * 0.03}px) scale(.94)`, offset: 0.16 },
    { transform: `translate(${dx}px, ${dy}px) scale(${s})`, borderRadius: "0" },
  ], { duration: 560, easing: "cubic-bezier(.6,0,.25,1)", fill: "forwards" }).finished;
}

async function obre(a) {
  if (triant) return;
  const c = perId.get(a.dataset.id);
  if (!c) return;
  const url = enllac(c);
  const marc = a.querySelector(".marc");
  const r = marc.getBoundingClientRect();
  const img = marc.querySelector("img");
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
      // the boy moves to a layer over the page, from where he stands now (or from below the screen)
      const e = personatge.estat();
      const capa = nou("div", "capa-salt");
      capa.setAttribute("aria-hidden", "true");
      document.body.append(capa);
      const mida = Math.max(90, Math.min(personatge.mida, r.width * 0.9));
      let x = e.vx * innerWidth, y = innerHeight - e.vy * innerHeight;
      if (y < -mida * 0.2 || y > innerHeight) { y = -mida * 1.1; x = Math.min(innerWidth - 40, Math.max(40, centre.x + 120)); }
      const objecte = personatge.objecte;
      personatge.destrueix();
      personatge = crearPersonatge(capa, { mida, x, y, mirant: x > centre.x ? "esquerra" : "dreta" });
      personatge.sosté(objecte);
      await personatge.salta(centre.x, innerHeight - r.top);
      const ona = onada(img || marc);
      await personatge.entra({ x: centre.x, y: innerHeight - centre.y });
      await ona;
    } else {
      await onada(img || marc, 700);
    }
    await creix(marc, r);
  } catch { /* any hiccup in the show: still open the tale */ }
  surt(url, centre);
}

// back from the reader with the browser's back button: the page is restored mid-show, so start again clean
addEventListener("pageshow", (e) => { if (e.persisted && document.documentElement.classList.contains("triant")) location.reload(); });

// ── load ──
graella.replaceChildren(...esquelets());
muntaPersonatge();
arriba(null);

async function carrega() {
  $("error").hidden = true;
  const p = perfil();
  const r = await api(`/api/llegir/biblioteca?${new URLSearchParams({ alumne: p.alumne, classe: p.classe })}`, { timeout: 20000 })
    .catch(() => ({ ok: false }));
  if (!r.ok) {
    $("error").hidden = false;
    graella.replaceChildren();
    $("paginacio").hidden = true;
    return;
  }
  tots = r.data?.contes || [];
  catalegs = { ...catalegs, ...(r.data?.catalegs || {}) };
  perId.clear();
  for (const c of tots) perId.set(c.id, c);
  lliures = tots.filter((c) => !c.assignat);
  // a level group's link from Classroom (`?nivell=`) opens the library on that level
  const nivellURL = new URLSearchParams(location.search).get("nivell");
  if (nivellURL && catalegs.nivells && nivellURL in catalegs.nivells) filtres.nivell = nivellURL;
  muntaFiltres(r.data?.edats || [3, 4, 5, 6, 7, 8]);
  muntaCarrusel(tots.filter((c) => c.assignat));
  aplica();
}
$("reintenta").addEventListener("click", carrega);
await carrega();
