// Escriure: the child writes a book (docs/disseny-app.md §4 Writer). The same open book as the reader
// (comu/llibre.js): the left page shows the scene of what was written (comu/escena.js, painted on the paper), the
// right page is a ruled notebook sheet with the round «Fes-ho moure» button. Each finished sentence (. ! ? or Enter)
// becomes a scene at once (ALIA, or rules) and plays on the page's stage; more sentences add to the same scene, a new
// page starts a new one. Words the scene does not show yet (`no_entes`) get a gentle wavy amber underline in a mirror
// layer under the textarea and a suggestion bubble. The Saltacontes boy holds a pencil, reacts and turns the pages.
// The page sends the page's finished sentences to /api/escriure/escenes (so the place and the characters carry over)
// and plays only the new ones, matched by `escena.text`. The story lives in this page's memory only.
import { $, api, perfil, veu } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";
import { gravaConte, potGravar } from "/static/comu/gravacio.js";
import { posaSo, soActiu } from "/static/comu/so.js";
import { muntaLlibre } from "/static/comu/llibre.js";
import { muntaCapcalera } from "/static/comu/capcalera.js";
import { crearPersonatge } from "/static/comu/personatge.js";
import { arriba, enllacos } from "/static/comu/transicio.js";
import { ambCelebracions, movimentReduit } from "/static/comu/ajustos.js";
import { anuncia } from "/static/comu/anuncia.js";

