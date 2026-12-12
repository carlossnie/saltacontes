// Jocs (#203): four general vocabulary games on the everyday words of /api/jocs/vocabulari, plus the words to review.
// Troba-la a l'escena (Matxa says a word, the child taps it in an animated scene), Pont de llengües (Catalan ↔ home
// language), Memory parlant (picture ↔ word pairs, every card speaks), Completa la frase (the child writes the missing
// word and the sentence animates, parsed like Escriure). Kind feedback only: no score is shown to the child.
import { $, api, digues, estat, perfil } from "/static/comu/api.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";
import { escenaDe, pinta } from "/static/comu/escena.js";
import { dibuix } from "/static/comu/dibuixos.js";
import { so } from "/static/comu/so.js";
import { muntaCapcalera } from "/static/comu/capcalera.js";
import { enllacos } from "/static/comu/transicio.js";

muntaCapcalera(document.querySelector(".capcalera"), { tornar: "/", etiquetaTornar: "Torna a l'inici" });
enllacos();
demanaNom();
const p = perfil();
const RTL = new Set(["ar", "ur"]);
let vocab = [];
let llenguaNom = "";

const barreja = (a) => {
  const b = [...a];
  for (let i = b.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [b[i], b[j]] = [b[j], b[i]];
  }
  return b;
};
// words to review first, then the rest in random order
const tria = (llista, n) => [...barreja(llista.filter((w) => w.repassar)), ...barreja(llista.filter((w) => !w.repassar))].slice(0, n);
const el = (tag, text, cls) => {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
};
const avis = (text, to = "") => {
  const box = $("avis-joc");
  if (Array.isArray(text)) box.replaceChildren(...text);
  else box.textContent = text;
  box.className = `avis-joc ${to}`;
};
const BE = ["Molt bé!", "Genial!", "Ho has trobat!", "Fantàstic!", "Bravo!"];
const QUASI = ["Gairebé! Prova-ho una altra vegada.", "Uix, aquesta no. Torna-hi!", "Quasi! Escolta-la un altre cop."];
const atzar = (a) => a[Math.floor(Math.random() * a.length)];

function pintaJoc(stage, escena, opcions) {
  const torn = pinta(stage, escena, opcions);
  // pinta creates the engine synchronously, then queues the scene.
  escenaDe(stage).reduit = document.documentElement.dataset.moviment === "redueix";
  return torn;
}

let jocActual = null;
let marcador = { encerts: 0, intents: 0, paraules: new Set() };
// a game opened from a tale (`?conte=<id>`, read before obre() rewrites the address): when it ends, this browser
// remembers which games the child played from that tale, and the library's frame climbs with them (#289)
const conteOrigen = new URLSearchParams(location.search).get("conte");
function recordaJocDelConte(joc) {
  if (!conteOrigen) return;
  try {
    const clau = "saltacontes.jocs_contes";
    const tots = JSON.parse(localStorage.getItem(clau) || "{}") || {};
    tots[conteOrigen] = [...new Set([...(tots[conteOrigen] || []), joc])];
    localStorage.setItem(clau, JSON.stringify(tots));
  } catch { /* private mode */ }
}

async function acaba(joc, titol) {
  avis("Has acabat! 🌟 Molt bona feina.", "be");
  so("musica");
  recordaJocDelConte(joc);
  await api("/api/jocs/partida", { json: { joc, encerts: marcador.encerts, intents: marcador.intents,
    paraules: [...marcador.paraules], alumne: p.alumne, classe: p.classe } });
  const f = $("classroom");
  const tornar = el("button", "🔁 Juga una altra vegada");
  tornar.type = "button";
  tornar.onclick = () => obre(joc);
  f.replaceChildren(tornar, botoLliura({ url: enllacSaltacontes("/static/jocs/index.html", { classe: p.classe }),
    titol: `Jocs: ${titol}`, text: `He jugat a «${titol}» a Saltacontes.` }));
  f.hidden = false;
}

