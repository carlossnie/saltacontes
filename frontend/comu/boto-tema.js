// Sun/moon button next to the home-language picker: switches the look between light and dark at once.
// It writes the same `tema` setting as Configuració > Com es veu (comu/ajustos.js), so both stay in step;
// the icon shows what you get by pressing it (a moon on a light page, a sun on a dark one).
import { desa, escolta, esFosc } from "./ajustos.js";
import { anuncia } from "./anuncia.js";

const NS = "http://www.w3.org/2000/svg";
const SOL = ["M12 7.5 a4.5 4.5 0 1 0 0.01 0 Z", "M12 2.5 V4.5", "M12 19.5 V21.5", "M2.5 12 H4.5", "M19.5 12 H21.5",
  "M5.3 5.3 L6.7 6.7", "M17.3 17.3 L18.7 18.7", "M5.3 18.7 L6.7 17.3", "M17.3 6.7 L18.7 5.3"];
const LLUNA = ["M20 14.5 A8.5 8.5 0 1 1 9.5 4 A6.8 6.8 0 0 0 20 14.5 Z", "M17 3.5 v2.4 M15.8 4.7 h2.4"];

function icona(trossos) {
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("width", "24");
  s.setAttribute("height", "24");
  for (const d of trossos) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", d);
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", "currentColor");
    p.setAttribute("stroke-width", "2.1");
    p.setAttribute("stroke-linecap", "round");
    p.setAttribute("stroke-linejoin", "round");
    s.append(p);
  }
  return s;
}

/** A `<button>` that toggles light/dark. `classe` defaults to the paper header's bare icon button. */
export function botoTema(classe = "boto-icona boto-tema") {
  const boto = document.createElement("button");
  boto.type = "button";
  boto.className = classe;
  const pinta = () => {
    const fosc = esFosc();
    boto.replaceChildren(icona(fosc ? SOL : LLUNA));
    boto.setAttribute("aria-label", fosc ? "Posa el mode clar" : "Posa el mode fosc");
    boto.title = boto.getAttribute("aria-label");
    boto.setAttribute("aria-pressed", String(fosc));
  };
  boto.addEventListener("click", () => {
    const fosc = !esFosc();
    desa("tema", fosc ? "fosc" : "clar");
    pinta();
    boto.classList.remove("gira");
    void boto.offsetWidth; // restart the little spin
    boto.classList.add("gira");
    anuncia(fosc ? "Mode fosc" : "Mode clar");
  });
  pinta();
  escolta(() => pinta());
  matchMedia?.("(prefers-color-scheme: dark)").addEventListener?.("change", () => setTimeout(pinta));
  return boto;
}
