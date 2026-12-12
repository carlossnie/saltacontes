// Llegir: the open book (docs/disseny-app.md §4 Reader). Left page: the scene of the page (comu/escena.js) painted on
// the paper, or the cover. Right page: the text (1-3 sentences), read aloud sentence by sentence (Whisper + tolerant
// alignment, live tracking every ~1.5 s in seguiment.js), the «escolta» speaker and the round mic. Touching a word
// asks for its translation in the child's home language (SalamandraTA) and says it (Matxa), any time, in both modes.
// The Saltacontes boy opens the cover and turns the pages (comu/personatge.js); the book is comu/llibre.js.
import { $, api, perfil, veu, mantenPerGravar } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";
import { aplicaParcial, confirmadesViu, creaSeguiment, decideixFinal, decideixRepas, esParaula, MAX_FALLADES, lecturaCompleta, vistaFinalPronunciacio, vistaSeguiment } from "/static/llegir/seguiment.js";
import { muntaLlibre } from "/static/comu/llibre.js";
import { muntaCapcalera, LLENGUES } from "/static/comu/capcalera.js";
import { crearPersonatge } from "/static/comu/personatge.js";
import { arriba, enllacos, nota } from "/static/comu/transicio.js";
import { ajust, movimentReduit } from "/static/comu/ajustos.js";
import { anuncia } from "/static/comu/anuncia.js";
import { so, reprodueix, encamina } from "/static/comu/so.js";
import { creaAutoAtura } from "/static/llegir/autoatura.js";
import { creaGuia, estatGuia, notaResposta, notaVeu, veuTotal } from "/static/llegir/guia.js";
import { guiaFrases, missatgeSeguent } from "/static/llegir/frases.js";

demanaNom();
const p = perfil();
const params = new URLSearchParams(location.search);
// «Al meu aire» (free reading): no microphone, no marks, nothing recorded; the child just turns pages.
// ?lliure=1 (the library passes the chosen mode) wins; without it, the reading mode of the settings.
let lliure = params.has("lliure") ? params.get("lliure") === "1" : ajust("mode") === "lliure";
// Optional Pronunciation Practice mode: 5-state feedback + single-word practice. Default OFF.
let pronunciacio = params.get("pronunciacio") === "1"
  || (params.get("pronunciacio") !== "0" && localStorage.getItem("practica_pronunciacio") === "1");