// ---------- Troba-la a l'escena ----------
const LLOCS = ["bosc", "castell", "platja", "casa", "muntanya", "escola"];
async function troba() {
  const personatges = tria(vocab.filter((w) => w.tipus === "personatge"), 2);
  const coses = tria(vocab.filter((w) => w.tipus === "cosa"), 2);
  const escena = {
    text: "", lloc: atzar(LLOCS), accions: [],
    personatges: personatges.map((w) => ({ id: w.paraula, emocio: null })),
    extres: coses.map((w) => ({ paraula: w.paraula, emoji: w.emoji, qui: null, on: "terra" })),
  };
  const objectius = barreja([...personatges.map((w) => ({ w, id: w.paraula })), ...coses.map((w) => ({ w, id: `extra:${w.paraula}` }))]);
  const c = $("contingut");
  const consigna = el("p", null, "consigna");
  const escolta = el("button", "🔊", "secundari");
  escolta.type = "button";
  escolta.setAttribute("aria-label", "Escolta la paraula");
  escolta.title = "Escolta la paraula";
  const pista = el("button", "💡 En la meva llengua", "secundari");
  pista.type = "button";
  const text = el("span");
  text.setAttribute("aria-live", "polite");
  consigna.append("Toca:", text, escolta, pista);
  const stage = el("div", null, "escenari joc-escena");
  const opcions = el("div", null, "troba-opcions");
  opcions.setAttribute("role", "group");
  opcions.setAttribute("aria-label", "Dibuixos de l'escena");
  c.replaceChildren(consigna, stage, opcions);
  await pintaJoc(stage, escena, { text: false });
  if (!stage.isConnected) return;
  let n = 0;
  const posa = () => {
    const o = objectius[n];
    text.textContent = `«${o.w.paraula}»`;
    escolta.onclick = () => digues(o.w.paraula);
    pista.onclick = () => {
      if (!o.w.traduccio) { avis(o.w.emoji); return; }
      const trad = el("bdi", o.w.traduccio);
      trad.lang = p.llengua;
      trad.dir = RTL.has(p.llengua) ? "rtl" : "ltr";
      avis([`${o.w.emoji} `, trad, ` (${llenguaNom})`]);
    };
    digues(o.w.paraula);
  };
  let ocupat = false;
  const triaDibuix = async (id) => {
    if (!id || ocupat || n >= objectius.length) return;
    const o = objectius[n];
    marcador.intents++;
    if (id !== o.id) {
      avis(atzar(QUASI), "quasi");
      so("nega");
      return;
    }
    ocupat = true;
    marcador.encerts++;
    marcador.paraules.add(o.w.paraula);
    avis(`${atzar(BE)} ${o.w.emoji} ${o.w.paraula}`, "be");
    so("espurna");
    await pintaJoc(stage, { ...escena, accions: [{ qui: o.id, fa: "saltar", relacio: null, desti: null }] }, { text: false });
    if (!stage.isConnected) return;
    ocupat = false;
    if (++n < objectius.length) posa();
    else acaba("troba", "Troba-la a l'escena");
  };
  stage.onclick = (ev) => triaDibuix(ev.target.closest(".actor")?.dataset.id);
  // The pictures in the SVG can be small on a phone. Offer the same choices as native buttons.
  for (const o of barreja(objectius)) {
    const b = el("button");
    b.type = "button";
    b.setAttribute("aria-label", o.w.paraula);
    const icona = dibuix(o.w.paraula) || el("span", o.w.emoji);
    icona.setAttribute("aria-hidden", "true");
    b.append(icona);
    b.onclick = () => triaDibuix(o.id);
    opcions.append(b);
  }
  posa();
}

// ---------- Pont de llengües ----------
function pont() {
  const amb = vocab.filter((w) => w.traduccio);
  const c = $("contingut");
  if (amb.length < 3) {
    c.replaceChildren(el("p", `Encara no tinc les paraules en ${llenguaNom || "la teva llengua"}. Prova un altre joc!`, "nota"));
    return;
  }
  const paraules = tria(amb, 5);
  const graella = el("div", null, "pont");
  const esq = barreja(paraules), dre = barreja(paraules);
  let triada = null;
  let fetes = 0;
  for (let i = 0; i < paraules.length; i++) {
    const a = el("button", esq[i].paraula);
    a.type = "button";
    a.lang = "ca";
    a.dir = "ltr";
    a.dataset.w = esq[i].paraula;
    a.setAttribute("aria-pressed", "false");
    const b = el("button", dre[i].traduccio);
    b.type = "button";
    b.lang = p.llengua;
    b.dir = RTL.has(p.llengua) ? "rtl" : "ltr";
    b.dataset.w = dre[i].paraula;
    a.onclick = () => {
      if (a.classList.contains("fet")) return;
      triada?.setAttribute("aria-pressed", "false");
      graella.querySelector(".no")?.classList.remove("no");
      a.setAttribute("aria-pressed", "true");
      triada = a;
      digues(a.dataset.w);
    };
    b.onclick = () => {
      if (!triada || b.classList.contains("fet")) {
        if (!triada) avis("Primer toca una paraula en català.", "quasi");
        return;
      }
      marcador.intents++;
      if (b.dataset.w === triada.dataset.w) {
        marcador.encerts++;
        marcador.paraules.add(b.dataset.w);
        for (const x of [triada, b]) {
          x.classList.add("fet");
          x.disabled = true;
        }
        triada.setAttribute("aria-pressed", "false");
        graella.querySelector(".no")?.classList.remove("no");
        avis(atzar(BE), "be");
        so("cor");
        triada = null;
        if (++fetes === paraules.length) acaba("pont", "Pont de llengües");
      } else {
        graella.querySelector(".no")?.classList.remove("no");
        void b.offsetWidth;
        b.classList.add("no");
        avis(atzar(QUASI), "quasi");
      }
    };
    graella.append(a, b);
  }
  c.replaceChildren(el("p", `Toca una paraula en català i després la mateixa en ${llenguaNom}.`, "nota"), graella);
}