demanaNom();
const PAUSA_MS = 800; // after the child stops typing, a sentence that ends with . ! ? counts as finished
const MAX_FRASES = 12; // per page, as the backend
const FINAL = /[.!?…]["»”')]*$/;
// verbs every scene knows, offered in the bubble of a word it does not understand yet
const SUGGERIMENTS = ["salta", "vola", "corre", "balla"];
const normal = (w) => w.toLocaleLowerCase("ca").normalize("NFD").replace(/[\u0300-\u036f]/g, "");

/** @type {{text: string, jugades: string[], escenes: object[], noEntes: string[]}[]} jugades = finished sentences already animated */
// A story handed in to Classroom comes back as `?pagina=…` (one per page): it is written again here and plays.
const rebudes = new URLSearchParams(location.search).getAll("pagina").map((t) => t.slice(0, 2000)).filter((t) => t.trim()).slice(0, 30);
const pagines = (rebudes.length ? rebudes : [""]).map((text) => ({ text, jugades: [], escenes: [], noEntes: [] }));
let actual = 0;
let generacio = 0; // bumps on every page change, so a late answer for another page is dropped
let ocupat = false;
let pendent = false;
let rellotge = null;
let gravant = false;
const text = $("text");
const tactil = matchMedia("(hover: none)").matches; // no keyboard popping up on its own on phones
const mou = $("mou");
// stickers the model draws for words with no emoji (asked once per word; null keeps the sign)
const dibuixos = new Map();
const dibuixa = (paraula) => {
  if (!dibuixos.has(paraula)) dibuixos.set(paraula, api("/api/escriure/dibuix", { json: { paraula } }).then((r) => (r.ok ? r.data.svg : null)));
  return dibuixos.get(paraula);
};

/** Finished sentences, split as the backend does (after . ! ? + space, or at a line break). */
function acabades(t) {
  const trossos = t.split(/(?<=[.!?…]["»”')]*)\s+|\n+/).map((f) => f.trim()).filter(Boolean);
  const fi = /\s$/.test(t) || FINAL.test(t.trim()); // the last piece is done if punctuated (or followed by a break)
  return trossos.filter((f, i) => i < trossos.length - 1 || (fi && FINAL.test(f))).slice(0, MAX_FRASES);
}

const esPrefix = (a, b) => a.length <= b.length && a.every((f, i) => f === b[i]);
const mateixa = (escena, frase) => (escena.text || "").trim() === frase.slice(0, 300);

// ── the book, the header, the boy ───────────────────────────────────────────────────────────────────────────────────
muntaCapcalera(document.querySelector(".capcalera"), { tornar: "/", etiquetaTornar: "Torna a l'inici" });
enllacos();
const taula = $("taula");
let nen = null, llibre = null;
let reaccionant = false;
function reaccionaNen(tipus) {
  if (!nen || reaccionant) return;
  reaccionant = true;
  Promise.resolve(nen.reacciona(tipus)).finally(() => { reaccionant = false; });
}

function colocaNen(geo) {
  if (!nen || !geo) return;
  const t = taula.getBoundingClientRect();
  if (geo.unaPagina) {
    // one page: small, standing on the floor between the «He acabat» slip and the next arrow (works in LTR and RTL)
    const ein = $("obre-eines").getBoundingClientRect(), fl = llibre?.fletxes.endavant.getBoundingClientRect();
    const rtl = fl && ein.width && fl.left < ein.left;
    const buit = fl && ein.width ? (rtl ? ein.left - fl.right : fl.left - ein.right) : geo.nav.width * 0.3;
    const mida = Math.round(Math.max(28, Math.min(84, geo.nav.height + 8, buit - 6)));
    nen.mesura(mida);
    const x = fl && ein.width
      ? ((rtl ? fl.right + ein.left : ein.right + fl.left) / 2) - t.left
      : geo.nav.left - t.left + geo.nav.width * 0.76;
    nen.posa({ x, y: Math.max(0, t.bottom - geo.nav.bottom), mirant: "front" });
    return;
  }
  // in the margin right of the book, as tall as fits (his drawing is about half as wide as tall)
  const rect = geo.cos;
  const marge = t.right - rect.right - 8;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 || 1;
  const mida = Math.round(Math.max(80, Math.min(230 * rem, rect.height * 0.34, marge / 0.56)));
  nen.mesura(mida);
  const peus = Math.max(0, t.bottom - rect.bottom - 4);
  nen.posa({ x: Math.min(t.width - mida * 0.28, rect.right - t.left + mida * 0.3), y: peus, mirant: "front" });
}

llibre = muntaLlibre($("llibre"), {
  etiqueta: "El teu conte",
  onPassa: (dir) => passaPagina(dir),
  onMida: (geo) => { colocaNen(geo); pintaMirall(); },
});
llibre.paginaEsquerra.append($("pagina-esquerra"));
llibre.paginaDreta.append($("pagina-dreta"));
llibre.centre.append($("eines"));
nen = crearPersonatge(taula, { mida: 150, mirant: "front", x: 0, y: 0 });
nen.sosté("llapis");
colocaNen(llibre.geometria());

// ── the mirror under the sheet: the same text, transparent, with the words not understood underlined ───────────────

// {inici, fi}: the word the review note is about, lit in the mirror; `var` because the book paints the mirror while it mounts
var revisant = null;
function pintaMirall() {
  const mirall = $("mirall");
  const t = text.value;
  const marcades = new Set((pagines[actual]?.noEntes || []).map(normal));
  const nodes = [];
  if (revisant && revisant.fi <= t.length) { // the boy is showing a note: light that word only
    const s = document.createElement("span");
    s.className = "revisant";
    s.textContent = t.slice(revisant.inici, revisant.fi) || " ";
    nodes.push(t.slice(0, revisant.inici), s, t.slice(revisant.fi));
  } else if (marcades.size) {
    // walk the text word by word: words in no_entes become spans, the rest stays plain text
    const re = /[\p{L}\p{M}'’·-]+/gu;
    let ultim = 0, m;
    while ((m = re.exec(t))) {
      const net = m[0].replace(/^['’·-]+|['’·-]+$/g, "");
      if (!marcades.has(normal(net))) continue;
      const inici = m.index + m[0].indexOf(net);
      nodes.push(t.slice(ultim, inici));
      const s = document.createElement("span");
      s.className = "no-entesa";
      s.dataset.paraula = net;
      s.textContent = net;
      nodes.push(s);
      ultim = inici + net.length;
    }
    nodes.push(t.slice(ultim));
  } else {
    nodes.push(t);
  }
  nodes.push("\u200b"); // a trailing line break still takes its line, as in the textarea
  mirall.replaceChildren(...nodes);
  const lit = mirall.querySelector(".revisant");
  if (lit) { // bring it into view on a long page
    const y = lit.offsetTop - mirall.clientHeight / 2;
    if (lit.offsetTop < text.scrollTop || lit.offsetTop > text.scrollTop + mirall.clientHeight - 24) text.scrollTop = Math.max(0, y);
  }
  mirall.scrollTop = text.scrollTop;
}
text.addEventListener("scroll", () => { $("mirall").scrollTop = text.scrollTop; tancaSuggeriment(); });

// ── the suggestion bubble of a word the scene does not show yet ─────────────────────────────────────────────────────
let bombolla = null;
function tancaSuggeriment(enfoca = false) {
  if (!bombolla) return;
  bombolla.remove();
  bombolla = null;
  if (enfoca) text.focus();
}

function obreSuggeriment(paraula, { enfoca = false } = {}) {
  tancaSuggeriment();
  const span = [...$("mirall").querySelectorAll(".no-entesa")].find((s) => normal(s.dataset.paraula) === normal(paraula));
  const quadern = $("quadern");
  const b = document.createElement("div");
  b.className = "bombolla-paper suggeriment entra";
  b.setAttribute("role", "group");
  b.setAttribute("aria-label", `Suggeriments per a «${paraula}»`);
  const p = document.createElement("p");
  p.className = "suggeriment-text";
  const fort = document.createElement("strong");
  fort.textContent = `«${paraula}»`;
  p.append("Encara no sé fer moure ", fort, ". Prova amb:");
  const xips = document.createElement("div");
  xips.className = "suggeriment-xips";
  for (const v of SUGGERIMENTS) {
    const x = document.createElement("button");
    x.type = "button";
    x.className = "xip";
    x.textContent = v;
    x.addEventListener("click", () => canviaParaula(paraula, v));
    xips.append(x);
  }
  const tanca = document.createElement("button");
  tanca.type = "button";
  tanca.className = "boto-icona suggeriment-tanca";
  tanca.setAttribute("aria-label", "Tanca els suggeriments");
  tanca.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6 L18 18 M18 6 L6 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>';
  tanca.addEventListener("click", () => tancaSuggeriment(true));
  b.append(tanca, p, xips);
  b.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); tancaSuggeriment(true); } });
  // inside the page (not only the sheet), so a short sheet never clips it; under the word (the tail points up to it),
  // or over it when the word is low on the page
  const fulla = $("pagina-dreta");
  fulla.append(b);
  bombolla = b;
  const q = fulla.getBoundingClientRect();
  const r = span?.getBoundingClientRect();
  const bw = b.offsetWidth, bh = b.offsetHeight;
  const dins = (y) => Math.max(4, Math.min(q.height - bh - 4, y));
  if (r && r.bottom > quadern.getBoundingClientRect().top && r.top < quadern.getBoundingClientRect().bottom) {
    const cx = r.left + r.width / 2 - q.left;
    const x = Math.max(4, Math.min(q.width - bw - 4, cx - bw / 2));
    const sota = r.bottom - q.top + bh + 14 <= q.height || r.top - q.top < bh + 14;
    b.classList.toggle("sota", sota);
    b.style.left = `${x}px`;
    b.style.top = `${dins(sota ? r.bottom - q.top + 12 : r.top - q.top - bh - 12)}px`;
    b.style.setProperty("--cua", `${Math.max(16, Math.min(bw - 16, cx - x))}px`);
  } else {
    b.classList.add("sota");
    b.style.left = `${Math.max(4, (q.width - bw) / 2)}px`;
    b.style.top = `${dins(8)}px`;
  }
  anuncia(`Encara no sé fer moure «${paraula}». Prova amb ${SUGGERIMENTS.join(", ")}.`);
  if (enfoca) xips.firstChild.focus();
}

/** The child picked a suggested verb: it replaces the word (whole word, first time it appears) and the page plays. */
function canviaParaula(paraula, nova) {
  const esc = paraula.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp(`(^|[^\\p{L}\\p{M}])${esc}(?![\\p{L}\\p{M}])`, "iu");
  const m = re.exec(text.value);
  tancaSuggeriment();
  if (!m) { text.focus(); return; }
  const inici = m.index + m[1].length;
  text.value = text.value.slice(0, inici) + nova + text.value.slice(inici + paraula.length);
  const pg = pagines[actual];
  pg.text = text.value;
  pg.noEntes = pg.noEntes.filter((w) => normal(w) !== normal(paraula));
  mostraNoEntes();
  text.focus();
  text.setSelectionRange(inici + nova.length, inici + nova.length);
  processa();
}

// the words not understood, also as buttons under the sheet (keyboard and screen readers reach them there)
function mostraNoEntes() {
  const c = $("no-entes");
  const ws = pagines[actual].noEntes;
  c.hidden = !ws.length;
  if (!ws.length) { c.replaceChildren(); pintaMirall(); return; }
  const botons = ws.map((w) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "xip ambre";
    b.textContent = w;
    b.setAttribute("aria-label", `«${w}»: veure suggeriments`);
    b.addEventListener("click", () => obreSuggeriment(w, { enfoca: true }));
    return b;
  });
  c.replaceChildren("Encara no entenc ", ...botons.flatMap((b, k) => (k ? [" ", b] : [b])));
  pintaMirall();
}

