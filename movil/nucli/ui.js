// Small UI pieces every screen shares: an element builder, icons, the top bar, the bottom sheet and the spoken guide.
import { digues } from "./api.js";
import { ajust } from "./ajustos.js";

/** h("button.boto.principal", { onclick, "aria-label": … }, child, "text", …) — text always through textContent. */
export function h(sel, props, ...fills) {
  const [tag, ...classes] = sel.split(".");
  const el = document.createElement(tag || "div");
  if (classes.length) el.className = classes.join(" ");
  if (props && (typeof props !== "object" || props instanceof Node || Array.isArray(props))) { fills.unshift(props); props = null; }
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (k === "style") el.style.cssText = v;
    else if (k in el && k !== "list") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const f of fills.flat()) if (f != null && f !== false) el.append(f instanceof Node ? f : document.createTextNode(String(f)));
  return el;
}

// icons: fixed markup (no data inside), thick round strokes that read at any size
const P = (d, extra = "") => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"${extra}>${d}</svg>`;
const ICONES = {
  casa: P('<path d="M3.5 11 12 4l8.5 7"/><path d="M5.5 9.5V20h5v-5.5h3V20h5V9.5"/>'),
  enrere: P('<path d="M15 5l-7 7 7 7"/>'),
  endavant: P('<path d="M9 5l7 7-7 7"/>'),
  micro: P('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>'),
  atura: P('<rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor"/>'),
  altaveu: P('<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z" fill="currentColor"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/>'),
  ajustos: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" fill-rule="evenodd" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round" d="M9.32 4.89L9.38 2.14A10.2 10.2 0 0 1 14.62 2.14L14.68 4.89A7.6 7.6 0 0 1 15.14 5.08L17.12 3.18A10.2 10.2 0 0 1 20.82 6.88L18.92 8.86A7.6 7.6 0 0 1 19.11 9.32L21.86 9.38A10.2 10.2 0 0 1 21.86 14.62L19.11 14.68A7.6 7.6 0 0 1 18.92 15.14L20.82 17.12A10.2 10.2 0 0 1 17.12 20.82L15.14 18.92A7.6 7.6 0 0 1 14.68 19.11L14.62 21.86A10.2 10.2 0 0 1 9.38 21.86L9.32 19.11A7.6 7.6 0 0 1 8.86 18.92L6.88 20.82A10.2 10.2 0 0 1 3.18 17.12L5.08 15.14A7.6 7.6 0 0 1 4.89 14.68L2.14 14.62A10.2 10.2 0 0 1 2.14 9.38L4.89 9.32A7.6 7.6 0 0 1 5.08 8.86L3.18 6.88A10.2 10.2 0 0 1 6.88 3.18L8.86 5.08A7.6 7.6 0 0 1 9.32 4.89ZM12 8.6a3.4 3.4 0 1 0 0 6.8a3.4 3.4 0 1 0 0-6.8Z"/></svg>',
  camera: P('<path d="M4 8h3l1.6-2.5h6.8L17 8h3v11H4z"/><circle cx="12" cy="13.2" r="3.6"/>'),
  llapis: P('<path d="M4 20l1-4.5L16 4.5l3.5 3.5-11 11z"/><path d="M13.5 7l3.5 3.5"/>'),
  estrella: P('<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.8z" fill="currentColor"/>'),
  mes: P('<path d="M12 5v14M5 12h14"/>'),
  cerca: P('<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/>'),
  tanca: P('<path d="M6 6l12 12M18 6 6 18"/>'),
  repeteix: P('<path d="M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3"/><path d="M18 3v4h-4M6 21v-4h4"/>'),
  moure: P('<path d="M5 19c2-6 5-9 9-10M14 9l-1-4 4 1.5M14 9l4 1"/><circle cx="6" cy="18" r="2.2" fill="currentColor"/>'),
  ok: P('<path d="M5 12.5l4.5 4.5L19 7.5"/>'),
  llibre: P('<path d="M12 6.5C9.5 4.5 6.5 4.3 3.5 5v13.5c3-.7 6-.5 8.5 1.5 2.5-2 5.5-2.2 8.5-1.5V5c-3-.7-6-.5-8.5 1.5zM12 6.5V20"/>'),
};
export function icona(nom) {
  const t = document.createElement("template");
  t.innerHTML = ICONES[nom] || "";
  return t.content.firstChild;
}

/** Round icon button with a spoken name for screen readers. */
export const rodo = (nom, etiqueta, onclick, cls = "") => h(`button.rodo${cls ? "." + cls : ""}`, { type: "button", "aria-label": etiqueta, title: etiqueta, onclick }, icona(nom));

/** The top bar: home (or back) on the left, the title, optional buttons on the right. */
export function barra(titol, { enrere = "#/", dreta = [] } = {}) {
  const casa = enrere === "#/";
  return h("header.barra",
    rodo(casa ? "casa" : "enrere", casa ? "Inici" : "Enrere", () => vesA(enrere)),
    h("h1", titol),
    dreta.length ? h("div.dreta", dreta) : null);
}

export const vesA = (ruta) => { if (location.hash !== ruta) location.hash = ruta; else dispatchEvent(new HashChangeEvent("hashchange")); };

/** A bottom sheet (<dialog>). Returns { dialog, dins, obre(), tanca() }; closes on backdrop tap. */
export function full(...contingut) {
  const dins = h("div.dins", { tabindex: "-1", autofocus: true }, h("div.nansa", { "aria-hidden": "true" }), ...contingut);
  const dialog = h("dialog.full", dins);
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener("close", () => setTimeout(() => dialog.remove(), 300));
  document.body.append(dialog);
  return { dialog, dins, obre: () => dialog.showModal(), tanca: () => dialog.close() };
}

/** The spoken guide: the boy reads a screen's instruction aloud for children who cannot read yet. */
let darrera = "";
export function guia(text) {
  if (!ajust("guia") || !text || text === darrera) return;
  darrera = text;
  digues(text);
}
export const oblidaGuia = () => { darrera = ""; };

/** Light haptic tick where the phone supports it. */
export const vibra = (ms = 12) => { try { navigator.vibrate?.(ms); } catch { /* not allowed */ } };

/** Load an <img> lazily with its box reserved (no layout jump). */
export function imatge(src, alt = "", { ample = 400, alt: alcada = 400, ansios = false } = {}) {
  return h("img", { src, alt, width: ample, height: alcada, loading: ansios ? "eager" : "lazy", decoding: "async" });
}
