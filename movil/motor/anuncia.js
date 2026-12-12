// One polite live region per page: what the character says, page turns, where an iris transition arrived.
let regio = null;

export function anuncia(text, { urgent = false } = {}) {
  if (!regio || !regio.isConnected) {
    regio = document.createElement("div");
    regio.className = "visualment-amagat";
    regio.setAttribute("aria-live", "polite");
    regio.setAttribute("aria-atomic", "true");
    document.body.append(regio);
  }
  regio.setAttribute("aria-live", urgent ? "assertive" : "polite");
  regio.textContent = "";
  // a new text node on the next frame is read even when the same sentence repeats
  requestAnimationFrame(() => { regio.textContent = text; });
}
