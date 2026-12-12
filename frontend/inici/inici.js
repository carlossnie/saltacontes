// Home (docs/disseny-app.md §4): the greeting and two paper doors, Llegir and Escriure. The boy stands in front of
// the open door; ← → (A D), a swipe or focusing a door makes him run to the other one (the door he leaves shuts, the
// one he reaches opens); ↑ Enter Space, a click or a tap make him go in, and the iris closes on the doorway.
// Coming back from a page through the iris, he steps out of the door he went in by.
import { muntaCapcalera } from "/static/comu/capcalera.js";
import { crearPersonatge } from "/static/comu/personatge.js";
import { arriba, nota, surt } from "/static/comu/transicio.js";
import { ajust, ambPersonatge, movimentReduit } from "/static/comu/ajustos.js";
import { triaSalutacio, llegeixVisita, desaVisita } from "/static/inici/salutacions.js";

const $ = (s, el = document) => el.querySelector(s);
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const PISTA = "saltacontes.pista-portes";

muntaCapcalera($(".capcalera"));

// ── greeting: chosen from the previous visit, then this visit is stored ──
const visita = llegeixVisita();
const salutacio = triaSalutacio(ajust("alumne"), new Date(), visita);
const h1 = $("#salutacio");
$(".crida", h1).textContent = salutacio.crida;
$(".resta", h1).textContent = salutacio.resta;
$(".resta", h1).hidden = !salutacio.resta;
h1.classList.toggle("llarg", salutacio.crida.length > 22);
desaVisita({ ultima: Date.now(), salutacio: salutacio.clau });

// ── the doors and where the boy stands ──
const escena = $("#escena");
const actor = $("#actor");
const portes = { llegir: $("#porta-llegir"), escriure: $("#porta-escriure") };
const altra = (nom) => (nom === "llegir" ? "escriure" : "llegir");

/** Positions inside .actor (x from the left, y up from the bottom) and on screen, for one door. */
function lloc(nom) {
  const a = actor.getBoundingClientRect();
  const m = $(".marc", portes[nom]).getBoundingClientRect();
  const b = $(".buit", portes[nom]).getBoundingClientRect();
  const cx = m.left + m.width / 2;
  return {
    x: cx - a.left,
    y: a.bottom - m.bottom - m.height * 0.025, // a step in front of the door
    mida: Math.round(m.height * 0.6),
    dins: { x: b.left + b.width / 2 - a.left, y: a.bottom - (b.top + b.height * 0.52) },
    pantalla: { x: b.left + b.width / 2, y: b.top + b.height * 0.55 },
  };
}

const obre = (nom, quieta = false) => { portes[nom].dataset.estat = quieta ? "quieta" : "oberta"; };
const tanca = (nom) => {
  const d = portes[nom].dataset;
  if (d.estat === "oberta" || d.estat === "quieta") d.estat = "tancant";
};

// where he starts: the door of the page we came back from, else Llegir
const n = nota();
const de = document.referrer ? new URL(document.referrer, location.href).pathname : "";
let actual = de.includes("/escriure/") ? "escriure" : de.includes("/llegir/") ? "llegir" : n && visita?.porta in portes ? visita.porta : "llegir";
portes[actual].dataset.estat = "quieta";
portes[altra(actual)].dataset.estat = "tancada";
desaVisita({ porta: actual });

const inici = lloc(actual);
const p = crearPersonatge(actor, { mida: inici.mida, x: inici.x, y: inici.y, mirant: "front" });

// ── moving between doors ──
let token = 0;
let viatge = Promise.resolve();
let entrant = false;
const quiet = () => movimentReduit() || !ambPersonatge();

/** Run to a door. Newer choices replace older ones still waiting, so mashing the arrows ends at the last door. */
function vesA(nom) {
  if (entrant || nom === actual) return viatge;
  const abans = actual;
  actual = nom;
  const t = ++token;
  tanca(abans);
  desaVisita({ porta: nom });
  viatge = viatge.then(async () => {
    if (t !== token) return;
    const l = lloc(nom);
    if (quiet()) obre(nom);
    else { // the door opens as he skids in: follow his run, not a clock (the animation speed setting slows him)
      const dist = Math.abs(l.x - p.x);
      const vigila = () => {
        if (t !== token) return;
        if (Math.abs(l.x - p.x) < dist * 0.32) obre(nom);
        else requestAnimationFrame(vigila);
      };
      requestAnimationFrame(vigila);
    }
    await p.corre(l.x);
    if (t !== token) return;
    obre(nom);
    p.gira("front");
  });
  return viatge;
}

