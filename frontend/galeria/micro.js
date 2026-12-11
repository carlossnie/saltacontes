import { $, api, mantenPerGravar } from "../comu/api.js";
import { veu } from "../comu/micro.js";

const modes = { veu, base: true, natural: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } };
const estat = msg => { $("estat").textContent = msg; };
const db = x => Math.round(20 * Math.log10(x)) + " dBFS";
const si = x => x == null ? "?" : x ? "sí" : "no";
let prova;

async function obre() {
  const id = $("conte").value;
  $("micro").disabled = true;
  $("frase").textContent = "";
  const r = await api("/api/llegir/contes/" + encodeURIComponent(id));
  if (id !== $("conte").value) return;
  if (!r.ok) return estat(r.error);
  $("frase").textContent = r.data.frases[0].text;
  $("micro").disabled = false;
}

function prepara() {
  prova = { conte: $("conte").value, frase: $("frase").textContent, mode: $("mode").selectedOptions[0].text };
  estat("");
  return modes[$("mode").value];
}

async function compara(audio, ms, { nivell, settings: s }) {
  const fitxa = document.createElement("article");
  fitxa.className = "targeta";
  const afegeix = (tag, text) => {
    const el = document.createElement(tag);
    el.textContent = text;
    fitxa.append(el);
  };
  afegeix("strong", prova.mode + " · " + (ms / 1000).toFixed(1) + " s");
  afegeix("p", "Frase · " + prova.frase);
  const volum = nivell ? "Pic " + db(nivell.pic) + " · Mitjana RMS " + db(nivell.rms) : "Nivell no disponible";
  afegeix("div", volum + " · " + audio.type);
  afegeix("small", (s.sampleRate ?? "?") + " Hz · Canals " + (s.channelCount ?? "?") +
    " · Reducció de soroll " + si(s.noiseSuppression) + " · Cancel·lació d’eco " + si(s.echoCancellation) +
    " · Guany automàtic " + si(s.autoGainControl));
  $("resultats").prepend(fitxa);
  estat("Transcrivint…");
  const form = new FormData();
  form.append("audio", audio, "veu");
  const inici = performance.now();
  const r = await api("/api/transcriu", { form, timeout: 15000 });
  if (!r.ok) return estat(r.error);
  afegeix("p", "Transcripció · " + (r.data.text || "Sense text"));
  afegeix("small", "ASR " + r.data.temps_asr_ms + " ms · Petició completa " + Math.round(performance.now() - inici) + " ms");
  if (!r.data.text.trim()) return estat("No s’ha reconegut cap paraula.");
  const text = new FormData();
  text.append("conte", prova.conte);
  text.append("frase", "0");
  text.append("text", r.data.text);
  const res = await api("/api/llegir/segueix", { form: text });
  if (!res.ok) return estat(res.error);
  const { paraules, encerts, total } = res.data;
  const exactes = paraules.filter(p => p.estat === "ok").length;
  afegeix("p", exactes + " de " + total + " coincidències directes · " + (encerts - exactes) + " aproximades");
  const altres = paraules.filter(p => !["ok", "aprox"].includes(p.estat));
  if (altres.length) afegeix("div", "Sense coincidència · " + altres.map(p => p.text).join(" "));
  estat("Prova completada.");
}

$("neteja").onclick = () => { $("resultats").replaceChildren(); estat(""); };
$("conte").onchange = () => obre().catch(() => estat("No s’ha pogut obrir el conte."));
mantenPerGravar($("micro"), compara, estat, null, { audio: prepara, alterna: true, ocupat(on) { $("conte").disabled = $("mode").disabled = on; } });
try {
  const { data } = await api("/api/estat");
  $("model").textContent = data.models.asr === "mock" ? "Simulació sense reconeixement real" : data.models.asr;
  const r = await api("/api/llegir/contes");
  for (const c of r.data.contes) $("conte").add(new Option(c.titol, c.id));
  if (r.data.contes.some(c => c.id === "el-gat-al-bosc")) $("conte").value = "el-gat-al-bosc";
  await obre();
} catch { estat("No es pot contactar amb el servidor."); }
