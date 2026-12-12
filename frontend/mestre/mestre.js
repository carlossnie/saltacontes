// Mestres: class + per-child reading report (fluency, accuracy, time, pages, comprehension, words looked up),
// printable to paper/PDF with window.print() (print CSS in mestre.css hides the navigation).
import { $, api, estat, perfil } from "/static/comu/api.js";
import { botoClassroom, enllacSaltacontes } from "/static/comu/classroom.js";

const pct = (v) => (v == null ? "—" : `${Math.round(v * 100)} %`);
const num = (v) => (v == null ? "—" : String(Math.round(v * 10) / 10));
const minuts = (s) => (s == null ? "—" : s < 60 ? `${Math.round(s)} s` : `${Math.round(s / 6) / 10} min`);
const llista = (v) => (v && v.length ? v.join(", ") : "—");

const COLS = [["alumne", "Alumne", String], ["pagines_llegides", "Pàgines llegides", num],
  ["precisio", "Coincidència amb el text", pct], ["ppm_global", "Paraules/minut", num], ["temps_s", "Temps llegint", minuts],
  ["comprensio", "Comprensió", pct], ["paraules_consultades", "Ha consultat", llista],
  ["encallades", "Sense coincidència", llista]];

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

function resum(r) {
  const s = $("resum");
  s.replaceChildren();
  if (!r) return;
  for (const [v, nom] of [[r.alumnes, "alumnes"], [r.pagines_llegides, "pàgines llegides"],
    [minuts(r.temps_s), "temps llegint"], [r.paraules_consultades, "paraules consultades"],
    [num(r.ppm_global), "paraules/minut"], [pct(r.precisio), "coincidència amb el text"]]) {
    const d = el("div");
    d.append(el("b", v), el("span", nom));
    s.append(d);
  }
}

function detall(a) {
  const d = $("detall");
  d.replaceChildren(el("h3", `Informe de ${a.alumne}`));
  const ul = el("ul");
  for (const [k, nom, f] of COLS.slice(1)) ul.append(el("li", `${nom}: ${f(a[k])}`));
  ul.append(el("li", `Frases llegides: ${a.frases_llegides} (${a.intents} intents)`));
  const aprox = a.paraules_aproximades;
  ul.append(el("li", `Coincidències directes: ${a.paraules_encertades - aprox} · Aproximades: ${aprox}`));
  ul.append(el("li", `Avanços amb ajuda: ${a.avancos_assistits} (no compten com a frases llegides)`));
  d.append(ul, el("p", "Les coincidències inclouen aproximacions. El reconeixement pot fallar i no avalua la pronunciació.", "nota"));
  d.hidden = false;
}

let totsContes = null;
let assignatsIds = [];
let assignatsSeq = 0;
let filtreContes = "";
let classeActual = "DEMO";

const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

function textAssignats(classe, n) {
  if (!n) return `Cap conte assignat a la classe ${classe}.`;
  return n === 1 ? `1 conte assignat a la classe ${classe}.` : `${n} contes assignats a la classe ${classe}.`;
}

