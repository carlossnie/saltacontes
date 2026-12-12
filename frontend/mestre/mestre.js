// Espai del mestre, one screen: top bar (class, code, settings), the students table with search / group / sort,
// a narrow column of tasks, one child's file as a side panel and a small settings dialog.
// Classes live in localStorage (the teacher's own list, nothing about children). Data: docs/API.md#mestre.
import { $, api, estat, perfil } from "/static/comu/api.js";
import { botoClassroom, enllacSaltacontes } from "/static/comu/classroom.js";
import { botoTema } from "/static/comu/boto-tema.js";
import { anuncia } from "/static/comu/anuncia.js";
import { llegeix, desa, escolta, restableix } from "/static/comu/ajustos.js";

const pct = (v) => (v == null ? "—" : `${Math.round(v * 100)} %`);
const num = (v) => (v == null ? "—" : String(Math.round(v * 10) / 10));
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const fa = (t) => {
  if (!t) return "—";
  const s = Date.now() / 1000 - t;
  if (s < 90) return "ara mateix";
  if (s < 3600) return `fa ${Math.round(s / 60)} min`;
  if (s < 86400) return `fa ${Math.round(s / 3600)} h`;
  return new Date(t * 1000).toLocaleDateString("ca");
};
const diaCurt = (d) => new Date(`${d}T12:00`).toLocaleDateString("ca", { weekday: "short", day: "numeric", month: "short" });
const diaLlarg = (d) => new Date(`${d}T12:00`).toLocaleDateString("ca", { weekday: "long", day: "numeric", month: "long" });

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
// Transient status line (live region): shown, then fades out after a few seconds (reduced motion: just disappears).
let avisTemps = 0;
const avis = (t) => {
  const e = $("avis");
  clearTimeout(avisTemps);
  e.classList.remove("es-va");
  e.textContent = t || "";
  if (!t) return;
  avisTemps = setTimeout(() => {
    const quiet = matchMedia("(prefers-reduced-motion: reduce)").matches || document.documentElement.dataset.moviment === "redueix";
    e.classList.add("es-va");
    avisTemps = setTimeout(() => { e.textContent = ""; e.classList.remove("es-va"); }, quiet ? 0 : 600);
  }, 5000);
};
const obert = (d) => d.open;
function obreDialeg(id) { const d = $(id); if (!d.open) d.showModal(); return d; }

// every dialog: ✕ / Cancel·la close it, and so does a click on the dimmed background
for (const d of document.querySelectorAll("dialog")) {
  d.addEventListener("click", (e) => {
    if (e.target.closest("[data-tanca]")) { d.close(); return; }
    if (e.target !== d) return;
    const r = d.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close();
  });
}

// ---------- classes ----------
const CLAU = "mestre_classes";
const neteja = (c) => c.trim().toUpperCase().replace(/\s+/g, "").slice(0, 12);
function classes() {
  try { return JSON.parse(localStorage[CLAU] || "[]").filter((c) => c && c.codi); } catch { return []; }
}
let enSessio = false; // signed in with Google: the class list is also kept on the server (per teacher)
function desaClasses(llista) {
  localStorage[CLAU] = JSON.stringify(llista);
  if (enSessio) api("/api/docent/classes", { json: { classes: llista } });
}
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
let informe = { alumnes: [], classe_resum: null, grups: [] };
let ordre = { clau: "alumne", asc: true };
let fitxaNom = null;
let tasques = [];
let totsContes = null;
let modesAssignats = {}; // tale id -> "veu" | "lliure"
let classroom = null;
let cursos = null;