// ── the scene ───────────────────────────────────────────────────────────────────────────────────────────────────────
function nouEscenari() {
  $("escenari").replaceChildren(); // a new stage (and a new scene) for this page
}
const pintaAqui = (escena, opcions) => {
  const fet = pinta($("escenari"), escena, opcions);
  $("escenari").querySelector(":scope > svg")?.setAttribute("preserveAspectRatio", "xMidYMid slice");
  return fet;
};

function estatMou(e) {
  mou.dataset.estat = e;
  document.querySelector(".estat-mou").textContent = e === "pensa" ? "Dibuixant…" : e === "fet" ? "Ja es mou!" : "Fes-ho moure";
  if (e === "fet") setTimeout(() => { if (mou.dataset.estat === "fet") estatMou("llest"); }, 1600);
}

async function processa() {
  if (ocupat) {
    pendent = true;
    return;
  }
  const pg = pagines[actual];
  const fr = acabades(pg.text);
  if (!esPrefix(pg.jugades, fr)) {
    // an earlier sentence changed: the page's scene is rebuilt from the start
    nouEscenari();
    pg.jugades = [];
    pg.escenes = [];
    pg.noEntes = [];
    mostraNoEntes();
  }
  const noves = fr.slice(pg.jugades.length);
  if (!noves.length) {
    $("video").disabled = gravant || !pagines.some((p) => p.escenes.length);
    lliura();
    permetGir();
    return;
  }
  ocupat = true;
  const gen = generacio;
  $("pensant").textContent = "Dibuixant la teva frase…";
  estatMou("pensa");
  let mogudes = [];
  try {
    // nickname + class code + page id: the teacher's report counts words and sentences per page (never the text)
    const { alumne, classe } = perfil();
    pg.id ||= Math.random().toString(36).slice(2, 12);
    // the earlier pages travel along (never stored): the scenes keep the same characters and place across pages
    // the server answers within ~10 s (ALIA, else the rules): past 20 s the network is gone, never an endless «Dibuixant…»
    const context = pagines.slice(0, actual).map((p) => p.text.trim()).filter(Boolean).join("\n").slice(-4000);
    const r = await api("/api/escriure/escenes", { timeout: 20000, json: { text: fr.join("\n"), alumne, classe, pagina: pg.id, context } });
    if (gen !== generacio) return; // the child turned the page meanwhile
    if (!r.ok) {
      $("missatge").textContent = r.error;
      reaccionaNen("anima");
      return;
    }
    $("missatge").textContent = "";
    const abans = new Set(pg.noEntes.map(normal));
    pg.noEntes = [...new Set(r.data.no_entes || [])];
    mostraNoEntes();
    const disponibles = [...r.data.escenes];
    for (const f of noves) {
      const i = disponibles.findIndex((e) => mateixa(e, f));
      const escena = i >= 0 ? disponibles.splice(i, 1)[0] : null;
      pg.jugades.push(f);
      if (!escena) continue; // the sentence names nothing to draw: nothing moves, nothing is wrong
      pg.escenes.push(escena);
      mogudes.push(f);
      // queues on the page's stage: characters stay, new ones enter (the sentence is already beside it);
      // the Matxa voice reads it as it plays (asked now, so it is ready when its turn comes)
      pintaAqui(escena, { text: false, dibuixa, veu: soActiu() ? veu(escena.text) : null });
    }
    $("video").disabled = gravant || !pagines.some((p) => p.escenes.length);
    const nova = pg.noEntes.find((w) => !abans.has(normal(w)));
    if (mogudes.length) {
      reaccionaNen("content");
      anuncia(`Ja es mou: ${mogudes.join(" ")}`);
    } else {
      reaccionaNen("anima");
      if (!nova) $("missatge").textContent = "Aquesta frase no té ningú per dibuixar. Qui hi surt? Un drac, una nena, un gat…";
    }
    if (nova) obreSuggeriment(nova);
  } finally {
    $("pensant").textContent = "";
    estatMou(mogudes.length ? "fet" : "llest");
    ocupat = false;
    lliura();
    permetGir();
    if (pendent) {
      pendent = false;
      processa();
    }
  }
}