let conte = null, pg = 0, i = 0;
let practicaActiva = null; // { idx, text, frase, escoltada, span }
let audioParaula = null;
const pagina = () => conte.pagines[pg];
const micro = $("llegeix");
const alFinal = () => conte && pg >= conte.pagines.length; // the back cover
const tactil = matchMedia("(hover: none)").matches;
const net = (t) => t.replace(/[.,;:!?«»"()…]/g, "").trim();

// what the child already read on each page: final word views per sentence, pages read, first-try sentences
const vistes = new Map();        // `${pg}:${frase}` → [{ text, estat }]
const enganxats = new Map();     // frase → Set of word positions already read right (presence = in retry)
const llegides = new Set();      // pages read
const intents = new Map();       // frase → attempts
const estancats = new Map();     // frase → stalled attempts without newly confirmed words (#479)
const fallades = new Map();      // frase → failed requests in a row (ASR down): the fallback lets the child go on

function anunciaObjectiu(text) {
  const t = net(text || "");
  if (t) anuncia(t);
}

// ── the book, the header, the boy ───────────────────────────────────────────────────────────────────────────────────
muntaCapcalera(document.querySelector(".capcalera"), {
  tornar: "/static/llegir/biblioteca.html", etiquetaTornar: "Torna a la biblioteca",
});
enllacos();

let llibre = null, nen = null;
const taula = $("taula");

function colocaNen(geo) {
  if (!nen || !geo) return;
  const t = taula.getBoundingClientRect();
  const rect = llibre?.obert() || !geo.portada ? geo.cos : geo.portada;
  // #458 one page (phone portrait): the book takes the whole table, the boy steps aside (llegir.css hides him)
  taula.classList.toggle("sense-nen", Boolean(geo.unaPagina));
  if (geo.unaPagina) return;
  // in the margin right of the book, as tall as fits (his drawing is about half as wide as tall)
  const marge = t.right - rect.right - 8;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 || 1;
  const mida = Math.round(Math.max(80, Math.min(230 * rem, rect.height * 0.34, marge / 0.56)));
  nen.mesura(mida);
  const peus = Math.max(0, t.bottom - rect.bottom - 4);
  const x = Math.min(t.width - mida * 0.28, rect.right - t.left + mida * 0.3);
  nen.posa({ x, y: peus, mirant: "front" });
}

// ── the text page ───────────────────────────────────────────────────────────────────────────────────────────────────
function paraulesFrase(j) {
  return conte.frases[j].text.split(" ").map((text) => ({ text, estat: "", frase: j }));
}

// words already read right stay green during targeted retry of missed words (only the missing ones remain marked)
function ambEnganxats(ws, j) {
  return ambFetes(ws, enganxats.get(j));
}
function ambFetes(ws, s) {
  if (!s || !s.size || pronunciacio) return ws;
  let b = 0;
  return ws.map((w) => {
    if (!esParaula(w.text)) return w;
    const idx = b++;
    return s.has(idx) && !w.actual && w.estat !== "ok" ? { ...w, estat: "ok" } : w;
  });
}

function fetesCsv(j, viu = null) {
  const s = !pronunciacio ? enganxats.get(j) : null;
  if (!s || !s.size) return ""; // first attempt: the whole sentence is aligned with its usual tolerance
  return [...new Set([...s, ...(viu || [])])].sort((a, b) => a - b).join(",");
}

/** Paint the page's words: `paraules` is the view of sentence `j` (the one being read or heard); the other sentences
 *  show what was read (green/amber) or wait (plain). `cascada`: newly green words paint one after another. */
function mostraFrase(paraules, opcions) {
  pintaFrase(paraules, opcions);
  seguiActual(opcions?.j ?? i);
}

// #274: long pages scroll only the text pane so the current word (confirmed reading or narration, never the provisional
// guide) stays in view with some upcoming text. Nothing moves when the text fits, and a manual scroll is respected.
let manualFins = 0;
for (const ev of ["wheel", "touchmove", "pointerdown"]) {
  $("text-pagina").addEventListener(ev, (e) => {
    if (e.target.closest?.("button")) return; // tapping the listen button is not a manual scroll
    manualFins = performance.now() + 2500;
  }, { passive: true });
}
let seguida = 0; // sentence last followed, so a resize keeps following the narrated one
function seguiActual(j = i) {
  seguida = j;
  const zona = $("text-pagina");
  if (zona.scrollHeight <= zona.clientHeight + 2 || performance.now() < manualFins) return;
  // follow the `.actual` word of the sentence being painted (narrated or read), not another sentence's own cursor
  const s = $("frase").querySelector(`span.actual[data-frase="${j}"]`) || $("frase").querySelector("span.actual");
  if (!s) return;
  const z = zona.getBoundingClientRect(), r = s.getBoundingClientRect();
  const linia = r.height || 24, marge = linia * 2.2;
  if (r.bottom <= z.bottom - marge && r.top >= z.top + linia * 0.2) return;
  const desti = zona.scrollTop + (r.top - z.top) - zona.clientHeight * 0.3;
  zona.scrollTo({ top: Math.max(0, desti), behavior: movimentReduit() ? "auto" : "smooth" });
}
addEventListener("resize", () => { manualFins = 0; seguiActual(seguida); });

// Guided sentences (frases.js): the «Frase 1 de 2» dots above the text follow the sentence being read (or narrated).
function pintaGuiaFrases(j = i) {
  const g = conte && !alFinal() ? guiaFrases(pagina().frases, j, (jj) => vistes.has(`${pg}:${jj}`), lliure) : { visible: false };
  const caixa = $("guia-frases");
  caixa.hidden = !g.visible;
  if (!g.visible) return;
  const clau = `${g.text}|${g.punts.map((p) => p.estat).join(",")}`;
  if (caixa.dataset.clau === clau) return;
  caixa.dataset.clau = clau;
  const punts = document.createElement("span");
  punts.className = "punts-frases";
  punts.setAttribute("aria-hidden", "true");
  for (const p of g.punts) {
    const d = document.createElement("span");
    d.className = `punt-frase ${p.estat}`;
    d.textContent = p.estat === "feta" ? "✓" : String(p.num);
    punts.append(d);
  }
  const t = document.createElement("span");
  t.className = "text-frases";
  t.textContent = g.text;
  caixa.replaceChildren(punts, t);
}
const numeroFrase = () => (pagina().frases.length > 1 ? ` número ${pagina().frases.indexOf(i) + 1}` : "");
// the next sentence of the page slides in on its band so the eye goes there (no motion with reduced motion)
function canviDeFrase() {
  const cont = $("frase");
  cont.classList.remove("canvia-frase");
  void cont.offsetWidth;
  cont.classList.add("canvia-frase");
  setTimeout(() => cont.classList.remove("canvia-frase"), 1100);
  anuncia(`Frase ${pagina().frases.indexOf(i) + 1} de ${pagina().frases.length}`);
}

function pintaFrase(paraules, { j = i, cascada = false } = {}) {
  const cont = $("frase");
  cont.classList.toggle("mode-pronunciacio", pronunciacio && !lliure);
  cont.classList.toggle("lliure", lliure);
  if (!conte || alFinal()) { cont.replaceChildren(); cont.parentElement.classList.remove("varies"); pintaGuiaFrases(); return; }
  const ws = pagina().frases.flatMap((jj) => {
    if (jj === j && paraules) return paraules.map((w) => ({ ...w, frase: jj, fase: lliure ? "lliure" : "actual" }));
    if (lliure) return conte.frases[jj].text.split(" ").map((text) => ({ text, estat: "", frase: jj, fase: "lliure" }));
    const desada = vistes.get(`${pg}:${jj}`);
    if (desada) return desada.map((w) => ({ ...w, actual: false, frase: jj, fase: "llegida" }));
    const parts = conte.frases[jj].text.split(" ");
    if (jj === i) {
      const fets = !pronunciacio ? enganxats.get(jj) : null;
      if (fets) {
        let b = 0, primera = -1;
        const marcades = parts.map((text, k) => {
          const fase = jj === j ? "actual" : "despres";
          if (!esParaula(text)) return { text, estat: "", actual: false, frase: jj, fase };
          const idx = b++;
          const feta = fets.has(idx);
          if (!feta && primera < 0) primera = k;
          return { text, estat: feta ? "ok" : "falta", actual: false, frase: jj, fase };
        });
        if (primera >= 0 && jj === j) marcades[primera].actual = true;
        return marcades;
      }
      const primera = Math.max(0, parts.findIndex(esParaula));
      const fase = jj === j ? "actual" : "despres"; // narrating another sentence: the one to read waits like the rest
      return parts.map((text, k) => ({ text, estat: "", actual: k === primera && jj === j, frase: jj, fase }));
    }
    return parts.map((text) => ({ text, estat: "", frase: jj, fase: jj < i ? "llegida" : "despres" }));
  });
  // #458/#479: during a retry every word still to say is red (thick underline) until said; only the active one has outline + mic
  const fets = !pronunciacio && !lliure ? enganxats.get(i) : null;
  if (fets) {
    let b = 0;
    for (const w of ws) {
      if (w.frase !== i || !esParaula(w.text)) continue;
      const idx = b++;
      if (!fets.has(idx) && w.estat !== "ok" && w.estat !== "aprox") w.pendent = true;
    }
  }
  pintaGuiaFrases(j);
  const classe = (w) => [w.estat || "", w.actual ? "actual" : "", w.pendent ? "pendent" : ""].filter(Boolean).join(" ");
  const spans = cont.children;
  const mateix = spans.length === ws.length && ws.every((w, k) =>
    spans[k].dataset.text === w.text && spans[k].dataset.frase === String(w.frase));
  if (mateix) {
    let ordre = 0;
    for (let k = 0; k < ws.length; k++) {
      const w = ws[k], s = spans[k], estatW = w.estat || "";
      const cls = classe(w);
      const cur = w.pendent && w.actual ? "step" : null;
      if (s.dataset.fase !== w.fase) s.dataset.fase = w.fase;
      if (s.getAttribute("aria-current") !== cur) {
        if (cur) s.setAttribute("aria-current", cur);
        else s.removeAttribute("aria-current");
      }
      if (s.className === cls && s.dataset.estat === estatW) continue;
      if (cascada && estatW && s.dataset.estat !== estatW) {
        s.style.setProperty("--d", `${(ordre++) * 55 + (estatW === "ok" || estatW === "aprox" ? 0 : 260)}ms`);
        s.className = `${cls} cascada`;
      } else {
        s.className = cls;
      }
      s.dataset.estat = estatW;
    }
    return;
  }
  let wordIdx = 0, fraseAnterior = null;
  const nodes = ws.map((w) => {
    if (w.frase !== fraseAnterior) { fraseAnterior = w.frase; wordIdx = 0; }
    const s = document.createElement("span"), estatW = w.estat || "";
    const idxReal = esParaula(w.text) ? wordIdx++ : -1;
    s.textContent = w.text;
    s.className = classe(w);
    if (w.pendent && w.actual) s.setAttribute("aria-current", "step");
    s.dataset.text = w.text;
    s.dataset.frase = String(w.frase);
    s.dataset.estat = estatW;
    s.dataset.idx = String(idxReal);
    s.dataset.fase = w.fase;
    return s;
  });
  // guided sentences: with 2+ sentences each one starts on its own line («\n» in a pre-line paragraph, so the spans stay
  // the only children) and its first word carries the sentence number painted in the margin
  const varies = pagina().frases.length > 1;
  let num = 0;
  const inici = nodes.map((n, k) => !k || n.dataset.frase !== nodes[k - 1].dataset.frase);
  if (varies) nodes.forEach((n, k) => { if (inici[k]) n.dataset.num = String(++num); });
  cont.parentElement.classList.toggle("varies", varies);
  // words are inline blocks (they hop and get a check); the spaces stay real text for screen readers and wrapping
  cont.replaceChildren(...nodes.flatMap((n, k) => (k ? [varies && inici[k] ? "\n" : " ", n] : [n])), " ");
  const llarg = pagina().text.length;
  $("text-pagina").dataset.llarg = llarg > 360 ? "2" : llarg > 200 ? "1" : "0";
}

// one listener for every word: tap → hint bubble + voice; double tap on an amber word → practise it
$("frase").addEventListener("click", (e) => {
  const s = e.target.closest("span[data-text]");
  if (!s || $("escolta").disabled) return;
  const idxReal = Number(s.dataset.idx), estatActual = s.dataset.estat;
  if (pronunciacio && !lliure && idxReal >= 0 && (estatActual === "aprox" || estatActual === "incorrecta")) {
    obrePractica(s, idxReal, Number(s.dataset.frase));
    return;
  }
  demanaPista(s);
});
$("frase").addEventListener("dblclick", (e) => {
  const s = e.target.closest("span[data-text]");
  if (!s || lliure || pronunciacio || $("escolta").disabled) return;
  if ((s.dataset.estat === "falta" || s.dataset.estat === "escolta") && Number(s.dataset.idx) >= 0) {
    tancaPista();
    obrePractica(s, Number(s.dataset.idx), Number(s.dataset.frase));
  }
});

// ── left page: the scene or the cover ─────────────────────────────────────────────────────────────────────────────
function mostraPortada() {
  if (!conte || !conte.portada) return;
  const esc = $("escenari");
  esc.replaceChildren();
  const img = document.createElement("img");
  img.src = conte.portada;
  img.alt = conte.titol || "";
  img.className = "portada-pagina";
  esc.appendChild(img);
}

async function mostraEscenaOPortada(escena) {
  if (escena) {
    if ($("escenari").querySelector("img")) $("escenari").replaceChildren();
    const fet = pinta($("escenari"), escena, { text: false });
    $("escenari").querySelector(":scope > svg")?.setAttribute("preserveAspectRatio", "xMidYMid meet");
    await fet;
  } else {
    // a page with no scene (some corpus pages) still gets the soft page cue, never silence (#283)
    so("pagina");
    if (!$("escenari").querySelector("svg")) mostraPortada();
  }
}

// ── the tale ─────────────────────────────────────────────────────────────────────────────────────────────────────────
const COLORS_TAPA = ["var(--salvia-fosc)", "var(--malva-fosc)", "var(--tomaquet-fosc)", "hsl(232 34% 30%)", "hsl(94.5 36% 30%)"];
const colorTapa = (id) => COLORS_TAPA[[...id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7) % COLORS_TAPA.length];

async function obre(id) {
  const r = await api(`/api/llegir/contes/${encodeURIComponent(id)}`);
  if (!r.ok) return false;
  conte = r.data;
  document.title = `${conte.titol}, a Saltacontes`;
  $("titol").textContent = conte.titol;
  pg = 0;
  i = pagina().frases[0];
  $("escenari").replaceChildren(); // a new tale starts on a new stage; within a tale the scene carries on
  mostraPortada();
  return true;
}

// End of the tale: the child can hand it in to the Google Classroom assignment (attach the link + turn in). Only the
// tale link and class code go to Classroom, never what the child read or how.
function lliura(ultima) {
  const c = $("classroom");
  c.hidden = !ultima;
  if (!ultima) return c.replaceChildren();
  c.replaceChildren(botoLliura({ url: enllacSaltacontes("/static/llegir/index.html", { conte: conte.id, classe: p.classe }),
    titol: `He llegit «${conte.titol}»`, text: `He llegit «${conte.titol}» a Saltacontes.` }));
}

// the right page of the end: «Fi», another tale or the games of this one, the Classroom hand-in
function contraportada(on) {
  let fi = document.querySelector(".fi-conte");
  $("pagina-dreta").classList.toggle("es-fi", on);
  if (!on) { fi?.remove(); lliura(false); return; }
  if (!fi) {
    fi = document.createElement("div");
    fi.className = "fi-conte";
    const t = document.createElement("p");
    t.className = "fi-titol";
    t.textContent = "Fi";
    const s = document.createElement("p");
    s.className = "fi-text";
    s.textContent = lliure ? "Quin conte més bonic! Què fem ara?" : "Has llegit tot el conte! Què fem ara?";
    const botons = document.createElement("div");
    botons.className = "fi-botons";
    const enllac = (text, href, cls) => {
      const a = document.createElement("a");
      a.className = `boto-paper ${cls}`;
      a.href = href;
      a.dataset.iris = "";
      a.textContent = text;
      return a;
    };
    botons.append(enllac("Un altre conte", "/static/llegir/biblioteca.html", ""),
      enllac("Juguem amb aquest", `/static/jocs/index.html?conte=${encodeURIComponent(conte.id)}`, "principal"));
    fi.append(t, s, botons);
    $("pagina-dreta").prepend(fi);
  }
  lliura(true);
}

function posa() {
  reiniciaSeguiment();
  paraEscolta();
  tancaPractica();
  tancaPista();
  $("missatge").textContent = "";
  $("text-pagina").scrollTop = 0;
  manualFins = 0;
  const fi = alFinal();
  contraportada(fi);
  micro.hidden = lliure || fi;
  if (fi) { permetGir(); desaMarcador(); return; }
  mostraFrase();
  desaMarcador();
  if (lliure) { if (llibre?.obert()) paginaLliure(); }
  else if (llegides.has(pg)) $("missatge").textContent = "Aquesta pàgina ja l'has llegida. Pots tornar-hi o seguir.";
  permetGir();
}

let convidat = -1; // the page whose forward corner already invited the child once
function permetGir() {
  if (!llibre || !conte) return;
  const n = conte.pagines.length;
  const fi = alFinal();
  const pot = lliure || llegides.has(pg) || fi;
  llibre.permet({ enrere: pg > 0, endavant: !fi && pot, bloquejat: !fi && !pot });
  llibre.progres(Math.min(1, pg / n));
  // the page was just read: the forward corner waves once (lower-right, like a real book)
  if (!lliure && pot && !fi && convidat !== pg && llegides.has(pg)) {
    convidat = pg;
    const c = llibre.fletxes.endavant;
    c.classList.remove("convida");
    void c.offsetWidth;
    c.classList.add("convida");
    setTimeout(() => c.classList.remove("convida"), 3400);
  }
}

// #458/#479 a forward tap on a page still to read: say why, kindly, and point at what to do (respecting reduced motion)
function girBloquejat() {
  if (girant || lliure || !conte || alFinal()) return;
  const c = llibre.fletxes.endavant;
  if (!movimentReduit()) {
    c.classList.remove("tremola");
    void c.offsetWidth;
    c.classList.add("tremola");
    setTimeout(() => c.classList.remove("tremola"), 500);
  }
  const enRepas = Boolean(!pronunciacio && enganxats.has(i));
  const text = !micro.disabled && micro.dataset.estat === "escolta"
    ? "Quan acabis de llegir, passarem la pàgina."
    : enRepas ? "Primer digues la paraula marcada 🎤" : "Primer llegeix la pàgina en veu alta 🎤";
  $("missatge").textContent = text;
  anuncia(text);
  nen?.reacciona("anima");
  if (!movimentReduit() && !micro.disabled) {
    micro.animate([{ transform: "scale(1)" }, { transform: "scale(1.14)" }, { transform: "scale(.96)" }, { transform: "scale(1)" }],
      { duration: 620, easing: "ease-out" });
  }
}

// Free mode: the whole page is shown and its scene plays at once; the arrows are always open.
async function paginaLliure() {
  permetGir();
  await mostraEscenaOPortada(pagina().escena);
}

function posaLliure(on) {
  lliure = on;
  $("pronunciacio-label").hidden = on;
  $("lliure").checked = on;
  $("llegeix").hidden = on;
  $("micro-zona").hidden = on;
  document.body.classList.toggle("al-meu-aire", on);
  nen?.sosté(on ? "llibre" : "micro");
  if (on) tancaPractica();
  if (conte && !alFinal()) { i = pagina().frases[0]; posa(); }
}

function posaPronunciacio(on) {
  pronunciacio = Boolean(on);
  localStorage.setItem("practica_pronunciacio", pronunciacio ? "1" : "0");
  $("pronunciacio").checked = pronunciacio;
  $("frase").classList.toggle("mode-pronunciacio", pronunciacio && !lliure);
  if (!pronunciacio) tancaPractica();
}

// ── remember where the child stopped (this browser only) ──────────────────────────────────────────────────────────
const MARCADOR = "saltacontes.marcador";
let guardaMarcador = true; // keep the saved page until the child answers «Seguim on ho havíem deixat?»
function desaMarcador() {
  if (guardaMarcador) return;
  try {
    const m = JSON.parse(localStorage.getItem(MARCADOR) || "{}");
    if (alFinal() || pg === 0) delete m[conte.id]; else m[conte.id] = pg;
    localStorage.setItem(MARCADOR, JSON.stringify(m));
  } catch { /* private mode */ }
}
function marcador() {
  try { return Number(JSON.parse(localStorage.getItem(MARCADOR) || "{}")[conte.id]) || 0; } catch { return 0; }
}

function preguntaMarcador(on) {
  const fet = (avis) => avis.remove();
  const avis = document.createElement("div");
  avis.className = "avis-marcador";
  avis.setAttribute("role", "group");
  avis.setAttribute("aria-label", "On ho havíem deixat");
  const t = document.createElement("p");
  t.textContent = "Seguim on ho havíem deixat?";
  const si = document.createElement("button");
  si.type = "button";
  si.className = "boto-paper principal";
  si.textContent = "Sí, seguim";
  const no = document.createElement("button");
  no.type = "button";
  no.className = "boto-paper";
  no.textContent = "Des del principi";
  si.onclick = () => { fet(avis); guardaMarcador = false; for (let k = 0; k < on; k++) llegides.add(k); gira(on - pg); };
  no.onclick = () => { fet(avis); guardaMarcador = false; desaMarcador(); $("text-pagina").focus(); };
  const botons = document.createElement("div");
  botons.className = "avis-botons";
  botons.append(si, no);
  avis.append(t, botons);
  $("pagina-dreta").append(avis);
  si.focus();
}

// ── page turns: the boy pushes the page, the leaf curls over ─────────────────────────────────────────────────────
const FRASES_AIRE = ["Quina pàgina més bonica!", "Ja portes la meitat!", "Què creus que passarà ara?",
  "Llegeixes com un drac volador!", "Fem-ne una més?", "M'encanta aquesta part.", "Mira el dibuix: hi veus alguna cosa nova?",
  "Ui, això s'embolica!", "Quina sort que llegim junts.", "Ets un saltacontes de veritat!", "Ara ve una pàgina molt xula.",
  "Com ho farà per sortir-se'n?", "Tu també ho hauries fet així?", "Uf, quina aventura!", "Ja gairebé som al final!"];
let darreraFrase = -1, fins = 2 + Math.floor(Math.random() * 3);

function comentaAlMeuAire() {
  if (!lliure || alFinal() || --fins > 0) return;
  fins = 2 + Math.floor(Math.random() * 3); // every 2-4 pages, never the same line twice in a row
  const n = conte.pagines.length;
  let k;
  do {
    k = Math.floor(Math.random() * FRASES_AIRE.length);
    if (FRASES_AIRE[k] === "Ja portes la meitat!" && Math.abs(pg - n / 2) > 1) k = darreraFrase;
    if (FRASES_AIRE[k] === "Ja gairebé som al final!" && pg < n - 2) k = darreraFrase;
  } while (k === darreraFrase);
  darreraFrase = k;
  nen?.parla(FRASES_AIRE[k]);
}

let girant = false;
async function gira(salt) {
  if (!llibre || !conte || girant || !salt) return;
  const dir = Math.sign(salt);
  const desti = Math.max(0, Math.min(conte.pagines.length, pg + salt));
  if (desti === pg) return;
  girant = true;
  try {
    const canvia = () => { document.querySelector(".avis-marcador")?.remove(); guardaMarcador = false; pg = desti; if (!alFinal()) i = pagina().frases[0]; posa(); };
    let fet;
    const turn = new Promise((r) => { fet = r; });
    // facing the book from its right: the left hand pushes the next page over, the right one brings it back
    const empeny = nen ? nen.empeny(dir > 0 ? "ma-esquerra" : "ma-dreta", { cap: "esquerra",
      onContacte: () => llibre.passa(dir, canvia).then(fet) }) : null;
    if (!nen) await llibre.passa(dir, canvia).then(fet);
    await turn;
    await empeny;
    anuncia(alFinal() ? "Fi del conte." : `Pàgina ${pg + 1} de ${conte.pagines.length}. ${pagina().text}`);
    if (lliure) comentaAlMeuAire();
  } finally {
    girant = false;
  }
}

// ── practice of one word (pronunciation mode, or a double tap on an amber word) ────────────────────────────────
function paraAudioParaula() {
  if (audioParaula) { audioParaula.pause(); audioParaula = null; }
  $("practica-grava").disabled = !practicaActiva;
}

function tancaPractica() {
  aturaGuia();
  practicaActiva = null;
  paraAudioParaula();
  $("practica-paraula").hidden = true;
}

async function escoltaParaulaPractica() {
  if (!practicaActiva) return;
  paraEscolta();
  paraAudioParaula();
  practicaActiva.escoltada = true;
  $("practica-msg").textContent = "Escolta com sona aquesta paraula.";
  // Disable recording while reference TTS plays so Matxa audio is never recorded as user speech.
  $("practica-grava").disabled = true;
  const a = await veu(practicaActiva.text);
  if (!practicaActiva) { $("practica-grava").disabled = false; return; }
  if (!a) { $("practica-grava").disabled = false; return; }
  audioParaula = a;
  const acaba = () => {
    if (audioParaula === a) audioParaula = null;
    $("practica-grava").disabled = false;
  };
  a.addEventListener("ended", acaba, { once: true });
  a.addEventListener("error", acaba, { once: true });
  const ok = await encamina(a).play().then(() => true, () => false); // voice gain, mute and limiter (#283)
  if (!ok) acaba();
}

async function obrePractica(span, idx, frase) {
  const paraula = net(span.dataset.text);
  if (!paraula) return;
  paraAudioParaula();
  aturaGuia();
  practicaActiva = { idx, text: paraula, frase, escoltada: false, span };
  $("practica-grava").disabled = false;
  $("practica-titol").textContent = paraula;
  $("practica-msg").textContent = "Escolta com sona aquesta paraula i repeteix-la.";
  $("practica-pista").textContent = "";
  $("practica-paraula").hidden = false;
  $("practica-escolta").focus();
  // Preserve home-language vocabulary assistance alongside pronunciation practice.
  const llengua = ajust("llengua") || p.llengua;
  const r = await api("/api/llegir/pista", {
    json: { conte: conte.id, frase, text: paraula, llengua, alumne: p.alumne, classe: p.classe, lliure },
  });
  if (practicaActiva && practicaActiva.text === paraula && r.ok && r.data.traduccio) {
    const el = $("practica-pista");
    el.lang = llengua;
    el.dir = LLENGUES.find((l) => l.codi === llengua)?.dir || "ltr";
    el.textContent = r.data.traduccio;
  }
}

// ── the hint bubble: the word, its translation in the home language, and its voice ─────────────────────────────
let bombolla = null, pistaN = 0;
function tancaPista() {
  pistaN++;
  bombolla?.remove();
  bombolla = null;
  document.querySelectorAll("#frase .tocada").forEach((s) => s.classList.remove("tocada"));
}

async function digues(text) {
  const a = await veu(text);
  if (a) await reprodueix(a, 6);
}

async function demanaPista(span) {
  const text = net(span.dataset.text);
  if (!text) return;
  tancaPista();
  const n = pistaN;
  span.classList.add("tocada");
  const llengua = ajust("llengua") || p.llengua;
  const b = bombolla = document.createElement("div");
  b.className = "bombolla-paper pista entra";
  b.setAttribute("role", "status");
  const cat = document.createElement("span");
  cat.className = "pista-cat";
  cat.lang = "ca";
  cat.textContent = text;
  const tra = document.createElement("span");
  tra.className = "pista-trad carregant";
  tra.lang = llengua;
  tra.dir = LLENGUES.find((l) => l.codi === llengua)?.dir || "ltr";
  tra.textContent = "…";
  const sona = document.createElement("button");
  sona.type = "button";
  sona.className = "pista-veu";
  sona.setAttribute("aria-label", `Escolta «${text}»`);
  sona.innerHTML = '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 12.5 H10 L17 6.5 V25.5 L10 19.5 H5 Z"/><path class="ona" d="M21 12 Q23.6 16 21 20"/><path class="ona" d="M24.4 8.8 Q29.4 16 24.4 23.2"/></svg>';
  sona.onclick = (e) => { e.stopPropagation(); digues(text); };
  b.append(cat, tra, sona);
  document.body.append(b); // fixed over everything: never clipped by the page
  situaBombolla(b, span);
  digues(text);
  const r = await api("/api/llegir/pista", {
    json: { conte: conte.id, frase: Number(span.dataset.frase), text, llengua, alumne: p.alumne, classe: p.classe, lliure },
  });
  if (n !== pistaN) return;
  tra.classList.remove("carregant");
  tra.textContent = r.ok && r.data.traduccio ? r.data.traduccio : "Encara no tinc aquesta paraula.";
  if (!(r.ok && r.data.traduccio)) { tra.lang = "ca"; tra.dir = "ltr"; }
  situaBombolla(b, span);
  anuncia(`${text}: ${tra.textContent}`);
}

function situaBombolla(b, span) {
  const r = span.getBoundingClientRect();
  const w = b.offsetWidth, h = b.offsetHeight;
  const cx = r.left + r.width / 2;
  const left = Math.max(8, Math.min(innerWidth - w - 8, cx - w / 2));
  const sota = r.top - h - 14 < 8;
  b.classList.toggle("sota", sota);
  b.style.left = `${left}px`;
  b.style.top = `${sota ? r.bottom + 12 : r.top - h - 12}px`;
  b.style.setProperty("--cua", `${Math.max(16, Math.min(w - 16, cx - left))}px`);
}
addEventListener("resize", () => tancaPista());
$("text-pagina").addEventListener("scroll", () => tancaPista(), { passive: true });
document.addEventListener("pointerdown", (e) => {
  if (bombolla && !bombolla.contains(e.target) && !e.target.closest("#frase span")) tancaPista();
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (bombolla) tancaPista();
  if (!$("panell-opcions").hidden) tancaOpcions(true);
});

// ── reading aloud: the final result of a sentence ────────────────────────────────────────────────────────────────
function paginaPerfecta() {
  return pagina().frases.every((j) => (vistes.get(`${pg}:${j}`) || []).every((w) => !esParaula(w.text) || w.estat === "ok" || w.estat === "aprox"));
}

function onadaDeParaules() {
  const cont = $("frase");
  [...cont.children].forEach((s, k) => s.style.setProperty("--k", k));
  cont.classList.remove("onada");
  void cont.offsetWidth;
  cont.classList.add("onada");
  setTimeout(() => cont.classList.remove("onada"), 900 + cont.children.length * 45);
  // a handful of paper sparkles around the text
  if (movimentReduit()) return;
  const zona = $("text-pagina");
  for (let k = 0; k < 9; k++) {
    const e = document.createElement("span");
    e.className = "espurna";
    e.setAttribute("aria-hidden", "true");
    e.style.left = `${6 + Math.random() * 88}%`;
    e.style.top = `${8 + Math.random() * 70}%`;
    e.style.setProperty("--r", `${Math.round(Math.random() * 90 - 45)}deg`);
    e.style.setProperty("--d", `${k * 70}ms`);
    e.style.setProperty("--c", ["var(--girasol)", "var(--salvia)", "var(--malva)", "var(--tomaquet)"][k % 4]);
    zona.append(e);
    setTimeout(() => e.remove(), 1500);
  }
}

function completaFrase(vista, { ppm = null } = {}) {
  enganxats.delete(i);
  estancats.delete(i);
  vistes.set(`${pg}:${i}`, vista.map((w) => ({ text: w.text, estat: w.estat })));
  estatMicro("fet");
  const fs = pagina().frases, k = fs.indexOf(i);
  if (k < fs.length - 1) { // more sentences on this page: read the next one before the scene moves
    i = fs[k + 1];
    reiniciaSeguiment();
    const pagina0 = pg;
    setTimeout(() => { if (pg === pagina0 && i === fs[k + 1]) { mostraFrase(); canviDeFrase(); } }, 650);
    $("missatge").textContent = missatgeSeguent(k + 2, fs.length);
    return;
  }
  llegides.add(pg);
  const ultima = pg >= conte.pagines.length - 1;
  const totVerd = paginaPerfecta();
  const fluida = totVerd && fs.every((j) => intents.get(j) === 1) && !(ppm && ppm < 35);
  $("missatge").textContent = ultima ? "Has acabat el conte! Mira què passa…" : fluida ? "Perfecte! Mira què passa…" : "Molt bé! Mira què passa…";
  if (totVerd) {
    setTimeout(onadaDeParaules, 420);
    if (fluida) { nen?.celebra(); so("musica"); } else nen?.reacciona("content");
  } else nen?.reacciona("content");
  permetGir();
  // not awaited: this runs inside the mic's onAudio, and holding it for the whole scene kept the recording session
  // open after the arrow unlocked, so the first tap after a page turn only closed it (#350)
  const llegida = pg;
  mostraEscenaOPortada(pagina().escena).then(() => {
    if (!girant && pg === llegida && llegides.has(pg) && !alFinal()) {
      $("missatge").textContent = ultima ? "Has acabat el conte! Passa la pàgina." : "Passa la pàgina quan vulguis.";
    }
  }, () => {}); // a scene that fails to animate must not surface as a recording error
}

async function resultat(r, viu = null) {
  if (!r.ok) {
    const n = (fallades.get(i) || 0) + 1;
    fallades.set(i, n);
    if (r.status !== 400 && n >= MAX_FALLADES && !pronunciacio) {
      // rule-based fallback (#458): the ears are down; after a gentle number of tries the child goes on anyway
      const vista = ambEnganxats(paraulesFrase(i), i);
      fallades.delete(i);
      enganxats.delete(i);
      estancats.delete(i);
      mostraFrase(vista);
      completaFrase(vista);
      $("missatge").textContent = "Ara no et puc escoltar bé. Seguim igualment!";
      return;
    }
    $("missatge").textContent = r.status === 503
      ? "Ara mateix no et puc escoltar. Pots tocar l'altaveu per sentir la frase."
      : r.error;
    estatMicro("llest");
    return;
  }
  fallades.delete(i);
  tancaPractica();
  intents.set(i, (intents.get(i) || 0) + 1);
  let vista = pronunciacio && !lliure
    ? vistaFinalPronunciacio(r.data.paraules, r.data.classificacio)
    : r.data.paraules;
  let repas = null, completa = Boolean(r.data.llegida || r.data.assistida);
  if (!pronunciacio) {
    // #458/#479: every missed word is asked again before the sentence counts, preserving confirmed words and resetting
    // the stall budget whenever the child confirms a new pending word.
    vista = ambFetes(ambEnganxats(vista, i), viu);
    const d = decideixFinal(vista, {
      prevFetes: enganxats.has(i) ? enganxats.get(i) : null,
      llegida: r.data.llegida,
      assistida: r.data.assistida,
      intents: intents.get(i),
      estancats: estancats.get(i) || 0,
    });
    repas = d.repas;
    completa = d.completa;
    if (!completa && repas.mode === "paraules") {
      enganxats.set(i, repas.fetes);
      estancats.set(i, d.estancats);
      vista = vista.map((w, k) => ({ ...w, actual: k === repas.pendents[0] }));
    } else {
      enganxats.delete(i);
      estancats.delete(i);
    }
  }
  mostraFrase(vista, { cascada: true });
  if (completa) {
    completaFrase(vista, { ppm: r.data.ppm });
  } else {
    estatMicro("llest");
    const tePractica = pronunciacio && vista.some((w) => w.estat === "aprox" || w.estat === "incorrecta");
    if (tePractica) {
      $("missatge").textContent = "Vols tornar-ho a provar? Toca una paraula per escoltar-la.";
    } else if (!pronunciacio && repas?.mode === "paraules") {
      // #479: the text itself cues the retry (red pending words + one active target); no written instructions or lists
      $("missatge").textContent = "";
      anunciaObjectiu(vista[repas.pendents[0]]?.text);
    } else {
      $("missatge").textContent = "Gairebé! Escolta-la i torna-ho a provar.";
    }
    nen?.reacciona("anima");
  }
}

function forma(extra, fetes = fetesCsv(i)) {
  const f = new FormData();
  f.append("conte", conte.id);
  f.append("frase", i);
  f.append("alumne", p.alumne);
  f.append("classe", p.classe);
  if (fetes) f.append("fetes", fetes);
  for (const [k, v] of Object.entries(extra)) f.append(k, v);
  return f;
}

// Live follow while recording: per-recording state preserves confirmed greens and cursor; uncertain words stay neutral.
let seguiment = null, sessio = 0, seq = 0;
function nomAudio(blob) {
  return (blob.type || "").includes("ogg") ? "veu.ogg" : "veu.webm";
}

// Provisional visual guidance (#202, `guia.js`): a blue underline that fills the current target word only while the
// mic hears speech, at the reader's measured pace, capped below the word's end; plus at most a faint dotted hint on
// the next word. It never changes `seguiment` (colours, cursor, credit, reports): only ASR responses do that.
// The open book shows every sentence of the page, so the guide only touches the spans of sentence `i`.
let guia = null, rafGuia = 0;
const spansFrase = () => [...$("frase").children].filter((s) => s.dataset.frase === String(i));
function netejaGuia() {
  for (const s of $("frase").children) {
    if (s.style.getPropertyValue("--guia")) s.style.removeProperty("--guia");
    if (s.dataset.guia) delete s.dataset.guia;
  }
}
function aturaGuia() {
  guia = null;
  cancelAnimationFrame(rafGuia);
  rafGuia = 0;
  netejaGuia();
}
function pintaGuia() {
  rafGuia = 0;
  if (!guia || !seguiment || seguiment.acabada) return netejaGuia();
  const textos = seguiment.paraules.map((w) => w.text);
  const e = estatGuia(guia, performance.now(), textos, seguiment.actual);
  // Reduced motion: the fill moves in quarter steps instead of continuously.
  const q = movimentReduit() ? 4 : 50;
  const valor = String(Math.floor(e.fraccio * q) / q);
  const spans = spansFrase();
  for (let k = 0; k < spans.length; k++) {
    const s = spans[k];
    const v = k === e.idx ? valor : "";
    if (s.style.getPropertyValue("--guia") !== v) v ? s.style.setProperty("--guia", v) : s.style.removeProperty("--guia");
    const g = k === e.propera ? "propera" : "";
    if ((s.dataset.guia || "") !== g) g ? (s.dataset.guia = g) : delete s.dataset.guia;
  }
  if (guia.parlant) rafGuia = requestAnimationFrame(pintaGuia); // silence: freeze the fill, drop the hint, stop
}
// Auto-stop (#277): once fresh recognition shows the sentence fully read, the recording ends by itself after a short
// grace, through the same stop path as a manual stop (so the last chunk is included). `micro` handle = mantenPerGravar.
let microCtl = null, tokenAuto = null;
const autoAtura = creaAutoAtura(() => { if (microCtl && tokenAuto) microCtl.acaba(tokenAuto); });
function posaVeuActiva(activa) {
  const on = Boolean(activa && seguiment && !seguiment.acabada);
  $("frase").classList.toggle("veu-activa", on);
  $("llegeix").classList.toggle("sent-veu", Boolean(activa));
  if (guia) notaVeu(guia, on, performance.now());
  if (!rafGuia) rafGuia = requestAnimationFrame(pintaGuia);
}
function reiniciaSeguiment() {
  autoAtura.cancela();
  tokenAuto = null;
  aturaGuia();
  seguiment = null;
  sessio++;
  seq++;
  posaVeuActiva(false);
}
async function segueix(blob, signal) {
  // keep evaluating fresh previews until completion evidence is sufficient (an isolated last word is not enough)
  if (!seguiment || lecturaCompleta(seguiment)) return;
  const sess = sessio, n = ++seq, audio = new File([blob], nomAudio(blob), { type: blob.type });
  const veuEnviada = guia ? veuTotal(guia, performance.now()) : 0;
  const r = await api("/api/llegir/segueix", { signal, timeout: 5000, form: forma({ audio }) });
  // 429 / Retry-After = the gateway or our preview budget is saturated: tell the recorder to back off (comu/micro.js).
  // A refused preview is not a reading mistake: nothing is applied and no word changes state.
  if (!signal.aborted && !r.ok && (r.status === 429 || r.retryAfter != null)) return { ocupat: true, retryAfterMs: r.retryAfter != null ? r.retryAfter * 1000 : null };
  if (signal.aborted || !r.ok || sess !== sessio || n < seq || !seguiment) return; // a newer chunk, reset or final wins
  const actualAbans = seguiment.actual;
  seguiment = aplicaParcial(seguiment, r.data);
  notaResposta(guia, { abans: actualAbans, actual: seguiment.actual, paraules: seguiment.paraules.map((w) => w.text), veuEnviada });
  if (seguiment.repas && !seguiment.acabada && seguiment.actual !== actualAbans) {
    anunciaObjectiu(seguiment.paraules[seguiment.actual]?.text);
  }
  if (seguiment.acabada) posaVeuActiva(false);
  if (lecturaCompleta(seguiment) && microCtl) { tokenAuto = microCtl.activa(); autoAtura.completa(Boolean(tokenAuto)); }
  // Confirmed words render at once (CSS colour fades soften batches); a staggered reveal was measured slower (#202).
  mostraFrase(ambEnganxats(vistaSeguiment(seguiment), i));
  // the book updates its spans in place: move the guide now, so the old fill never lingers on a confirmed word
  cancelAnimationFrame(rafGuia);
  pintaGuia();
}

// Listen mode «Escolta el conte»: Matxa reads the whole page, sentence by sentence, and each word lights up as it is
// said. Matxa gives no timestamps, so every word gets a share of the audio length by its letters (plus a pause after
// punctuation). If the voice is down or silent (mock), the same highlight runs silently at a calm reading pace.
const RITME = 0.07; // seconds per weight unit without a voice (~0.5 s for a 5-letter word)
const pesos = (ws) => ws.map((w) => w.replace(/[«»"()]/g, "").length + 2 + (/[.,;:!?…]$/.test(w) ? 3 : 0));
let escolta = 0, audio = null; // escolta: token of the running listen; bump it to stop

function paraEscolta() {
  escolta++;
  if (audio) audio.pause();
  audio = null;
  $("escolta").querySelector(".etiqueta").textContent = "Escolta el conte";
  $("escolta").setAttribute("aria-pressed", "false");
  $("frase").classList.remove("escoltant");
}

async function escoltaFrase(j, id) {
  const ws = conte.frases[j].text.split(" "), pes = pesos(ws), total = pes.reduce((a, b) => a + b, 0);
  const a = await veu(conte.frases[j].text);
  if (id !== escolta) return;
  // a voice shorter than ~0.15 s per word is the mock's silence (or broken audio): use the reading pace instead
  const amb = a && isFinite(a.duration) && a.duration >= 0.15 * ws.length;
  audio = amb ? a : null;
  const durada = amb ? a.duration : total * RITME;
  let acc = 0;
  const fins = pes.map((x) => (acc += x) / total * durada); // when each word ends, in seconds
  let t0 = performance.now(), sona = false;
  if (audio) sona = await encamina(audio).play().then(() => true, () => false); // through the mixer (#283)
  if (id !== escolta) return;
  if (!sona) { audio = null; t0 = performance.now(); }
  let k = -1;
  await new Promise((fet) => {
    const pas = () => {
      if (id !== escolta) return fet();
      const t = audio ? audio.currentTime : (performance.now() - t0) / 1000;
      const ara = fins.findIndex((f) => t < f);
      if (ara === -1 || (audio && audio.ended)) return fet();
      if (ara !== k) {
        k = ara;
        mostraFrase(ws.map((text, n) => ({ text, estat: "", actual: n === k, frase: j })), { j });
      }
      requestAnimationFrame(pas);
    };
    pas();
  });
}

async function escoltaPagina() {
  if ($("escolta").getAttribute("aria-pressed") === "true") { paraEscolta(); mostraFrase(); return; }
  paraEscolta();
  tancaPista();
  const id = escolta;
  $("escolta").querySelector(".etiqueta").textContent = "Para la lectura";
  $("escolta").setAttribute("aria-pressed", "true");
  $("frase").classList.add("escoltant");
  if (!lliure) $("missatge").textContent = "Escolta i segueix les paraules.";
  for (const j of pagina().frases) {
    if (id !== escolta) return;
    await escoltaFrase(j, id);
  }
  if (id !== escolta) return;
  paraEscolta();
  mostraFrase(); // back to the sentence the child is reading
  if (!lliure) $("missatge").textContent = "Ara llegeix-ho tu!";
}

$("escolta").onclick = escoltaPagina;
$("lliure").onchange = () => posaLliure($("lliure").checked);
$("pronunciacio").onchange = () => posaPronunciacio($("pronunciacio").checked);
$("practica-tanca").onclick = tancaPractica;
$("practica-escolta").onclick = escoltaParaulaPractica;

mantenPerGravar($("practica-grava"), async (blob) => {
  if (!practicaActiva) return;
  const act = practicaActiva;
  $("practica-msg").textContent = "Escoltant…";
  const f = new FormData();
  f.append("conte", conte.id);
  f.append("frase", act.frase);
  f.append("paraula_idx", act.idx);
  f.append("escoltada", act.escoltada ? "true" : "false");
  f.append("alumne", p.alumne);
  f.append("classe", p.classe);
  f.append("audio", new File([blob], nomAudio(blob), { type: blob.type }));
  const r = await api("/api/llegir/practica", { timeout: 12000, form: f });
  if (!r.ok) { $("practica-msg").textContent = r.error; return; }
  $("practica-msg").textContent = r.data.missatge || "Anem a poc a poc.";
  if (r.data.corregida && act.span) {
    // Promote the corrected word directly to green without restarting the sentence.
    act.span.className = "ok cascada";
    act.span.dataset.estat = "ok";
    const s = enganxats.get(act.frase) || new Set();
    if (act.idx >= 0) s.add(act.idx);
    enganxats.set(act.frase, s);
    if (!pronunciacio && act.frase === i) {
      estancats.set(act.frase, 0);
      const vistaActual = ambEnganxats(paraulesFrase(i), i);
      const repas = decideixRepas(vistaActual, s);
      if (repas.mode === "completada") {
        tancaPractica();
        mostraFrase(vistaActual, { cascada: true });
        completaFrase(vistaActual);
      } else {
        mostraFrase();
        anunciaObjectiu(vistaActual[repas.pendents[0]]?.text);
      }
    }
  }
}, (msg) => { $("practica-msg").textContent = msg; }, null, {
  ocupat(on) {
    if (on) { paraEscolta(); paraAudioParaula(); }
    $("llegeix").disabled = on;
    $("practica-escolta").disabled = on;
  },
});

// ── the round mic: ready, listening (a ring that breathes with the voice), thinking, done ────────────────────────
const TEXTOS_MICRO = {
  llest: tactil ? "Toca i llegeix" : "Toca o prem Espai",
  prepara: "Un moment…",
  escolta: "T'escolto. Toca per acabar",
  pensa: "Pensant…",
  fet: "Molt bé!",
};
let tempsFet = 0;
function estatMicro(e) {
  clearTimeout(tempsFet);
  micro.dataset.estat = e;
  $("estat-micro").textContent = TEXTOS_MICRO[e];
  if (e === "fet") tempsFet = setTimeout(() => estatMicro("llest"), 1600);
}
estatMicro("llest");
// mantenPerGravar writes its state into the button's text: read it back as the visual state
new MutationObserver(() => {
  const t = micro.textContent, gravant = micro.getAttribute("aria-pressed") === "true";
  if (gravant) estatMicro("escolta");
  else if (/Preparant/.test(t)) estatMicro("prepara");
  else if (/Escoltant/.test(t)) estatMicro("pensa");
  else if (micro.dataset.estat !== "fet") estatMicro("llest");
}).observe(micro, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ["aria-pressed"] });

let nivell = 0;
microCtl = mantenPerGravar(micro, async (blob, ms) => {
  autoAtura.cancela(); // final attempt is on its way: no timer may fire a second one
  $("missatge").textContent = "Un moment, que t'escolto…";
  // #445: words the live follow confirmed in this recording stay said. Dropping them made a retry that turned every
  // missed word green fall back to amber whenever the final transcript of a short clip lost them (empty, hallucination).
  const viu = !pronunciacio ? confirmadesViu(seguiment) : null;
  reiniciaSeguiment(); // drop live answers still in flight
  const audio = new File([blob], nomAudio(blob), { type: blob.type });
  const form = forma({ audio, durada_ms: Math.round(ms) }, fetesCsv(i, viu));
  await resultat(await api("/api/llegir/intent", { timeout: 15000, form }), viu);
}, (msg) => {
  reiniciaSeguiment();
  mostraFrase();
  estatMicro("llest");
  const permis = /permís|micròfon/.test(msg);
  $("missatge").textContent = permis
    ? "🎤 No et sento. Torna-ho a provar!"
    : msg;
}, segueix, {
  alterna: true,
  // the real mic speech state feeds the auto-stop; posaVeuActiva(false) on completion is only visual
  onVeu(activa) { autoAtura.veu(activa); posaVeuActiva(activa); },
  onNivell(rms) {
    nivell += (Math.min(1, rms / 0.12) - nivell) * 0.5;
    micro.style.setProperty("--nivell", nivell.toFixed(3));
  },
  ocupat(on) {
    if (on) { paraEscolta(); paraAudioParaula(); tancaPista(); }
    for (const id of ["lliure", "pronunciacio", "escolta"]) $(id).disabled = on;
    llibre?.permet(on ? { enrere: false, endavant: false, bloquejat: !alFinal() && !lliure } : {});
    if (!on) { permetGir(); nivell = 0; micro.style.setProperty("--nivell", "0"); }
  },
  inici() {
    reiniciaSeguiment();
    tancaPractica();
    const enRepas = !pronunciacio && enganxats.has(i);
    const jaFetes = enRepas ? enganxats.get(i) : null;
    seguiment = creaSeguiment(paraulesFrase(i), { pronunciacio: pronunciacio && !lliure, jaFetes, enRepas });
    guia = creaGuia();
    $("missatge").textContent = enRepas
      ? ""
      : `Llegeix la frase${numeroFrase()} en veu alta.${tactil ? "" : " Esc per cancel·lar."}`;
    mostraFrase(vistaSeguiment(seguiment));
  },
});

// ── options slip ─────────────────────────────────────────────────────────────────────────────────────────────────
function tancaOpcions(enfoca) {
  $("panell-opcions").hidden = true;
  $("obre-opcions").setAttribute("aria-expanded", "false");
  if (enfoca) $("obre-opcions").focus();
}
$("obre-opcions").onclick = () => {
  const obert = !$("panell-opcions").hidden;
  if (obert) return tancaOpcions(false);
  $("panell-opcions").hidden = false;
  $("obre-opcions").setAttribute("aria-expanded", "true");
  $("panell-opcions").querySelector("input, select")?.focus();
};
document.addEventListener("pointerdown", (e) => {
  if (!$("panell-opcions").hidden && !$("opcions").contains(e.target)) tancaOpcions(false);
});

// ── start: the closed book arrives, the boy opens it ──────────────────────────────────────────────────────────────
$("pronunciacio").checked = pronunciacio;

const triat = params.get("conte"); // opened from the library
let id = triat;
if (!id) {
  const { data } = await api("/api/llegir/contes");
  id = data.contes[0]?.id;
}
if (!id || !(await obre(id))) {
  const { data } = await api("/api/llegir/contes");
  id = data.contes[0]?.id;
  if (id) await obre(id);
}

let portadaDesada = null;
try {
  portadaDesada = JSON.parse(sessionStorage.getItem("saltacontes.portada") || "null");
  sessionStorage.removeItem("saltacontes.portada");
} catch { /* private mode */ }
if (portadaDesada && portadaDesada.id !== conte?.id) portadaDesada = null;

llibre = muntaLlibre($("llibre"), {
  portada: conte ? { src: conte.portada, titol: conte.titol, autor: conte.autor } : null,
  etiqueta: conte ? `El llibre «${conte.titol}»` : "Llibre",
  onPassa: (dir) => { if (!girant && !$("llegeix").disabled) gira(dir); },
  onBloquejat: (dir) => { if (dir > 0) girBloquejat(); },
  onMida: (geo) => colocaNen(geo),
});
if (conte) $("llibre").style.setProperty("--tapa-color", colorTapa(conte.id));
llibre.paginaEsquerra.append($("pagina-esquerra"));
llibre.paginaDreta.append($("pagina-dreta"));
llibre.centre.append($("opcions"));

const arribada = nota(); // the iris note (with the boy's pose when he dove into a cover in the library)
nen = crearPersonatge(taula, { mida: 150, mirant: "front", x: 0, y: 0 });
colocaNen(llibre.geometria());
if (lliure) posaLliure(true); else posaLliure(false);
nen.sosté(lliure ? "llibre" : "micro");
micro.disabled = true;
mostraFrase();
permetGir();

const geo0 = llibre.geometria();
const centreTapa = geo0.portada ? { x: geo0.portada.left + geo0.portada.width / 2, y: geo0.portada.top + geo0.portada.height / 2 } : null;
const repos = { x: nen.x, y: nen.y };
if (arribada && !movimentReduit()) nen.posa({ x: repos.x, y: repos.y, opacitat: 0 });
await Promise.all([
  arriba(centreTapa, { titol: conte ? `${conte.titol}. Toca la portada per obrir el llibre.` : undefined }),
  portadaDesada?.rect ? llibre.creixDes(portadaDesada.rect) : null,
]);

let obert = false;
async function obreLlibre() {
  if (obert) return;
  obert = true;
  colocaNen(llibre.geometria());
  await nen.empeny("ma-dreta", { onContacte: () => llibre.obre() });
  await llibre.obre();
  colocaNen(llibre.geometria());
  micro.disabled = false;
  permetGir();
  const desat = conte ? marcador() : 0;
  if (desat > 0 && desat < conte.pagines.length) preguntaMarcador(desat);
  else { guardaMarcador = false; if (lliure) paginaLliure(); }
}
llibre.alObrir(obreLlibre);

if (conte) {
  // he comes out of the cover he dove into (library), then pushes it open with his right hand
  if (arribada && !movimentReduit()) {
    const t = taula.getBoundingClientRect();
    await nen.surt({ x: centreTapa.x - t.left, y: t.bottom - centreTapa.y }, repos);
  }
  setTimeout(obreLlibre, movimentReduit() ? 0 : 380);
}