function pintaClasses() {
  const ul = $("llista-classes");
  ul.replaceChildren();
  for (const c of classes()) {
    const li = el("li");
    const b = el("button");
    b.type = "button";
    b.setAttribute("aria-current", String(c.codi === actual?.codi));
    b.append(el("span", c.nom), el("small", c.codi));
    b.onclick = () => { tancaMenu(); triaClasse(c.codi); };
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
  $("selector-nom").textContent = actual.nom;
  $("codi").textContent = actual.codi;
  pintaCopiaCodi();
  document.title = `${actual.nom} · Espai del mestre`;
  pintaClasses();
  tancaFitxa();
  $("filtre-grup").value = "";
  await Promise.all([carrega(), carregaAssignats(), carregaClassroom()]);
}

// class menu in the top bar
function tancaMenu() { $("menu-classes").hidden = true; $("tria-classe").setAttribute("aria-expanded", "false"); }
$("tria-classe").onclick = () => {
  const obre = $("menu-classes").hidden;
  $("menu-classes").hidden = !obre;
  $("tria-classe").setAttribute("aria-expanded", String(obre));
  if (obre) $("menu-classes").querySelector("button")?.focus();
};
document.addEventListener("click", (e) => { if (!e.target.closest(".selector")) tancaMenu(); });
$("menu-classes").addEventListener("keydown", (e) => { if (e.key === "Escape") { tancaMenu(); $("tria-classe").focus(); e.stopPropagation(); } });

$("nova-classe").onclick = () => {
  tancaMenu();
  $("form-nova").reset();
  $("nova-codi").value = codiNou();
  obreDialeg("d-classe");
  $("nova-nom").focus();
};
$("form-nova").onsubmit = (e) => {
  e.preventDefault();
  const codi = neteja($("nova-codi").value);
  if (!codi) return;
  const c = afegeixClasse(codi, $("nova-nom").value.trim());
  $("d-classe").close();
  triaClasse(c.codi);
};

async function copia(text, ok) {
  try { await navigator.clipboard.writeText(text); avis(ok); } catch { avis(text); }
}
// the copy icon turns into a tick and stays so while the shown code is the same; a different code brings the icon back
let codiCopiat = null;
function pintaCopiaCodi() {
  const fet = codiCopiat !== null && codiCopiat === actual.codi;
  $("copia-codi").querySelector(".ico-copia").toggleAttribute("hidden", fet);
  $("copia-codi").querySelector(".ico-fet").toggleAttribute("hidden", !fet);
  $("copia-codi").classList.toggle("fet", fet);
}
$("copia-codi").onclick = async () => {
  try { await navigator.clipboard.writeText(actual.codi); } catch { return avis(actual.codi); }
  codiCopiat = actual.codi;
  pintaCopiaCodi();
  anuncia(`Codi ${actual.codi} copiat`);
};
$("copia-enllac").onclick = () => copia(`${location.origin}/static/entrar/index.html?classe=${encodeURIComponent(actual.codi)}`,
  "Enllaç copiat: l'alumnat només haurà d'escriure el seu sobrenom.");

// light/dark toggle, top-right corner next to the settings gear (writes the same `tema` setting as the children's pages)
$("obre-ajustos").before(botoTema("icona boto-tema"));

// ---------- settings ----------
$("obre-ajustos").onclick = () => {
  $("input-nom").value = actual.nom;
  pintaCurs();
  pintaClassroomAjustos();
  obreDialeg("d-ajustos");
};

// ---------- accessibility: the children's `accessibilitat` settings, saved in this browser and applied at once ----------
// Selects/checkboxes write through comu/ajustos.js, comu/tema.js puts them on <html> and mestre.css reads them.
const OPCIONS_ACC = [
  ["midaText", "Mida del text", [[1, "Molt petita"], [2, "Petita"], [3, "Normal"], [4, "Gran"], [5, "Molt gran"]], Number],
  ["interlineat", "Espai entre línies", [[1.4, "Juntes"], [1.7, "Normal"], [1.9, "Separades"], [2.2, "Molt separades"]], Number],
  ["espaiLletres", "Espai entre lletres", [[0, "Normal"], [0.04, "Una mica"], [0.08, "Més"], [0.12, "Molt"]], Number],
  ["espaiParaules", "Espai entre paraules", [[0, "Normal"], [0.15, "Una mica"], [0.25, "Més"], [0.4, "Molt"]], Number],
  ["lletra", "Tipus de lletra", [["andika", "Andika"], ["pal", "Lletra de pal (majúscules)"], ["lligada", "Lletra lligada (escolar)"], ["dislexia", "Lletra espaiada (dislèxia)"]], String],
  ["moviment", "Animacions", [["auto", "Com l'aparell"], ["redueix", "Menys moviment"], ["ple", "Tot el moviment"]], String],
  ["contrast", "Contrast alt", "interruptor"],
  ["regla", "Regle de lectura: una franja segueix el ratolí o el dit", "interruptor"],
  ["cursorGran", "Fletxa del ratolí grossa", "interruptor"],
];
function pintaAcc() {
  const a = llegeix();
  const cont = $("acc-controls");
  cont.replaceChildren();
  for (const [clau, nom, opcions, tipus] of OPCIONS_ACC) {
    const lab = el("label", null, opcions === "interruptor" ? "interruptor" : "");
    if (opcions === "interruptor") {
      const c = el("input");
      c.type = "checkbox";
      c.checked = !!a[clau];
      c.onchange = () => desa(clau, c.checked);
      lab.append(c, ` ${nom}`);
    } else {
      const sel = el("select");
      for (const [v, t] of opcions) sel.add(new Option(t, v));
      // numbers: the nearest step, so a value saved by the children's page still selects something
      const vals = opcions.map(([v]) => v);
      sel.value = String(tipus === Number ? vals.reduce((m, v) => (Math.abs(v - a[clau]) < Math.abs(m - a[clau]) ? v : m)) : a[clau]);
      sel.onchange = () => desa(clau, tipus(sel.value));
      lab.append(nom, sel);
    }
    cont.append(lab);
  }
}
$("obre-acc").onclick = () => { pintaAcc(); obreDialeg("d-acc"); };
$("acc-restableix").onclick = () => { restableix("accessibilitat"); pintaAcc(); };
escolta(() => { if ($("d-acc").open) pintaAcc(); });

$("form-nom").onsubmit = (e) => {
  e.preventDefault();
  const nom = $("input-nom").value.trim();
  if (!nom) return;
  desaClasses(classes().map((c) => (c.codi === actual.codi ? { ...c, nom } : c)));
  actual.nom = nom;
  $("nom-classe").textContent = nom;
  $("selector-nom").textContent = nom;
  document.title = `${nom} · Espai del mestre`;
  pintaClasses();
  avis("Nom desat.");
};
$("treu-classe").onclick = () => {
  if (!confirm(`Treure «${actual.nom}» de la teva llista? Les lectures no s'esborren: pots tornar-la a afegir amb el codi ${actual.codi}.`)) return;
  const resta = classes().filter((c) => c.codi !== actual.codi);
  desaClasses(resta);
  $("d-ajustos").close();
  triaClasse(resta[0]?.codi || afegeixClasse(perfil().classe).codi);
};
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
  if (!r.ok) { $("barem").textContent = r.error; return; }
  await carrega();
  pintaCurs();
};
let rellotge = null;
$("auto").onchange = () => {
  clearInterval(rellotge);
  localStorage.mestre_auto = $("auto").checked ? "1" : "";
  if ($("auto").checked) rellotge = setInterval(() => { if (!document.hidden && !fitxaNom) carrega(); }, 20000);
};
$("actualitza").onclick = async () => { await carrega(); if (fitxaNom) obreFitxa(fitxaNom, true); avis("Dades actualitzades."); };

