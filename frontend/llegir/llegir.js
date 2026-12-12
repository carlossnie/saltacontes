// Llegir: one page (1-3 sentences) at a time; each sentence is read aloud (Whisper + tolerant alignment) and, once the
// whole page is read, its scene plays beside the text.
// Touching a word asks for a translation, any time, in the child's language (SalamandraTA).
import { $, api, digues, estat, mantenPerGravar, perfil, veu } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";
import { aplicaParcial, creaSeguiment, esParaula, vistaFinalPronunciacio, vistaSeguiment } from "/static/llegir/seguiment.js";
import { creaGuia, estatGuia, fotogramesRevelat, notaResposta, notaVeu, veuTotal } from "/static/llegir/guia.js";

demanaNom();
const p = perfil();
const params = new URLSearchParams(location.search);
// Free reading («Lectura lliure»): no microphone check, no marks, nothing recorded; the child just turns pages.
let lliure = params.get("lliure") === "1";
// Optional Pronunciation Practice mode: 5-state colour feedback + single-word practice. Default OFF.
let pronunciacio = params.get("pronunciacio") === "1"
  || (params.get("pronunciacio") !== "0" && localStorage.getItem("practica_pronunciacio") === "1");
let conte = null, pg = 0, i = 0;
let practicaActiva = null; // { idx, text, frase, escoltada, span }
let audioParaula = null;
const pagina = () => conte.pagines[pg];

function paraulesFrase(j) {
  return conte.frases[j].text.split(" ").map((text) => ({ text, estat: "", frase: j }));
}

function mostraFrase(paraules) {
  const cont = $("frase");
  cont.classList.toggle("mode-pronunciacio", pronunciacio && !lliure);
  $("progres").textContent = `Pàgina ${pg + 1} de ${conte.pagines.length}`;
  const ws = paraules || (lliure ? pagina().frases : [i]).flatMap((j) => {
    const parts = conte.frases[j].text.split(" ");
    const primera = lliure ? -1 : Math.max(0, parts.findIndex(esParaula));
    return parts.map((text, k) => ({ text, estat: "", actual: k === primera, frase: j }));
  });
  const spans = cont.children;
  const mateix = spans.length === ws.length && ws.every((w, k) =>
    spans[k].dataset.text === w.text && spans[k].dataset.frase === String(w.frase ?? i)
  );
  if (mateix) {
    for (let k = 0; k < ws.length; k++) {
      const w = ws[k], s = spans[k], estatW = w.estat || "";
      const cls = w.actual ? (estatW ? `${estatW} actual` : "actual") : estatW;
      if (s.className !== cls) s.className = cls;
      if (s.dataset.estat !== estatW) s.dataset.estat = estatW;
    }
    return;
  }
  let wordIdx = 0;
  const nodes = ws.map((w) => {
    const s = document.createElement("span"), estatW = w.estat || "";
    const idxReal = esParaula(w.text) ? wordIdx++ : -1;
    s.textContent = w.text + " ";
    s.className = w.actual ? (estatW ? `${estatW} actual` : "actual") : estatW;
    s.dataset.text = w.text;
    s.dataset.frase = String(w.frase ?? i);
    s.dataset.estat = estatW;
    s.dataset.idx = String(idxReal);
    s.onclick = () => {
      if ($("text").disabled) return;
      const estatActual = s.dataset.estat;
      if (pronunciacio && !lliure && idxReal >= 0 && (estatActual === "aprox" || estatActual === "incorrecta")) {
        obrePractica(s, idxReal, Number(s.dataset.frase));
        return;
      }
      if (estatActual === "escolta") digues(s.dataset.text.replace(/[.,;:!?«»]/g, ""));
      demanaPista(s.dataset.text, Number(s.dataset.frase));
    };
    return s;
  });
  cont.replaceChildren(...nodes);
}

function mostraPortada() {
  if (!conte || !conte.portada) return;
  const esc = $("escenari");
  esc.replaceChildren();
  const img = document.createElement("img");
  img.src = conte.portada;
  img.alt = conte.titol || "";
  img.style.cssText = "width:100%;height:100%;object-fit:contain;display:block;background:#FBF4E4;padding:.4rem;";
  esc.appendChild(img);
}

