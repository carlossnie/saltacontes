// Library: all Saltacontes books (curated + corpus) with uniform covers, filters, teacher assignments and progress.
// Every card opens directly into the full Saltacontes reader (`/static/llegir/index.html?conte=<id>`).
import { $, api, estat, perfil } from "/static/comu/api.js";
import { demanaNom } from "/static/comu/classroom.js";

demanaNom();

const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

const filtres = { q: "", edat: "", nivell: "", tipus: "", genere: "", epoca: "", ordena: "destacats" };
let tots = [];
let catalegs = { tipus: {}, generes: {}, epoques: {}, nivells: {} };
let filtratsActuals = [];

const nomDe = (grup, clau) => (catalegs[grup] && catalegs[grup][clau]) || clau;

function enllacConte(id) {
  const u = new URL("/static/llegir/index.html", location.origin);
  u.searchParams.set("conte", id);
  if ($("lliure").checked) u.searchParams.set("lliure", "1");
  return u.pathname + u.search;
}

function targeta(c) {
  const li = document.createElement("li");
  const a = document.createElement("a");
  a.className = "llibre targeta";
  a.href = enllacConte(c.id);

  const marc = document.createElement("div");
  marc.className = "portada-marc";
  const img = document.createElement("img");
  img.className = "portada";
  img.src = c.portada || `/static/comu/portades/${c.id}.webp`;
  img.alt = "";
  img.loading = "lazy";
  img.decoding = "async";
  img.width = 400;
  img.height = 400;
  marc.append(img);

  if (c.edat_min != null && c.edat_max != null) {
    const ed = document.createElement("span");
    ed.className = "portada-edat";
    ed.textContent = c.edat_min === c.edat_max ? `${c.edat_min} anys` : `${c.edat_min}–${c.edat_max} anys`;
    marc.append(ed);
  }

  const et = document.createElement("div");
  et.className = "etiquetes";
  if (c.assignat) {
    const m = document.createElement("span");
    m.className = "etiqueta mestre";
    m.textContent = "Del mestre";
    et.append(m);
  }
  if (c.data_lliurament && c.pagines_llegides < c.pagines) {
    const d = document.createElement("span");
    d.className = "etiqueta mestre";
    d.textContent = `📅 Per al ${new Date(`${c.data_lliurament}T12:00`).toLocaleDateString("ca", { day: "numeric", month: "short" })}`;
    et.append(d);
  }
  if (c.destacat) {
    const o = document.createElement("span");
    o.className = "etiqueta original";
    o.textContent = "⭐ Interactiu";
    et.append(o);
  }
  const nivell = document.createElement("span");
  nivell.className = "etiqueta";
  nivell.textContent = c.nivell_etiqueta || `Nivell ${c.nivell}`;
  et.append(nivell);
  if (c.tipus) {
    const tp = document.createElement("span");
    tp.className = "etiqueta";
    tp.textContent = nomDe("tipus", c.tipus);
    et.append(tp);
  }
  if (c.epoca && !c.destacat) {
    const ep = document.createElement("span");
    ep.className = "etiqueta epoca";
    ep.textContent = nomDe("epoques", c.epoca);
    et.append(ep);
  }

  const h = document.createElement("h3");
  h.textContent = c.titol;

  const autor = document.createElement("p");
  autor.className = "llibre-autor";
  autor.textContent = c.autor || "";

  const resum = document.createElement("p");
  resum.className = "llibre-resum";
  resum.textContent = c.resum || "";

  const fet = Math.min(c.pagines_llegides || 0, c.pagines || 0);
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
  nota.textContent = fet >= c.pagines && c.pagines > 0 ? "Acabat! ⭐" : fet ? `${fet} de ${c.pagines} pàgines` : `${c.pagines} pàgines · Comença!`;
  barra.setAttribute("aria-label", nota.textContent);

  a.append(marc, et, h, autor, resum, barra, nota);
  li.append(a);
  return li;
}

function ompleSelect(sel, entrades, etiquetaTots) {
  const previ = sel.value;
  sel.replaceChildren();
  sel.add(new Option(etiquetaTots, ""));
  for (const [k, v] of entrades) sel.add(new Option(v, k));
  sel.value = previ;
}

function pintaBotonsEdat(edats) {
  const cont = $("edats-botons");
  cont.replaceChildren();
  const crea = (val, txt) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "secundari pill";
    b.textContent = txt;
    b.setAttribute("aria-pressed", String(filtres.edat === val));
    b.onclick = () => { filtres.edat = val; pintaBotonsEdat(edats); aplicaFiltres(); };
    cont.append(b);
  };
  crea("", "Totes");
  for (const a of edats) crea(String(a), `${a} anys`);
}