// ---------- class report ----------
async function carrega() {
  const codi = actual.codi;
  const q = new URLSearchParams({ classe: codi });
  const [r, rt] = await Promise.all([api(`/api/mestre/informe?${q}`), api(`/api/mestre/tasques?${q}`)]);
  if (codi !== actual.codi) return;
  if (!r.ok) { avis(r.error); return; }
  informe = r.data;
  tasques = rt.ok ? rt.data.tasques : [];
  pintaGrups();
  pintaResum();
  pintaTaula();
  pintaTasques();
}

function pintaResum() {
  const r = informe.classe_resum;
  const s = $("resum");
  s.replaceChildren();
  if (!r || !informe.alumnes.length) return;
  if (!r.actius) return;
  s.append(el("b", String(r.actius)), ` de ${r.alumnes} han llegit · de mitjana encerten `, el("b", pct(r.precisio)), " de les paraules");
}

// ---------- students table ----------
const NIVELL = { autonom: ["verd", "Llegeix sol"], amb_suport: ["ambre", "Amb suport"], massa_dificil: ["ambre", "Amb suport"] };
const to = (a) => NIVELL[a.nivell_precisio?.id]?.[0] || "";
const COLS = [["alumne", "Alumne", true], ["grup", "Grup", true], ["precisio", "Coincidència", true], ["ppm_global", "Paraules/min", true],
  ["pagines_llegides", "Pàgines", false], ["darrera_activitat", "Última lectura", true]];
const valorOrdre = (a, k) => (k === "alumne" ? norm(a.alumne) : k === "grup" ? (a.grup ? norm(a.grup) : null) : a[k] ?? null);

function filtrats() {
  const q = norm($("cerca").value);
  const g = $("filtre-grup").value;
  return informe.alumnes.filter((a) => (!q || norm(a.alumne).includes(q)) && (!g || a.grup === g));
}
function ordenats(ll) {
  const { clau, asc } = ordre;
  return [...ll].sort((x, y) => {
    const a = valorOrdre(x, clau), b = valorOrdre(y, clau);
    if (a == null || b == null) return a == null && b == null ? 0 : a == null ? 1 : -1; // no data always last
    return (a < b ? -1 : a > b ? 1 : 0) * (asc ? 1 : -1);
  });
}
function posaOrdre(clau, asc) {
  ordre = { clau, asc };
  if ([...$("ordena").options].some((o) => o.value === clau)) $("ordena").value = clau;
  pintaTaula();
}
$("ordena").onchange = () => posaOrdre($("ordena").value, $("ordena").value === "alumne");
$("sentit").onclick = () => posaOrdre(ordre.clau, !ordre.asc);
function pintaSentit() {
  $("sentit").textContent = ordre.asc ? "↑" : "↓";
  $("sentit").setAttribute("aria-label", ordre.asc ? "Ordre ascendent" : "Ordre descendent");
}

function pintaTaula() {
  pintaSentit();
  const t = $("informe");
  t.replaceChildren();
  const llista = ordenats(filtrats());
  const sense = !informe.alumnes.length;
  $("buit").hidden = !sense;
  $("buit-codi").textContent = actual.codi;
  t.hidden = sense;
  $("llegenda").hidden = sense;
  // with nobody in the class, only «+ Afegeix alumnes» makes sense in the toolbar
  for (const id of ["cerca", "filtre-grup", "esborra-grup", "sentit", "csv", "imprimeix"]) if (sense) $(id).hidden = true; else if (id !== "esborra-grup") $(id).hidden = false;
  document.querySelector(".ordre").hidden = sense;
  const cap = t.createTHead().insertRow();
  for (const [k, nom, ordenable] of COLS) {
    const th = el("th");
    th.scope = "col";
    if (ordenable) {
      const b = el("button", nom);
      b.type = "button";
      b.onclick = () => posaOrdre(k, ordre.clau === k ? !ordre.asc : k === "alumne" || k === "grup");
      th.append(b);
      if (ordre.clau === k) th.setAttribute("aria-sort", ordre.asc ? "ascending" : "descending");
    } else th.textContent = nom;
    cap.append(th);
  }
  cap.append(el("th", null, "no-imprimir"));
  const cos = t.createTBody();
  for (const a of llista) {
    const r = cos.insertRow();
    const cel = (nom, contingut, cls) => {
      const c = r.insertCell();
      c.dataset.etiqueta = nom;
      if (cls) c.className = cls;
      if (contingut instanceof Node) c.append(contingut); else c.textContent = contingut;
      return c;
    };
    const nom = el("button", a.alumne, "nom-enllac");
    nom.type = "button";
    nom.onclick = () => obreFitxa(a.alumne, false, nom);
    const cn = cel("Alumne", nom, "cel-nom");
    if (!a.a_la_llista) {
      const f = el("span", "no és a la llista", "fora");
      f.title = "Ha entrat amb el codi de la classe però no l'has afegit. Pots afegir-lo amb el botó de la dreta.";
      cn.append(f);
    }

    const gc = el("span");
    const sel = el("select", null, "tria-grup no-imprimir");
    sel.setAttribute("aria-label", `Grup de ${a.alumne}`);
    sel.add(new Option("—", ""));
    for (const g of informe.grups || []) sel.add(new Option(g, g, false, g === a.grup));
    sel.add(new Option("+ Nou grup…", "__nou"));
    sel.onchange = () => {
      if (sel.value === "__nou") { sel.value = a.grup || ""; demanaGrup(a.alumne); return; }
      posaGrup(a.alumne, sel.value);
    };
    gc.append(sel, el("span", a.grup || "—", "nomes-imprimir"));
    cel("Grup", gc);

    const nivell = NIVELL[a.nivell_precisio?.id];
    const v = el("span", null, "valor");
    const punt = el("span", null, `punt ${to(a)}`);
    punt.title = nivell ? nivell[1] : "Sense dades";
    v.append(punt, el("span", pct(a.precisio)));
    cel("Coincidència", v, "num");
    cel("Paraules/min", num(a.ppm_global), "num");
    cel("Pàgines", String(a.pagines_llegides), "num");
    cel("Última lectura", fa(a.darrera_activitat), "num");

    const acc = r.insertCell();
    acc.className = "no-imprimir";
    const accio = (text, titol, f) => {
      const x = el("button", text, "boto-text accio-fila");
      x.type = "button";
      x.title = titol;
      x.onclick = f;
      acc.append(x);
    };
    if (a.a_la_llista) {
      const x = el("button", null, "boto-icona paperera");
      x.type = "button";
      x.setAttribute("aria-label", `Treu ${a.alumne} de la llista`);
      x.title = `Treu ${a.alumne} de la llista`;
      x.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13M10 11v5M14 11v5"/></svg>';
      x.onclick = () => treuAlumne(a.alumne);
      acc.append(x);
    }
    else if (a.intents) accio("Afegeix", `Afegeix ${a.alumne} a la llista`, () => posaLlista([...llistaActual(), a.alumne]));
  }
}
$("cerca").oninput = pintaTaula;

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
$("mostra-afegeix").onclick = () => {
  const f = $("form-afegeix");
  f.hidden = !f.hidden;
  $("mostra-afegeix").setAttribute("aria-expanded", String(!f.hidden));
  if (!f.hidden) $("nous").focus();
};
$("form-afegeix").onsubmit = async (e) => {
  e.preventDefault();
  const nous = $("nous").value.split(/[,;\n]/).map((s) => s.trim()).filter(Boolean);
  if (!nous.length) return;
  await posaLlista([...llistaActual(), ...nous]);
  $("nous").value = "";
  avis(nous.length === 1 ? `${nous[0]} afegit a la classe.` : `${nous.length} alumnes afegits a la classe.`);
};

