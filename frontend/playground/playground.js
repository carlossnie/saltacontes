// Corpus playground: filter and read scraped Catalan children's tales (ages 3-8).
// Plain ES module, no inline scripts, textContent only (never innerHTML with data).
import { $, api, estat, veu } from "/static/comu/api.js";

const estatFiltres = {
  q: "",
  edat: "",
  tipus: "",
  genere: "",
  epoca: "",
  font: "",
  ordena: "edat",
};

let catalegs = { tipus: {}, generes: {}, epoques: {} };
let darrersContes = [];
let timerCerca = null;
let audioActual = null;
let conteObert = null;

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
  $("lector-escolta").textContent = "🔊 Escolta un fragment";
}

lector.addEventListener("close", () => {
  lector.returnValue = "";
  paraAudio();
});

function etiqueta(text, classe = "") {
  const span = document.createElement("span");
  span.className = classe ? `pg-badge ${classe}` : "pg-badge";
  span.textContent = text;
  return span;
}

function nomDe(grup, clau) {
  return (catalegs[grup] && catalegs[grup][clau]) || clau;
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

  const badges = document.createElement("div");
  badges.className = "pg-badges";
  const rang = c.edat_min === c.edat_max ? `${c.edat_min} anys` : `${c.edat_min}–${c.edat_max} anys`;
  badges.appendChild(etiqueta(rang, "edat"));
  badges.appendChild(etiqueta(nomDe("tipus", c.tipus), "tipus"));
  badges.appendChild(etiqueta(nomDe("epoques", c.epoca), "epoca"));
  for (const g of (c.generes || []).slice(0, 2)) {
    badges.appendChild(etiqueta(nomDe("generes", g), "genere"));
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
  const temps = document.createElement("span");
  temps.textContent = `${c.paraules} paraules · ~${c.temps_lectura_min} min`;
  const font = document.createElement("span");
  font.textContent = c.font_nom;
  peu.append(temps, font);

  boto.append(badges, titol, autor, resum, peu);
  li.appendChild(boto);
  return li;
}

function pintaResultats(data) {
  catalegs = data.catalegs || catalegs;
  darrersContes = data.contes || [];
  const fac = data.faceta || {};

  pintaBotonsEdat(data.edats || [3, 4, 5, 6, 7, 8], fac.edats);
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
    if (v) params.set(k, v);
  }
  const { ok, data, error } = await api(`/api/corpus/contes?${params.toString()}`);
  if (!ok) {
    $("resum-comptador").textContent = error;
    return;
  }
  pintaResultats(data);
}

async function obreConte(id) {
  paraAudio();
  const { ok, data, error } = await api(`/api/corpus/contes/${encodeURIComponent(id)}`);
  if (!ok) {
    $("resum-comptador").textContent = error;
    return;
  }
  conteObert = data;
  $("lector-titol").textContent = data.titol;
  $("lector-autor").textContent = `${data.autor} · ${data.paraules} paraules (~${data.temps_lectura_min} min)`;

  const meta = $("lector-meta");
  meta.replaceChildren();
  const rang = data.edat_min === data.edat_max ? `${data.edat_min} anys` : `${data.edat_min}–${data.edat_max} anys`;
  meta.appendChild(etiqueta(rang, "edat"));
  meta.appendChild(etiqueta(nomDe("tipus", data.tipus), "tipus"));
  meta.appendChild(etiqueta(nomDe("epoques", data.epoca), "epoca"));
  for (const g of data.generes || []) meta.appendChild(etiqueta(nomDe("generes", g), "genere"));
  meta.appendChild(etiqueta(data.font_nom));

  const enllac = $("lector-font");
  enllac.href = data.font_url;
  enllac.textContent = `Llegir a ${data.font_nom} ↗`;

  const cos = $("lector-cos");
  cos.replaceChildren();
  for (const textParagraf of data.paragrafs || []) {
    const p = document.createElement("p");
    p.textContent = textParagraf;
    cos.appendChild(p);
  }
  cos.scrollTop = 0;

  if (!lector.open) lector.showModal();
}

$("lector-escolta").addEventListener("click", async () => {
  if (audioActual) {
    paraAudio();
    return;
  }
  if (!conteObert) return;
  const boto = $("lector-escolta");
  boto.disabled = true;
  boto.textContent = "⏳ Generant veu…";
  const fragment = (conteObert.paragrafs || []).join(" ").slice(0, 700);
  const a = await veu(`${conteObert.titol}. ${fragment}`);
  boto.disabled = false;
  if (!a) {
    boto.textContent = "🔇 Veu no disponible";
    return;
  }
  audioActual = a;
  boto.textContent = "⏹ Atura la veu";
  a.addEventListener("ended", paraAudio);
  a.addEventListener("error", paraAudio);
  await a.play().catch(paraAudio);
});

$("q").addEventListener("input", (ev) => {
  estatFiltres.q = ev.target.value.trim();
  clearTimeout(timerCerca);
  timerCerca = setTimeout(carrega, 150);
});

for (const id of ["tipus", "genere", "epoca", "font", "ordena"]) {
  $(id).addEventListener("change", (ev) => {
    estatFiltres[id] = ev.target.value;
    carrega();
  });
}

$("neteja").addEventListener("click", () => {
  estatFiltres.q = "";
  estatFiltres.edat = "";
  estatFiltres.tipus = "";
  estatFiltres.genere = "";
  estatFiltres.epoca = "";
  estatFiltres.font = "";
  estatFiltres.ordena = "edat";
  $("q").value = "";
  for (const id of ["tipus", "genere", "epoca", "font"]) $(id).value = "";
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
