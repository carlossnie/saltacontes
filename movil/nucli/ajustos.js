// The child's settings for the phone app, kept on this phone only (minors' privacy: nothing new goes to the server).
// One JSON object in localStorage["saltacontes.movil"], separate from the web's keys, so changing the web never
// changes the app. Same small API the vendored engine and character expect (ajust, escolta, movimentReduit…).

const CLAU = "saltacontes.movil";

export const PER_DEFECTE = {
  alumne: "", classe: "DEMO", llengua: "es", accent: "central", estil: "vectorial", // «Món vectorial» by default (Carlos, 12 Dec)
  avatar: "taronja", vestit: {},
  mode: "veu",          // library: "veu" read aloud, "lliure" on my own
  tema: "clar",         // clar (default: light even on a dark phone) | fosc | auto (follow the phone)
  midaText: 2,          // 1 normal, 2 big (default for small children), 3 huge
  so: true, volumVeu: 1, volumEfectes: 1,
  guia: true,           // the boy reads each screen's instruction aloud
  moviment: "auto",     // auto | redueix
  personatge: true, celebracions: true,
  benvingut: false,     // first run done
};

const oients = new Set();
let cau = null;

function guardat() {
  if (cau) return cau;
  try { cau = JSON.parse(localStorage.getItem(CLAU) || "{}") || {}; } catch { cau = {}; }
  return cau;
}

export function llegeix() { return { ...PER_DEFECTE, ...guardat() }; }
export const ajust = (k) => llegeix()[k];

/** Save one setting (or an object of them), apply the look at once and tell the listeners. */
export function desa(clau, valor) {
  const canvis = typeof clau === "object" ? clau : { [clau]: valor };
  const g = { ...guardat(), ...canvis };
  cau = g;
  try { localStorage.setItem(CLAU, JSON.stringify(g)); } catch { /* private mode: lasts this session */ }
  const a = llegeix();
  aplica(a);
  for (const f of oients) f(a, canvis);
  return a;
}

export function escolta(fn) { oients.add(fn); return () => oients.delete(fn); }

/** Settings → <html data-*>, before the first paint (called from app.js at import time). */
export function aplica(a = llegeix()) {
  const h = document.documentElement;
  const fosc = a.tema === "fosc" || (a.tema === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
  h.dataset.tema = fosc ? "fosc" : "clar";
  h.dataset.mida = String(a.midaText);
  const reduit = a.moviment === "redueix" || (a.moviment === "auto" && matchMedia("(prefers-reduced-motion: reduce)").matches);
  h.dataset.moviment = reduit ? "redueix" : "ple";
  h.dataset.personatge = a.personatge ? "visible" : "amagat";
  h.dataset.celebracions = a.celebracions ? "si" : "no";
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", fosc ? "#151933" : "#FCF6E8");
}
matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => aplica());

export const esFosc = () => document.documentElement.dataset.tema === "fosc";
export const movimentReduit = () => document.documentElement.dataset.moviment === "redueix";
export const ambPersonatge = () => document.documentElement.dataset.personatge !== "amagat";
export const ambCelebracions = () => document.documentElement.dataset.celebracions !== "no";

/** Who is reading: the nickname and class code the progress endpoints key on (memory only on the server). */
export const qui = () => { const a = llegeix(); return { alumne: a.alumne || "anonim", classe: a.classe || "DEMO" }; };

/** Erase everything this app keeps on this phone (settings, stories, game state). */
export function esborraTot() {
  for (const k of Object.keys(localStorage)) if (k.startsWith(CLAU)) localStorage.removeItem(k);
  cau = null;
}

/** Small JSON stores of the app beside the settings (stories written, last page read…). */
export function magatzem(nom, defecte) {
  const k = `${CLAU}.${nom}`;
  return {
    llegeix() { try { return JSON.parse(localStorage.getItem(k)) ?? defecte; } catch { return defecte; } },
    desa(v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* full or private */ } },
  };
}