// ---------- groups (names and members on the server, in memory) ----------
const membres = () => Object.fromEntries(informe.alumnes.filter((a) => a.grup).map((a) => [a.alumne, a.grup]));
async function desaGrups(grups, alumnes) {
  const r = await api("/api/mestre/grups", { json: { classe: actual.codi, grups, alumnes } });
  if (!r.ok) return r.error;
  await carrega();
  return "";
}
function posaGrup(nom, grup) {
  const m = membres();
  if (grup) m[nom] = grup; else delete m[nom];
  desaGrups(informe.grups, m).then((err) => err && avis(err));
}
function pintaGrups() {
  const gs = informe.grups || [];
  for (const id of ["filtre-grup", "tasca-grup"]) {
    const sel = $(id);
    const abans = sel.value;
    while (sel.options.length > 1) sel.remove(1);
    for (const g of gs) sel.add(new Option(id === "tasca-grup" ? `Grup ${g}` : g, g));
    if (id === "filtre-grup") sel.add(new Option("+ Nou grup…", "__nou"));
    sel.value = [...sel.options].some((o) => o.value === abans && o.value !== "__nou") ? abans : "";
  }
  mostraEsborraGrup();
}
function mostraEsborraGrup() {
  const g = $("filtre-grup").value;
  $("esborra-grup").hidden = !g;
  $("esborra-grup").setAttribute("aria-label", `Esborra el grup ${g}`);
}
let pendentGrup = null; // pupil that gets the new group (null = just create it)
function demanaGrup(alumne) {
  pendentGrup = alumne;
  $("form-grup").reset();
  $("grup-error").textContent = "";
  obreDialeg("d-grup");
  $("nou-grup").focus();
}
$("filtre-grup").onchange = () => {
  if ($("filtre-grup").value === "__nou") { $("filtre-grup").value = ""; demanaGrup(null); }
  mostraEsborraGrup();
  pintaTaula();
};
$("form-grup").onsubmit = async (e) => {
  e.preventDefault();
  const g = $("nou-grup").value.trim();
  if (!g) return;
  const gs = informe.grups || [];
  if (gs.includes(g)) { $("grup-error").textContent = "Aquest grup ja existeix."; return; }
  if (gs.length >= 8) { $("grup-error").textContent = "Com a molt 8 grups per classe."; return; }
  const m = membres();
  if (pendentGrup) m[pendentGrup] = g;
  const err = await desaGrups([...gs, g], m);
  if (err) { $("grup-error").textContent = err; return; }
  $("d-grup").close();
  if (!pendentGrup) { $("filtre-grup").value = g; mostraEsborraGrup(); pintaTaula(); }
};
$("esborra-grup").onclick = async () => {
  const g = $("filtre-grup").value;
  if (!g || !confirm(`Esborrar el grup «${g}»? Els infants queden sense grup; les tasques del grup es mantenen.`)) return;
  const m = membres();
  for (const k of Object.keys(m)) if (m[k] === g) delete m[k];
  const err = await desaGrups((informe.grups || []).filter((x) => x !== g), m);
  if (err) avis(err);
};

// ---------- CSV, print ----------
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
$("imprimeix").onclick = () => window.print();

// ---------- one child's file (side panel) ----------
const CRITERIS = [["fluidesa", "Fluïdesa lectora"], ["comprensio", "Comprensió"], ["vocabulari", "Vocabulari"], ["autonomia", "Autonomia i ganes"]];
const NIVELLS = [["NA", "No assolit"], ["AS", "Satisfactori"], ["AN", "Notable"], ["AE", "Excel·lent"]];

