// Espai del mestre: several classes (kept in this browser), the class summary, the roster with alerts, the tales
// assigned and one child's file (evolution, tales, words, suggested next step, the teacher's NA/AS/AN/AE assessment).
// Printable to paper/PDF with window.print() (print CSS in mestre.css). Data: docs/API.md#mestre.
import { $, api, estat, perfil } from "/static/comu/api.js";
import { botoClassroom, enllacSaltacontes } from "/static/comu/classroom.js";

const pct = (v) => (v == null ? "—" : `${Math.round(v * 100)} %`);
const num = (v) => (v == null ? "—" : String(Math.round(v * 10) / 10));
const minuts = (s) => (!s ? "—" : s < 60 ? `${Math.round(s)} s` : `${Math.round(s / 6) / 10} min`);
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const fa = (t) => {
  if (!t) return "—";
  const s = Date.now() / 1000 - t;
  if (s < 90) return "ara mateix";
  if (s < 3600) return `fa ${Math.round(s / 60)} min`;
  if (s < 86400) return `fa ${Math.round(s / 3600)} h`;
  return new Date(t * 1000).toLocaleDateString("ca");
};

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
const avis = (t) => { $("avis").textContent = t || ""; };

// ---------- classes (localStorage: the teacher's own list; nothing about children) ----------
const CLAU = "mestre_classes";
const neteja = (c) => c.trim().toUpperCase().replace(/\s+/g, "").slice(0, 12);
function classes() {
  try { return JSON.parse(localStorage[CLAU] || "[]").filter((c) => c && c.codi); } catch { return []; }
}
function desaClasses(llista) { localStorage[CLAU] = JSON.stringify(llista); }
function afegeixClasse(codi, nom) {
  const ll = classes();
  const ja = ll.find((c) => c.codi === codi);
  if (ja) return ja;
  const c = { codi, nom: nom || `Classe ${codi}` };
  desaClasses([...ll, c]);
  return c;
}
const PARAULES = ["DRAC", "LLUNA", "GAT", "SOL", "BOSC", "MAR", "ESTEL", "OCELL", "NUVOL", "PEIX"];
function codiNou() {
  const ja = new Set(classes().map((c) => c.codi));
  for (;;) {
    const c = PARAULES[Math.floor(Math.random() * PARAULES.length)] + String(Math.floor(Math.random() * 90) + 10);
    if (!ja.has(c)) return c;
  }
}

let actual = null; // { codi, nom }
let informe = { alumnes: [], classe_resum: null };
let ordre = { clau: "alumne", asc: true };
let fitxaNom = null;
let tasques = [];

function pintaClasses() {
  const ul = $("llista-classes");
  ul.replaceChildren();
  for (const c of classes()) {
    const li = el("li");
    const b = el("button", null, "classe-boto");
    b.type = "button";
    b.setAttribute("aria-current", String(c.codi === actual?.codi));
    b.append(el("span", c.nom, "classe-nom"), el("span", c.codi, "classe-codi"));
    b.onclick = () => triaClasse(c.codi);
    li.append(b);
    ul.append(li);
  }
}

async function triaClasse(codi) {
  actual = classes().find((c) => c.codi === codi) || afegeixClasse(codi);
  localStorage.mestre_actual = actual.codi;
  const u = new URL(location.href);
  u.searchParams.set("classe", actual.codi);
  history.replaceState(null, "", u);
  $("nom-classe").textContent = actual.nom;
  $("codi").textContent = actual.codi;
  document.title = `${actual.nom} · Espai del mestre`;
  pintaClasses();
  tancaFitxa();
  totsAssignats = null;
  await Promise.all([carrega(), carregaAssignats(), carregaClassroom()]);
}

$("nova-classe").onclick = () => {
  $("form-nova").hidden = false;
  $("nova-classe").hidden = true;
  $("nova-codi").value = codiNou();
  $("nova-nom").focus();
};
$("cancel-nova").onclick = () => { $("form-nova").hidden = true; $("nova-classe").hidden = false; };
$("form-nova").onsubmit = (e) => {
  e.preventDefault();
  const codi = neteja($("nova-codi").value);
  if (!codi) return;
  const c = afegeixClasse(codi, $("nova-nom").value.trim());
  $("form-nova").reset();
  $("form-nova").hidden = true;
  $("nova-classe").hidden = false;
  triaClasse(c.codi);
};
$("canvia-nom").onclick = () => {
  $("form-nom").hidden = false;
  $("input-nom").value = actual.nom;
  $("input-nom").focus();
};
$("form-nom").onsubmit = (e) => {
  e.preventDefault();
  const nom = $("input-nom").value.trim();
  if (nom) {
    desaClasses(classes().map((c) => (c.codi === actual.codi ? { ...c, nom } : c)));
    actual.nom = nom;
    $("nom-classe").textContent = nom;
    pintaClasses();
  }
  $("form-nom").hidden = true;
};
$("treu-classe").onclick = () => {
  if (!confirm(`Treure «${actual.nom}» de la teva llista? Les lectures no s'esborren: pots tornar-la a afegir amb el codi ${actual.codi}.`)) return;
  const resta = classes().filter((c) => c.codi !== actual.codi);
  desaClasses(resta);
  triaClasse(resta[0]?.codi || afegeixClasse(perfil().classe).codi);
};
async function copia(text, ok) {
  try { await navigator.clipboard.writeText(text); avis(ok); } catch { avis(text); }
}
$("copia-codi").onclick = () => copia(actual.codi, `Codi ${actual.codi} copiat.`);
$("copia-enllac").onclick = () => copia(`${location.origin}/static/entrar/index.html?classe=${encodeURIComponent(actual.codi)}`,
  "Enllaç copiat: l'alumnat només haurà d'escriure el seu sobrenom.");

