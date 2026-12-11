// Llegir: one page (1-3 sentences) at a time; each sentence is read aloud (Whisper + tolerant alignment) and, once the
// whole page is read, its scene plays beside the text.
// Touching a word asks for a translation, any time, in the child's language (SalamandraTA).
import { $, api, digues, estat, mantenPerGravar, perfil } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";

const p = perfil();
let conte = null, pg = 0, i = 0;
const pagina = () => conte.pagines[pg];

function mostraFrase(paraules) {
  $("frase").replaceChildren();
  $("progres").textContent = `Pàgina ${pg + 1} de ${conte.pagines.length}`;
  const ws = paraules || conte.frases[i].text.split(" ").map((text) => ({ text, estat: "" }));
  for (const w of ws) {
    const s = document.createElement("span");
    s.textContent = w.text + " ";
    s.className = w.estat;
    if (w.actual) s.className += " actual";
    s.onclick = () => { if (w.estat === "escolta") digues(w.text.replace(/[.,;:!?«»]/g, "")); demanaPista(w.text); };
    $("frase").appendChild(s);
  }
}

async function obre(id) {
  conte = (await api(`/api/llegir/contes/${id}`)).data;
  pg = 0;
  i = pagina().frases[0];
  $("escenari").replaceChildren(); // a new tale starts on a new stage; within a tale the scene carries on
  posa();
}

function posa() {
  $("seguent").disabled = true;
  $("missatge").textContent = "";
  mostraFrase();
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
    await pinta($("escenari"), pagina().escena, { text: false });
    $("seguent").disabled = ultima;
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

async function demanaPista(paraula) {
  const text = paraula.replace(/[.,;:!?«»]/g, "").trim();
  const r = await api("/api/llegir/pista", { json: { conte: conte.id, frase: i, text, llengua: p.llengua, alumne: p.alumne, classe: p.classe } });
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

$("escolta").onclick = () => digues(conte.frases[i].text);
$("seguent").onclick = () => { pg++; i = pagina().frases[0]; posa(); };
$("escrit").onsubmit = async (e) => {
  e.preventDefault();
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
const triat = new URLSearchParams(location.search).get("conte"); // opened from the library
const primer = data.contes.some((c) => c.id === triat) ? triat : data.contes[0]?.id;
if (primer) { $("conte").value = primer; obre(primer); }
