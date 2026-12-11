// Mestres: class + per-child reading report (fluency, accuracy, time, pages, comprehension, words looked up),
// printable to paper/PDF with window.print() (print CSS in mestre.css hides the navigation).
import { $, api, estat, perfil } from "/static/comu/api.js";

const pct = (v) => (v == null ? "—" : `${Math.round(v * 100)} %`);
const num = (v) => (v == null ? "—" : String(Math.round(v * 10) / 10));
const minuts = (s) => (s == null ? "—" : s < 60 ? `${Math.round(s)} s` : `${Math.round(s / 6) / 10} min`);
const llista = (v) => (v && v.length ? v.join(", ") : "—");

const COLS = [["alumne", "Alumne", String], ["pagines_llegides", "Pàgines llegides", num],
  ["precisio", "Precisió", pct], ["ppm_global", "Paraules/minut", num], ["temps_s", "Temps llegint", minuts],
  ["comprensio", "Comprensió", pct], ["paraules_consultades", "Ha consultat", llista],
  ["encallades", "S'encalla a", llista]];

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
    [num(r.ppm_global), "paraules/minut"], [pct(r.precisio), "precisió"]]) {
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
  d.append(ul);
  d.hidden = false;
}

async function informe() {
  const classe = $("classe").value;
  const { data } = await api(`/api/mestre/informe?${new URLSearchParams({ classe })}`);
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
informe();
estat($("estat"));