// ---------- tabs ----------
function mostraPanell(id) {
  for (const t of document.querySelectorAll('[role="tab"]')) {
    const si = t.dataset.panell === id;
    t.setAttribute("aria-selected", String(si));
    t.tabIndex = si ? 0 : -1;
    $(t.dataset.panell).hidden = !si;
  }
  $("p-fitxa").hidden = true;
  fitxaNom = null;
}
for (const t of document.querySelectorAll('[role="tab"]')) {
  t.onclick = () => mostraPanell(t.dataset.panell);
  t.onkeydown = (e) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const tabs = [...document.querySelectorAll('[role="tab"]')];
    const n = tabs[(tabs.indexOf(t) + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
    n.focus();
    mostraPanell(n.dataset.panell);
  };
}
const panellActiu = () => document.querySelector('[role="tab"][aria-selected="true"]')?.dataset.panell;

// ---------- class report ----------
async function carrega() {
  const codi = actual.codi;
  const q = new URLSearchParams({ classe: codi });
  const [r, rt] = await Promise.all([api(`/api/mestre/informe?${q}`), api(`/api/mestre/tasques?${q}`)]);
  if (codi !== actual.codi) return;
  if (!r.ok) { avis(r.error); return; }
  informe = r.data;
  tasques = rt.ok ? rt.data.tasques : [];
  $("n-alumnes").textContent = informe.alumnes.length || "";
  $("n-tasques").textContent = tasques.filter((t) => t.fets < t.total).length || "";
  pintaGrups();
  pintaResum();
  pintaTaula();
  pintaTasques();
  pintaClassroom();
}

function kpi(cont, valor, nom, to, ajuda) {
  const d = el("div", null, `kpi ${to || ""}`);
  d.append(el("b", valor), el("span", nom));
  if (ajuda) d.title = ajuda;
  cont.append(d);
}

function xips(cont, llista, buit) {
  cont.replaceChildren();
  if (!llista.length) { cont.append(el("span", buit, "nota")); return; }
  for (const x of llista) {
    const s = el("span", typeof x === "string" ? x : x.paraula, "xip");
    if (x.n > 1) s.append(el("small", ` ×${x.n}`));
    cont.append(s);
  }
}

function pintaResum() {
  const r = informe.classe_resum;
  const k = $("kpis");
  k.replaceChildren();
  kpi(k, `${r.actius}/${r.alumnes}`, "alumnes han llegit", "girasol");
  kpi(k, r.pagines_llegides, "pàgines llegides", "salvia");
  kpi(k, pct(r.precisio), "coincidència amb el text", "malva", "Mitjana dels alumnes que han llegit");
  kpi(k, pct(r.comprensio), "comprensió (jocs)", "salvia");
  kpi(k, num(r.ppm_global), "paraules/minut", "girasol");
  kpi(k, minuts(r.temps_s), "temps llegint", "malva");
  if (r.comprensio_literal != null || r.comprensio_inferencial != null) {
    kpi(k, `${pct(r.comprensio_literal)} · ${pct(r.comprensio_inferencial)}`, "comprensió literal · inferencial", "salvia");
  }
  pintaCurs();
  const NOMS_BANDA = { en_linia: ["En línia amb el curs", "be"], a_prop: ["A prop del referent", "suau"], per_sota: ["Per sota del referent", "alerta"] };
  const bd = $("bandes");
  bd.replaceChildren();
  if (!informe.curs) bd.append(el("span", "Tria el curs de la classe (a dalt) per comparar amb el referent.", "nota"));
  else if (!Object.keys(r.fluidesa_bandes || {}).length) bd.append(el("span", "Encara no hi ha prou lectures cronometrades.", "nota"));
  for (const [id, [text, to]] of Object.entries(NOMS_BANDA)) {
    if (r.fluidesa_bandes?.[id]) bd.append(el("span", `${text}: ${r.fluidesa_bandes[id]}`, `xip ${to}`));
  }
  const ec = $("escriptura-classe");
  ec.replaceChildren();
  const e = r.escriptura;
  if (!e) ec.append(el("p", "Quan escriguin contes a Escriure, aquí en veuràs les xifres.", "nota"));
  else {
    kpi(ec, String(e.escriptors), "alumnes han escrit", "girasol");
    kpi(ec, String(e.paraules), "paraules escrites", "salvia");
    kpi(ec, String(e.frases), "frases", "malva");
    kpi(ec, num(e.longitud_frase), "paraules per frase", "girasol", "Mitjana dels alumnes");
  }

  const at = $("atencio");
  at.replaceChildren();
  const amb = informe.alumnes.filter((a) => a.alertes.length);
  if (!amb.length) at.append(el("li", informe.alumnes.length ? "Cap alerta ara mateix. 🌟" : "Encara no hi ha alumnes.", "nota"));
  for (const a of amb.sort((x, y) => Number(!!y.intents) - Number(!!x.intents))) {
    const li = el("li");
    const b = el("button", a.alumne, "nom-enllac");
    b.type = "button";
    b.onclick = () => obreFitxa(a.alumne);
    li.append(b);
    for (const t of a.alertes) li.append(el("span", t, `xip ${a.intents ? "alerta" : "suau"}`));
    at.append(li);
  }
  xips($("dificils"), r.paraules_dificils, "Encara cap.");
  xips($("consultades"), r.mes_consultades, "Encara cap.");

  const br = $("barres");
  br.replaceChildren();
  const amb_p = informe.alumnes.filter((a) => a.precisio != null).sort((x, y) => y.precisio - x.precisio);
  if (!amb_p.length) br.append(el("p", "Quan els alumnes llegeixin, aquí veuràs com ho fa cadascú.", "nota"));
  for (const a of amb_p) {
    const fila = el("button", null, "barra-fila");
    fila.type = "button";
    fila.onclick = () => obreFitxa(a.alumne);
    const pista = el("span", null, "barra-pista");
    const ple = el("span", null, `barra-ple ${a.precisio < 0.6 ? "baix" : a.precisio < 0.85 ? "mig" : "alt"}`);
    ple.style.width = `${Math.round(a.precisio * 100)}%`;
    pista.append(ple);
    fila.append(el("span", a.alumne, "barra-nom"), pista, el("span", pct(a.precisio), "barra-valor"));
    br.append(fila);
  }
}

const COLS = [
  ["alumne", "Alumne"], ["estat", "Estat"], ["grup", "Grup"], ["pagines_llegides", "Pàgines"], ["precisio", "Coincidència"],
  ["ppm_global", "Paraules/min"], ["comprensio", "Comprensió"], ["darrera_activitat", "Darrera"],
];
const valorOrdre = (a, k) => (k === "alumne" ? norm(a.alumne) : k === "estat" ? -a.alertes.length
  : k === "grup" ? norm(a.grup || "~")
  : k === "paraules_consultades" ? a.paraules_consultades.length : a[k] ?? -1);

function filtrats() {
  const q = norm($("cerca").value);
  const f = $("filtre").value;
  const g = $("filtre-grup").value;
  return informe.alumnes.filter((a) => (!q || norm(a.alumne).includes(q)) && (!g || a.grup === g)
    && (f === "tots" || (f === "atencio" && a.alertes.length && a.intents) || (f === "sense" && !a.intents)
      || (f === "be" && !a.alertes.length) || (f === "tasques" && a.tasques_pendents)));
}
function ordenats(ll) {
  const { clau, asc } = ordre;
  return [...ll].sort((x, y) => {
    const a = valorOrdre(x, clau), b = valorOrdre(y, clau);
    return (a < b ? -1 : a > b ? 1 : 0) * (asc ? 1 : -1);
  });
}

function mesura(v) {
  const s = el("span", null, "mesura");
  if (v == null) { s.textContent = "—"; return s; }
  const b = el("span", null, "mesura-barra");
  const p = el("span", null, v < 0.6 ? "baix" : v < 0.85 ? "mig" : "alt");
  p.style.width = `${Math.round(v * 100)}%`;
  b.append(p);
  s.append(b, el("span", pct(v)));
  return s;
}

function pintaTaula() {
  const t = $("informe");
  t.replaceChildren();
  const llista = ordenats(filtrats());
  $("buit").hidden = informe.alumnes.length > 0;
  t.hidden = !informe.alumnes.length;
  const cap = t.createTHead().insertRow();
  for (const [k, nom] of COLS) {
    const th = el("th");
    th.scope = "col";
    const b = el("button", nom, "ordena");
    b.type = "button";
    if (ordre.clau === k) th.setAttribute("aria-sort", ordre.asc ? "ascending" : "descending");
    b.onclick = () => { ordre = { clau: k, asc: ordre.clau === k ? !ordre.asc : k === "alumne" }; pintaTaula(); };
    th.append(b);
    cap.append(th);
  }
  cap.append(el("th"));
  const cos = t.createTBody();
  for (const a of llista) {
    const r = cos.insertRow();
    const cel = (nom, contingut) => {
      const c = r.insertCell();
      c.dataset.etiqueta = nom;
      if (contingut instanceof Node) c.append(contingut); else c.textContent = contingut;
      return c;
    };
    const nom = el("button", a.alumne, "nom-enllac");
    nom.type = "button";
    nom.onclick = () => obreFitxa(a.alumne);
    cel("Alumne", nom);
    const est = el("span", null, "xips");
    if (!a.alertes.length) est.append(el("span", "Bé", "xip be"));
    for (const x of a.alertes) est.append(el("span", x, `xip ${a.intents ? "alerta" : "suau"}`));
    if (!a.a_la_llista) est.append(el("span", "Fora de llista", "xip suau"));
    cel("Estat", est);
    const sel = el("select", null, "tria-grup");
    sel.setAttribute("aria-label", `Grup de ${a.alumne}`);
    sel.add(new Option("—", ""));
    for (const g of informe.grups || []) sel.add(new Option(g, g, false, g === a.grup));
    sel.disabled = !(informe.grups || []).length;
    sel.onchange = () => posaGrup(a.alumne, sel.value);
    cel("Grup", sel);
    cel("Pàgines", String(a.pagines_llegides));
    cel("Coincidència", mesura(a.precisio));
    cel("Paraules/min", num(a.ppm_global));
    cel("Comprensió", pct(a.comprensio));
    cel("Darrera", fa(a.darrera_activitat));
    const acc = r.insertCell();
    acc.className = "no-imprimir";
    if (a.a_la_llista) {
      const x = el("button", "Treu", "boto-text petit");
      x.type = "button";
      x.title = `Treu ${a.alumne} de la llista de la classe`;
      x.onclick = () => treuAlumne(a.alumne);
      acc.append(x);
    } else if (a.intents) {
      const x = el("button", "Afegeix", "boto-text petit");
      x.type = "button";
      x.onclick = () => posaLlista([...(llistaActual()), a.alumne]);
      acc.append(x);
    }
  }
}

const llistaActual = () => informe.alumnes.filter((a) => a.a_la_llista).map((a) => a.alumne);
async function posaLlista(noms) {
  const r = await api("/api/mestre/llista", { json: { classe: actual.codi, alumnes: noms } });
  if (!r.ok) { avis(r.error); return; }
  await carrega();
}
async function treuAlumne(nom) {
  if (!confirm(`Treure ${nom} de la llista? Si ja ha llegit, les lectures es mantenen.`)) return;
  await posaLlista(llistaActual().filter((n) => n !== nom));
}
$("form-afegeix").onsubmit = async (e) => {
  e.preventDefault();
  const nous = $("nous").value.split(/[,;\n]/).map((s) => s.trim()).filter(Boolean);
  if (!nous.length) return;
  await posaLlista([...llistaActual(), ...nous]);
  $("nous").value = "";
  avis(nous.length === 1 ? `${nous[0]} afegit a la classe.` : `${nous.length} alumnes afegits a la classe.`);
};
$("cerca").oninput = pintaTaula;
$("filtre").onchange = pintaTaula;
$("filtre-grup").onchange = pintaTaula;

// ---------- groups (names and members on the server, in memory) ----------
const membres = () => Object.fromEntries(informe.alumnes.filter((a) => a.grup).map((a) => [a.alumne, a.grup]));
async function desaGrups(grups, alumnes) {
  const r = await api("/api/mestre/grups", { json: { classe: actual.codi, grups, alumnes } });
  if (!r.ok) { avis(r.error); return false; }
  await carrega();
  return true;
}
function posaGrup(nom, grup) {
  const m = membres();
  if (grup) m[nom] = grup; else delete m[nom];
  desaGrups(informe.grups, m);
}
function pintaGrups() {
  const gs = informe.grups || [];
  const cont = $("grups");
  cont.replaceChildren();
  if (!gs.length) cont.append(el("span", "Encara no hi ha grups.", "nota"));
  for (const g of gs) {
    const n = informe.alumnes.filter((a) => a.grup === g).length;
    const x = el("span", null, "xip grup");
    const b = el("button", "×", "treu-xip");
    b.type = "button";
    b.title = `Esborra el grup ${g}`;
    b.setAttribute("aria-label", `Esborra el grup ${g}`);
    b.onclick = () => {
      if (!confirm(`Esborrar el grup «${g}»? Els infants queden sense grup; les tasques del grup es mantenen.`)) return;
      const m = membres();
      for (const k of Object.keys(m)) if (m[k] === g) delete m[k];
      desaGrups(gs.filter((x) => x !== g), m);
    };
    x.append(el("b", g), el("small", ` ${n} ${n === 1 ? "infant" : "infants"} `), b);
    cont.append(x);
  }
  for (const id of ["filtre-grup", "tasca-grup"]) {
    const sel = $(id);
    const abans = sel.value;
    while (sel.options.length > 1) sel.remove(1);
    for (const g of gs) sel.add(new Option(`Grup ${g}`, g));
    sel.value = [...sel.options].some((o) => o.value === abans) ? abans : "";
  }
}
$("form-grup").onsubmit = async (e) => {
  e.preventDefault();
  const g = $("nou-grup").value.trim();
  if (!g) return;
  if ((informe.grups || []).length >= 8) { avis("Com a molt 8 grups per classe."); return; }
  if (await desaGrups([...(informe.grups || []), g], membres())) $("nou-grup").value = "";
};
// groups by how each child reads (classic reading levels: on their own, with support, needs an easier text)
const GRUPS_NIVELL = { autonom: "Llegeixen sols", amb_suport: "Amb suport", massa_dificil: "Textos més fàcils" };
$("suggereix-grups").onclick = async () => {
  const proposta = {};
  for (const a of informe.alumnes) if (a.nivell_precisio && GRUPS_NIVELL[a.nivell_precisio.id]) proposta[a.alumne] = GRUPS_NIVELL[a.nivell_precisio.id];
  const n = Object.keys(proposta).length;
  if (!n) { avis("Encara no hi ha prou lectures per proposar grups."); return; }
  const usats = Object.values(GRUPS_NIVELL).filter((g) => Object.values(proposta).includes(g));
  const resum = usats.map((g) => `${g}: ${Object.keys(proposta).filter((k) => proposta[k] === g).join(", ")}`).join("\n");
  if (!confirm(`Proposta segons la coincidència amb el text:\n\n${resum}\n\nEls que encara no han llegit queden sense grup. L'apliquem?`)) return;
  const grups = [...new Set([...(informe.grups || []).filter((g) => !usats.includes(g)), ...usats])].slice(0, 8);
  if (await desaGrups(grups, { ...membres(), ...proposta })) avis(`${n} infants agrupats per nivell. Pots canviar qualsevol grup a la taula.`);
};

// ---------- CSV ----------
// One quoted cell; text starting with = + - @ tab or CR gets a leading ' so a spreadsheet never runs it as a formula
const celaCsv = (v) => {
  const t = typeof v === "string" && /^[=+\-@\t\r]/.test(v) ? `'${v}` : String(v);
  return `"${t.replaceAll('"', '""')}"`;
};
$("csv").onclick = () => {
  const cap = ["Alumne", "Grup", "Tasques pendents", "A la llista", "Alertes", "Frases llegides", "Pàgines llegides", "Intents", "Coincidència %",
    "Paraules/minut", "Comprensió %", "Temps (s)", "Paraules consultades", "On s'encalla"];
  const files = informe.alumnes.map((a) => [a.alumne, a.grup || "", a.tasques_pendents, a.a_la_llista ? "sí" : "no", a.alertes.join(" / "),
    a.frases_llegides, a.pagines_llegides, a.intents, a.precisio == null ? "" : Math.round(a.precisio * 100),
    a.ppm_global ?? "", a.comprensio == null ? "" : Math.round(a.comprensio * 100), a.temps_s,
    a.paraules_consultades.join(" "), a.encallades.join(" ")]);
  const csv = [cap, ...files].map((f) => f.map(celaCsv).join(";")).join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" }));
  a.download = `saltacontes-${actual.codi}-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

// ---------- one child's file ----------
const CRITERIS = [["fluidesa", "Fluïdesa lectora"], ["comprensio", "Comprensió"], ["vocabulari", "Vocabulari"],
  ["autonomia", "Autonomia i ganes"]];
const NIVELLS = [["NA", "No assolit"], ["AS", "Satisfactori"], ["AN", "Notable"], ["AE", "Excel·lent"]];

function grafic(evolucio) {
  const cont = $("grafic");
  cont.replaceChildren();
  const punts = evolucio.map((e, i) => ({ i, v: e.precisio })).filter((p) => p.v != null);
  if (punts.length < 2) { cont.append(el("p", "Calen almenys dues lectures per veure l'evolució.", "nota")); return; }
  const W = 520, H = 190, ml = 40, mr = 12, mt = 12, mb = 26;
  const NS = "http://www.w3.org/2000/svg";
  const s = (tag, at) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); return e; };
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `Coincidència a les darreres ${punts.length} lectures: de ${pct(punts[0].v)} a ${pct(punts.at(-1).v)}` });
  const x = (i) => ml + (i / Math.max(1, evolucio.length - 1)) * (W - ml - mr);
  const y = (v) => mt + (1 - v) * (H - mt - mb);
  for (const v of [0, 0.5, 0.75, 1]) {
    svg.append(s("line", { x1: ml, x2: W - mr, y1: y(v), y2: y(v), class: v === 0 ? "eix" : "guia" }));
    const t = s("text", { x: ml - 6, y: y(v) + 4, "text-anchor": "end", class: "eix-text" });
    t.textContent = `${v * 100}%`;
    svg.append(t);
  }
  const tx = s("text", { x: (W + ml) / 2, y: H - 4, "text-anchor": "middle", class: "eix-text" });
  tx.textContent = "lectures, de la més antiga a la més recent";
  svg.append(tx);
  const d = punts.map((p, k) => `${k ? "L" : "M"}${x(p.i).toFixed(1)} ${y(p.v).toFixed(1)}`).join(" ");
  svg.append(s("path", { d: `${d} L${x(punts.at(-1).i)} ${y(0)} L${x(punts[0].i)} ${y(0)} Z`, class: "area" }));
  svg.append(s("path", { d, class: "linia" }));
  for (const p of punts) {
    const c = s("circle", { cx: x(p.i), cy: y(p.v), r: 3.5, class: "punt" });
    const t = s("title");
    t.textContent = `Lectura ${p.i + 1}: ${pct(p.v)}`;
    c.append(t);
    svg.append(c);
  }
  cont.append(svg);
}

function pintaFitxa(a) {
  $("fitxa-inicial").textContent = a.alumne.slice(0, 1).toUpperCase();
  $("fitxa-nom").textContent = a.alumne;
  $("fitxa-sub").textContent = `${actual.nom}${a.grup ? ` · grup ${a.grup}` : ""} · darrera activitat: ${fa(a.darrera_activitat)}`;
  $("fitxa-tasques-caixa").hidden = !a.tasques.length;
  $("fitxa-tasques").replaceChildren(...a.tasques.map((t) => {
    const li = el("li");
    li.append(el("strong", t.titol), el("span", t.data ? `per al ${diaCurt(t.data)}` : "sense data", "nota"),
      el("span", `${t.pagines_llegides}/${t.pagines} pàg.`, "nota"), xipEstat(t));
    return li;
  }));
  const al = $("fitxa-alertes");
  al.replaceChildren();
  if (!a.alertes.length) al.append(el("span", "Sense alertes", "xip be"));
  for (const t of a.alertes) al.append(el("span", t, `xip ${a.intents ? "alerta" : "suau"}`));

  const k = $("fitxa-kpis");
  k.replaceChildren();
  kpi(k, String(a.pagines_llegides), "pàgines llegides", "girasol");
  kpi(k, `${a.frases_llegides}`, `frases llegides (${a.intents} intents)`, "salvia");
  kpi(k, pct(a.precisio), "coincidència amb el text", "malva",
    `Directes: ${a.paraules_encertades - a.paraules_aproximades} · aproximades: ${a.paraules_aproximades}`);
  kpi(k, num(a.ppm_global), "paraules/minut", "girasol");
  kpi(k, pct(a.comprensio), a.respostes ? `comprensió (${a.encerts_comprensio}/${a.respostes} preguntes)` : "comprensió", "salvia");
  kpi(k, String(a.pistes), "ajudes en la seva llengua", "malva");
  kpi(k, String(a.avancos_assistits), "avanços amb ajuda", "girasol", "No compten com a frases llegides");
  kpi(k, minuts(a.temps_s), "temps llegint", "salvia");
  if (a.nivell_precisio) kpi(k, a.nivell_precisio.text, "nivell de lectura (precisió)", "malva", "≥ 97 % llegeix sol · 90-96 % amb suport · < 90 % text massa difícil");
  if (a.fluidesa_banda) kpi(k, a.fluidesa_banda.text, `referent ${a.fluidesa_banda.curs}: ${a.fluidesa_banda.referent} p/min`, a.fluidesa_banda.id === "per_sota" ? "alerta" : "girasol", "Referent orientatiu de final de curs (XTEC)");
  if (a.creixement_setmanal != null) kpi(k, `${a.creixement_setmanal > 0 ? "+" : ""}${num(a.creixement_setmanal)}`, "paraules/min per setmana", "salvia", "Pendent de les lectures al llarg dels dies");
  if (a.respostes) kpi(k, `${pct(a.comprensio_tipus?.literal)} · ${pct(a.comprensio_tipus?.inferencia)}`, "comprensió literal · inferencial", "malva");
  const es = a.escriptura;
  $("fitxa-escriptura-caixa").hidden = !es;
  if (es) {
    const ke = $("fitxa-escriptura");
    ke.replaceChildren();
    kpi(ke, String(es.paraules), `paraules en ${es.pagines} ${es.pagines === 1 ? "pàgina" : "pàgines"}`, "girasol");
    kpi(ke, String(es.frases), "frases", "salvia");
    kpi(ke, num(es.longitud_frase), "paraules per frase", "malva");
    kpi(ke, pct(es.varietat), "varietat de vocabulari", "girasol", "Paraules diferents sobre paraules escrites, per pàgina");
    kpi(ke, String(es.connectors), "connectors (i, després…)", "salvia");
    kpi(ke, pct(es.frases_animades), "frases que s'han pogut animar", "malva", "Aproximació a si la frase s'entén: qui fa què");
  }

  $("fitxa-recomanacio").textContent = a.recomanacio;
  const tnd = a.tendencia;
  $("fitxa-tendencia").textContent = !tnd ? "" : tnd.canvi > 0.04
    ? `Millora: de ${pct(tnd.abans)} a ${pct(tnd.ara)} entre la primera i la segona meitat de les lectures.`
    : tnd.canvi < -0.04 ? `Baixa una mica: de ${pct(tnd.abans)} a ${pct(tnd.ara)}. Potser els contes són més difícils?`
      : `Estable al voltant de ${pct(tnd.ara)}.`;
  grafic(a.evolucio);
  xips($("fitxa-encallades"), a.encallades_freq, "Cap paraula de moment.");
  xips($("fitxa-consultades"), a.paraules_consultades, "No n'ha consultat cap.");
  // reading observations from the pronunciation practice (#152): educational, never a diagnosis
  const obs = a.observacions;
  $("fitxa-observacions").hidden = !obs;
  if (obs) {
    const ll = (v) => (v && v.length ? v.join(", ") : "—");
    $("fitxa-obs").replaceChildren(...[
      `Possibles substitucions: ${obs.possibles_substitucions} · Possibles omissions: ${obs.possibles_omissions} · Paraules incompletes: ${obs.paraules_incompletes}`,
      `Autocorreccions: ${obs.autocorreccions} · Paraules a practicar: ${ll(obs.paraules_a_practicar)}`,
      `Corregides després d'escoltar: ${ll(obs.corregides_despres_escoltar)}`,
      `Reconeixements incerts: ${obs.reconeixements_incerts} · Avanços amb ajuda: ${obs.avancos_assistits}`,
    ].map((t) => el("li", t)));
  }

  const t = $("fitxa-contes");
  t.replaceChildren();
  if (!a.contes.length) {
    t.createTBody().insertRow().insertCell().textContent = "Encara no ha llegit cap conte.";
  } else {
    const cap = t.createTHead().insertRow();
    for (const n of ["Conte", "Pàgines", "Intents", "Coincidència"]) cap.append(el("th", n));
    const cos = t.createTBody();
    for (const c of a.contes) {
      const r = cos.insertRow();
      const td = r.insertCell();
      td.dataset.etiqueta = "Conte";
      const img = document.createElement("img");
      img.className = "conte-mini";
      img.src = `/static/comu/portades/${c.id}.webp`;
      img.alt = "";
      img.loading = "lazy";
      td.append(img, el("span", c.titol));
      td.className = "conte-cel";
      const pag = r.insertCell();
      pag.dataset.etiqueta = "Pàgines";
      pag.textContent = `${c.pagines_llegides} de ${c.pagines}`;
      const it = r.insertCell();
      it.dataset.etiqueta = "Intents";
      it.textContent = String(c.intents);
      const pr = r.insertCell();
      pr.dataset.etiqueta = "Coincidència";
      pr.append(mesura(c.precisio));
    }
  }

  const cr = $("criteris");
  cr.replaceChildren();
  for (const [clau, nom] of CRITERIS) {
    const fs = el("fieldset", null, "criteri");
    fs.append(el("legend", nom));
    const grup = el("div", null, "segments");
    for (const [n, desc] of NIVELLS) {
      const lab = el("label", null, `segment n-${n}`);
      lab.title = desc;
      const r = el("input");
      r.type = "radio";
      r.name = `c-${clau}`;
      r.value = n;
      r.checked = a.valoracio.criteris[clau] === n;
      lab.append(r, el("span", n));
      grup.append(lab);
    }
    fs.append(grup);
    cr.append(fs);
  }
  $("nota-mestre").value = a.valoracio.nota || "";
  $("valoracio-estat").textContent = "";
}

