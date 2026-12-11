// Parlar: the child retells the tale by voice to its protagonist, who reacts and asks 2-3 questions, one by one.
// Audio goes to our backend (Whisper) and is never stored; typed mode for children without a microphone.
import { $, api, digues, estat, mantenPerGravar } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";

let conte = null, preguntes = [], k = -1, darrer = ""; // k = -1: retelling; k >= 0: answering preguntes[k]

async function diu(text, escena) {
  darrer = text;
  $("diu").textContent = text;
  if (escena) pinta($("escenari"), escena, { text: false });
  digues(text);
}

async function obre(id) {
  const r = await api(`/api/parlar/${id}`);
  preguntes = []; k = -1;
  $("sentit").textContent = ""; $("missatge").textContent = ""; $("torna").hidden = true;
  $("parla").disabled = false;
  if (!r.ok) { $("diu").textContent = r.error; $("parla").disabled = true; return; }
  conte = id;
  diu(r.data.salutacio, r.data.escena);
}

let ocupat = false;  // one request at a time: ignore a second submit while waiting
async function envia(extra) {
  if (ocupat) return;
  ocupat = true;
  try { await enviaAra(extra); } finally { ocupat = false; }
}

async function enviaAra(extra) {
  const f = new FormData();
  f.append("conte", conte);
  if (k >= 0) f.append("pregunta", preguntes[k].n);
  for (const [c, v] of Object.entries(extra)) f.append(c, v);
  $("missatge").textContent = "Escoltant…";
  const r = await api(k < 0 ? "/api/parlar/explica" : "/api/parlar/respon", { form: f });
  if (!r.ok) { $("missatge").textContent = r.error; return; }
  $("missatge").textContent = "";
  $("sentit").textContent = r.data.sentit ? `He entès: «${r.data.sentit}»` : "";
  if (k < 0) preguntes = r.data.preguntes;
  k++;
  const seguent = k < preguntes.length ? ` ${preguntes[k].pregunta}` : " Gràcies per parlar amb mi!";
  await diu(r.data.resposta + seguent, r.data.escena);
  if (k >= preguntes.length) { $("parla").disabled = true; $("torna").hidden = false; }
}

$("escolta").onclick = () => darrer && digues(darrer);
$("torna").onclick = () => obre(conte);
$("escrit").onsubmit = (e) => {
  e.preventDefault();
  if (!$("text").value.trim() || $("parla").disabled) return;
  envia({ text: $("text").value });
  $("text").value = "";
};
mantenPerGravar($("parla"), (blob) => {
  if ($("parla").disabled) return;
  return envia({ audio: new File([blob], "veu.webm", { type: blob.type }) });
}, (msg) => ($("missatge").textContent = msg));

const { data } = await api("/api/llegir/contes");
for (const c of data.contes) $("conte").add(new Option(c.titol, c.id));
$("conte").onchange = () => obre($("conte").value);
estat($("estat"));
if (data.contes.length) obre(data.contes[0].id);
