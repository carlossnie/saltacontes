// Famílies: read-only reading report of one child (nickname + class code), same numbers as the teacher's view.
import { $, api, estat, perfil } from "/static/comu/api.js";
import { anuncia } from "/static/comu/anuncia.js";

const pct = (v) => (v == null ? "—" : `${Math.round(v * 100)} %`);
const num = (v) => (v == null ? "—" : String(Math.round(v * 10) / 10));
const minuts = (s) => (s == null ? "—" : s < 60 ? `${Math.round(s)} s` : `${Math.round(s / 6) / 10} min`);

function el(tag, text) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  return e;
}

function amaga() {
  for (const id of ["titol", "contes", "paraules", "buit", "imprimeix"]) $(id).hidden = true;
  $("resum").replaceChildren();
}

function pinta(a) {
  $("titol").textContent = `Informe de lectura de ${a.alumne}`;
  $("titol").hidden = false;
  $("imprimeix").hidden = false;
  for (const [v, nom] of [[a.pagines_llegides, "pàgines llegides"], [a.frases_llegides, "frases llegides"],
    [minuts(a.temps_s), "temps llegint"], [num(a.ppm_global), "paraules/minut"], [pct(a.precisio), "precisió"],
    [pct(a.comprensio), "comprensió"]]) {
    const d = el("div");
    d.append(el("b", v), el("span", nom));
    $("resum").append(d);
  }
  const ul = $("llista-contes");
  ul.replaceChildren(...a.contes.map((c) => el("li", `${c.titol}: ${c.pagines_llegides} de ${c.pagines} pàgines`)));
  $("contes").hidden = !a.contes.length;
  const p = $("llista-paraules");
  p.replaceChildren();
  if (a.paraules_consultades.length) p.append(el("li", `Ha buscat a la seva llengua: ${a.paraules_consultades.join(", ")}`));
  if (a.encallades.length) p.append(el("li", `Podeu practicar a casa: ${a.encallades.join(", ")}`));
  $("paraules").hidden = !p.children.length;
  anuncia(`Informe de lectura de ${a.alumne}`);
}

async function informe() {
  const alumne = $("alumne").value.trim();
  const classe = $("classe").value.trim();
  amaga();
  if (!alumne || !classe) {
    $("buit").textContent = "Escriviu el nom i el codi de classe.";
    $("buit").hidden = false;
    return;
  }
  const r = await api(`/api/familia/informe?${new URLSearchParams({ alumne, classe })}`);
  if (!r.ok) {
    $("buit").textContent = r.status === 404 ? "Encara no hi ha cap lectura amb aquest nom i codi de classe." : r.error;
    $("buit").hidden = false;
    return;
  }
  pinta(r.data);
}

const p = perfil();
const q = new URLSearchParams(location.search);
$("alumne").value = q.get("alumne") || (p.alumne !== "anonim" ? p.alumne : "") || "";
$("classe").value = q.get("classe") || p.classe || "";
$("form").onsubmit = (e) => { e.preventDefault(); informe(); };
$("imprimeix").onclick = () => window.print();
if ($("alumne").value && $("classe").value) informe();
estat($("estat"));