async function obreFitxa(nom) {
  const r = await api(`/api/mestre/alumne?${new URLSearchParams({ alumne: nom, classe: actual.codi })}`);
  if (!r.ok) { avis(r.error); return; }
  fitxaNom = nom;
  for (const p of ["p-resum", "p-tasques", "p-alumnes", "p-contes", "p-classroom"]) $(p).hidden = true;
  $("p-fitxa").hidden = false;
  pintaFitxa(r.data);
  const ll = ordenats(filtrats()).map((a) => a.alumne);
  const i = ll.indexOf(nom);
  $("anterior").disabled = i <= 0;
  $("seguent").disabled = i < 0 || i >= ll.length - 1;
  $("anterior").onclick = () => obreFitxa(ll[i - 1]);
  $("seguent").onclick = () => obreFitxa(ll[i + 1]);
  window.scrollTo({ top: 0, behavior: "smooth" });
}
function tancaFitxa() {
  if (!$("p-fitxa").hidden) mostraPanell(panellActiu() || "p-resum");
}
$("torna").onclick = tancaFitxa;
$("imprimeix-fitxa").onclick = () => window.print();
$("form-valoracio").onsubmit = async (e) => {
  e.preventDefault();
  const criteris = {};
  for (const [clau] of CRITERIS) {
    const v = document.querySelector(`input[name="c-${clau}"]:checked`);
    if (v) criteris[clau] = v.value;
  }
  const r = await api("/api/mestre/valoracio", { json: { classe: actual.codi, alumne: fitxaNom, criteris,
    nota: $("nota-mestre").value } });
  $("valoracio-estat").textContent = r.ok ? `Desat ${new Date().toLocaleTimeString("ca", { hour: "2-digit", minute: "2-digit" })}.` : r.error;
};

