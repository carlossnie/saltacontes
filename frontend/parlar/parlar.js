// Parlar: the child retells any tale (curated + corpus) by voice to its character, who reacts and asks 2-3 questions.
// Audio goes to our backend (Whisper) and is never stored; typed mode for children without a microphone.
import { $, api, veu, estat, mantenPerGravar } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";
import { muntaCapcalera } from "/static/comu/capcalera.js";

muntaCapcalera(document.querySelector(".capcalera"), { tornar: "/", etiquetaTornar: "Torna a l'inici" });

demanaNom();
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const params = new URLSearchParams(location.search);

let totsContes = [], conversa = 0;
const SENSE_MICRO = "Aquí no puc fer servir el micròfon, però m'ho pots escriure!";
const NO_ENTES = "No t'he pogut entendre ara mateix. Prova d'escriure-ho aquí sota!";

// No microphone (denied, missing or unsupported browser): say so kindly and open the typed mode, which always works.
function senseMicro(msg, enfoca = true) {
  $("missatge").textContent = msg;
  $("sense-micro").open = true;
  if (enfoca && !$("text").disabled) $("text").focus();
}
const potGravar = !!(navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== "undefined" && isSecureContext);
let conte = null, portadaActual = null, preguntes = [], k = -1, darrer = ""; // k = -1: retelling; k >= 0: answering preguntes[k]
let gravant = false;

function actualitzaEscrit() {
  const desactivat = gravant || !conte || k >= preguntes.length;
  $("text").disabled = desactivat;
  $("envia").disabled = desactivat;
}

function mostraSentit(text) {
  const el = $("sentit");
  if (!text) { el.replaceChildren(); return; }
  const fragment = document.createElement("bdi");
  fragment.textContent = text;
  el.replaceChildren("He entès: «", fragment, "»");
}

function mostraPortada() {
  if (!portadaActual) return;
  const esc = $("escenari");
  esc.replaceChildren();
  const img = document.createElement("img");
  img.src = portadaActual;
  img.alt = "";
  esc.appendChild(img);
}

let audio = null, versio = 0;
function aturaVeu() {
  versio++;
  audio?.pause();
  audio = null;
}
async function digues(text) {
  aturaVeu();
  const id = versio;
  const a = await veu(text);
  if (!a || id !== versio) return;
  audio = a;
  await a.play().catch(() => {});
}

async function diu(text, escena) {
  darrer = text;
  $("diu").textContent = text;
  if (escena) {
    if ($("escenari").querySelector("img")) $("escenari").replaceChildren();
    pinta($("escenari"), escena, { text: false });
  } else if (!$("escenari").querySelector("svg")) {
    mostraPortada();
  }
  digues(text);
}

async function obre(id) {
  const actual = ++conversa;
  ocupat = false;
  conte = null;
  $("parla").disabled = true;
  actualitzaEscrit();
  $("text").value = "";
  aturaVeu();
  const r = await api(`/api/parlar/${encodeURIComponent(id)}`);
  if (actual !== conversa) return;
  preguntes = []; k = -1;
  $("sentit").textContent = ""; $("missatge").textContent = potGravar ? "" : SENSE_MICRO; $("torna").hidden = true;
  $("parla").disabled = false;
  $("classroom").hidden = true;
  $("escenari").replaceChildren();
  if (!r.ok) { $("diu").textContent = r.error; $("parla").disabled = true; return; }
  conte = id;
  actualitzaEscrit();
  portadaActual = r.data.portada || null;
  diu(r.data.salutacio, r.data.escena);
}

let ocupat = false;
async function envia(extra) {
  if (ocupat || !conte) return;
  const actual = conversa;
  ocupat = true;
  try { await enviaAra(extra, actual); } finally { if (actual === conversa) ocupat = false; }
}

