// Llegir: one page (1-3 sentences) at a time; each sentence is read aloud (Whisper + tolerant alignment) and, once the
// whole page is read, its scene plays beside the text.
// Touching a word asks for a translation, any time, in the child's language (SalamandraTA).
import { $, api, digues, estat, mantenPerGravar, perfil, veu } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";

demanaNom();
const p = perfil();
const params = new URLSearchParams(location.search);
// Free reading («Lectura lliure»): no microphone check, no marks, nothing recorded; the child just turns pages.
let lliure = params.get("lliure") === "1";
let conte = null, pg = 0, i = 0;
const pagina = () => conte.pagines[pg];

function mostraFrase(paraules) {
  $("frase").replaceChildren();
  $("progres").textContent = `Pàgina ${pg + 1} de ${conte.pagines.length}`;
  const ws = paraules || (lliure ? pagina().frases : [i]).flatMap((j) => conte.frases[j].text.split(" ").map((text) => ({ text, estat: "", frase: j })));
  for (const w of ws) {
    const s = document.createElement("span");
    s.textContent = w.text + " ";
    s.className = w.estat;
    if (w.actual) s.className += " actual";
    s.onclick = () => { if (w.estat === "escolta") digues(w.text.replace(/[.,;:!?«»]/g, "")); demanaPista(w.text, w.frase ?? i); };
    $("frase").appendChild(s);
  }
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
  conte = (await api(`/api/llegir/contes/${id}`)).data;
  pg = 0;
  i = pagina().frases[0];
  $("escenari").replaceChildren(); // a new tale starts on a new stage; within a tale the scene carries on
  mostraPortada();
  posa();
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
  paraEscolta();
  lliura(false);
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
  $("lliure").checked = on;
  $("llegeix").hidden = $("escrit").closest("details").hidden = on;
  if (conte) { i = pagina().frases[0]; posa(); }
}

async function resultat(r) {
  if (!r.ok) { $("missatge").textContent = r.error; return; }
  mostraFrase(r.data.paraules);
  if (r.data.llegida) {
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
    $("missatge").textContent = "Gairebé! Escolta-la i torna-ho a provar.";
  }
}

function forma(extra) {
  const f = new FormData();
  f.append("conte", conte.id);
  f.append("frase", i);
  f.append("alumne", p.alumne);
  f.append("classe", p.classe);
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

// Live follow while the button is held: highlight the word being read, amber «Escolta» underline on misread ones.
let seq = 0;
async function segueix(blob) {
  const n = ++seq, audio = new File([blob], "veu.webm", { type: blob.type });
  const r = await api("/api/llegir/segueix", { form: forma({ audio }) });
  if (!r.ok || n < seq) return; // a newer chunk or the final attempt wins
  const d = r.data;
  mostraFrase(d.paraules.map((w, k) => ({ text: w.text, estat: w.estat === "pendent" ? "" : w.estat, actual: k === d.actual && !d.acabada })));
  if (d.paraules.some((w) => w.estat === "escolta")) $("missatge").textContent = "Toca la paraula subratllada i escolta-la.";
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
$("llegeix").addEventListener("pointerdown", () => { if (audio || $("escolta").getAttribute("aria-pressed") === "true") { paraEscolta(); mostraFrase(); } });
$("seguent").onclick = () => { pg++; i = pagina().frases[0]; posa(); };
$("escrit").onsubmit = async (e) => {
  e.preventDefault();
  paraEscolta();
  resultat(await api("/api/llegir/intent", { form: forma({ text: $("text").value }) }));
};
mantenPerGravar($("llegeix"), async (blob, ms) => {
  $("missatge").textContent = "Escoltant…";
  seq++; // drop live answers still in flight
  const audio = new File([blob], "veu.webm", { type: blob.type });
  resultat(await api("/api/llegir/intent", { form: forma({ audio, durada_ms: Math.round(ms) }) }));
}, (msg) => ($("missatge").textContent = msg), segueix);

const { data } = await api("/api/llegir/contes");
for (const c of data.contes) $("conte").add(new Option(`${c.titol} (${c.nivell_etiqueta || "nivell " + c.nivell})`, c.id));
$("conte").onchange = () => obre($("conte").value);
estat($("estat"));
const triat = params.get("conte"); // opened from the library
const primer = data.contes.some((c) => c.id === triat) ? triat : data.contes[0]?.id;
if (lliure) posaLliure(true); // before obre(): no double render
if (primer) { $("conte").value = primer; await obre(primer); }