// ---------- assigned tales ----------
let totsContes = null;
let totsAssignats = null;
let modesAssignats = {}; // tale id -> "veu" | "lliure" (the teacher's reading mode)
let assignatsSeq = 0;

function textAssignats(n) {
  if (!n) return "Cap conte assignat a aquesta classe.";
  return n === 1 ? "1 conte assignat a aquesta classe." : `${n} contes assignats a aquesta classe.`;
}

function pintaContes() {
  const ul = $("llista-contes");
  ul.replaceChildren();
  const marcats = new Set(totsAssignats || []);
  const q = norm($("cerca-contes").value);
  const nivell = $("nivell-contes").value;
  const nomes = $("nomes-assignats").checked;
  const base = (totsContes || []).filter((c) => (!q || norm(`${c.titol} ${c.autor || ""} ${c.nivell_etiqueta || ""}`).includes(q))
    && (!nivell || c.nivell_etiqueta === nivell) && (!nomes || marcats.has(c.id)));
  base.sort((a, b) => Number(marcats.has(b.id)) - Number(marcats.has(a.id)));
  const frag = document.createDocumentFragment();
  for (const c of base.slice(0, 120)) {
    const li = el("li", null, "conte-fila");
    const lab = el("label", null, "conte-opcio");
    const chk = el("input");
    chk.type = "checkbox";
    chk.value = c.id;
    chk.checked = marcats.has(c.id);
    chk.onchange = () => canviaAssignat(c.id, chk);
    const img = document.createElement("img");
    img.className = "conte-mini";
    img.src = c.portada || `/static/comu/portades/${c.id}.webp`;
    img.alt = "";
    img.loading = "lazy";
    const info = el("span", null, "conte-info");
    const meta = el("span", null, "conte-meta");
    meta.append(el("span", c.nivell_etiqueta || `Nivell ${c.nivell}`, "etiqueta"), el("span", `${c.pagines} pàg.`));
    info.append(el("strong", c.titol), meta);
    lab.append(chk, img, info);
    li.append(lab);
    if (marcats.has(c.id)) li.append(triaMode(c));
    frag.append(li);
  }
  ul.append(frag);
  if (base.length > 120) ul.append(el("li", `I ${base.length - 120} més: afina la cerca.`, "nota"));
  $("assignats-estat").textContent = textAssignats(marcats.size);
  $("n-contes").textContent = marcats.size || "";
}

