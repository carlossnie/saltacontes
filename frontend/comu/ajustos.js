// The child's settings, kept in this browser only (minors' privacy: nothing new goes to the server).
// One JSON object in localStorage["saltacontes.ajustos"]; the older keys every page already reads (alumne, classe,
// llengua, accent, estil, saltacontes.so) stay where they are and are read/written through the same API.
// comu/tema.js applies them to <html> before the first paint; `desa` re-applies them at once (live preview).

const CLAU = "saltacontes.ajustos";

/** Defaults, grouped by the sections of the settings page (configuracio/). */
export const PER_DEFECTE = {
  perfil: {},
  // what the boy wears (comu/armari.js: wardrobe and coins; comu/personatge.js draws it)
  armari: { avatar: "taronja", vestit: {} },
  lectura: { mode: "veu", midaLlibre: "normal", velocitatEscolta: 1, marques: "tot", traduccio: "toc",
    micro: "toca" },
  so: { volumVeu: 1, volumEfectes: 1 },
  idioma: { direccio: "auto" },
  aparenca: { tema: "clar", midaInterficie: "normal" }, // light unless the child picks dark or "auto" (follow the device)
  accessibilitat: { midaText: 3, interlineat: 1.7, espaiLletres: 0, espaiParaules: 0, lletra: "andika",
    contrast: false, regla: false, cursorGran: false, textures: true, moviment: "auto", velocitat: 1,
    celebracions: true, personatge: true, modeSimple: false },
};

// keys stored outside the JSON (older pages read them directly)
const SOLTES = { alumne: "alumne", classe: "classe", llengua: "llengua", accent: "accent", estil: "estil" };
const DEFECTE_SOLTES = { alumne: "", classe: "DEMO", llengua: "es", accent: "central", estil: "vectorial" };

const pla = Object.assign({}, ...Object.values(PER_DEFECTE));
const oients = new Set();

function guardat() {
  try { return JSON.parse(localStorage.getItem(CLAU) || "{}") || {}; } catch { return {}; }
}

/** Every setting, defaults filled in. */
export function llegeix() {
  const a = { ...pla, ...guardat() };
  for (const [k, ls] of Object.entries(SOLTES)) a[k] = localStorage.getItem(ls) ?? DEFECTE_SOLTES[k];
  a.so = localStorage.getItem("saltacontes.so") !== "0";
  return a;
}

export const ajust = (clau) => llegeix()[clau];

/** Save one setting (or an object of them), re-apply the theme at once and tell the listeners. */
export function desa(clau, valor) {
  const canvis = typeof clau === "object" ? clau : { [clau]: valor };
  const g = guardat();
  for (const [k, v] of Object.entries(canvis)) {
    try {
      if (k in SOLTES) localStorage.setItem(SOLTES[k], String(v));
      else if (k === "so") localStorage.setItem("saltacontes.so", v ? "1" : "0");
      else g[k] = v;
    } catch { /* private mode: the choice lasts this page */ }
  }
  try { localStorage.setItem(CLAU, JSON.stringify(g)); } catch { /* private mode */ }
  const a = llegeix();
  window.SaltacontesTema?.aplica(a);
  for (const f of oients) f(a, canvis);
  return a;
}

/** Back to the defaults of one section of PER_DEFECTE. */
export function restableix(seccio) {
  const g = guardat();
  for (const k of Object.keys(PER_DEFECTE[seccio] || {})) delete g[k];
  try { localStorage.setItem(CLAU, JSON.stringify(g)); } catch { /* private mode */ }
  const a = llegeix();
  window.SaltacontesTema?.aplica(a);
  for (const f of oients) f(a, {});
  return a;
}

/** Call `fn(ajustos, canvis)` after every change (this tab or another one). Returns a function that stops it. */
export function escolta(fn) {
  oients.add(fn);
  return () => oients.delete(fn);
}
addEventListener("storage", (e) => {
  if (e.key !== CLAU && !Object.values(SOLTES).includes(e.key)) return;
  const a = llegeix();
  for (const f of oients) f(a, {});
});

/** Live state of things the settings decide (the theme follows the system when set to auto). */
export const esFosc = () => document.documentElement.dataset.tema === "fosc";
export const movimentReduit = () => document.documentElement.dataset.moviment === "redueix";
export const ambPersonatge = () => document.documentElement.dataset.personatge !== "amagat";
export const ambCelebracions = () => document.documentElement.dataset.celebracions !== "no";

/** Erase everything this app keeps in this browser (Privacitat). */
export function esborraTot() {
  for (const k of [CLAU, "saltacontes.so", "saltacontes.visites", "saltacontes.salutacio", "saltacontes.punts",
    ...Object.values(SOLTES), "sessio", "practica_pronunciacio"]) {
    try { localStorage.removeItem(k); } catch { /* private mode */ }
  }
  for (const k of Object.keys(localStorage)) if (k.startsWith("saltacontes.")) localStorage.removeItem(k);
}