function grafic(evolucio) {
  const cont = $("grafic");
  cont.replaceChildren();
  const punts = evolucio.map((e, i) => ({ i, v: e.precisio })).filter((p) => p.v != null);
  if (punts.length < 2) { cont.append(el("p", "Calen almenys dues lectures per veure l'evolució.", "nota")); return; }
  const W = 520, H = 180, ml = 40, mr = 12, mt = 12, mb = 26;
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
    const c = s("circle", { cx: x(p.i), cy: y(p.v), r: 3.2, class: "punt-g" });
    const t = s("title");
    t.textContent = `Lectura ${p.i + 1}: ${pct(p.v)}`;
    c.append(t);
    svg.append(c);
  }
  cont.append(svg);
}

function kpi(cont, valor, nom, tò, ajuda) {
  const d = el("div", null, `kpi ${tò || ""}`);
  d.append(el("b", valor), el("span", nom));
  if (ajuda) d.title = ajuda;
  cont.append(d);
}

function pintaFitxa(a) {
  $("fitxa-nom").textContent = a.alumne;
  $("fitxa-sub").textContent = `${actual.nom}${a.grup ? ` · grup ${a.grup}` : ""} · última lectura: ${fa(a.darrera_activitat)}`;
  $("fitxa-recomanacio").textContent = a.recomanacio;
  const k = $("fitxa-kpis");
  k.replaceChildren();
  kpi(k, pct(a.precisio), NIVELL[a.nivell_precisio?.id]?.[1].toLowerCase() || "coincidència", to(a) || "gris",
    `Directes: ${a.paraules_encertades - a.paraules_aproximades} · aproximades: ${a.paraules_aproximades}`);
  kpi(k, num(a.ppm_global), "paraules/min");
  kpi(k, String(a.pagines_llegides), "pàgines llegides");
  kpi(k, pct(a.comprensio), a.respostes ? `comprensió (${a.encerts_comprensio}/${a.respostes})` : "comprensió");
  const tnd = a.tendencia;
  $("fitxa-tendencia").textContent = !tnd ? "" : tnd.canvi > 0.04
    ? `Millora: de ${pct(tnd.abans)} a ${pct(tnd.ara)} entre la primera i la segona meitat de les lectures.`
    : tnd.canvi < -0.04 ? `Baixa una mica: de ${pct(tnd.abans)} a ${pct(tnd.ara)}. Potser els contes són més difícils?`
      : `Estable al voltant de ${pct(tnd.ara)}.`;
  grafic(a.evolucio);

  const en = $("fitxa-encallades");
  en.replaceChildren();
  if (!a.encallades_freq.length) en.append(el("span", "Cap paraula de moment.", "nota"));
  for (const x of a.encallades_freq) {
    const s = el("span", x.paraula);
    if (x.n > 1) s.append(el("small", ` ×${x.n}`));
    en.append(s);
  }

  const t = $("fitxa-contes");
  t.replaceChildren();
  if (!a.contes.length) {
    t.createTBody().insertRow().insertCell().textContent = "Encara no ha llegit cap conte.";
  } else {
    const cap = t.createTHead().insertRow();
    for (const n of ["Conte", "Pàgines", "Coincidència"]) cap.append(el("th", n));
    const cos = t.createTBody();
    for (const c of a.contes) {
      const r = cos.insertRow();
      r.insertCell().textContent = c.titol;
      r.insertCell().textContent = `${c.pagines_llegides} de ${c.pagines}`;
      r.insertCell().textContent = pct(c.precisio);
    }
  }

  const cr = $("criteris");
  cr.replaceChildren();
  for (const [clau, nom] of CRITERIS) {
    const fs = el("fieldset", null, "criteri");
    fs.append(el("legend", nom));
    const grup = el("div", null, "segments");
    for (const [n, desc] of NIVELLS) {
      const lab = el("label", null, "segment");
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

let obridor = null; // element that opened the panel, to give the focus back
async function obreFitxa(nom, silenci, origen) {
  const r = await api(`/api/mestre/alumne?${new URLSearchParams({ alumne: nom, classe: actual.codi })}`);
  if (!r.ok) { avis(r.error); return; }
  const jaObert = fitxaNom != null;
  fitxaNom = nom;
  if (origen) obridor = origen;
  $("p-fitxa").hidden = false;
  $("fons-fitxa").hidden = false;
  document.body.classList.add("fitxa-oberta");
  pintaFitxa(r.data);
  const ll = ordenats(filtrats()).map((a) => a.alumne);
  const i = ll.indexOf(nom);
  $("anterior").disabled = i <= 0;
  $("seguent").disabled = i < 0 || i >= ll.length - 1;
  $("anterior").onclick = () => obreFitxa(ll[i - 1]);
  $("seguent").onclick = () => obreFitxa(ll[i + 1]);
  if (!silenci) { $("p-fitxa").scrollTop = 0; if (!jaObert) $("torna").focus(); }
}
function tancaFitxa() {
  if (fitxaNom == null) return;
  fitxaNom = null;
  $("p-fitxa").hidden = true;
  $("fons-fitxa").hidden = true;
  document.body.classList.remove("fitxa-oberta");
  if (obridor?.isConnected) obridor.focus();
  obridor = null;
}
$("torna").onclick = tancaFitxa;
$("fons-fitxa").onclick = tancaFitxa;
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && fitxaNom != null && ![...document.querySelectorAll("dialog")].some(obert) && $("menu-classes").hidden) tancaFitxa();
});
$("imprimeix-fitxa").onclick = () => window.print();
$("obre-metode").onclick = () => {
  const h = $("metode").hidden;
  $("metode").hidden = !h;
  $("obre-metode").setAttribute("aria-expanded", String(h));
};
$("form-valoracio").onsubmit = async (e) => {
  e.preventDefault();
  const criteris = {};
  for (const [clau] of CRITERIS) {
    const v = document.querySelector(`input[name="c-${clau}"]:checked`);
    if (v) criteris[clau] = v.value;
  }
  const r = await api("/api/mestre/valoracio", { json: { classe: actual.codi, alumne: fitxaNom, criteris, nota: $("nota-mestre").value } });
  $("valoracio-estat").textContent = r.ok ? `Desat ${new Date().toLocaleTimeString("ca", { hour: "2-digit", minute: "2-digit" })}.` : r.error;
};