/** «Fes-ho moure» (button or Ctrl/Cmd+Enter): the sentence being written counts as finished now. */
function fesMoure() {
  if (gravant) return;
  const net = text.value.replace(/\s+$/, "");
  if (!net) {
    $("missatge").textContent = "Escriu una frase i la farem moure.";
    reaccionaNen("anima");
    text.focus();
    return;
  }
  if (!FINAL.test(net)) text.value = `${net}.`;
  pagines[actual].text = text.value;
  revisaText(); // the boy reads it too and says kindly what to fix
  pintaMirall();
  clearTimeout(rellotge);
  mou.classList.remove("bota");
  void mou.offsetWidth; // restart the hop
  mou.classList.add("bota");
  espurnes();
  const pg = pagines[actual];
  if (esPrefix(acabades(pg.text), pg.jugades) && pg.jugades.length) {
    // nothing new: the page's scene plays again from the start
    nouEscenari();
    for (const e of pg.escenes) pintaAqui(e, { text: false, dibuixa });
    if (pg.escenes.length) reaccionaNen("content");
    return;
  }
  processa();
}
mou.addEventListener("click", fesMoure);

// ── the boy reads it too: kind spelling and grammar notes after «Fes-ho moure» (/api/escriure/revisa) ─────────────
// One note at a time, like a teacher sitting beside the child: the words around it before and after, why, and
// «Canvia-ho» / «Deixa-ho així». The word is lit on the sheet; the bubble never needs scrolling.
let revisio = null, revisat = "", peticioRevisio = 0;
function tancaRevisio(enfoca = false) {
  if (!revisio) return;
  revisio.remove();
  revisio = null;
  if (revisant) { revisant = null; pintaMirall(); }
  if (enfoca) text.focus();
}
/** Where a correction is in the text: its exact place when the rules gave it, else its first appearance. */
function llocDe(c, valor = text.value) {
  if (Number.isInteger(c.inici) && valor.slice(c.inici, c.inici + c.original.length) === c.original) return c.inici;
  const i = valor.indexOf(c.original);
  return i >= 0 ? i : valor.toLocaleLowerCase("ca").indexOf(c.original.toLocaleLowerCase("ca"));
}
function aplicaCorreccio(c, valor = text.value) {
  const i = llocDe(c, valor);
  if (i < 0) return valor;
  return valor.slice(0, i) + c.correcte + valor.slice(i + c.original.length);
}
function desaCorreccio(nou) {
  text.value = nou;
  pagines[actual].text = nou;
  revisat = nou;
  pintaMirall();
  processa();
}
/** A few words on each side of [i, i+n), cut at word edges, with «…» where the sentence goes on. */
function entorn(valor, i, n) {
  let abans = valor.slice(Math.max(0, i - 28), i), despres = valor.slice(i + n, i + n + 28);
  if (i > 28) abans = "…" + abans.replace(/^\S*\s/, "");
  if (i + n + 28 < valor.length) despres = despres.replace(/\s\S*$/, "") + "…";
  return [abans.replace(/\s+/g, " "), despres.replace(/\s+/g, " ")];
}
function frase(etiqueta, classe, [abans, despres], paraula, marca) {
  const p = document.createElement("p");
  p.className = `revisio-frase ${classe}`;
  const e = document.createElement("span");
  e.className = "revisio-etiqueta";
  e.textContent = etiqueta;
  const t = document.createElement("span");
  t.className = "revisio-text";
  const m = document.createElement(marca);
  m.textContent = paraula.trim() ? paraula : "·";
  t.append(abans, m, despres);
  p.append(e, t);
  return p;
}
function boto(textBoto, classe, fes) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = classe;
  b.textContent = textBoto;
  b.addEventListener("click", fes);
  return b;
}
function mostraRevisio({ correccions, missatge }) {
  tancaRevisio();
  if (!correccions.length) { // nothing to fix: a short happy word, no panel
    reaccionaNen("content");
    if (llibre.unaPagina()) $("missatge").textContent = missatge; else nen.parla(missatge);
    return;
  }
  // own copies: the places move as earlier notes are applied
  const notes = correccions.map((c) => ({ ...c })).sort((x, y) => (x.inici ?? 1e9) - (y.inici ?? 1e9));
  let pas = 0, canviades = 0;
  const b = document.createElement("div");
  b.className = "bombolla-paper revisio entra";
  b.setAttribute("role", "dialog");
  b.setAttribute("aria-label", "El Saltacontes ha llegit el teu conte");
  const tanca = document.createElement("button");
  tanca.type = "button";
  tanca.className = "boto-icona revisio-tanca";
  tanca.setAttribute("aria-label", "Tanca");
  tanca.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6 L18 18 M18 6 L6 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>';
  tanca.addEventListener("click", () => tancaRevisio(true));
  const cap = document.createElement("p");
  cap.className = "revisio-titol";
  cap.textContent = missatge.replace(/:\s*$/, ".");
  const passos = document.createElement("ol"); // paper dots: where we are, never a score
  passos.className = "revisio-passos";
  passos.setAttribute("aria-hidden", "true");
  for (let k = 0; k < notes.length; k++) passos.append(document.createElement("li"));
  const cos = document.createElement("div");
  cos.className = "revisio-pas";
  cos.setAttribute("aria-live", "polite");
  const botons = document.createElement("div");
  botons.className = "revisio-botons";
  b.append(tanca, cap, passos, cos, botons);
  if (notes.length < 2) passos.hidden = true;

  const mou = (c, delta) => { for (const d of notes) if (d !== c && Number.isInteger(d.inici) && d.inici > c.inici) d.inici += delta; };
  function seguent(fet) {
    passos.children[pas]?.classList.add(fet ? "fet" : "deixat");
    pas++;
    if (pas >= notes.length) return final();
    b.classList.remove("canvi");
    void b.offsetWidth; // restart the slide-in
    b.classList.add("canvi");
    pinta();
  }
  function pinta() {
    const c = notes[pas];
    const i = llocDe(c);
    if (i < 0) return seguent(false); // the child already changed it
    c.inici = i;
    [...passos.children].forEach((li, k) => li.classList.toggle("ara", k === pas));
    revisant = { inici: i, fi: i + c.original.length };
    pintaMirall();
    const valor = text.value;
    const vora = entorn(valor, i, c.original.length);
    const num = document.createElement("p");
    num.className = "revisio-num";
    num.textContent = notes.length > 1 ? `${pas + 1} de ${notes.length}` : "";
    const perque = document.createElement("p");
    perque.className = "revisio-perque";
    perque.textContent = c.per_que;
    cos.replaceChildren(
      frase("Has escrit", "abans", vora, c.original, "s"),
      frase("Millor així", "ara", vora, c.correcte, "strong"),
      perque,
    );
    const fes = boto("Canvia-ho", "boto-paper principal revisio-fes", () => {
      const delta = c.correcte.length - c.original.length;
      desaCorreccio(aplicaCorreccio(c));
      mou(c, delta);
      canviades++;
      reaccionaNen("content");
      seguent(true);
    });
    fes.setAttribute("aria-label", `Canvia «${c.original.trim() || "l'espai"}» per «${c.correcte.trim() || "un espai"}»`);
    const deixa = boto("Deixa-ho així", "boto-paper revisio-deixa", () => seguent(false));
    const resta = notes.length - pas;
    const extra = resta > 1 ? [boto(pas ? `Canvia les ${resta} que queden` : "Canvia-les totes", "revisio-totes", () => {
      let v = text.value;
      for (const d of [...notes.slice(pas)].sort((x, y) => llocDe(y, v) - llocDe(x, v))) v = aplicaCorreccio(d, v); // from the end
      canviades += resta;
      desaCorreccio(v);
      for (let k = pas; k < notes.length; k++) passos.children[k].classList.add("fet");
      pas = notes.length - 1;
      seguent(true);
    })] : [];
    botons.replaceChildren(fes, deixa, ...extra);
    anuncia(`${pas ? "" : missatge + " "}Has escrit ${c.original.trim()}. Millor així: ${c.correcte.trim()}. ${c.per_que}`);
    fes.focus({ preventScroll: true });
  }
  function final() {
    revisant = null;
    pintaMirall();
    const bo = canviades === notes.length;
    const dit = bo ? "Perfecte! Ara està molt bé." : canviades ? "Molt bé! Ja ho has repassat." : "D'acord! Ho deixem com tu vols.";
    b.classList.add("acaba");
    cap.textContent = dit;
    passos.hidden = true;
    cos.replaceChildren();
    botons.replaceChildren();
    anuncia(dit);
    reaccionaNen("content");
    if (bo && ambCelebracions()) nen.celebra();
    setTimeout(() => { if (revisio === b) tancaRevisio(true); }, 1600);
  }
  b.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); tancaRevisio(true); } });
  // over the boy, beside the book; on a phone (one page) a slip over the bottom of the screen
  if (llibre.unaPagina()) {
    b.classList.add("fixa");
    document.body.append(b);
  } else {
    taula.append(b);
    const t = taula.getBoundingClientRect();
    const x = nen.x ?? t.width - 120;
    const w = b.offsetWidth;
    const left = Math.max(8, Math.min(t.width - w - 8, x - w + 60));
    b.style.left = `${left}px`;
    b.style.bottom = `${(nen.y || 0) + (nen.mida || 150) * 1.02}px`;
    b.style.setProperty("--cua", `${Math.max(20, Math.min(w - 20, x - left))}px`);
  }
  revisio = b;
  nen.bombolla?.remove(); // drop any older bubble of his
  reaccionaNen("anima");
  pinta();
}
async function revisaText() {
  const valor = text.value.trim();
  if (!valor || valor === revisat.trim()) return;
  revisat = text.value;
  const n = ++peticioRevisio, pagina = actual;
  const r = await api("/api/escriure/revisa", { json: { text: valor } });
  if (n !== peticioRevisio || pagina !== actual || !r.ok) return; // a newer press, another page, or no answer
  await new Promise((fet) => setTimeout(fet, 500)); // the scene starts first, then he talks
  if (n === peticioRevisio) mostraRevisio(r.data);
}