function pintaContes(classe) {
  classeActual = classe;
  const ul = $("llista-contes");
  ul.replaceChildren();
  const marcats = new Set(assignatsIds);
  const q = norm(filtreContes);
  const base = (totsContes || []).filter((c) => !q || norm(`${c.titol} ${c.autor || ""} ${c.nivell_etiqueta || ""}`).includes(q));
  base.sort((a, b) => (Number(marcats.has(b.id)) - Number(marcats.has(a.id))));
  const frag = document.createDocumentFragment();
  for (const c of base) {
    const li = el("li");
    const lab = el("label", null, "conte-opcio");
    const chk = el("input");
    chk.type = "checkbox";
    chk.value = c.id;
    chk.checked = marcats.has(c.id);
    chk.onchange = async () => {
      const abans = [...assignatsIds];
      const seg = chk.checked
        ? (assignatsIds.includes(c.id) ? assignatsIds : [...assignatsIds, c.id])
        : assignatsIds.filter((x) => x !== c.id);
      assignatsIds = seg;
      const seq = ++assignatsSeq;
      const r = await api("/api/mestre/assignats", { json: { classe, contes: seg } });
      if (seq !== assignatsSeq) return;
      if (!r.ok) {
        chk.checked = !chk.checked;
        assignatsIds = abans;
        $("assignats-estat").textContent = r.error;
        return;
      }
      assignatsIds = r.data?.contes || seg;
      $("assignats-estat").textContent = `Desat · ${textAssignats(classe, assignatsIds.length)}`;
      pintaClassroom(classe);
    };
    const img = document.createElement("img");
    img.className = "conte-mini";
    img.src = c.portada || `/static/comu/portades/${c.id}.webp`;
    img.alt = "";
    img.loading = "lazy";
    img.width = 45;
    img.height = 45;
    const info = el("span", null, "conte-info");
    const meta = el("span", null, "conte-meta");
    meta.append(el("span", c.nivell_etiqueta || `Nivell ${c.nivell}`, "etiqueta"), el("span", `${c.pagines} pàg.`));
    info.append(el("strong", c.titol), meta);
    lab.append(chk, img, info);
    li.append(lab);
    frag.append(li);
  }
  ul.append(frag);
  $("assignats-estat").textContent = textAssignats(classe, assignatsIds.length);
  pintaClassroom(classe);
}

async function carregaAssignats(classe) {
  const [rc, ra] = await Promise.all([
    totsContes ? Promise.resolve({ ok: true, data: { contes: totsContes } }) : api("/api/llegir/contes"),
    api(`/api/mestre/assignats?${new URLSearchParams({ classe })}`),
  ]);
  if (!rc.ok) { $("assignats-estat").textContent = rc.error; return; }
  totsContes = rc.data?.contes || [];
  if (!ra.ok) { $("assignats-estat").textContent = ra.error; return; }
  assignatsIds = ra.data?.contes || [];
  pintaContes(classe);
}

async function informe() {
  const classe = $("classe").value.trim() || perfil().classe;
  $("classe").value = classe;
  const [{ data }] = await Promise.all([
    api(`/api/mestre/informe?${new URLSearchParams({ classe })}`),
    carregaAssignats(classe),
  ]);
  informeActual = data?.alumnes?.length ? data : null;
  pintaClassroom(classe);
  const alumnes = (data && data.alumnes) || [];
  $("titol").textContent = `Informe de lectura · classe ${classe}`;
  resum(alumnes.length ? data.classe_resum : null);
  $("buit").hidden = alumnes.length > 0;
  $("detall").hidden = true;
  const t = $("informe");
  t.replaceChildren();
  t.hidden = !alumnes.length;
  const cap = t.createTHead().insertRow();
  for (const [, nom] of COLS) cap.append(el("th", nom));
  const cos = t.createTBody();
  for (const a of alumnes) {
    const r = cos.insertRow();
    COLS.forEach(([k, nom, f], i) => {
      const c = r.insertCell();
      c.dataset.etiqueta = nom;
      if (i === 0) {
        const l = el("a", a.alumne);
        l.tabIndex = 0;
        l.onclick = async () => {
          const { ok, data: x } = await api(`/api/mestre/alumne?${new URLSearchParams({ alumne: a.alumne, classe })}`);
          if (ok) { t.querySelectorAll("tr").forEach((q) => q.classList.remove("triat")); r.classList.add("triat"); detall(x); }
        };
        l.onkeydown = (e) => { if (e.key === "Enter") l.onclick(); };
        c.append(l);
      } else c.textContent = f(a[k]);
    });
  }
}

// Google Classroom (comu/classroom.js): the class library as material, the class code as an announcement, a
// class-level summary (no child named) and a reading plan: one assignment per assigned tale, one tale a week per level
// group. Only links, the class code and class totals leave Saltacontes.
let informeActual = null;

const dataCurta = (d) => d.toLocaleDateString("ca", { day: "numeric", month: "long" });

