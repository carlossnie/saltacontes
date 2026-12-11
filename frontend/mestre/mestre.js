// Mestres: class report per child (fluency, comprehension, words looked up, where they get stuck).
import { $, api, estat, perfil } from "/static/comu/api.js";

const COLS = [["alumne", "Alumne"], ["frases_llegides", "Frases llegides"], ["ppm", "Paraules/minut"],
  ["comprensio", "Comprensió"], ["paraules_consultades", "Ha consultat"], ["encallades", "S'encalla a"]];

function cel(v, k) {
  if (v === null || v === undefined) return "—";
  if (k === "comprensio") return `${Math.round(v * 100)} %`;
  return Array.isArray(v) ? v.join(", ") : String(v);
}

async function informe() {
  const { data } = await api(`/api/mestre/informe?${new URLSearchParams({ classe: $("classe").value })}`);
  const t = $("informe");
  t.innerHTML = "";
  const cap = t.createTHead().insertRow();
  for (const [, nom] of COLS) {
    const th = document.createElement("th");
    th.style.textAlign = "left";
    th.textContent = nom;
    cap.appendChild(th);
  }
  for (const a of data.alumnes) {
    const r = t.insertRow();
    for (const [k] of COLS) r.insertCell().textContent = cel(a[k], k);
  }
  if (!data.alumnes.length) t.insertRow().insertCell().textContent = "Encara no hi ha lectures en aquesta classe.";
}

$("classe").value = perfil().classe;
$("form").onsubmit = (e) => { e.preventDefault(); informe(); };
informe();
estat($("estat"));