mou.addEventListener("animationend", () => mou.classList.remove("bota"));

// paper stars thrown by the wand (follow-through of the press)
function espurnes() {
  if (movimentReduit() || !ambCelebracions() || document.documentElement.dataset.simple === "si") return;
  const zona = document.querySelector(".mou-zona");
  const colors = ["var(--girasol)", "var(--salvia)", "var(--malva)", "var(--tomaquet)"];
  for (let k = 0; k < 7; k++) {
    const e = document.createElement("span");
    e.className = "espurna";
    e.setAttribute("aria-hidden", "true");
    const a = -Math.PI / 2 + (k - 3) * 0.42;
    e.style.cssText = `--c:${colors[k % 4]};--dx:${Math.cos(a) * 46}px;--dy:${Math.sin(a) * 46}px;--r:${k * 37}deg;--d:${k * 18}ms`;
    zona.append(e);
    setTimeout(() => e.remove(), 1000);
  }
}

// ── the pages ───────────────────────────────────────────────────────────────────────────────────────────────────────
function permetGir() {
  const pg = pagines[actual];
  const ultima = actual === pagines.length - 1;
  llibre.permet({ enrere: actual > 0 && !gravant, endavant: !gravant && (!ultima || pg.jugades.length > 0) });
  llibre.fletxes.endavant.setAttribute("aria-label", ultima ? "Pàgina nova" : "Pàgina següent");
  llibre.progres(pagines.length > 1 ? actual / (pagines.length - 1) : 0);
}

