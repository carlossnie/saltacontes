// Corpus playground: uniform cover grid, faceted filtering and Saltacontes-ready page reader.
// Plain ES module, no inline scripts, textContent only (never innerHTML with data).
import { $, api, estat, veu } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";

const estatFiltres = {
  q: "",
  edat: "",
  nivell: "",
  tipus: "",
  genere: "",
  epoca: "",
  font: "",
  ordena: "edat",
};

let catalegs = { tipus: {}, generes: {}, epoques: {}, nivells: {} };
let darrersContes = [];
let timerCerca = null;
let audioActual = null;
let conteObert = null;
let paginaActual = 0;
let modeVista = "pagines";
let tornEscena = 0;

const lector = $("lector");

// Fallback light-dismiss for browsers without native <dialog closedby="any">.
if (!("closedBy" in HTMLDialogElement.prototype)) {
  const fora = (ev, dlg) => {
    const r = dlg.getBoundingClientRect();
    return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom;
  };
  let premutFora = false;
  lector.addEventListener("pointerdown", (ev) => { premutFora = fora(ev, lector); });
  lector.addEventListener("pointerup", (ev) => {
    if (premutFora && fora(ev, lector)) lector.close();
    premutFora = false;
  });
}

function paraAudio() {
  if (audioActual) {
    audioActual.pause();
    audioActual = null;
  }
  $("lector-escolta").textContent = "🔊 Escolta";
}

lector.addEventListener("close", () => {
  lector.returnValue = "";
  tornEscena++;
  paraAudio();
});

function etiqueta(text, classe = "") {
  const span = document.createElement("span");
  span.className = classe ? `pg-badge ${classe}` : "pg-badge";
  span.textContent = text;
  return span;
}

function nomDe(grup, clau) {
  return (catalegs[grup] && catalegs[grup][clau]) || String(clau);
}

function nomNivellCurt(n) {
  if (n === 0) return "Nivell 0 · P3–P5";
  if (n === 1) return "Nivell 1 · 1r–2n";
  return `Nivell ${n} · 3r–4t`;
}

function ompleSelect(selectEl, opcions, etiquetaTots, comptadors = {}) {
  const valorPrevi = selectEl.value;
  selectEl.replaceChildren();
  selectEl.add(new Option(etiquetaTots, ""));
  for (const [clau, nom] of opcions) {
    const n = comptadors[clau] ?? 0;
    selectEl.add(new Option(`${nom} (${n})`, clau));
  }
  selectEl.value = valorPrevi;
}

function pintaBotonsEdat(edats, comptadors = {}) {
  const cont = $("edats-botons");
  cont.replaceChildren();

  const crea = (valor, text) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "secundari pg-pill";
    b.textContent = text;
    b.setAttribute("aria-pressed", String(estatFiltres.edat === valor));
    b.addEventListener("click", () => {
      estatFiltres.edat = valor;
      carrega();
    });
    cont.appendChild(b);
  };

  crea("", "Totes");
  for (const a of edats) {
    const k = String(a);
    const n = comptadors[k] ?? 0;
    crea(k, `${a} anys (${n})`);
  }
}

function creaTargeta(c) {
  const li = document.createElement("li");
  li.className = "pg-card";

  const boto = document.createElement("button");
  boto.type = "button";
  boto.className = "pg-card-boto";
  boto.addEventListener("click", () => obreConte(c.id));

  const marc = document.createElement("div");
  marc.className = "pg-portada-marc";

  const img = document.createElement("img");
  img.className = "pg-portada";
  img.src = c.portada;
  img.alt = "";
  img.loading = "lazy";
  img.decoding = "async";
  img.width = 400;
  img.height = 400;

  const rang = c.edat_min === c.edat_max ? `${c.edat_min} anys` : `${c.edat_min}–${c.edat_max} anys`;
  const edatPill = document.createElement("span");
  edatPill.className = "pg-portada-edat";
  edatPill.textContent = rang;
  marc.append(img, edatPill);

  const badges = document.createElement("div");
  badges.className = "pg-badges";
  badges.appendChild(etiqueta(nomNivellCurt(c.nivell), "nivell"));
  badges.appendChild(etiqueta(nomDe("tipus", c.tipus), "tipus"));
  badges.appendChild(etiqueta(nomDe("epoques", c.epoca), "epoca"));
  if (c.generes && c.generes.length) {
    badges.appendChild(etiqueta(nomDe("generes", c.generes[0]), "genere"));
  }

  const titol = document.createElement("h2");
  titol.className = "pg-card-titol";
  titol.textContent = c.titol;

  const autor = document.createElement("p");
  autor.className = "pg-card-autor";
  autor.textContent = c.autor;

  const resum = document.createElement("p");
  resum.className = "pg-card-resum";
  resum.textContent = c.resum;

  const peu = document.createElement("div");
  peu.className = "pg-card-peu";
  const info = document.createElement("span");
  info.textContent = `${c.n_pagines} pàg. · ${c.n_frases} fr. · ~${c.temps_lectura_min} min`;
  const font = document.createElement("span");
  font.textContent = c.font_nom;
  peu.append(info, font);

  boto.append(marc, badges, titol, autor, resum, peu);
  li.appendChild(boto);
  return li;
}