function aplicaFiltres() {
  const lliuresBase = tots.filter((c) => !c.assignat);
  const termes = norm(filtres.q).split(/\s+/).filter(Boolean);
  const edatNum = filtres.edat ? Number(filtres.edat) : null;

  const llista = lliuresBase.filter((c) => {
    if (edatNum !== null && !(c.edat_min <= edatNum && edatNum <= c.edat_max)) return false;
    if (filtres.nivell !== "" && String(c.nivell) !== filtres.nivell) return false;
    if (filtres.tipus && c.tipus !== filtres.tipus) return false;
    if (filtres.genere && !(c.generes || [c.genere]).includes(filtres.genere)) return false;
    if (filtres.epoca && c.epoca !== filtres.epoca) return false;
    if (termes.length) {
      const blob = norm(`${c.titol} ${c.autor || ""} ${c.resum || ""}`);
      if (!termes.every((t) => blob.includes(t))) return false;
    }
    return true;
  });

  if (filtres.ordena === "titol") llista.sort((a, b) => norm(a.titol).localeCompare(norm(b.titol)));
  else if (filtres.ordena === "edat") llista.sort((a, b) => (a.edat_min - b.edat_min) || norm(a.titol).localeCompare(norm(b.titol)));
  else if (filtres.ordena === "curts") llista.sort((a, b) => (a.pagines - b.pagines) || norm(a.titol).localeCompare(norm(b.titol)));
  else if (filtres.ordena === "llargs") llista.sort((a, b) => (b.pagines - a.pagines) || norm(a.titol).localeCompare(norm(b.titol)));
  else llista.sort((a, b) => (Number(Boolean(b.destacat)) - Number(Boolean(a.destacat))) || (a.nivell - b.nivell) || norm(a.titol).localeCompare(norm(b.titol)));

  filtratsActuals = llista;
  $("comptador").textContent = `Mostrant ${llista.length} de ${lliuresBase.length} contes`;
  $("buit").hidden = llista.length > 0;
  $("atzar").disabled = llista.length === 0;

  const frag = document.createDocumentFragment();
  for (const c of llista) frag.append(targeta(c));
  $("lliures").replaceChildren(frag);
}

const p = perfil();
$("hola").textContent = p.alumne === "anonim" ? "Tria un conte i llegeix-lo en veu alta." : `Hola, ${p.alumne}! Tria un conte i llegeix-lo en veu alta.`;
const q = new URLSearchParams({ alumne: p.alumne, classe: p.classe });
const r = await api(`/api/llegir/biblioteca?${q}`);
if (!r.ok) $("hola").textContent = r.error;
tots = r.data?.contes || [];
catalegs = r.data?.catalegs || catalegs;
const edats = r.data?.edats || [3, 4, 5, 6, 7, 8];

ompleSelect($("nivell"), Object.entries(catalegs.nivells || {}), "Tots els nivells");
// a level group's link from Classroom (`?nivell=`) opens the library on that level
const nivellURL = new URLSearchParams(location.search).get("nivell");
if (nivellURL && catalegs.nivells && nivellURL in catalegs.nivells) { filtres.nivell = nivellURL; $("nivell").value = nivellURL; }
ompleSelect($("tipus"), Object.entries(catalegs.tipus || {}), "Tots els tipus");
ompleSelect($("genere"), Object.entries(catalegs.generes || {}), "Tots els gèneres");
ompleSelect($("epoca"), Object.entries(catalegs.epoques || {}), "Totes les èpoques");
pintaBotonsEdat(edats);

const assignats = tots.filter((c) => c.assignat);
$("assignats").replaceChildren(...assignats.map(targeta));
$("del-mestre").hidden = !assignats.length;
$("tria-titol").textContent = assignats.length ? "📚 Altres contes" : "📚 Tria un conte";
aplicaFiltres();
estat($("estat"));

let timer = null;
$("q").addEventListener("input", (ev) => {
  filtres.q = ev.target.value;
  clearTimeout(timer);
  timer = setTimeout(aplicaFiltres, 120);
});
for (const id of ["nivell", "tipus", "genere", "epoca", "ordena"]) {
  $(id).addEventListener("change", (ev) => { filtres[id] = ev.target.value; aplicaFiltres(); });
}
$("neteja").onclick = () => {
  Object.assign(filtres, { q: "", edat: "", nivell: "", tipus: "", genere: "", epoca: "", ordena: "destacats" });
  $("q").value = "";
  for (const id of ["nivell", "tipus", "genere", "epoca"]) $(id).value = "";
  $("ordena").value = "destacats";
  pintaBotonsEdat(edats);
  aplicaFiltres();
};
$("atzar").onclick = () => {
  if (!filtratsActuals.length) return;
  const triat = filtratsActuals[Math.floor(Math.random() * filtratsActuals.length)];
  location.href = enllacConte(triat.id);
};

// Free reading: update card links with ?lliure=1 (no word check, nothing recorded).
$("lliure").onchange = () => {
  for (const a of document.querySelectorAll("a.llibre")) {
    const u = new URL(a.href);
    if ($("lliure").checked) u.searchParams.set("lliure", "1"); else u.searchParams.delete("lliure");
    a.href = u.pathname + u.search;
  }
};