function mostra() {
  generacio++;
  tancaSuggeriment();
  const pg = pagines[actual];
  text.value = pg.text;
  text.setAttribute("aria-label", `La teva història, pàgina ${actual + 1}`);
  $("numero").textContent = String(actual + 1);
  $("missatge").textContent = "";
  $("pensant").textContent = "";
  estatMou("llest");
  $("video").disabled = gravant || !pagines.some((p) => p.escenes.length);
  nouEscenari();
  mostraNoEntes();
  for (const e of pg.escenes) pintaAqui(e, { text: false, dibuixa }); // the page's scene plays again
  processa(); // a page received in the link is drawn the first time it is shown
  lliura();
  permetGir();
}

let girant = false;
async function passaPagina(dir) {
  tancaRevisio();
  if (girant || gravant) return;
  const pg = pagines[actual];
  if (dir > 0 && actual === pagines.length - 1) {
    if (!pg.jugades.length) {
      $("missatge").textContent = "Escriu almenys una frase en aquesta pàgina abans de passar-la.";
      text.focus();
      return;
    }
  }
  if (dir < 0 && actual === 0) return;
  girant = true;
  try {
    const canvia = () => {
      if (dir > 0 && actual === pagines.length - 1) pagines.push({ text: "", jugades: [], escenes: [], noEntes: [] });
      actual += dir;
      mostra();
    };
    if (reaccionant) {
      // the boy is still reacting to the sentence just typed: turn the page immediately instead of queueing behind him
      await llibre.passa(dir, canvia);
    } else {
      let fet;
      const gir = new Promise((r) => { fet = r; });
      // facing the book from its right: the left hand pushes the next page over, the right one brings it back
      // (the hidden boy's stub calls onContacte at once, so the page always turns)
      const empeny = nen.empeny(dir > 0 ? "ma-esquerra" : "ma-dreta", { cap: "esquerra",
        onContacte: () => llibre.passa(dir, canvia).then(fet) });
      await gir;
      await empeny;
    }
    const nova = !pagines[actual].text;
    anuncia(nova ? `Pàgina nova, la ${actual + 1}. Escriu què passa ara.` : `Pàgina ${actual + 1} de ${pagines.length}.`);
    // the push ends a few seconds later: by then the child may be in «He acabat», which must stay open
    if (!tactil && !$("eines").contains(document.activeElement)) text.focus({ preventScroll: true });
  } finally {
    girant = false;
  }
}