async function mostraEscenaOPortada(escena) {
  if (escena) {
    // Clear cover image before 2D engine draws its SVG stage.
    if ($("escenari").querySelector("img")) $("escenari").replaceChildren();
    await pinta($("escenari"), escena, { text: false });
  } else if (!$("escenari").querySelector("svg")) {
    mostraPortada();
  }
}

async function obre(id) {
  $("llegeix").disabled = true;
  conte = (await api(`/api/llegir/contes/${id}`)).data;
  pg = 0;
  i = pagina().frases[0];
  $("escenari").replaceChildren(); // a new tale starts on a new stage; within a tale the scene carries on
  mostraPortada();
  posa();
  $("llegeix").disabled = false;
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

function posa() {
  reiniciaSeguiment();
  paraEscolta();
  lliura(false);
  tancaPractica();
  $("seguent").disabled = true;
  $("missatge").textContent = "";
  mostraFrase();
  if (lliure) paginaLliure();
}

// Free mode: the whole page is shown, its scene plays at once and «Següent» is always open.
async function paginaLliure() {
  const ultima = pg >= conte.pagines.length - 1;
  $("seguent").disabled = ultima;
  $("missatge").textContent = ultima ? "Has arribat al final del conte!" : "";
  lliura(ultima);
  await mostraEscenaOPortada(pagina().escena);
}

function posaLliure(on) {
  lliure = on;
  $("suport-label").hidden = on;
  $("pronunciacio-label").hidden = on;
  $("lliure").checked = on;
  $("llegeix").hidden = $("escrit").closest("details").hidden = on;
  if (on) tancaPractica();
  if (conte) { i = pagina().frases[0]; posa(); }
}

function posaPronunciacio(on) {
  pronunciacio = Boolean(on);
  localStorage.setItem("practica_pronunciacio", pronunciacio ? "1" : "0");
  $("pronunciacio").checked = pronunciacio;
  $("frase").classList.toggle("mode-pronunciacio", pronunciacio && !lliure);
  if (!pronunciacio) tancaPractica();
}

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
  const ok = await a.play().then(() => true, () => false);
  if (!ok) acaba();
}

async function obrePractica(span, idx, frase) {
  const net = span.dataset.text.replace(/[.,;:!?«»]/g, "").trim();
  if (!net) return;
  paraAudioParaula();
  aturaGuia();
  practicaActiva = { idx, text: net, frase, escoltada: false, span };
  $("practica-grava").disabled = false;
  $("practica-titol").textContent = net;
  $("practica-msg").textContent = "Escolta com sona aquesta paraula.";
  $("practica-pista").textContent = "";
  $("practica-paraula").hidden = false;
  // Preserve home-language vocabulary assistance alongside pronunciation practice.
  const r = await api("/api/llegir/pista", {
    json: { conte: conte.id, frase, text: net, llengua: p.llengua, alumne: p.alumne, classe: p.classe, lliure },
  });
  if (practicaActiva && practicaActiva.text === net && r.ok && r.data.traduccio) {
    $("practica-pista").textContent = `${net} → ${r.data.traduccio}`;
  }
}

async function resultat(r) {
  if (!r.ok) { $("missatge").textContent = r.error; return; }
  tancaPractica();
  const vista = pronunciacio && !lliure
    ? vistaFinalPronunciacio(r.data.paraules, r.data.classificacio)
    : r.data.paraules;
  mostraFrase(vista);
  if (r.data.llegida || r.data.assistida) {
    const fs = pagina().frases, k = fs.indexOf(i);
    if (k < fs.length - 1) { // more sentences on this page: read the next one before the scene moves
      i = fs[k + 1];
      posa();
      $("missatge").textContent = "Molt bé! Ara la frase següent.";
      return;
    }
    const ultima = pg >= conte.pagines.length - 1;
    $("missatge").textContent = ultima ? "Has acabat el conte! Ara pots anar als jocs." : "Molt bé! Mira què passa…";
    await mostraEscenaOPortada(pagina().escena);
    $("seguent").disabled = ultima;
    lliura(ultima);
  } else {
    const tePractica = pronunciacio && vista.some((w) => w.estat === "aprox" || w.estat === "incorrecta");
    $("missatge").textContent = tePractica
      ? "Vols tornar-ho a provar? Toca una paraula per escoltar-la."
      : "Gairebé! Escolta-la i torna-ho a provar.";
  }
}

