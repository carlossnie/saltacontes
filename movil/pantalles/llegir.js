// Reader: the scene on top, the page's text below in big letters, the controls at thumb height.
// «En veu alta»: tap the big mic, read the bright sentence, tap again; when it is read (≥70 %, server rule) its scene
// plays and the next sentence lights up. «Al meu aire»: no mic, each page plays its scene and can be heard.
// Any word, any time: tap it to hear it and see it in the home language (product rule 6).
import { desa, ajust, magatzem, qui } from "../nucli/ajustos.js";
import { api, apiCau, avisaMicro, digues, calla, grava, motiuOida, potGravar, prepara } from "../nucli/api.js";
import { avisa } from "../nucli/avis.js";
import { nomLlengua } from "../nucli/llengues.js";
import { posaNen } from "../nucli/nen.js";
import { barra, full, guia, h, icona, rodo, vesA, vibra } from "../nucli/ui.js";
import { pinta } from "../motor/escena.js";
import { so } from "../motor/so.js";

const marcadors = magatzem("marcadors", {});
const compta = (w) => /[\p{L}\p{N}]/u.test(w); // the server counts a word only if it has a letter or digit

export async function munta(el, [id, modeRuta]) {
  const lliure = modeRuta === "lliure";
  const escenari = h("div.escenari", { role: "img", "aria-label": "L'escena del conte" });
  const text = h("div.lectura", { lang: "ca" });
  const indicador = h("p.guia-frases", { hidden: true }); // «Frase 1 de 2» dots on pages with 2+ sentences
  const progres = h("div.progres", { role: "progressbar", "aria-label": "Pàgines llegides" }, h("i", { style: "width:0" }));
  const accions = h("nav.accions", { "aria-label": "Controls de lectura" });
  const titol = h("h1", "…");
  const cap = barra(titol, { enrere: "#/biblioteca" });
  cap.querySelector("h1").replaceWith(titol);
  el.append(cap, h("div.cos", progres, h("div.duo", escenari, h("div", indicador, text)), accions));

  const r = await apiCau(`/api/llegir/contes/${encodeURIComponent(id)}`);
  if (!el.isConnected) return;
  if (!r.ok) {
    text.replaceChildren(h("p", "No hem trobat aquest conte."), h("button.boto", { type: "button", onclick: () => vesA("#/biblioteca") }, "Tria'n un altre"));
    return;
  }
  const conte = r.data;
  titol.textContent = conte.titol;
  const pagines = conte.pagines?.length ? conte.pagines : conte.frases.map((f, i) => ({ text: f.text, frases: [i], escena: f.escena }));
  let pag = Math.min(marcadors.llegeix()[id] ?? 0, pagines.length - 1);
  let actual = 0;          // sentence index (inside the page) the child reads now
  const llegides = new Set(); // global sentence indices read this time
  let gravant = null, ocupat = false, viu = true;

  el.classList.add("amb-controls");
  posaPortada();
  const { alumne, classe } = qui();

  // ── words of a sentence as buttons (tap = help) ──
  function frase(i, num) {
    const s = h("span.frase", { dataset: { i, num } });
    const toks = conte.frases[i].text.split(/\s+/).filter(Boolean);
    let n = 0;
    toks.forEach((w, k) => {
      if (k) s.append(" ");
      if (!compta(w)) { s.append(w); return; }
      s.append(h("button.p", { type: "button", dataset: { n: n++ }, onclick: () => ajuda(i, w) }, w));
    });
    return s;
  }

  function mostraPagina() {
    const p = pagines[pag];
    actual = 0;
    text.replaceChildren(...p.frases.flatMap((i, k) => (k ? [" ", frase(i, k + 1)] : [frase(i, k + 1)])));
    marcaActual();
    progres.firstChild.style.width = `${Math.round((100 * pag) / pagines.length)}%`;
    progres.setAttribute("aria-valuenow", String(pag + 1));
    progres.setAttribute("aria-valuemax", String(pagines.length));
    const m = marcadors.llegeix(); m[id] = pag; marcadors.desa(m);
    fesAccions();
    p.frases.forEach((i) => prepara(conte.frases[i].text));
    if (lliure && p.escena) juga(p.escena);
    else if (lliure && !p.escena) posaPortada();
  }
  function posaPortada() {
    if (escenari.querySelector("img.portada-fons")) return;
    escenari.replaceChildren(h("img.portada-fons", { src: conte.portada, alt: "" }));
    escenari.classList.add("amb-portada");
    escenari.style.setProperty("--fons-portada", `url("${conte.portada.replace(/["\\\n]/g, "")}")`);
  }
  async function juga(escena) {
    escenari.querySelector("img.portada-fons")?.remove();
    escenari.classList.remove("amb-portada");
    try { await pinta(escenari, escena); } catch { /* the text is still there */ }
  }
  // Guided sentences: with 2+ sentences each one gets its own line and number; the one to read is on a yellow band with
  // a tomato arrow, the read ones get a green ✓, the ones still to come are faded. The next lights up only once the
  // current one is read (acaba).
  const varies = () => !lliure && pagines[pag].frases.length > 1;
  function marcaActual() {
    const fs = pagines[pag].frases, multi = varies();
    text.classList.toggle("varies", multi);
    text.querySelectorAll(".frase").forEach((s, k) => {
      s.classList.toggle("activa", !lliure && k === actual);
      s.classList.toggle("feta", multi && k !== actual && llegides.has(fs[k]));
      s.classList.toggle("ve", multi && k > actual && !llegides.has(fs[k]));
    });
    indicador.hidden = !multi;
    if (!multi) return;
    indicador.replaceChildren(
      h("span.punts-frases", { "aria-hidden": "true" }, ...fs.map((i, k) => {
        const estat = k === actual ? "ara" : llegides.has(i) ? "feta" : "falta";
        return h(`span.punt-frase.${estat}`, estat === "feta" ? "✓" : String(k + 1));
      })),
      h("span", `Frase ${actual + 1} de ${fs.length}`));
  }
  const quinaFrase = () => (varies() ? ` la frase ${actual + 1}` : "");
  const paginaLlegida = () => lliure || pagines[pag].frases.every((i) => llegides.has(i));

  // ── the bottom bar ──
  const bEnrere = rodo("enrere", "Pàgina anterior", () => passa(-1));
  const bEndavant = rodo("endavant", "Pàgina següent", () => passa(1));
  const micro = h("button.rodo.gran.accio.micro", { type: "button", "aria-label": "Llegeix en veu alta" }, h("span.ona"), icona("micro"));
  const etiqueta = h("span.etiqueta");
  const escolta = h("button.rodo" + (lliure ? ".gran.accio" : ""), { type: "button", "aria-label": "Escolta", onclick: escoltaFrase }, icona("altaveu"));
  micro.addEventListener("click", () => (gravant ? acaba() : comenca()));
  function fesAccions() {
    const darrera = pag === pagines.length - 1;
    bEnrere.disabled = pag === 0;
    bEndavant.setAttribute("aria-label", darrera ? "He acabat" : "Pàgina següent");
    bEndavant.replaceChildren(icona(darrera ? "ok" : "endavant"));
    bEndavant.classList.toggle("crida", paginaLlegida());
    bEndavant.classList.toggle("accio", paginaLlegida() && !lliure);
    if (lliure) {
      etiqueta.textContent = "Escolta";
      accions.replaceChildren(bEnrere, h("div.mig", escolta, etiqueta), bEndavant);
    } else {
      etiqueta.textContent = gravant ? "Toca quan acabis" : paginaLlegida() ? "Molt bé! Passa la pàgina" : `Toca i llegeix${quinaFrase()}`;
      accions.replaceChildren(bEnrere, escolta, h("div.mig", micro, etiqueta), bEndavant);
      if (!potGravar()) { micro.disabled = true; etiqueta.textContent = "Sense micròfon"; }
    }
  }

  function passa(d) {
    if (ocupat || gravant) return;
    vibra();
    calla();
    if (d > 0 && pag === pagines.length - 1) return final();
    const nova = pag + d;
    if (nova < 0 || nova >= pagines.length) return;
    pag = nova;
    so("pagina");
    mostraPagina();
    el.scrollIntoView?.({ block: "start" });
  }

  async function escoltaFrase() {
    vibra();
    const p = pagines[pag];
    const quines = lliure ? p.frases : [p.frases[Math.min(actual, p.frases.length - 1)]];
    for (const i of quines) {
      const s = text.querySelector(`.frase[data-i="${i}"]`);
      s?.classList.add("activa");
      await digues(conte.frases[i].text);
      if (lliure) s?.classList.remove("activa");
      if (!viu) return;
    }
  }

  // ── reading aloud ──
  async function comenca() {
    if (ocupat) return;
    if (paginaLlegida()) return passa(1);
    vibra(20);
    try {
      gravant = await grava({ maxMs: 45000, onNivell: (v) => micro.style.setProperty("--nivell", v.toFixed(2)) });
    } catch (e) {
      avisaMicro(e);
      return senseMicro();
    }
    micro.classList.add("grava");
    micro.setAttribute("aria-label", "Acaba de llegir");
    micro.replaceChildren(h("span.ona"), icona("atura"));
    fesAccions();
  }

  async function acaba() {
    const g = gravant; gravant = null;
    micro.classList.remove("grava");
    micro.classList.add("pensa");
    micro.replaceChildren(h("span.ona"), icona("micro"));
    micro.setAttribute("aria-label", "Llegeix en veu alta");
    etiqueta.textContent = "Escoltant…";
    ocupat = true;
    const { blob, ms } = await g.atura();
    const i = pagines[pag].frases[actual];
    const res = await api("/api/llegir/intent", { form: { conte: id, frase: String(i), audio: blob, durada_ms: String(ms), alumne, classe } });
    ocupat = false;
    micro.classList.remove("pensa");
    if (!viu) return;
    if (!res.ok) {
      fesAccions();
      etiqueta.textContent = res.status === 503 ? "Ara no et sento. Torna-ho a provar" : "Torna-ho a provar";
      avisa(await motiuOida(res));
      return;
    }
    pintaParaules(i, res.data.paraules || []);
    if (res.data.llegida || res.data.assistida) {
      llegides.add(i);
      so("espurna");
      if (res.data.escena) juga(res.data.escena);
      const seguent = actual < pagines[pag].frases.length - 1;
      if (seguent) actual++;
      marcaActual();
      if (seguent) { // the next sentence of the page: name it, and let it slide in so the eye goes there
        const s = text.querySelectorAll(".frase")[actual];
        s?.classList.add("entra");
        setTimeout(() => s?.classList.remove("entra"), 900);
        s?.scrollIntoView?.({ block: "nearest", behavior: "smooth" });
        guia(`Molt bé! Ara la frase ${actual + 1}.`);
      }
    } else {
      avisa("Quasi! Escolta la frase i torna-ho a provar.");
      digues("Quasi! Escolta i torna-ho a provar.");
    }
    fesAccions();
  }

  function pintaParaules(i, paraules) {
    const bs = text.querySelectorAll(`.frase[data-i="${i}"] .p`);
    paraules.forEach((p, k) => { if (bs[k]) { bs[k].classList.remove("ok", "aprox", "falta", "escolta"); bs[k].classList.add(p.estat); } });
  }

  function senseMicro() {
    const f = full(h("h2", "No et sento"),
      h("p", "El micròfon no està encès. Pots demanar ajuda a un adult o llegir al teu aire."),
      h("button.boto.principal.ample", { type: "button", onclick: () => { f.tanca(); desa("mode", "lliure"); vesA(`#/llegir/${encodeURIComponent(id)}/lliure`); } }, icona("llibre"), "Llegeix al meu aire"),
      h("button.boto.ample", { type: "button", onclick: () => f.tanca() }, "Tanca"));
    f.obre();
  }

  // ── help on any word ──
  async function ajuda(i, w) {
    vibra();
    const net = w.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
    const trad = h("p.traduccio", h("span.punts", ""));
    const llengua = ajust("llengua");
    const f = full(
      h("p.paraula", { lang: "ca" }, net),
      h("button.boto.principal.ample", { type: "button", onclick: () => digues(net) }, icona("altaveu"), "Escolta-la"),
      h("p.suau", { style: "text-align:center" }, nomLlengua(llengua)),
      trad,
      h("button.boto.ample", { type: "button", onclick: () => f.tanca() }, "Tanca"));
    f.obre();
    digues(net);
    const t = await api("/api/llegir/pista", { json: { conte: id, frase: i, text: net, llengua, alumne, classe, lliure } });
    trad.textContent = t.ok && t.data.traduccio ? t.data.traduccio : "No en tinc la traducció.";
    if (t.ok && t.data.traduccio) trad.setAttribute("dir", "auto");
  }

  // ── the end ──
  let nen = null;
  function final() {
    const m = marcadors.llegeix(); delete m[id]; marcadors.desa(m);
    progres.firstChild.style.width = "100%";
    const caixa = h("div.nen-gran");
    const n = lliure ? 3 : Math.max(1, Math.min(3, Math.round((3 * llegides.size) / conte.frases.length) || 1));
    el.replaceChildren(barra("Fi del conte", { enrere: "#/biblioteca" }), h("div.cos", h("section.final",
      h("p.estrelles", { "aria-label": `${n} estrelles` }, "⭐".repeat(n)),
      caixa,
      h("h2", `Has acabat «${conte.titol}»!`),
      h("div.fila", { style: "width:100%" },
        h("button.boto.principal", { type: "button", onclick: () => vesA("#/biblioteca") }, icona("llibre"), "Un altre conte"),
        h("button.boto", { type: "button", onclick: () => vesA(`#/parlar/${encodeURIComponent(id)}`) }, "💬 Explica'l"),
        h("button.boto", { type: "button", onclick: () => vesA("#/jocs") }, "🧩 Juga")))));
    requestAnimationFrame(() => { nen = posaNen(caixa); nen.celebra(); });
    so("musica");
    guia(`Molt bé! Has acabat el conte.`);
  }

  mostraPagina();
  guia(lliure ? "Llegeix al teu aire. Toca una paraula si no la saps." : "Toca el micròfon i llegeix la frase groga.");
  return () => { viu = false; gravant?.cancela(); calla(); nen?.destrueix(); };
}