// ── typing ──────────────────────────────────────────────────────────────────────────────────────────────────────────
text.addEventListener("input", () => {
  pagines[actual].text = text.value;
  tancaRevisio(); // the child fixes it by hand: the notes would point at the wrong places
  pintaMirall();
  tancaSuggeriment();
  clearTimeout(rellotge);
  // a sentence followed by a space or a line break is finished now; one that just got its full stop waits a moment
  rellotge = setTimeout(processa, /\s$/.test(text.value) ? 0 : PAUSA_MS);
});

text.addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter" || ev.isComposing) return;
  if (ev.ctrlKey || ev.metaKey) {
    ev.preventDefault();
    fesMoure();
    return;
  }
  if (ev.shiftKey) return;
  ev.preventDefault(); // Enter ends the sentence: add the full stop the child forgot, then a new line
  const net = text.value.replace(/\s+$/, "");
  if (!net) return;
  text.value = (FINAL.test(net) ? net : `${net}.`) + "\n";
  pagines[actual].text = text.value;
  pintaMirall();
  clearTimeout(rellotge);
  processa();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && bombolla) tancaSuggeriment(true);
});
document.addEventListener("pointerdown", (e) => {
  if (bombolla && !bombolla.contains(e.target) && !e.target.closest("#no-entes")) tancaSuggeriment();
});
addEventListener("resize", () => tancaSuggeriment());

