// Page-to-page transition: an iris (circle) closes on the point the child chose, the screen goes to night (--nit,
// also in dark mode), the next page opens the iris from where its book or title appears. docs/disseny-app.md §3.
//
// Works everywhere: a clip/mask overlay plus a note in sessionStorage. Where cross-document View Transitions exist
// (@view-transition in paper.css) the browser also cross-fades the root, which hides the gap between documents.
// tema.js (head) puts html.iris-arriba before the first paint, so a page never flashes before its iris opens.
// Reduced motion or the manual setting: a 180 ms fade to night and back.
import { movimentReduit } from "./ajustos.js";
import { anuncia } from "./anuncia.js";

const CLAU = "saltacontes.transicio";
const VIDA = 6000;

function capa() {
  let c = document.querySelector(".iris");
  if (!c) {
    c = document.createElement("div");
    c.className = "iris";
    c.setAttribute("aria-hidden", "true");
    document.body.append(c);
  }
  return c;
}

const radiMax = (x, y) => Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y)) + 24;

function anima(c, de, a, ms, corba) {
  return new Promise((fet) => {
    const t0 = performance.now();
    const pas = (ara) => {
      const u = Math.min(1, (ara - t0) / ms);
      c.style.setProperty("--ir", `${Math.max(0, de + (a - de) * corba(u))}px`);
      if (u < 1) requestAnimationFrame(pas); else fet();
    };
    requestAnimationFrame(pas);
  });
}

// anticipation: the circle first swells a little, then shuts fast (slow in, fast out)
const tanca = (u) => (u < 0.18 ? -0.06 * Math.sin((u / 0.18) * Math.PI) : ((u - 0.18) / 0.82) ** 2.2);
// opening with a small overshoot past the screen edge, then settles
const obre = (u) => 1 - (1 - u) ** 3 + Math.sin(u * Math.PI) * 0.04;

function punt(p) {
  if (!p) return { x: innerWidth / 2, y: innerHeight / 2 };
  if (p instanceof Element) {
    const r = p.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }
  return { x: p.x ?? innerWidth / 2, y: p.y ?? innerHeight / 2 };
}

let enCurs = false;

/** Leave the page: close the iris on `x, y` (px or an element) and go to `url`. `personatge` keeps his pose. */
export async function surt(url, { x, y, element, personatge } = {}) {
  if (enCurs) return;
  enCurs = true;
  const p = punt(element || (x != null ? { x, y } : null));
  try {
    sessionStorage.setItem(CLAU, JSON.stringify({ x: p.x / innerWidth, y: p.y / innerHeight, personatge, t: Date.now() }));
  } catch { /* private mode: the page just opens without the iris */ }
  const c = capa();
  c.style.setProperty("--ix", `${p.x}px`);
  c.style.setProperty("--iy", `${p.y}px`);
  if (movimentReduit()) {
    c.classList.add("fosa");
    void c.offsetWidth;
    c.classList.add("plena");
    await new Promise((r) => setTimeout(r, 190));
  } else {
    const r0 = radiMax(p.x, p.y);
    c.style.setProperty("--ir", `${r0}px`);
    c.classList.add("activa");
    await anima(c, r0, 0, 420, tanca);
  }
  location.href = url;
  // bfcache: coming back with the browser's back button must not show a black page
  addEventListener("pageshow", (e) => { if (e.persisted) { c.remove(); enCurs = false; } }, { once: true });
}

/** On arrival: read the note left by `surt` (or null). */
export function nota() {
  try {
    const n = JSON.parse(sessionStorage.getItem(CLAU) || "null");
    if (!n || Date.now() - n.t > VIDA) return null;
    return n;
  } catch { return null; }
}

/**
 * Open the iris from `origen` (element or {x, y}); focus the page's h1 and announce the title.
 * Safe to call on every page: without a fresh note it only removes the night cover.
 */
export async function arriba(origen, { titol } = {}) {
  const n = nota();
  sessionStorage.removeItem(CLAU);
  const html = document.documentElement;
  const h1 = document.querySelector("h1");
  const enfoca = () => {
    if (!h1) return;
    if (!h1.hasAttribute("tabindex")) h1.setAttribute("tabindex", "-1");
    h1.focus({ preventScroll: true });
    anuncia(titol || h1.textContent.trim());
  };
  if (!n) { html.classList.remove("iris-arriba"); return null; }
  const c = capa();
  const p = punt(origen);
  c.style.setProperty("--ix", `${p.x}px`);
  c.style.setProperty("--iy", `${p.y}px`);
  if (movimentReduit()) {
    c.classList.add("fosa", "plena");
    html.classList.remove("iris-arriba");
    void c.offsetWidth;
    c.classList.remove("plena");
    await new Promise((r) => setTimeout(r, 200));
  } else {
    c.style.setProperty("--ir", "0px");
    c.classList.add("activa");
    html.classList.remove("iris-arriba");
    await anima(c, 0, radiMax(p.x, p.y), 520, obre);
  }
  c.remove();
  enfoca();
  return n;
}

/** Make every `a[data-iris]` leave with the iris from where it was clicked. */
export function enllacos(arrel = document) {
  arrel.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-iris]");
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    const r = a.getBoundingClientRect();
    const x = e.clientX || r.left + r.width / 2, y = e.clientY || r.top + r.height / 2;
    surt(a.href, { x, y });
  });
}
