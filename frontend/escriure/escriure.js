// Escriure: the story becomes scenes (ALIA, or rules) and plays sentence by sentence, exactly as written.
import { $, api, estat } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";

$("form").onsubmit = async (e) => {
  e.preventDefault();
  $("missatge").textContent = "";
  $("escenari").replaceChildren(); // each story starts on a new stage
  const r = await api("/api/escriure/escenes", { json: { text: $("text").value } });
  if (!r.ok) { $("missatge").textContent = r.error; return; }
  $("via").textContent = r.data.via === "model" ? "Entès pel model" : "Entès per regles";
  if (r.data.no_entes.length) $("missatge").textContent = `Encara no sé dibuixar: ${r.data.no_entes.join(", ")}.`;
  for (const esc of r.data.escenes) await pinta($("escenari"), esc);
};
estat($("estat"));
