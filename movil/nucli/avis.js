// A visible message at the bottom of the screen. Every failure the child or the adult must know about is shown here,
// never only spoken: when the voice is the broken part, a spoken error is silence.
let caixa = null;
let temps = 0;
const vistos = new Map();

/** Show `text` for a few seconds. `cada` (ms): do not repeat the same text sooner than that. */
export function avisa(text, { cada = 0, ms = 4500 } = {}) {
  if (!text) return;
  const ara = Date.now();
  if (cada && ara - (vistos.get(text) || 0) < cada) return;
  vistos.set(text, ara);
  if (!caixa) {
    caixa = document.createElement("div");
    caixa.className = "avis-flotant";
    caixa.setAttribute("role", "status");
    caixa.setAttribute("aria-live", "polite");
    // in the top layer (over an open sheet) where the browser can; a plain fixed box otherwise
    if ("popover" in HTMLElement.prototype) caixa.popover = "manual";
  }
  if (!caixa.isConnected) document.body.append(caixa);
  caixa.textContent = text;
  try { caixa.hidePopover?.(); caixa.showPopover?.(); } catch { /* not a popover */ }
  caixa.classList.add("vist");
  clearTimeout(temps);
  temps = setTimeout(amaga, ms);
}

function amaga() {
  if (!caixa) return;
  caixa.classList.remove("vist");
  try { caixa.hidePopover?.(); } catch { /* not a popover */ }
}

/** What is showing now (tests). */
export const avisActual = () => (caixa?.classList.contains("vist") ? caixa.textContent : "");
