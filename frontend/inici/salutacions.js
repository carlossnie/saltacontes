// The home greeting (docs/disseny-app.md §7): picked by date > visit history > weekend > hour, never the same as the
// greeting of the last visit when there is another one to say. The last visit lives in this browser only
// (localStorage["saltacontes.visita"] = { ultima: ms, salutacio: key, porta: "llegir" | "escriure" }).
// Every line is gender-neutral: we never guess a child's gender from a nickname.

const CLAU = "saltacontes.visita";
const DIA = 86400000;

/** key → text; `{nom}` is the nickname (dropped with its comma when there is none). */
export const SALUTACIONS = {
  "sant-jordi": "Feliç Sant Jordi, {nom}! Avui els contes fan olor de rosa.",
  nadal: "Bon Nadal, {nom}! Un conte vora el foc?",
  castanyada: "Castanyes i contes, {nom}!",
  primera: "Hola, {nom}! Tria una porta per començar.",
  "torna-avui": "Ja tornes, {nom}! On ens havíem quedat?",
  "torna-dies": "Quant de temps, {nom}! Et trobàvem a faltar.",
  dissabte: "Dissabte de contes, {nom}!",
  diumenge: "Diumenge de contes, {nom}!",
  "dia-1": "Bon dia, {nom}! Quin conte despertem avui?",
  "dia-2": "Bon dia, {nom}! Les portes ja són obertes.",
  "migdia-1": "Bon migdia, {nom}! Un conte per fer la digestió?",
  "migdia-2": "Bon migdia, {nom}! Quina porta obrim?",
  "tarda-1": "Bona tarda, {nom}! Quina porta triem?",
  "tarda-2": "Bona tarda, {nom}! Les portes t'esperen.",
  "nit-1": "Bona nit, {nom}! Un conte abans de dormir?",
  "nit-2": "Bona nit, {nom}! Les portes fan llum.",
  "tard-1": "Encara per aquí, {nom}? Un de curtet.",
  "tard-2": "Quina hora, {nom}! Un conte petitet i a dormir.",
};

const mateixDia = (a, b) => a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();

/** Candidate keys, most specific tier first. */
function nivells(ara, visita) {
  const d = ara.getDate(), m = ara.getMonth() + 1, h = ara.getHours(), dow = ara.getDay();
  const out = [];
  if (m === 4 && d === 23) out.push(["sant-jordi"]);
  if (m === 12 && d >= 24 && d <= 26) out.push(["nadal"]);
  if ((m === 10 && d === 31) || (m === 11 && d === 1)) out.push(["castanyada"]);
  const ultima = visita?.ultima ? new Date(visita.ultima) : null;
  if (!ultima || Number.isNaN(ultima.getTime())) out.push(["primera"]);
  else if (mateixDia(ultima, ara)) out.push(["torna-avui"]);
  else if (ara - ultima >= 3 * DIA) out.push(["torna-dies"]);
  if (dow === 6) out.push(["dissabte"]);
  if (dow === 0) out.push(["diumenge"]);
  const franja = h >= 6 && h < 12 ? "dia" : h >= 12 && h < 15 ? "migdia" : h >= 15 && h < 20 ? "tarda" : h >= 20 && h < 23 ? "nit" : "tard";
  out.push([`${franja}-1`, `${franja}-2`]);
  return out;
}

/** Pick the greeting for now: `{ clau, text, crida, resta }` (crida = the first sentence, the big Bagel line). */
export function triaSalutacio(nom, ara = new Date(), visita = llegeixVisita(), atzar = Math.random) {
  let clau = null;
  for (const opcions of nivells(ara, visita)) {
    const lliures = opcions.filter((k) => k !== visita?.salutacio);
    if (lliures.length) { clau = lliures[Math.floor(atzar() * lliures.length) % lliures.length]; break; }
  }
  const net = String(nom || "").trim().replace(/\s+/g, " ");
  const plantilla = SALUTACIONS[clau];
  const text = net ? plantilla.replace("{nom}", () => net) : plantilla.replace(/,? ?\{nom\}/, "");
  // split after the first sentence that holds the name: "Bon dia, Aya!" + "Quin conte despertem avui?"
  const nomFi = net ? plantilla.indexOf("{nom}") + net.length : 0;
  const tall = text.slice(nomFi).search(/[!?.](\s|$)/);
  const fi = tall < 0 ? text.length : nomFi + tall + 1;
  return { clau, text, crida: text.slice(0, fi).trim(), resta: text.slice(fi).trim() };
}

export function llegeixVisita() {
  try { return JSON.parse(localStorage.getItem(CLAU) || "null") || null; } catch { return null; }
}

/** Merge `canvis` into the stored visit (private mode: forgotten with the page). */
export function desaVisita(canvis) {
  try { localStorage.setItem(CLAU, JSON.stringify({ ...(llegeixVisita() || {}), ...canvis })); } catch { /* private mode */ }
}