// the teacher's reading mode for one assigned tale: the library opens it this way whatever the child's toggle says
const MODES = [["veu", "🎤 En veu alta", "Paraula per paraula, amb el micròfon"], ["lliure", "📖 Al meu aire", "Lectura lliure, sense micròfon"]];
function triaMode(c) {
  const grup = el("div", null, "conte-mode");
  grup.setAttribute("role", "radiogroup");
  grup.setAttribute("aria-label", `Com es llegeix «${c.titol}»`);
  for (const [valor, text, ajuda] of MODES) {
    const lab = el("label", null, "conte-mode-opcio");
    lab.title = ajuda;
    const r = el("input");
    r.type = "radio";
    r.name = `mode-${c.id}`;
    r.value = valor;
    r.checked = (modesAssignats[c.id] || "veu") === valor;
    r.onchange = () => { if (r.checked) desaAssignats(); };
    lab.append(r, el("span", text));
    grup.append(lab);
  }
  return grup;
}

async function canviaAssignat(id, chk) {
  const abans = [...totsAssignats];
  totsAssignats = chk.checked ? [...new Set([...totsAssignats, id])] : totsAssignats.filter((x) => x !== id);
  const li = chk.closest("li");
  const posaMode = (si) => {
    li.querySelector(".conte-mode")?.remove();
    if (si) li.append(triaMode((totsContes || []).find((c) => c.id === id) || { id, titol: id }));
  };
  posaMode(chk.checked); // in place, so the focus stays on the checkbox
  await desaAssignats(() => { chk.checked = !chk.checked; totsAssignats = abans; posaMode(chk.checked); });
}

/** Send the assigned tales with each one's mode (new contract form); `desfes` undoes the local change on error. */
async function desaAssignats(desfes) {
  const llista = document.querySelectorAll(".conte-mode input:checked");
  for (const r of llista) modesAssignats[r.name.slice(5)] = r.value;
  const seg = totsAssignats;
  const seq = ++assignatsSeq;
  const contes = seg.map((id) => ({ id, mode: modesAssignats[id] || "veu" }));
  const r = await api("/api/mestre/assignats", { json: { classe: actual.codi, contes } });
  if (seq !== assignatsSeq) return false;
  if (!r.ok) { desfes?.(); $("assignats-estat").textContent = r.error; return false; }
  totsAssignats = r.data?.contes || seg;
  modesAssignats = { ...modesAssignats, ...(r.data?.modes || {}) };
  pintaTriaConte();
  $("n-contes").textContent = totsAssignats.length || "";
  $("assignats-estat").textContent = `Desat · ${textAssignats(totsAssignats.length)}`;
  pintaClassroom();
  return true;
}