async function enviaAra(extra, actual) {
  const f = new FormData();
  f.append("conte", conte);
  if (k >= 0) f.append("pregunta", preguntes[k].n);
  for (const [c, v] of Object.entries(extra)) f.append(c, v);
  $("missatge").textContent = "Escoltant…";
  const r = await api(k < 0 ? "/api/parlar/explica" : "/api/parlar/respon", { form: f, timeout: 23000 });
  if (actual !== conversa) return;
  if (!r.ok) { senseMicro(r.error || NO_ENTES, false); return; }
  $("missatge").textContent = "";
  if (r.data.repeteix) {
    // Whisper could not hear it: stay on the same step, repeat the question and offer typing.
    $("sentit").textContent = "";
    $("sense-micro").open = true;
    await diu(r.data.resposta + (k >= 0 ? ` ${preguntes[k].pregunta}` : ""), r.data.escena);
    return;
  }
  mostraSentit(r.data.sentit);
  if (k < 0) preguntes = r.data.preguntes;
  k++;
  const seguent = k < preguntes.length ? ` ${preguntes[k].pregunta}` : " Gràcies per parlar amb mi!";
  await diu(r.data.resposta + seguent, r.data.escena);
  if (k >= preguntes.length) {
    $("torna").hidden = false;
    if (["parla", "text", "envia"].includes(document.activeElement?.id)) $("torna").focus();
    $("parla").disabled = true;
    actualitzaEscrit();
    lliura();
  }
}

// The talk is over: «Lliura a Classroom» (a link to talk about that tale; what the child said is never sent).
function lliura() {
  const c = totsContes.find((x) => x.id === conte);
  const titol = c ? c.titol : conte;
  $("classroom").replaceChildren(botoLliura({ url: enllacSaltacontes("/static/parlar/index.html", { conte, classe: localStorage.classe || "" }),
    titol: `He parlat de «${titol}»`, text: `He explicat «${titol}» al seu personatge a Saltacontes.` }));
  $("classroom").hidden = false;
}

$("escolta").onclick = () => darrer && digues(darrer);
$("torna").onclick = () => {
  if (document.activeElement === $("torna")) $("escolta").focus();
  obre(conte);
};
$("escrit").onsubmit = (e) => {
  e.preventDefault();
  if (!$("text").value.trim() || $("text").disabled) return;
  envia({ text: $("text").value });
  $("text").value = "";
};
mantenPerGravar($("parla"), (blob) => {
  if ($("parla").disabled) return;
  return envia({ audio: new File([blob], "veu.webm", { type: blob.type }) });
}, (msg) => senseMicro(`${msg} També m'ho pots escriure aquí sota.`), null, {
  alterna: true,
  ocupat(on) {
    gravant = on;
    if (on) aturaVeu();
    for (const id of ["conte", "cerca-conte", "escolta"]) $(id).disabled = on;
    actualitzaEscrit();
  },
  inici() { $("missatge").textContent = "Espai o un toc per acabar. Esc per cancel·lar."; },
});

function ompleSelect(filtre = "", selecciona = null) {
  const q = norm(filtre);
  const actual = selecciona || $("conte").value;
  const sel = $("conte");
  sel.replaceChildren();
  const llista = q ? totsContes.filter((c) => norm(`${c.titol} ${c.autor || ""}`).includes(q)) : totsContes;
  for (const c of llista) sel.add(new Option(c.titol, c.id));
  if (llista.some((c) => c.id === actual)) sel.value = actual;
  if (sel.value && sel.value !== conte) obre(sel.value);
}

if (!potGravar) {
  $("parla").hidden = true;
  senseMicro(SENSE_MICRO, false);
}
const { data } = await api("/api/llegir/contes");
totsContes = data?.contes || [];
if (!totsContes.length) {
  $("diu").textContent = "Ara no trobo els contes. Torna-ho a provar d'aquí a una estona.";
  $("parla").disabled = true;
}
const inicial = params.get("conte");
ompleSelect("", inicial && totsContes.some((c) => c.id === inicial) ? inicial : totsContes[0]?.id);
$("conte").onchange = () => obre($("conte").value);
$("cerca-conte").oninput = (e) => ompleSelect(e.target.value);
estat($("estat"));