function pintaResultats(data) {
  catalegs = data.catalegs || catalegs;
  darrersContes = data.contes || [];
  const fac = data.faceta || {};

  pintaBotonsEdat(data.edats || [3, 4, 5, 6, 7, 8], fac.edats);
  ompleSelect($("nivell"), Object.entries(catalegs.nivells || {}), "Tots els nivells", fac.nivells);
  ompleSelect($("tipus"), Object.entries(catalegs.tipus || {}), "Tots els tipus", fac.tipus);
  ompleSelect($("genere"), Object.entries(catalegs.generes || {}), "Tots els gèneres", fac.generes);
  ompleSelect($("epoca"), Object.entries(catalegs.epoques || {}), "Totes les èpoques", fac.epoques);
  ompleSelect(
    $("font"),
    (data.fonts || []).map((f) => [f.id, f.nom]),
    "Totes les fonts",
    fac.fonts,
  );

  $("resum-comptador").textContent = `Mostrant ${data.filtrats} de ${data.total} contes`;
  $("atzar").disabled = darrersContes.length === 0;
  $("buit").hidden = darrersContes.length > 0;

  const llista = $("llista");
  llista.replaceChildren();
  const frag = document.createDocumentFragment();
  for (const c of darrersContes) frag.appendChild(creaTargeta(c));
  llista.appendChild(frag);
}

async function carrega() {
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(estatFiltres)) {
    if (v !== "") params.set(k, v);
  }
  const { ok, data, error } = await api(`/api/corpus/contes?${params.toString()}`);
  if (!ok) {
    $("resum-comptador").textContent = error;
    return;
  }
  pintaResultats(data);
}

async function pintaPaginaActual() {
  if (!conteObert) return;
  const pagines = conteObert.pagines || [];
  const frases = conteObert.frases || [];
  const total = pagines.length;
  if (!total) return;

  paginaActual = Math.max(0, Math.min(paginaActual, total - 1));
  const pag = pagines[paginaActual];

  $("pag-indicador").textContent = `Pàgina ${paginaActual + 1} de ${total} · ${pag.frases.length} ${pag.frases.length === 1 ? "frase" : "frases"}`;
  $("pag-ant").disabled = paginaActual <= 0;
  $("pag-seg").disabled = paginaActual >= total - 1;

  const contFrases = $("lector-pagina-frases");
  contFrases.replaceChildren();
  for (const idx of pag.frases) {
    const f = frases[idx];
    if (!f) continue;
    const p = document.createElement("p");
    p.className = "pg-frase-app";
    const num = document.createElement("span");
    num.className = "pg-frase-num";
    num.textContent = `#${idx + 1}`;
    p.append(num, document.createTextNode(f.text));
    contFrases.appendChild(p);
  }

  const escEl = $("lector-escenari");
  const meu = ++tornEscena;
  if (pag.escena) {
    escEl.hidden = false;
    escEl.replaceChildren();
    await pinta(escEl, pag.escena, { text: false }).catch(() => {});
    if (meu !== tornEscena) return;
  } else {
    escEl.hidden = true;
    escEl.replaceChildren();
  }
}

function pintaTextComplet() {
  if (!conteObert) return;
  const cos = $("lector-cos");
  cos.replaceChildren();
  const pagines = conteObert.pagines || [];
  pagines.forEach((pag, idx) => {
    const sec = document.createElement("div");
    sec.className = "pg-bloc-pag";
    const tag = document.createElement("span");
    tag.className = "pg-bloc-pag-etiqueta";
    tag.textContent = `Pàgina ${idx + 1} (${pag.frases.length} ${pag.frases.length === 1 ? "frase" : "frases"})${pag.escena ? " · 🎬 escena 2D" : ""}`;
    const p = document.createElement("p");
    p.textContent = pag.text;
    sec.append(tag, p);
    cos.appendChild(sec);
  });
  cos.scrollTop = 0;
}

function aplicaModeVista(nouMode) {
  modeVista = nouMode;
  const esPagines = modeVista === "pagines";
  $("mode-pagines").setAttribute("aria-pressed", String(esPagines));
  $("mode-complet").setAttribute("aria-pressed", String(!esPagines));
  $("vista-pagines").hidden = !esPagines;
  $("lector-cos").hidden = esPagines;
  if (esPagines) pintaPaginaActual();
  else pintaTextComplet();
}