// ---------- Memory parlant ----------
function memory() {
  const paraules = tria(vocab, 6);
  const cartes = barreja(paraules.flatMap((w) => [{ w, cara: "dibuix" }, { w, cara: "paraula" }]));
  const graella = el("div", null, "cartes");
  let girades = [];
  let parelles = 0;
  let bloc = false;
  for (const carta of cartes) {
    const b = el("button", "?", "tapada");
    b.type = "button";
    b.setAttribute("aria-label", "Carta tapada");
    const destapa = () => {
      b.classList.remove("tapada");
      // the picture side shows a drawing of the word (comu/dibuixos.js); a word with none shows its emoji
      const d = carta.cara === "dibuix" && dibuix(carta.w.paraula);
      if (d) d.setAttribute("aria-hidden", "true");
      b.replaceChildren(d || el("span", carta.cara === "dibuix" ? carta.w.emoji : carta.w.paraula, carta.cara === "dibuix" ? "gran" : ""));
      b.setAttribute("aria-label", carta.cara === "dibuix" ? `Dibuix: ${carta.w.paraula}` : carta.w.paraula);
    };
    const tapa = () => {
      b.classList.add("tapada");
      b.replaceChildren("?");
      b.setAttribute("aria-label", "Carta tapada");
    };
    b.onclick = async () => {
      if (bloc || !b.classList.contains("tapada")) return;
      destapa();
      digues(carta.w.paraula);
      girades.push({ b, carta, tapa });
      if (girades.length < 2) return;
      const [x, y] = girades;
      girades = [];
      marcador.intents++;
      if (x.carta.w.paraula === y.carta.w.paraula && x.carta.cara !== y.carta.cara) {
        marcador.encerts++;
        marcador.paraules.add(x.carta.w.paraula);
        x.b.classList.add("fet");
        y.b.classList.add("fet");
        x.b.setAttribute("aria-disabled", "true");
        y.b.setAttribute("aria-disabled", "true");
        avis(`${atzar(BE)} ${x.carta.w.paraula}`, "be");
        so("espurna");
        if (++parelles === paraules.length) acaba("memory", "Memory parlant");
      } else {
        bloc = true;
        avis("Aquestes dues no fan parella. Recorda on són!", "quasi");
        await new Promise((ok) => setTimeout(ok, 1300));
        x.tapa();
        y.tapa();
        bloc = false;
      }
    };
    graella.append(b);
  }
  $("contingut").replaceChildren(el("p", "Gira dues cartes: el dibuix i la seva paraula. Cada carta parla!", "nota"), graella);
}

