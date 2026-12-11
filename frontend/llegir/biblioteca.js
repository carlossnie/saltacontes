// Library: the child's tales (assigned by the teacher first, then free choice) with level and pages read.
// A card opens the tale in the reader. Progress lives in the server's memory only (GET /api/llegir/biblioteca).
import { $, api, estat, perfil } from "/static/comu/api.js";

function targeta(c) {
  const li = document.createElement("li");
  const a = document.createElement("a");
  a.className = "llibre targeta";
  a.href = `/static/llegir/index.html?conte=${encodeURIComponent(c.id)}`;
  const h = document.createElement("h3");
  h.textContent = c.titol;
  const et = document.createElement("div");
  et.className = "etiquetes";
  const nivell = document.createElement("span");
  nivell.className = "etiqueta";
  nivell.textContent = c.nivell_etiqueta || `Nivell ${c.nivell}`;
  et.append(nivell);
  if (c.assignat) {
    const m = document.createElement("span");
    m.className = "etiqueta mestre";
    m.textContent = "Del mestre";
    et.append(m);
  }
  const fet = Math.min(c.pagines_llegides, c.pagines);
  const barra = document.createElement("div");
  barra.className = "barra";
  barra.setAttribute("role", "progressbar");
  barra.setAttribute("aria-valuemin", "0");
  barra.setAttribute("aria-valuemax", String(c.pagines));
  barra.setAttribute("aria-valuenow", String(fet));
  const ple = document.createElement("span");
  ple.style.width = `${c.pagines ? (100 * fet) / c.pagines : 0}%`;
  barra.append(ple);
  const nota = document.createElement("span");
  nota.className = "nota";
  nota.textContent = fet >= c.pagines ? "Acabat! ⭐" : fet ? `${fet} de ${c.pagines} pàgines` : `${c.pagines} pàgines · Comença!`;
  barra.setAttribute("aria-label", nota.textContent);
  a.append(h, et, barra, nota);
  li.append(a);
  return li;
}

const p = perfil();
$("hola").textContent = p.alumne === "anonim" ? "Tria un conte i llegeix-lo en veu alta." : `Hola, ${p.alumne}! Tria un conte i llegeix-lo en veu alta.`;
const q = new URLSearchParams({ alumne: p.alumne, classe: p.classe });
const r = await api(`/api/llegir/biblioteca?${q}`);
if (!r.ok) $("hola").textContent = r.error;
const contes = r.data?.contes || [];
const assignats = contes.filter((c) => c.assignat);
$("assignats").replaceChildren(...assignats.map(targeta));
$("del-mestre").hidden = !assignats.length;
$("tria-titol").textContent = assignats.length ? "📚 Altres contes" : "📚 Tria un conte";
$("lliures").replaceChildren(...contes.filter((c) => !c.assignat).map(targeta));
estat($("estat"));

// Free reading: the cards open the reader with ?lliure=1 (no word check, nothing recorded).
$("lliure").onchange = () => {
  for (const a of document.querySelectorAll("a.llibre")) {
    const u = new URL(a.href);
    if ($("lliure").checked) u.searchParams.set("lliure", "1"); else u.searchParams.delete("lliure");
    a.href = u.pathname + u.search;
  }
};