async function obreConte(id) {
  paraAudio();
  const { ok, data, error } = await api(`/api/corpus/contes/${encodeURIComponent(id)}`);
  if (!ok) {
    $("resum-comptador").textContent = error;
    return;
  }
  conteObert = data;
  paginaActual = 0;

  $("lector-portada").src = data.portada;
  $("lector-titol").textContent = data.titol;
  $("lector-autor").textContent = `${data.autor} · ${data.n_pagines} pàgines · ${data.n_frases} frases · ~${data.temps_lectura_min} min`;

  const meta = $("lector-meta");
  meta.replaceChildren();
  const rang = data.edat_min === data.edat_max ? `${data.edat_min} anys` : `${data.edat_min}–${data.edat_max} anys`;
  meta.appendChild(etiqueta(rang, "edat"));
  meta.appendChild(etiqueta(nomNivellCurt(data.nivell), "nivell"));
  meta.appendChild(etiqueta(nomDe("tipus", data.tipus), "tipus"));
  meta.appendChild(etiqueta(nomDe("epoques", data.epoca), "epoca"));
  for (const g of data.generes || []) meta.appendChild(etiqueta(nomDe("generes", g), "genere"));
  if (data.escenes_detectades > 0) {
    meta.appendChild(etiqueta(`🎬 ${data.escenes_detectades}/${data.n_pagines} escenes 2D`));
  }

  const enllac = $("lector-font");
  enllac.href = data.font_url;
  enllac.textContent = `${data.font_nom} ↗`;
  $("lector-copia").textContent = "📋 Copia JSON app";

  if (!lector.open) lector.showModal();
  aplicaModeVista(modeVista);
}

$("mode-pagines").addEventListener("click", () => aplicaModeVista("pagines"));
$("mode-complet").addEventListener("click", () => aplicaModeVista("complet"));
$("pag-ant").addEventListener("click", () => { paraAudio(); paginaActual--; pintaPaginaActual(); });
$("pag-seg").addEventListener("click", () => { paraAudio(); paginaActual++; pintaPaginaActual(); });

$("lector-copia").addEventListener("click", async () => {
  if (!conteObert) return;
  const payload = {
    id: conteObert.id,
    titol: conteObert.titol,
    nivell: conteObert.nivell,
    font: conteObert.font_url,
    portada: conteObert.portada,
    frases: conteObert.frases,
    pagines: (conteObert.pagines || []).map((p) => ({ frases: p.frases })),
  };
  try {
    await navigator.clipboard.writeText(JSON.stringify(payload, null, 2));
    $("lector-copia").textContent = "✅ JSON copiat";
  } catch {
    $("lector-copia").textContent = "No s'ha pogut copiar";
  }
});

$("lector-escolta").addEventListener("click", async () => {
  if (audioActual) {
    paraAudio();
    return;
  }
  if (!conteObert) return;
  const boto = $("lector-escolta");
  boto.disabled = true;
  boto.textContent = "⏳ Generant veu…";
  const textEscoltar = modeVista === "pagines" && conteObert.pagines?.[paginaActual]
    ? conteObert.pagines[paginaActual].text
    : `${conteObert.titol}. ${(conteObert.paragrafs || []).join(" ").slice(0, 700)}`;
  const a = await veu(textEscoltar);
  boto.disabled = false;
  if (!a) {
    boto.textContent = "🔇 Veu no disponible";
    return;
  }
  audioActual = a;
  boto.textContent = "⏹ Atura";
  a.addEventListener("ended", paraAudio);
  a.addEventListener("error", paraAudio);
  await a.play().catch(paraAudio);
});

$("q").addEventListener("input", (ev) => {
  estatFiltres.q = ev.target.value.trim();
  clearTimeout(timerCerca);
  timerCerca = setTimeout(carrega, 150);
});

for (const id of ["nivell", "tipus", "genere", "epoca", "font", "ordena"]) {
  $(id).addEventListener("change", (ev) => {
    estatFiltres[id] = ev.target.value;
    carrega();
  });
}

$("neteja").addEventListener("click", () => {
  estatFiltres.q = "";
  estatFiltres.edat = "";
  estatFiltres.nivell = "";
  estatFiltres.tipus = "";
  estatFiltres.genere = "";
  estatFiltres.epoca = "";
  estatFiltres.font = "";
  estatFiltres.ordena = "edat";
  $("q").value = "";
  for (const id of ["nivell", "tipus", "genere", "epoca", "font"]) $(id).value = "";
  $("ordena").value = "edat";
  carrega();
});

$("atzar").addEventListener("click", () => {
  if (!darrersContes.length) return;
  const triat = darrersContes[Math.floor(Math.random() * darrersContes.length)];
  obreConte(triat.id);
});

estat($("estat"));
carrega();