// ── «He acabat»: the video, the Classroom hand-in and the sound ────────────────────────────────────────────────────
const obreEines = $("obre-eines"), panell = $("panell-eines");
function tancaEines(enfoca) {
  panell.hidden = true;
  obreEines.setAttribute("aria-expanded", "false");
  if (enfoca) obreEines.focus();
}
obreEines.addEventListener("click", () => {
  const obrir = panell.hidden;
  panell.hidden = !obrir;
  obreEines.setAttribute("aria-expanded", String(obrir));
  if (obrir) panell.querySelector("button:not(:disabled), a:not([hidden])")?.focus();
});
$("eines").addEventListener("keydown", (e) => { if (e.key === "Escape" && !panell.hidden) { e.stopPropagation(); tancaEines(true); } });
document.addEventListener("pointerdown", (e) => { if (!panell.hidden && !$("eines").contains(e.target)) tancaEines(false); });
$("eines").addEventListener("focusout", (e) => { if (!panell.hidden && e.relatedTarget && !$("eines").contains(e.relatedTarget)) tancaEines(false); });

// «Lliura a Classroom» once the story has a finished sentence: the story itself travels in the link (built at click
// time, so it is always the latest text). Nothing is stored on our server.
function lliura() {
  const c = $("classroom");
  const te = pagines.some((pg) => pg.jugades.length);
  c.hidden = !te;
  if (te && !c.firstChild) {
    c.append(botoLliura(() => ({
      url: enllacSaltacontes("/static/escriure/index.html", { pagina: pagines.map((pg) => pg.text.trim()).filter(Boolean) }),
      titol: "La meva història", text: "He escrit una història a Saltacontes. Obre l'enllaç i mira com es mou!",
    })));
    c.firstChild.className = "boto-paper classroom";
  }
}
// sound and voice on/off (kept in this browser)
const botoSo = () => {
  $("so").setAttribute("aria-pressed", String(soActiu()));
  $("so").textContent = soActiu() ? "Veu i sons: sí" : "Veu i sons: no";
};
$("so").addEventListener("click", () => {
  posaSo(!soActiu());
  botoSo();
});
botoSo();

// the finished tale as a video: every page plays again on the stage and is recorded (comu/gravacio.js)
$("video").addEventListener("click", async () => {
  const conte = pagines.map((p) => p.escenes).filter((es) => es.length);
  if (!conte.length || gravant) return;
  if (!potGravar()) {
    $("gravant").textContent = "Aquest navegador no pot fer vídeos. Prova-ho amb Chrome o Edge.";
    return;
  }
  tancaEines(false);
  gravant = true;
  document.body.classList.add("gravant");
  $("video").disabled = true;
  $("baixa").hidden = true;
  text.disabled = true;
  mou.disabled = true;
  permetGir();
  generacio++; // a sentence still being drawn for the page will not play over the recording
  $("gravant").textContent = "Gravant el teu conte… mira'l mentre es fa!";
  try {
    const r = await gravaConte(conte, {
      escenari: $("escenari"), dibuixa,
      veu: soActiu() ? (t) => veu(t) : null,
      progres: (t) => ($("gravant").textContent = `Gravant… ${t}`),
    });
    if (r) {
      const url = URL.createObjectURL(r.blob);
      $("baixa").href = url;
      $("baixa").download = `el-meu-conte.${r.ext}`;
      $("baixa").hidden = false;
      $("gravant").textContent = "Ja està! El teu conte és un vídeo. El trobaràs a «He acabat».";
      nen.celebra?.();
    }
  } catch (err) {
    console.error(err);
    $("gravant").textContent = "No he pogut fer el vídeo. Torna-ho a provar.";
  } finally {
    gravant = false;
    document.body.classList.remove("gravant");
    text.disabled = false;
    mou.disabled = false;
    $("video").disabled = false;
    mostra(); // back to the page the child was writing
  }
});

// ── arrival ─────────────────────────────────────────────────────────────────────────────────────────────────────────
mostra();
const g = llibre.geometria();
await arriba({ x: g.dreta.left + g.dreta.width / 2, y: g.dreta.top + g.dreta.height / 2 },
  { titol: "Escriu el teu conte. Quan acabis una frase, es mourà." });
if (!tactil) text.focus({ preventScroll: true });
if (!pagines[0].text) {
  // on a phone the boy is small and his bubble would cover the sheet: the line goes under it instead
  if (llibre.unaPagina()) $("missatge").textContent = "Escriu una frase i la farem moure!";
  else nen.parla("Escriu una frase i la farem moure!");
}