function textResum(classe) {
  const r = informeActual?.classe_resum;
  if (!r) return null;
  const compta = new Map();
  for (const a of informeActual.alumnes || []) for (const w of a.encallades || []) compta.set(w, (compta.get(w) || 0) + 1);
  const dificils = [...compta].sort((x, y) => y[1] - x[1]).slice(0, 5).map(([w]) => w);
  return [`Aquesta setmana a Saltacontes, la classe ${classe} ha llegit ${r.pagines_llegides} pàgines`
    + ` durant ${minuts(r.temps_s)}`
    + (r.paraules_consultades ? ` i ha consultat ${r.paraules_consultades} paraules a la seva llengua.` : "."),
  dificils.length ? `Paraules per practicar junts: ${dificils.join(", ")}.` : "", "Molt bona feina, lectors!"]
    .filter(Boolean).join(" ");
}

function pintaClassroom(classe) {
  const biblio = enllacSaltacontes("/static/llegir/biblioteca.html", { classe });
  const botons = [
    botoClassroom({ url: biblio, titol: "Biblioteca de Saltacontes", tipus: "material",
      text: `Els contes de la nostra classe. Codi de classe: ${classe}` }, "📚 Comparteix la biblioteca"),
    botoClassroom({ url: enllacSaltacontes("/", { classe }), titol: "Entrem a Saltacontes", tipus: "announcement",
      text: `Obre Saltacontes, escriu el teu nom i el codi de classe ${classe}.` }, "📣 Anuncia el codi de classe")];
  const resum = textResum(classe);
  if (resum) {
    botons.push(botoClassroom({ url: biblio, titol: "Com hem llegit aquesta setmana", tipus: "announcement", text: resum },
      "📝 Publica el resum de la classe"));
  }
  $("classroom-classe").replaceChildren(...botons);

  const inici = $("pla-inici").value ? new Date(`${$("pla-inici").value}T12:00`) : null;
  const perId = new Map((totsContes || []).map((c) => [c.id, c]));
  const grups = new Map(); // level label → tales, in the teacher's order
  for (const id of assignatsIds) {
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
      text: `Contes del teu nivell (${grup}) a Saltacontes. Codi de classe: ${classe}` }, "📚 Biblioteca del grup"));
    const ul = el("ul", null, "classroom-contes");
    contes.forEach((c, n) => {
      const dia = inici ? new Date(inici.getTime() + n * 7 * 864e5) : null;
      const li = el("li");
      li.append(el("strong", `Setmana ${n + 1}: ${c.titol}`), el("span", dia ? `setmana del ${dataCurta(dia)}` : "", "nota"), botoClassroom({
        url: enllacSaltacontes("/static/llegir/index.html", { conte: c.id, classe }),
        titol: `Setmana ${n + 1} · Llegim: ${c.titol}`, tipus: "assignment",
        text: `Llegeix «${c.titol}» en veu alta a Saltacontes${dia ? ` durant la setmana del ${dataCurta(dia)}` : ""}.`
          + " Després fes-ne els jocs i parla amb el seu personatge. Quan acabis, prem «Lliura a Classroom»." },
      "🎓 Crea la tasca"));
      ul.append(li);
    });
    caixa.append(cap, ul);
  }
  $("classroom-buit").hidden = grups.size > 0;
}

$("classe").value = perfil().classe;
$("form").onsubmit = (e) => { e.preventDefault(); informe(); };
$("imprimeix").onclick = () => window.print();
// reading plan starts next Monday unless the teacher picks a date
const dilluns = new Date();
dilluns.setDate(dilluns.getDate() + ((8 - dilluns.getDay()) % 7 || 7));
$("pla-inici").value = [dilluns.getFullYear(), dilluns.getMonth() + 1, dilluns.getDate()].map((x) => String(x).padStart(2, "0")).join("-");
$("pla-inici").onchange = () => pintaClassroom(classeActual);
$("cerca-contes").oninput = (e) => { filtreContes = e.target.value; pintaContes(classeActual); };
informe();
estat($("estat"));