// ---------- assigned tales: they only change through tasks (tale + reading mode) ----------
async function carregaAssignats() {
  const codi = actual.codi;
  const [rc, ra] = await Promise.all([
    totsContes ? Promise.resolve({ ok: true, data: { contes: totsContes } }) : api("/api/llegir/contes"),
    api(`/api/mestre/assignats?${new URLSearchParams({ classe: codi })}`),
  ]);
  if (codi !== actual.codi) return;
  if (rc.ok) totsContes = rc.data?.contes || [];
  if (ra.ok) { modesAssignats = ra.data?.modes || {}; assignats = ra.data?.contes || []; }
  pintaTriaConte();
  pintaTasques();
}
let assignats = [];

// ---------- Google Classroom (signed-in link, #181) ----------
async function carregaClassroom() {
  const r = await api(`/api/classroom/estat?${new URLSearchParams({ classe: actual.codi })}`);
  classroom = r.ok ? r.data : null;
  $("tasca-cr-caixa").hidden = !(classroom?.connectat && classroom.vincle);
  pintaClassroomAjustos();
  pintaTasques();
}
async function pintaClassroomAjustos() {
  const c = classroom;
  $("cr-api").hidden = !c;
  if (!c) return;
  const cx = $("cr-connexio");
  cx.replaceChildren();
  if (!c.configurat) {
    cx.append(el("span", "Aquesta instal·lació encara no té connexió amb Google. Mentrestant, cada tasca té el seu botó per compartir-la a Classroom.", "nota"));
  } else if (!c.connectat) {
    const a = el("a", "Connecta amb Google Classroom", "boto-contorn");
    a.href = `/api/classroom/connecta?${new URLSearchParams({ classe: actual.codi })}`;
    cx.append(a);
    if (c.proveidor === "mock") cx.append(el("span", "Mode de prova: un Classroom de mostra, sense Google.", "nota"));
  } else {
    cx.append(el("span", `Connectat${c.nom ? ` com a ${c.nom}` : ""}${c.proveidor === "mock" ? " (Classroom de prova)" : ""}.`));
    const imp = el("button", "Importa les classes de Classroom", "boto-contorn");
    imp.type = "button";
    imp.onclick = importaClasses;
    cx.append(imp);
    const b = el("button", "Desconnecta", "boto-text");
    b.type = "button";
    b.onclick = async () => { await api("/api/classroom/desconnecta", { json: {} }); carregaClassroom(); };
    cx.append(b);
  }
  $("cr-vincle").hidden = !c.connectat;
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
}
async function importaClasses() {
  const r = await api("/api/classroom/importa", { json: {} });
  if (!r.ok) { $("cr-estat").textContent = r.error; return; }
  const ll = classes();
  for (const c of r.data.classes) if (!ll.some((x) => x.codi === c.codi)) ll.push({ codi: c.codi, nom: c.nom });
  desaClasses(ll);
  pintaClasses();
  const noves = r.data.classes.filter((c) => c.nova).length;
  avis(noves ? `S'han importat ${noves} ${noves === 1 ? "classe" : "classes"} de Classroom.` : "Les teves classes de Classroom ja hi són.");
  carregaClassroom();
}
$("cr-vincula").onclick = async () => {
  const r = await api("/api/classroom/vincula", { json: { classe: actual.codi, curs_id: $("cr-cursos").value } });
  $("cr-estat").textContent = r.ok ? "" : r.error;
  if (r.ok) carregaClassroom();
};

// ---------- tasks ----------
const ordreEstat = (x) => (x.endarrerida ? 0 : x.estat === "pendent" ? 1 : x.estat === "en_curs" ? 2 : 3);
const ETIQ = { fet: "feta", en_curs: "en curs", pendent: "pendent" };
function divendres() {
  const d = new Date();
  d.setDate(d.getDate() + ((12 - d.getDay()) % 7 || 7));
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((x) => String(x).padStart(2, "0")).join("-");
}
function botoEnllac(text, href) {
  const a = el("a", text, "boto-contorn");
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}
async function publicaDeure(t, boto) {
  if (boto) boto.disabled = true;
  const r = await api("/api/classroom/tasca", { json: { classe: actual.codi, tasca: t.id } });
  if (boto) boto.disabled = false;
  if (!r.ok) { avis(r.error); return; }
  avis(`«${t.titol}» publicada a Classroom${t.data ? `, per al ${diaLlarg(t.data)}` : ""}.`);
  await carrega();
  carregaClassroom();
}

