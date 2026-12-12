// Touch help for children of 3 to 9 who cannot read every button yet (loaded by comu/tema.js on every paper page):
// - hold a button or link with a finger (~0.6 s) and the app says what it does (Matxa voice, big label near the
//   finger), without pressing it;
// - a second tap on the same control within 0.4 s is ignored (small fingers double-tap and send things twice);
// - `html.tactil` while a finger is in use (comu/tactil.css: no stuck hover, a clear press).
// Hold-to-talk buttons (`.mantenir`, comu/micro.js), text fields and the stage keep their own gestures.

const MANTENIR_MS = 600;
const MOVIMENT_PX = 12;
const DOBLE_MS = 400;
const CONTROLS = "button, a[href], [role='button'], [role='tab'], [role='option'], [role='link'], summary";
const EXCLOSOS = ".mantenir, [data-sense-escolta], input, textarea, select, [contenteditable], .escenari";

const arrel = document.documentElement;
let premut = null; // { el, x, y, timer }
let silenciaFins = 0; // the click that ends a hold-to-hear does not press the control
let darrer = { el: null, t: 0 };
let bombolla = null;

function nom(el) {
  const t = el.getAttribute("aria-label") || el.getAttribute("title") || el.innerText || el.textContent || "";
  return t.replace(/\s+/g, " ").trim().slice(0, 120);
}

function control(e) {
  const el = e.target instanceof Element ? e.target.closest(CONTROLS) : null;
  return el && !el.closest(EXCLOSOS) ? el : null;
}

function amaga() {
  bombolla?.remove();
  bombolla = null;
  document.querySelectorAll(".tactil-escoltant").forEach((x) => x.classList.remove("tactil-escoltant"));
}

async function diu(el, x, y) {
  const text = nom(el);
  if (!text) return;
  amaga();
  el.classList.add("tactil-escoltant");
  bombolla = document.createElement("div");
  bombolla.className = "tactil-diu";
  bombolla.setAttribute("role", "status");
  bombolla.textContent = text;
  bombolla.style.left = `${Math.min(Math.max(x, 120), innerWidth - 120)}px`;
  bombolla.style.top = `${Math.max(y, 90)}px`;
  document.body.append(bombolla);
  navigator.vibrate?.(15);
  setTimeout(amaga, 2600);
  try {
    const { digues } = await import("./api.js");
    await digues(text);
  } catch { /* no voice: the big label is still there */ }
}

function cancella() {
  if (premut) clearTimeout(premut.timer);
  premut = null;
}

document.addEventListener("pointerdown", (e) => {
  arrel.classList.toggle("tactil", e.pointerType !== "mouse");
  cancella();
  if (e.pointerType === "mouse" || !e.isPrimary) return;
  const el = control(e);
  if (!el) return;
  premut = { el, x: e.clientX, y: e.clientY, timer: setTimeout(() => {
    silenciaFins = performance.now() + 900;
    diu(el, premut?.x ?? e.clientX, premut?.y ?? e.clientY);
    premut = null;
  }, MANTENIR_MS) };
}, { passive: true, capture: true });

document.addEventListener("pointermove", (e) => {
  if (premut && Math.hypot(e.clientX - premut.x, e.clientY - premut.y) > MOVIMENT_PX) cancella();
}, { passive: true, capture: true });
for (const ev of ["pointerup", "pointercancel", "scroll"]) document.addEventListener(ev, cancella, { passive: true, capture: true });

// Long press on touch opens the browser's menu: not on controls a child may hold to hear them.
document.addEventListener("contextmenu", (e) => {
  if (arrel.classList.contains("tactil") && control(e)) e.preventDefault();
}, { capture: true });

document.addEventListener("click", (e) => {
  const el = control(e);
  if (!el) return;
  const ara = performance.now();
  if (ara < silenciaFins) { // the finger was held to hear the name: do not press
    silenciaFins = 0;
    e.preventDefault();
    e.stopImmediatePropagation();
    return;
  }
  if (arrel.classList.contains("tactil") && e.detail !== 0 && darrer.el === el && ara - darrer.t < DOBLE_MS) {
    e.preventDefault(); // an accidental double tap: the first tap already did it
    e.stopImmediatePropagation();
    return;
  }
  darrer = { el, t: ara };
}, { capture: true });