/** Go in: run there if needed, dive into the doorway, close the iris on it. */
async function entra(nom) {
  if (entrant) return;
  vesA(nom);
  entrant = true;
  amagaPista();
  await viatge;
  const l = lloc(nom);
  desaVisita({ porta: nom });
  p.entra({ x: l.dins.x, y: l.dins.y });
  await espera(quiet() ? 40 : 300);
  surt(portes[nom].href, { x: l.pantalla.x, y: l.pantalla.y, personatge: p.estat() });
}

for (const [nom, a] of Object.entries(portes)) {
  a.addEventListener("focus", () => vesA(nom));
  a.addEventListener("click", (e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return; // new tab: the browser's
    e.preventDefault();
    if (Date.now() - darrerLliscament < 450) return;
    entra(nom);
  });
  a.addEventListener("dragstart", (e) => e.preventDefault());
}

document.addEventListener("keydown", (e) => {
  if (entrant || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
  const t = e.target;
  if (t.closest?.(".capcalera, input, textarea, select, [contenteditable], dialog")) return;
  const k = e.key;
  if (k === "ArrowLeft" || k === "a" || k === "A" || k === "ArrowRight" || k === "d" || k === "D") {
    e.preventDefault();
    const nom = k === "ArrowLeft" || k === "a" || k === "A" ? "llegir" : "escriure";
    portes[nom].focus({ preventScroll: true });
    vesA(nom);
    amagaPista();
  } else if (k === "ArrowUp" || k === "Enter" || k === " ") {
    const sobrePorta = t.closest?.(".porta");
    if (!sobrePorta && t !== document.body && t !== h1) return;
    e.preventDefault();
    entra(sobrePorta ? sobrePorta.dataset.porta : actual);
  }
});

// horizontal swipe on touch: the run goes the way the finger goes
let inici_ = null;
let darrerLliscament = 0;
escena.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse") inici_ = { x: e.clientX, y: e.clientY }; });
escena.addEventListener("pointercancel", () => { inici_ = null; });
escena.addEventListener("pointerup", (e) => {
  if (!inici_) return;
  const dx = e.clientX - inici_.x, dy = e.clientY - inici_.y;
  inici_ = null;
  if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.4) {
    darrerLliscament = Date.now();
    vesA(dx > 0 ? "escriure" : "llegir");
  }
});

// ── the key hint: keyboards only, until the first time the keys are used ──
const pista = $("#pista-tecles");
let vist = false;
try { vist = localStorage.getItem(PISTA) === "1"; } catch { /* private mode */ }
if (!vist && !matchMedia("(hover: none), (pointer: coarse)").matches) pista.hidden = false;
function amagaPista() {
  try { localStorage.setItem(PISTA, "1"); } catch { /* private mode */ }
  if (pista.hidden || pista.classList.contains("marxa")) return;
  pista.classList.add("marxa");
  setTimeout(() => { pista.hidden = true; }, 380);
}

// ── layout changes: keep him on his floor line at the right size ──
new ResizeObserver(() => {
  const l = lloc(actual);
  p.y = l.y;
  if (!entrant) p.x = l.x;
  p.mesura(l.mida);
}).observe(actor);

// ── arrival: the iris opens from the doorway and, back from a page, he steps out of it ──
const buit = $(".buit", portes[actual]);
if (n && !quiet()) {
  p.posa({ x: inici.dins.x, y: inici.dins.y, escala: 0.15, opacitat: 0 });
  const iris = arriba(buit);
  await espera(200);
  const l = lloc(actual);
  p.surt({ x: l.dins.x, y: l.dins.y }, { x: l.x, y: l.y });
  await iris;
} else {
  arriba(n ? buit : null);
}

// back with the browser's back button (bfcache): he comes out again
addEventListener("pageshow", (e) => {
  if (!e.persisted) return;
  entrant = false;
  const l = lloc(actual);
  p.surt({ x: l.dins.x, y: l.dins.y }, { x: l.x, y: l.y });
});