function targetaTasca(t) {
  const feta = t.fets >= t.total && t.total > 0;
  const tard = t.vencuda && !feta;
  const art = el("article", null, "tasca");
  art.append(el("h3", t.titol));
  const mode = (modesAssignats[t.conte] || "veu") === "lliure" ? "al seu aire" : "en veu alta";
  const meta = el("p", null, "tasca-meta");
  meta.append(`${t.grup ? `Grup ${t.grup}` : "Tota la classe"} · `);
  meta.append(el("span", t.data ? diaCurt(t.data) : "sense data", tard ? "tard" : ""));
  meta.append(` · ${mode}`);
  if (tard) meta.append(" · data passada");
  art.append(meta);
  if (t.nota) art.append(el("p", `«${t.nota}»`, "nota"));
  const prog = el("div", null, "progres");
  const pista = el("span", null, "pista");
  const ple = el("span", null, feta ? "fet" : "");
  ple.style.width = t.total ? `${Math.round((t.fets / t.total) * 100)}%` : "0";
  pista.append(ple);
  prog.append(pista, el("span", `${t.fets} de ${t.total} han acabat`, "nota"));
  art.append(prog);

  if (t.alumnes.length) {
    const det = el("details");
    det.append(el("summary", feta ? "Qui l'ha fet" : "Qui falta"));
    const qui = el("div", null, "pendents");
    for (const x of [...t.alumnes].sort((a, b) => ordreEstat(a) - ordreEstat(b))) {
      const b = el("button", x.alumne, `nom-enllac ${x.estat}`);
      b.type = "button";
      b.title = `${x.alumne}: ${x.endarrerida ? "endarrerida" : ETIQ[x.estat]} · ${x.pagines_llegides}/${t.pagines} pàgines`;
      b.onclick = () => obreFitxa(x.alumne, false, b);
      qui.append(b);
    }
    det.append(qui);
    art.append(det);
  }

  const acc = el("div", null, "tasca-accions no-imprimir");
  const classe = actual.codi;
  const enllac = enllacSaltacontes("/static/llegir/index.html", { conte: t.conte, classe, ...(mode === "al seu aire" ? { lliure: "1" } : {}) });
  if (t.classroom?.url) acc.append(botoEnllac("Obre a Classroom", t.classroom.url));
  else if (t.classroom) acc.append(el("span", "Publicada a Classroom", "nota"));
  else if (classroom?.connectat && classroom.vincle && !t.classroom) {
    const b = el("button", "Publica a Classroom", "boto-contorn");
    b.type = "button";
    b.title = `Publica-la a «${classroom.vincle.nom}» amb la data de lliurament`;
    b.onclick = () => publicaDeure(t, b);
    acc.append(b);
  } else if (!t.classroom) {
    acc.append(botoClassroom({ url: enllac, titol: `${t.grup ? `Grup ${t.grup} · ` : ""}Llegim: ${t.titol}`, tipus: "assignment",
      text: `${t.nota ? `${t.nota} ` : ""}Llegeix «${t.titol}» a Saltacontes${t.data ? ` abans del ${diaLlarg(t.data)}` : ""}. `
        + `Entra amb el teu nom i el codi de classe ${classe}.` }, "Classroom", "boto-contorn"));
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
  art.append(acc);
  return art;
}

function pintaTasques() {
  const actives = tasques.filter((t) => !t.vencuda || t.fets < t.total)
    .sort((a, b) => (a.data || "9999").localeCompare(b.data || "9999"));
  const passades = tasques.filter((t) => !actives.includes(t));
  $("tasques-buit").hidden = tasques.length > 0;
  $("llista-tasques").replaceChildren(...actives.map(targetaTasca));
  $("tasques-passades").hidden = !passades.length;
  $("n-passades").textContent = passades.length ? `(${passades.length})` : "";
  $("llista-passades").replaceChildren(...passades.map(targetaTasca));
}

// ---------- tale picker: a combobox (type to filter, arrows / Enter / Esc, tap) ----------
// The visible input only filters; the chosen tale id lives in the hidden #tasca-conte, which the rest of the code reads.
const entradaConte = $("tasca-conte-cerca");
const llistaConte = $("tasca-conte-llista");
let opcionsConte = []; // { id, titol, text, grup }
let visibles = [];     // the options now in the list
let actiu = -1;        // index in `visibles` of the highlighted one
let filtra = false;    // filter by what is typed (false just after opening or picking: show them all)

function pintaTriaConte() {
  const perId = new Map((totsContes || []).map((c) => [c.id, c]));
  const nom = (c) => `${c.titol} (${c.nivell_etiqueta || c.nivell})`;
  const assig = assignats.map((id) => perId.get(id)).filter(Boolean)
    .map((c) => ({ id: c.id, titol: c.titol, text: nom(c), grup: "Ja assignats" }));
  const resta = (totsContes || []).filter((c) => !assignats.includes(c.id)).sort((a, b) => a.titol.localeCompare(b.titol, "ca"))
    .map((c) => ({ id: c.id, titol: c.titol, text: nom(c), grup: "Tota la biblioteca" }));
  opcionsConte = [...assig, ...resta];
  const triat = $("tasca-conte").value;
  if (triat && !opcionsConte.some((o) => o.id === triat)) posaConte("");
}
function posaConte(id) {
  const o = opcionsConte.find((x) => x.id === id);
  $("tasca-conte").value = o ? o.id : "";
  entradaConte.value = o ? o.titol : "";
  modeDelConte();
}
function pintaLlistaConte() {
  const q = filtra ? norm(entradaConte.value.trim()) : "";
  visibles = opcionsConte.filter((o) => !q || norm(o.titol).includes(q));
  llistaConte.replaceChildren();
  let grup = null;
  visibles.forEach((o, i) => {
    if (o.grup !== grup && opcionsConte.some((x) => x.grup !== o.grup)) {
      grup = o.grup;
      const cap = el("li", grup, "combo-grup");
      cap.setAttribute("role", "presentation");
      llistaConte.append(cap);
    }
    const li = el("li", o.text, "combo-opcio");
    li.id = `tc-${i}`;
    li.setAttribute("role", "option");
    li.setAttribute("aria-selected", String(o.id === $("tasca-conte").value));
    li.onclick = () => { posaConte(o.id); tancaCombo(); };
    llistaConte.append(li);
  });
  if (!visibles.length) {
    const buit = el("li", q ? `Cap conte té «${entradaConte.value.trim()}» al títol.` : "Encara no s'ha carregat cap conte.", "combo-grup");
    buit.setAttribute("role", "presentation");
    llistaConte.append(buit);
  }
  actiu = -1;
  entradaConte.removeAttribute("aria-activedescendant");
}
function obreCombo() {
  pintaLlistaConte();
  llistaConte.hidden = false;
  entradaConte.setAttribute("aria-expanded", "true");
}
function tancaCombo() {
  llistaConte.hidden = true;
  entradaConte.setAttribute("aria-expanded", "false");
  entradaConte.removeAttribute("aria-activedescendant");
  actiu = -1;
  filtra = false;
}
function movCombo(d) {
  if (!visibles.length) return;
  actiu = (actiu + d + visibles.length) % visibles.length;
  llistaConte.querySelectorAll("[role=option]").forEach((li, i) => li.classList.toggle("actiu", i === actiu));
  const li = $(`tc-${actiu}`);
  entradaConte.setAttribute("aria-activedescendant", li.id);
  li.scrollIntoView({ block: "nearest" });
}
entradaConte.addEventListener("focus", () => { entradaConte.select(); if (llistaConte.hidden) obreCombo(); });
entradaConte.addEventListener("click", () => { if (llistaConte.hidden) obreCombo(); });
entradaConte.addEventListener("input", () => { filtra = true; obreCombo(); });
entradaConte.addEventListener("blur", () => {
  tancaCombo();
  const o = opcionsConte.find((x) => x.id === $("tasca-conte").value);
  if (o) entradaConte.value = o.titol; // an unfinished search goes back to the chosen tale
});
// keep the focus in the input while a finger or the mouse presses an option
llistaConte.addEventListener("mousedown", (e) => e.preventDefault());
entradaConte.addEventListener("keydown", (e) => {
  const oberta = !llistaConte.hidden;
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    if (!oberta) obreCombo();
    movCombo(e.key === "ArrowDown" ? 1 : -1);
  } else if (e.key === "Enter" && oberta) {
    e.preventDefault(); // never sends the form while the list is open
    const o = visibles[actiu >= 0 ? actiu : (filtra && visibles.length === 1 ? 0 : -1)];
    if (o) { posaConte(o.id); tancaCombo(); }
  } else if (e.key === "Escape" && oberta) {
    e.preventDefault(); // closes the list, not the dialog
    e.stopPropagation();
    tancaCombo();
  } else if (e.key === "Tab") tancaCombo();
});
function modeDelConte() {
  const m = modesAssignats[$("tasca-conte").value] || "veu";
  const r = document.querySelector(`input[name="tasca-mode"][value="${m}"]`);
  if (r) r.checked = true;
}
$("nova-tasca").onclick = () => {
  $("tasca-data").value = divendres();
  $("tasca-nota").value = "";
  $("tasca-error").textContent = "";
  posaConte("");
  tancaCombo();
  obreDialeg("d-tasca");
  entradaConte.focus();
};
$("form-tasca").onsubmit = async (e) => {
  e.preventDefault();
  const boto = $("crea-tasca");
  const conte = $("tasca-conte").value;
  if (!conte) { $("tasca-error").textContent = "Tria un conte de la llista: escriu part del títol i prem-lo."; entradaConte.focus(); return; }
  boto.disabled = true;
  const mode = document.querySelector('input[name="tasca-mode"]:checked').value;
  const r = await api("/api/mestre/tasques", { json: { classe: actual.codi, conte, grup: $("tasca-grup").value, data: $("tasca-data").value,
    nota: $("tasca-nota").value } });
  if (!r.ok) { boto.disabled = false; $("tasca-error").textContent = r.error; return; }
  // the task also fixes how the library opens that tale: write the mode into the assigned tales
  const ra = await api(`/api/mestre/assignats?${new URLSearchParams({ classe: actual.codi })}`);
  if (ra.ok) {
    const ids = ra.data.contes || [];
    const modes = { ...(ra.data.modes || {}), [conte]: mode };
    if ((ra.data.modes?.[conte] || "veu") !== mode || !ids.includes(conte)) {
      await api("/api/mestre/assignats", { json: { classe: actual.codi, contes: [...new Set([...ids, conte])].map((id) => ({ id, mode: modes[id] || "veu" })) } });
    }
  }
  if (!$("tasca-cr-caixa").hidden && $("tasca-cr").checked) await publicaDeure(r.data.tasca);
  boto.disabled = false;
  $("d-tasca").close();
  avis(`Tasca creada: «${r.data.tasca.titol}».`);
  await Promise.all([carrega(), carregaAssignats()]);
};