async function carregaAssignats() {
  const codi = actual.codi;
  const [rc, ra] = await Promise.all([
    totsContes ? Promise.resolve({ ok: true, data: { contes: totsContes } }) : api("/api/llegir/contes"),
    api(`/api/mestre/assignats?${new URLSearchParams({ classe: codi })}`),
  ]);
  if (codi !== actual.codi) return;
  if (!rc.ok) { $("assignats-estat").textContent = rc.error; return; }
  if (!totsContes) {
    totsContes = rc.data?.contes || [];
    const nivells = [...new Set(totsContes.map((c) => c.nivell_etiqueta).filter(Boolean))].sort();
    for (const n of nivells) $("nivell-contes").add(new Option(n, n));
  }
  if (!ra.ok) { $("assignats-estat").textContent = ra.error; return; }
  totsAssignats = ra.data?.contes || [];
  modesAssignats = ra.data?.modes || {};
  pintaContes();
  pintaTriaConte();
  pintaClassroom();
}
$("cerca-contes").oninput = pintaContes;
$("nivell-contes").onchange = pintaContes;
$("nomes-assignats").onchange = pintaContes;

// ---------- Google Classroom ----------
// Share links only (comu/classroom.js): the class library as material, the class code as an announcement, a
// class-level summary (no child named) and a reading plan: assigned tales grouped by level, one a week, one assignment
// each, plus a per-level library. Only links, the class code and class totals leave Saltacontes.
const dataCurta = (d) => d.toLocaleDateString("ca", { day: "numeric", month: "long" });
const BOTO_CR = "boto-contorn boto-petit";

function textResum() {
  const r = informe?.classe_resum;
  if (!r || !r.actius) return null;
  const dificils = (r.paraules_dificils || []).slice(0, 5).map((x) => x.paraula);
  return [`Aquesta setmana a Saltacontes, ${r.actius === 1 ? "1 lector ha" : `${r.actius} lectors han`} llegit`
    + ` ${r.pagines_llegides} pàgines durant ${minuts(r.temps_s)}`
    + (r.paraules_consultades ? ` i han consultat ${r.paraules_consultades} paraules a la seva llengua.` : "."),
  dificils.length ? `Paraules per practicar junts: ${dificils.join(", ")}.` : "", "Molt bona feina, lectors!"]
    .filter(Boolean).join(" ");
}

function pintaClassroom() {
  if (!actual) return;
  const classe = actual.codi;
  const biblio = enllacSaltacontes("/static/llegir/biblioteca.html", { classe });
  const botons = [
    botoClassroom({ url: biblio, titol: "Biblioteca de Saltacontes", tipus: "material",
      text: `Els contes de la nostra classe. Codi de classe: ${classe}` }, "📚 Comparteix la biblioteca", BOTO_CR),
    botoClassroom({ url: enllacSaltacontes("/static/entrar/index.html", { classe }), titol: "Entrem a Saltacontes",
      tipus: "announcement", text: `Obre l'enllaç, escriu el teu nom i entra a la classe ${classe}.` },
    "📣 Anuncia el codi de classe", BOTO_CR)];
  const resum = textResum();
  if (resum) {
    botons.push(botoClassroom({ url: biblio, titol: "Com hem llegit aquesta setmana", tipus: "announcement", text: resum },
      "📝 Publica el resum de la classe", BOTO_CR));
  }
  $("classroom-classe").replaceChildren(...botons);

  const inici = $("pla-inici").value ? new Date(`${$("pla-inici").value}T12:00`) : null;
  const perId = new Map((totsContes || []).map((c) => [c.id, c]));
  const grups = new Map(); // level label -> tales, in the teacher's order
  for (const id of totsAssignats || []) {
    const c = perId.get(id);
    if (!c) continue;
    const g = c.nivell_etiqueta || `Nivell ${c.nivell}`;
    if (!grups.has(g)) grups.set(g, []);
    grups.get(g).push(c);
  }
  const caixa = $("classroom-contes");
  caixa.replaceChildren();
  for (const [grup, contes] of grups) {
    const cap = el("div", null, "fila classroom-grup");
    cap.append(el("h4", `Grup ${grup}`), botoClassroom({
      url: enllacSaltacontes("/static/llegir/biblioteca.html", { classe, nivell: String(contes[0].nivell) }),
      titol: `Biblioteca del grup ${grup}`, tipus: "material",
      text: `Contes del teu nivell (${grup}) a Saltacontes. Codi de classe: ${classe}` }, "📚 Biblioteca del grup", BOTO_CR));
    const ul = el("ul", null, "classroom-contes");
    contes.forEach((c, n) => {
      const dia = inici ? new Date(inici.getTime() + n * 7 * 864e5) : null;
      const li = el("li");
      li.append(el("strong", `Setmana ${n + 1}: ${c.titol}`), el("span", dia ? `setmana del ${dataCurta(dia)}` : "", "nota"),
        botoClassroom({
          url: enllacSaltacontes("/static/llegir/index.html", { conte: c.id, classe }),
          titol: `Setmana ${n + 1} · Llegim: ${c.titol}`, tipus: "assignment",
          text: `Llegeix «${c.titol}» en veu alta a Saltacontes${dia ? ` durant la setmana del ${dataCurta(dia)}` : ""}.`
            + " Després fes-ne els jocs i parla amb el seu personatge. Quan acabis, prem «Lliura a Classroom»." },
        "🎓 Crea la tasca", BOTO_CR));
      if (classroom?.connectat && classroom.vincle) {
        const b = el("button", "⚡ Publica ara", "boto boto-petit");
        b.type = "button";
        b.title = `Publica-la directament a «${classroom.vincle.nom}»`;
        b.onclick = () => publicaTasca(c, `Setmana ${n + 1}`, b);
        li.append(b);
      }
      ul.append(li);
    });
    caixa.append(cap, ul);
  }
  $("classroom-buit").hidden = grups.size > 0;
}
// the reading plan starts next Monday unless the teacher picks a date
const dilluns = new Date();
dilluns.setDate(dilluns.getDate() + ((8 - dilluns.getDay()) % 7 || 7));
$("pla-inici").value = [dilluns.getFullYear(), dilluns.getMonth() + 1, dilluns.getDate()].map((x) => String(x).padStart(2, "0")).join("-");
$("pla-inici").onchange = pintaClassroom;

// ---------- course of the class (orientative XTEC benchmarks) ----------
let cursos = null;
async function pintaCurs() {
  if (!cursos) {
    const r = await api("/api/mestre/curs");
    if (!r.ok) return;
    cursos = r.data;
    for (const c of cursos.cursos) $("curs").add(new Option(`${c} de primària`, c));
  }
  $("curs").value = informe.curs || "";
  $("barem").textContent = informe.barem
    ? `Referent orientatiu a final de ${informe.barem.curs}: ${informe.barem.ppm} paraules correctes per minut (${informe.barem.font}).` : "";
}
$("curs").onchange = async () => {
  const r = await api("/api/mestre/curs", { json: { classe: actual.codi, curs: $("curs").value } });
  if (!r.ok) { avis(r.error); return; }
  await carrega();
};