// ---------- Completa la frase ----------
// cal: what the sentence must show once completed (checked on the scene the Escriure parser makes)
const FRASES = [
  { text: "El drac ___ per sobre del castell.", pistes: ["vola", "salta", "balla"], cal: "accio" },
  { text: "El gat ___ a la casa.", pistes: ["dorm", "menja", "canta"], cal: "accio" },
  { text: "La nena ___ pel bosc.", pistes: ["corre", "camina", "balla"], cal: "accio" },
  { text: "El ___ neda al mar.", pistes: ["peix", "gos", "nen"], cal: "personatge" },
  { text: "La princesa està molt ___.", pistes: ["contenta", "trista", "sorpresa"], cal: "emocio" },
  { text: "El conill menja una ___.", pistes: ["poma", "pastanaga", "flor"], cal: "cosa" },
  { text: "El cavaller ___ al castell.", pistes: ["entra", "arriba", "salta"], cal: "accio" },
  { text: "L'ocell ___ dalt de l'arbre.", pistes: ["canta", "dorm", "salta"], cal: "accio" },
];
function mostra(e, cal, paraula) {
  if (!e) return false;
  const w = paraula.toLowerCase();
  if (cal === "accio") return e.accions.length > 0 && !e.accions.every((a) => a.no);
  if (cal === "personatge") return e.personatges.length > 0 || (e.extres || []).some((x) => !x.qui);
  if (cal === "emocio") return e.personatges.some((x) => x.emocio);
  return (e.extres || []).some((x) => x.paraula.toLowerCase() === w) || e.personatges.length > 0;
}
async function completa() {
  const frases = barreja(FRASES).slice(0, 4);
  const c = $("contingut");
  const frase = el("p", null, "frase-joc");
  const pistes = el("div", null, "pistes");
  const stage = el("div", null, "escenari joc-escena");
  stage.setAttribute("role", "img");
  stage.setAttribute("aria-label", "Escena animada de la frase");
  c.replaceChildren(el("p", "Escriu la paraula que falta i prem Intro. Si et costa, toca una pista.", "nota"), frase, pistes, stage);
  let n = 0;
  const posa = () => {
    const f = frases[n];
    const [abans, despres] = f.text.split("___");
    const input = el("input");
    input.autocomplete = "off";
    input.setAttribute("aria-label", "Paraula que falta");
    input.setAttribute("enterkeyhint", "send");
    input.spellcheck = true;
    frase.replaceChildren(abans, input, despres);
    pistes.replaceChildren(...f.pistes.map((w) => {
      const b = el("button", w, "secundari");
      b.type = "button";
      b.onclick = () => { input.value = w; input.focus(); };
      return b;
    }));
    input.onkeydown = async (ev) => {
      if (ev.key !== "Enter") return;
      const w = input.value.trim().split(/\s+/)[0] || "";
      if (!w) return;
      marcador.intents++;
      input.disabled = true;
      const text = `${abans}${w}${despres}`.replace(/\s+/g, " ").trim();
      const r = await api("/api/escriure/escenes", { json: { text } });
      if (!stage.isConnected) return;
      const e = r.ok ? r.data.escenes[0] : null;
      if (!r.ok || !mostra(e, f.cal, w)) {
        input.disabled = false;
        input.select();
        avis(r.ok ? "Aquesta frase encara no la sé animar. Prova una altra paraula!" : r.error, "quasi");
        return;
      }
      marcador.encerts++;
      marcador.paraules.add(w.toLowerCase());
      avis(`${atzar(BE)} «${text}»`, "be");
      stage.replaceChildren();
      await pintaJoc(stage, e, { text: true });
      if (!stage.isConnected) return;
      if (++n < frases.length) posa();
      else acaba("completa", "Completa la frase");
    };
    input.focus();
  };
  posa();
}

// ---------- menu ----------
const JOCS = { troba: ["Troba-la a l'escena", troba], pont: ["Pont de llengües", pont],
  memory: ["Memory parlant", memory], completa: ["Completa la frase", completa] };

function obre(joc) {
  jocActual = joc;
  marcador = { encerts: 0, intents: 0, paraules: new Set() };
  $("menu").hidden = true;
  $("joc").hidden = false;
  $("classroom").hidden = true;
  avis("");
  $("titol-joc").textContent = JOCS[joc][0];
  if (joc !== "completa") $("titol-joc").focus();
  history.replaceState(null, "", `?joc=${joc}`);
  JOCS[joc][1]();
}
function menu() {
  const carta = document.querySelector(`[data-joc="${jocActual}"]`);
  jocActual = null;
  $("joc").hidden = true;
  $("menu").hidden = false;
  $("contingut").replaceChildren();
  history.replaceState(null, "", location.pathname);
  carta?.focus();
  repas();
}
for (const b of document.querySelectorAll("[data-joc]")) b.onclick = () => obre(b.dataset.joc);
$("torna").onclick = menu;

async function repas() {
  const q = new URLSearchParams({ alumne: p.alumne, classe: p.classe });
  const { data } = await api(`/api/jocs/repas?${q}`);
  const ws = [...new Set([...(data?.consultades || []), ...(data?.encallades || [])])];
  $("repas").replaceChildren();
  if (!ws.length) {
    $("repas").textContent = "Encara no hi ha paraules per repassar.";
    return;
  }
  for (const w of ws) {
    const b = el("button", `🔊 ${w}`, "secundari");
    b.type = "button";
    b.onclick = () => digues(w);
    $("repas").appendChild(b);
  }
}

const r = await api(`/api/jocs/vocabulari?${new URLSearchParams({ llengua: p.llengua, alumne: p.alumne, classe: p.classe })}`);
vocab = r.data?.paraules || [];
llenguaNom = r.data?.nom_llengua || "";
const inicial = new URLSearchParams(location.search).get("joc");
if (JOCS[inicial]) obre(inicial);
repas();
estat($("estat"));