// ---------- start ----------
const inicial = neteja(new URLSearchParams(location.search).get("classe") || "");
{ // signed in with Google: bring the classes saved for this teacher and keep them in step from now on
  const jo = await api("/api/docent/jo");
  if (jo.ok && jo.data.connectat && jo.data.correu) {
    const sv = await api("/api/docent/classes");
    if (sv.ok) {
      const ll = classes();
      for (const c of sv.data.classes) if (!ll.some((x) => x.codi === c.codi)) ll.push({ codi: c.codi, nom: c.nom });
      enSessio = true;
      desaClasses(ll);
    }
  }
}
if (!classes().length) afegeixClasse(neteja(perfil().classe) || "DEMO", perfil().classe === "DEMO" ? "Classe de demostració" : "");
if (inicial) afegeixClasse(inicial);
$("auto").checked = localStorage.mestre_auto === "1";
$("auto").onchange();
triaClasse(inicial || localStorage.mestre_actual || classes()[0].codi).then(() => {
  // back from the Google sign-in: open the settings and drop the marker from the address
  const q = new URLSearchParams(location.search);
  if (!q.has("classroom")) return;
  $("obre-ajustos").click();
  if (q.has("classroom_error")) $("cr-estat").textContent = "No s'ha connectat amb Classroom: torna-ho a provar.";
  const u = new URL(location.href);
  u.searchParams.delete("classroom");
  u.searchParams.delete("classroom_error");
  history.replaceState(null, "", u);
});
estat($("estat"));