// ---------- Google Classroom: signed-in link (#181) ----------
// The teacher signs in with Google (server-side OAuth: the browser never sees a token), links this class to a course,
// publishes assigned tales as assignments and sends the follow-up report as a teacher-only draft.
let classroom = null;
async function carregaClassroom() {
  const r = await api(`/api/classroom/estat?${new URLSearchParams({ classe: actual.codi })}`);
  classroom = r.ok ? r.data : null;
  pintaClassroomApi();
}

const DATA = (t) => new Date(t * 1000).toLocaleString("ca", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

async function pintaClassroomApi() {
  const c = classroom;
  $("cr-api").hidden = !c;
  if (!c) return;
  const cx = $("cr-connexio");
  cx.replaceChildren();
  if (!c.configurat) {
    cx.append(el("span", "Aquesta instal·lació encara no té connexió amb Google (falta el client de Google Cloud a la configuració). Mentrestant, fes servir els botons de sota.", "nota"));
  } else if (!c.connectat) {
    const a = el("a", "🔗 Connecta amb Google Classroom", "boto boto-petit");
    a.href = `/api/classroom/connecta?${new URLSearchParams({ classe: actual.codi })}`;
    cx.append(a);
    if (c.proveidor === "mock") cx.append(el("span", "Mode de prova: un Classroom de mostra, sense Google.", "nota"));
  } else {
    cx.append(el("span", `Connectat${c.nom ? ` com a ${c.nom}` : ""}${c.proveidor === "mock" ? " (Classroom de prova)" : ""}.`, "nota"));
    const b = el("button", "Desconnecta", "boto-text");
    b.type = "button";
    b.onclick = async () => { await api("/api/classroom/desconnecta", { json: {} }); carregaClassroom(); };
    cx.append(b);
  }
  $("cr-vincle").hidden = !c.connectat;
  $("tasca-cr-caixa").hidden = !(c.connectat && c.vincle);
  pintaTasques();
  $("cr-accions").hidden = !(c.connectat && c.vincle);
  if (c.connectat) {
    const r = await api("/api/classroom/cursos");
    const sel = $("cr-cursos");
    sel.replaceChildren();
    if (!r.ok) { $("cr-estat").textContent = r.error; return; }
    for (const k of r.data.cursos) sel.add(new Option(k.seccio ? `${k.nom} · ${k.seccio}` : k.nom, k.id));
    if (c.vincle) sel.value = c.vincle.curs_id;
    $("cr-vincula").textContent = c.vincle ? "Canvia el vincle" : "Vincula";
  }
  $("cr-estat").textContent = c.vincle ? `Vinculada a «${c.vincle.nom}».` : "";
  $("cr-historial").replaceChildren(...(c.historial || []).map((h) => {
    const li = el("li", `${h.tipus === "informe" ? "📊" : "📖"} ${h.titol} · ${h.estat === "DRAFT" ? "esborrany (només docents)" : "publicada"} · ${DATA(h.t)} `);
    if (h.url) {
      const a = el("a", "Obre a Classroom");
      a.href = h.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      li.append(a);
    }
    return li;
  }));
  pintaClassroom();
}

$("cr-vincula").onclick = async () => {
  const r = await api("/api/classroom/vincula", { json: { classe: actual.codi, curs_id: $("cr-cursos").value } });
  $("cr-estat").textContent = r.ok ? "" : r.error;
  if (r.ok) carregaClassroom();
};
$("cr-informe").onclick = async () => {
  $("cr-informe").disabled = true;
  const r = await api("/api/classroom/informe", { json: { classe: actual.codi } });
  $("cr-informe").disabled = false;
  if (!r.ok) { $("cr-estat").textContent = r.error; return; }
  avis("Informe enviat a Classroom com a esborrany: només el veuen els docents.");
  carregaClassroom();
};
async function publicaTasca(c, titol, boto) {
  boto.disabled = true;
  const r = await api("/api/classroom/tasca", { json: { classe: actual.codi, conte: c.id, titol } });
  boto.disabled = false;
  if (!r.ok) { avis(r.error); return; }
  avis(`«${c.titol}» publicat a Classroom com a tasca.`);
  carregaClassroom();
}

// ---------- homework (Tasques) ----------
// A tale for the whole class or one group, with a due date; done = every page read. Published to Classroom with its
// due date when the class is linked (#181), or shared with Classroom's own share link otherwise (#167).
const diaCurt = (d) => new Date(`${d}T12:00`).toLocaleDateString("ca", { weekday: "short", day: "numeric", month: "short" });
const diaLlarg = (d) => new Date(`${d}T12:00`).toLocaleDateString("ca", { weekday: "long", day: "numeric", month: "long" });
const ESTATS = { fet: ["Fet", "be"], en_curs: ["En curs", "mig"], pendent: ["Pendent", "suau"] };
function xipEstat(x) {
  const [nom, cls] = x.endarrerida ? ["Endarrerida", "alerta"] : ESTATS[x.estat];
  return el("span", nom, `xip ${cls}`);
}
function divendres() {
  const d = new Date();
  d.setDate(d.getDate() + ((12 - d.getDay()) % 7 || 7));
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((x) => String(x).padStart(2, "0")).join("-");
}

function pintaTriaConte() {
  const sel = $("tasca-conte");
  const abans = sel.value;
  sel.replaceChildren();
  const perId = new Map((totsContes || []).map((c) => [c.id, c]));
  const assig = (totsAssignats || []).map((id) => perId.get(id)).filter(Boolean);
  const g1 = document.createElement("optgroup");
  g1.label = "Contes assignats";
  for (const c of assig) g1.append(new Option(`${c.titol} (${c.nivell_etiqueta || c.nivell})`, c.id));
  const g2 = document.createElement("optgroup");
  g2.label = "Tota la biblioteca";
  const resta = (totsContes || []).filter((c) => !(totsAssignats || []).includes(c.id))
    .sort((a, b) => a.titol.localeCompare(b.titol, "ca"));
  for (const c of resta) g2.append(new Option(`${c.titol} (${c.nivell_etiqueta || c.nivell})`, c.id));
  if (assig.length) sel.append(g1);
  sel.append(g2);
  if ([...sel.options].some((o) => o.value === abans)) sel.value = abans;
}

function botoEnllac(text, href) {
  const a = el("a", text, "boto-contorn boto-petit");
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function targetaTasca(t) {
  const art = el("article", null, `targeta tasca${t.vencuda && t.fets < t.total ? " vencuda" : ""}`);
  const cap = el("div", null, "tasca-cap");
  const img = document.createElement("img");
  img.className = "conte-mini";
  img.src = `/static/comu/portades/${t.conte}.webp`;
  img.alt = "";
  img.loading = "lazy";
  const tit = el("div", null, "tasca-titol");
  const meta = el("div", null, "xips");
  meta.append(el("span", t.grup ? `Grup ${t.grup}` : "Tota la classe", "xip"),
    el("span", t.data ? `📅 ${diaCurt(t.data)}` : "Sense data", `xip ${t.vencuda && t.fets < t.total ? "alerta" : ""}`));
  if (t.classroom) meta.append(el("span", "🎓 A Classroom", "xip be"));
  tit.append(el("h3", t.titol), meta);
  if (t.nota) tit.append(el("p", `«${t.nota}»`, "nota"));
  const prog = el("div", null, "tasca-progres");
  const pista = el("span", null, "barra-pista");
  const ple = el("span", null, `barra-ple ${t.fets === t.total && t.total ? "alt" : "mig"}`);
  ple.style.width = t.total ? `${Math.round((t.fets / t.total) * 100)}%` : "0";
  pista.append(ple);
  prog.append(el("b", `${t.fets}/${t.total}`), el("span", "fetes", "nota"), pista);
  cap.append(img, tit, prog);

  const qui = el("div", null, "tasca-alumnes");
  if (!t.alumnes.length) qui.append(el("span", t.grup ? "Aquest grup encara no té infants." : "Encara no hi ha alumnes.", "nota"));
  const ordreEstat = (x) => (x.endarrerida ? 0 : x.estat === "pendent" ? 1 : x.estat === "en_curs" ? 2 : 3);
  for (const x of [...t.alumnes].sort((a, b) => ordreEstat(a) - ordreEstat(b))) {
    const b = el("button", null, `alumne-estat e-${x.endarrerida ? "endarrerida" : x.estat}`);
    b.type = "button";
    b.title = `${x.alumne}: ${x.endarrerida ? "endarrerida" : ESTATS[x.estat][0].toLowerCase()} · ${x.pagines_llegides}/${t.pagines} pàgines`;
    b.setAttribute("aria-label", b.title);
    b.append(el("span", x.alumne), el("small", x.estat === "fet" ? "✓" : `${x.pagines_llegides}/${t.pagines}`));
    b.onclick = () => obreFitxa(x.alumne);
    qui.append(b);
  }

  const acc = el("div", null, "fila no-imprimir tasca-accions");
  const classe = actual.codi;
  const enllac = enllacSaltacontes("/static/llegir/index.html", { conte: t.conte, classe });
  if (t.classroom?.url) acc.append(botoEnllac("Obre a Classroom", t.classroom.url));
  else if (classroom?.connectat && classroom.vincle && !t.classroom) {
    const b = el("button", "⚡ Publica a Classroom", "boto boto-petit");
    b.type = "button";
    b.title = `Publica-la a «${classroom.vincle.nom}» amb la data de lliurament`;
    b.onclick = () => publicaDeure(t, b);
    acc.append(b);
  } else if (!t.classroom) {
    acc.append(botoClassroom({ url: enllac, titol: `${t.grup ? `Grup ${t.grup} · ` : ""}Llegim: ${t.titol}`, tipus: "assignment",
      text: `${t.nota ? `${t.nota} ` : ""}Llegeix «${t.titol}» en veu alta a Saltacontes${t.data ? ` abans del ${diaLlarg(t.data)}` : ""}. `
        + `Entra amb el teu nom i el codi de classe ${classe}.` }, "🎓 Comparteix a Classroom", BOTO_CR));
  }
  if (t.fets < t.total) {
    acc.append(botoClassroom({ url: enllac, titol: `Recordatori: ${t.titol}`, tipus: "announcement",
      text: `Recordeu llegir «${t.titol}» a Saltacontes${t.data ? ` abans del ${diaLlarg(t.data)}` : ""}. `
        + `Ja l'han acabat ${t.fets} de ${t.total}. Ànims, lectors!` }, "📣 Recordatori a Classroom", BOTO_CR));
  }
  const pendents = t.alumnes.filter((x) => x.estat !== "fet").map((x) => x.alumne);
  if (pendents.length) {
    const c = el("button", "Copia qui falta", "boto-text");
    c.type = "button";
    c.onclick = () => copia(pendents.join(", "), `Copiat: ${pendents.length} ${pendents.length === 1 ? "infant" : "infants"} per acabar «${t.titol}».`);
    acc.append(c);
  }
  const del = el("button", "Esborra", "boto-text");
  del.type = "button";
  del.onclick = async () => {
    if (!confirm(`Esborrar la tasca «${t.titol}»? El conte continua assignat; a Classroom no s'esborra res.`)) return;
    const r = await fetch(`/api/mestre/tasques/${encodeURIComponent(t.id)}?${new URLSearchParams({ classe })}`, { method: "DELETE" });
    if (!r.ok) { avis("No s'ha pogut esborrar la tasca."); return; }
    carrega();
  };
  acc.append(del);
  art.append(cap, qui, acc);
  return art;
}

function pintaTasques() {
  const f = $("filtre-tasques").value;
  const llista = tasques.filter((t) => f === "totes" || (f === "vencudes" ? t.vencuda : (!t.vencuda || t.fets < t.total)));
  $("tasques-buit").hidden = tasques.length > 0;
  $("llista-tasques").replaceChildren(...llista.map(targetaTasca));
  if (tasques.length && !llista.length) $("llista-tasques").append(el("p", "Cap tasca amb aquest filtre.", "nota"));
  // summary: the active ones, nearest due date first
  const actives = tasques.filter((t) => t.fets < t.total)
    .sort((a, b) => (a.data || "9999").localeCompare(b.data || "9999")).slice(0, 4);
  $("resum-tasques").hidden = !actives.length;
  $("resum-tasques-llista").replaceChildren(...actives.map((t) => {
    const li = el("li");
    const pista = el("span", null, "barra-pista");
    const ple = el("span", null, "barra-ple mig");
    ple.style.width = `${Math.round((t.fets / Math.max(1, t.total)) * 100)}%`;
    pista.append(ple);
    li.append(el("strong", t.titol), el("span", `${t.grup ? `Grup ${t.grup} · ` : ""}${t.data ? diaCurt(t.data) : "sense data"}`,
      `nota${t.vencuda ? " passada" : ""}`), pista, el("span", `${t.fets}/${t.total}`, "nota"));
    return li;
  }));
}
$("filtre-tasques").onchange = pintaTasques;
$("veure-tasques").onclick = () => mostraPanell("p-tasques");
$("tasca-data").value = divendres();
$("form-tasca").onsubmit = async (e) => {
  e.preventDefault();
  const boto = e.submitter;
  if (boto) boto.disabled = true;
  const r = await api("/api/mestre/tasques", { json: { classe: actual.codi, conte: $("tasca-conte").value,
    grup: $("tasca-grup").value, data: $("tasca-data").value, nota: $("tasca-nota").value } });
  if (boto) boto.disabled = false;
  if (!r.ok) { avis(r.error); return; }
  $("tasca-nota").value = "";
  avis(`Tasca creada: «${r.data.tasca.titol}».`);
  if (!$("tasca-cr-caixa").hidden && $("tasca-cr").checked) await publicaDeure(r.data.tasca);
  totsAssignats = null;
  await Promise.all([carrega(), carregaAssignats()]);
};
async function publicaDeure(t, boto) {
  if (boto) boto.disabled = true;
  const r = await api("/api/classroom/tasca", { json: { classe: actual.codi, tasca: t.id } });
  if (boto) boto.disabled = false;
  if (!r.ok) { avis(r.error); return; }
  avis(`«${t.titol}» publicada a Classroom${t.data ? `, per al ${diaLlarg(t.data)}` : ""}.`);
  await carrega();
  carregaClassroom();
}

// ---------- refresh, print ----------
let rellotge = null;
$("auto").onchange = () => {
  clearInterval(rellotge);
  localStorage.mestre_auto = $("auto").checked ? "1" : "";
  if ($("auto").checked) rellotge = setInterval(() => { if (!document.hidden && $("p-fitxa").hidden) carrega(); }, 20000);
};
$("actualitza").onclick = async () => { await carrega(); if (fitxaNom) obreFitxa(fitxaNom); avis("Dades actualitzades."); };
$("imprimeix").onclick = () => window.print();

// ---------- start ----------
const inicial = neteja(new URLSearchParams(location.search).get("classe") || "");
if (!classes().length) afegeixClasse(neteja(perfil().classe) || "DEMO", perfil().classe === "DEMO" ? "Classe de demostració" : "");
if (inicial) afegeixClasse(inicial);
$("auto").checked = localStorage.mestre_auto === "1";
$("auto").onchange();
triaClasse(inicial || localStorage.mestre_actual || classes()[0].codi).then(() => {
  // back from the Google sign-in: open the Classroom tab and drop the marker from the address
  const q = new URLSearchParams(location.search);
  if (!q.has("classroom")) return;
  mostraPanell("p-classroom");
  if (q.has("classroom_error")) avis("No s'ha connectat amb Classroom: torna-ho a provar.");
  const u = new URL(location.href);
  u.searchParams.delete("classroom");
  u.searchParams.delete("classroom_error");
  history.replaceState(null, "", u);
});
estat($("estat"));