function forma(extra) {
  const f = new FormData();
  f.append("conte", conte.id);
  f.append("frase", i);
  f.append("alumne", p.alumne);
  f.append("classe", p.classe);
  f.append("suport", $("suport").value);
  for (const [k, v] of Object.entries(extra)) f.append(k, v);
  return f;
}

async function demanaPista(paraula, frase) {
  const text = paraula.replace(/[.,;:!?«»]/g, "").trim();
  const r = await api("/api/llegir/pista", { json: { conte: conte.id, frase, text, llengua: p.llengua, alumne: p.alumne, classe: p.classe, lliure } });
  if (!r.ok) { $("missatge").textContent = r.error; return; }
  const b = document.createElement("span");
  b.className = "bombolla";
  b.textContent = `${text} → ${r.data.traduccio || "(ara mateix no hi ha pista)"}`;
  $("missatge").replaceChildren(b);
}

// Live follow while recording: per-recording state preserves confirmed greens and cursor; uncertain words stay neutral.
let seguiment = null, sessio = 0, seq = 0;
function nomAudio(blob) {
  return (blob.type || "").includes("ogg") ? "veu.ogg" : "veu.webm";
}

// Provisional visual guidance (#202, `guia.js`): a blue underline that fills the current target word only while the
// mic hears speech, at the reader's measured pace, capped below the word's end; plus at most a faint dotted hint on
// the next word. It never changes `seguiment` (colours, cursor, credit, reports): only ASR responses do that.
const movimentReduit = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)");
let guia = null, rafGuia = 0, revelat = 0;
const timersRevelat = [];
function aturaRevelat() {
  revelat++;
  while (timersRevelat.length) clearTimeout(timersRevelat.pop());
}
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
  aturaRevelat();
  netejaGuia();
}
function pintaGuia() {
  rafGuia = 0;
  if (!guia || !seguiment || seguiment.acabada) return netejaGuia();
  const textos = seguiment.paraules.map((w) => w.text);
  const e = estatGuia(guia, performance.now(), textos, seguiment.actual);
  // Reduced motion: the fill moves in quarter steps instead of continuously.
  const q = movimentReduit?.matches ? 4 : 50;
  const valor = String(Math.floor(e.fraccio * q) / q);
  const spans = $("frase").children;
  for (let k = 0; k < spans.length; k++) {
    const s = spans[k];
    const v = k === e.idx ? valor : "";
    if (s.style.getPropertyValue("--guia") !== v) v ? s.style.setProperty("--guia", v) : s.style.removeProperty("--guia");
    const g = k === e.propera ? "propera" : "";
    if ((s.dataset.guia || "") !== g) g ? (s.dataset.guia = g) : delete s.dataset.guia;
  }
  if (guia.parlant) rafGuia = requestAnimationFrame(pintaGuia); // silence: freeze the fill, drop the hint, stop
}
function posaVeuActiva(activa) {
  const on = Boolean(activa && seguiment && !seguiment.acabada);
  $("frase").classList.toggle("veu-activa", on);
  if (guia) notaVeu(guia, on, performance.now());
  if (!rafGuia) rafGuia = requestAnimationFrame(pintaGuia);
}
// Several words confirmed at once are revealed in reading order (<= 200 ms total); a newer render cancels the rest.
function revela(abans, despres) {
  aturaRevelat();
  const tok = revelat;
  const frames = movimentReduit?.matches ? [{ ms: 0, vista: despres }] : fotogramesRevelat(abans, despres);
  mostraFrase(frames[0].vista);
  for (const f of frames.slice(1)) {
    timersRevelat.push(setTimeout(() => { if (tok === revelat) mostraFrase(f.vista); }, f.ms));
  }
}
function reiniciaSeguiment() {
  aturaGuia();
  seguiment = null;
  sessio++;
  seq++;
  posaVeuActiva(false);
}
async function segueix(blob, signal) {
  if (!seguiment || seguiment.acabada) return;
  const sess = sessio, n = ++seq, audio = new File([blob], nomAudio(blob), { type: blob.type });
  const veuEnviada = guia ? veuTotal(guia, performance.now()) : 0;
  const r = await api("/api/llegir/segueix", { signal, timeout: 5000, form: forma({ audio }) });
  if (signal.aborted || !r.ok || sess !== sessio || n < seq || !seguiment) return; // a newer chunk, reset or final wins
  const abans = vistaSeguiment(seguiment), actualAbans = seguiment.actual;
  seguiment = aplicaParcial(seguiment, r.data);
  notaResposta(guia, { abans: actualAbans, actual: seguiment.actual, paraules: seguiment.paraules.map((w) => w.text), veuEnviada });
  if (seguiment.acabada) posaVeuActiva(false);
  revela(abans, vistaSeguiment(seguiment));
  if (!rafGuia) rafGuia = requestAnimationFrame(pintaGuia);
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
  $("escolta").textContent = "🔊 Escolta el conte";
  $("escolta").setAttribute("aria-pressed", "false");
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
  if (audio) sona = await audio.play().then(() => true, () => false);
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
        mostraFrase(ws.map((text, n) => ({ text, estat: "", actual: n === k, frase: j })));
      }
      requestAnimationFrame(pas);
    };
    pas();
  });
}

