// Mestres: class + per-child reading report (fluency, accuracy, time, pages, comprehension, words looked up),
// printable to paper/PDF with window.print() (print CSS in mestre.css hides the navigation).
import { $, api, estat, perfil } from "/static/comu/api.js";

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
  const obs = a.observacions;
  if (obs) {
    ul.append(el("li", `Possibles substitucions: ${obs.possibles_substitucions} · Possibles omissions: ${obs.possibles_omissions} · Paraules incompletes: ${obs.paraules_incompletes}`));
    ul.append(el("li", `Autocorreccions: ${obs.autocorreccions} · Paraules a practicar: ${llista(obs.paraules_a_practicar)}`));
    ul.append(el("li", `Corregides després d'escoltar: ${llista(obs.corregides_despres_escoltar)}`));
    ul.append(el("li", `Reconeixements incerts (separats de les observacions confirmades): ${obs.reconeixements_incerts}`));
  }
  d.append(ul, el("p", "Les coincidències inclouen aproximacions. Observacions basades en la transcripció automàtica: no són un diagnòstic clínic ni una puntuació validada de pronunciació.", "nota"));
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

$("classe").value = perfil().classe;
$("form").onsubmit = (e) => { e.preventDefault(); informe(); };
$("imprimeix").onclick = () => window.print();
$("cerca-contes").oninput = (e) => { filtreContes = e.target.value; pintaContes(classeActual); };
informe();
estat($("estat"));