async function escoltaPagina() {
  if ($("escolta").getAttribute("aria-pressed") === "true") { paraEscolta(); mostraFrase(); return; }
  paraEscolta();
  const id = escolta;
  $("escolta").textContent = "⏹ Para";
  $("escolta").setAttribute("aria-pressed", "true");
  $("missatge").textContent = "Escolta i segueix les paraules.";
  for (const j of pagina().frases) {
    if (id !== escolta) return;
    await escoltaFrase(j, id);
  }
  if (id !== escolta) return;
  paraEscolta();
  mostraFrase(); // back to the sentence the child is reading
  $("missatge").textContent = "Ara llegeix-ho tu!";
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
    act.span.className = "ok";
    act.span.dataset.estat = "ok";
  }
}, (msg) => { $("practica-msg").textContent = msg; }, null, {
  ocupat(on) {
    if (on) { paraEscolta(); paraAudioParaula(); }
    $("llegeix").disabled = on;
    $("practica-escolta").disabled = on;
  },
});

$("seguent").onclick = () => { if ($("text").disabled) return; pg++; i = pagina().frases[0]; posa(); };
$("escrit").onsubmit = async (e) => {
  e.preventDefault();
  reiniciaSeguiment();
  paraEscolta();
  resultat(await api("/api/llegir/intent", { form: forma({ text: $("text").value }) }));
};
mantenPerGravar($("llegeix"), async (blob, ms) => {
  $("missatge").textContent = "Escoltant…";
  reiniciaSeguiment(); // drop live answers still in flight; final intent is always authoritative
  const audio = new File([blob], nomAudio(blob), { type: blob.type });
  await resultat(await api("/api/llegir/intent", { timeout: 15000, form: forma({ audio, durada_ms: Math.round(ms) }) }));
}, (msg) => { reiniciaSeguiment(); mostraFrase(); $("missatge").textContent = msg; }, segueix, {
  alterna: true,
  onVeu: posaVeuActiva,
  ocupat(on) {
    if (on) { paraEscolta(); paraAudioParaula(); }
    for (const id of ["conte", "lliure", "pronunciacio", "suport", "escolta", "text"]) $(id).disabled = on;
    $("escrit").querySelector("button").disabled = on;
  },
  inici() {
    reiniciaSeguiment();
    tancaPractica();
    seguiment = creaSeguiment(paraulesFrase(i), { pronunciacio: pronunciacio && !lliure });
    guia = creaGuia();
    $("missatge").textContent = "Espai o un toc per acabar. Esc per cancel·lar.";
    mostraFrase(vistaSeguiment(seguiment));
  },
});

const { data } = await api("/api/llegir/contes");
for (const c of data.contes) $("conte").add(new Option(`${c.titol} (${c.nivell_etiqueta || "nivell " + c.nivell})`, c.id));
$("conte").onchange = () => obre($("conte").value);
estat($("estat"));
const triat = params.get("conte"); // opened from the library
const primer = data.contes.some((c) => c.id === triat) ? triat : data.contes[0]?.id;
$("pronunciacio").checked = pronunciacio;
if (lliure) posaLliure(true); // before obre(): no double render
if (primer) { $("conte").value = primer; await obre(primer); }
