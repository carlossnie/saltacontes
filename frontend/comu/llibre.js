// The open book of the paper pages (docs/disseny-app.md §4, reader and writer): two pages on a hardcover with a spine
// shadow and visible page thickness, a closed cover that opens with a 3D turn, page turns with a curling leaf, ←/→ keys,
// swipe and the two lower page corners as the turn buttons (#458: no bar under the book; lower-left goes back,
// lower-right goes forward, mirrored in RTL). One page (left content over right content) on a phone in portrait. The component knows nothing about reading or writing: the page fills
// `paginaEsquerra` / `paginaDreta` and decides what a turn does.
//
//   import { muntaLlibre } from "/static/comu/llibre.js";
//   const llibre = muntaLlibre(el, {
//     portada: { src, titol, autor },   // the closed cover (null: the book starts open)
//     etiqueta: "El drac petit",        // accessible name of the book
//     onPassa: (dir) => { … },          // the child asked to turn (+1 next, -1 previous): corners, keys, swipe
//     onBloquejat: (dir) => { … },      // optional: a turn the page forbids was asked; the corner stays visible
//                                       // (aria-disabled) so the page can say why instead of doing nothing
//     onMida: (geo) => { … },           // after every layout: { cos, esquerra, dreta, portada, nav } DOMRects, unaPagina
//   });
//   llibre.paginaEsquerra / llibre.paginaDreta   // content slots (the scene, the text or the notebook sheet)
//   llibre.centre                                // a slot in the book's top outer corner (options, «He acabat»…)
//   await llibre.creixDes(rect)                  // closed book grows from a viewport rect (the library's cover)
//   await llibre.obre()                          // the cover turns open (with a slight bend); resolves when open
//   await llibre.passa(dir, canvia)              // a leaf turns; `canvia()` (may be async) swaps the content first
//   llibre.permet({ enrere, endavant, bloquejat }) // which turns are allowed; bloquejat keeps forward tappable to explain
//   llibre.fletxes.{enrere, endavant}            // the corner buttons (button.passa.cantonada)
//   llibre.progres(0…1)                          // page stacks thickness + the ribbon
//   llibre.geometria(), llibre.unaPagina(), llibre.obert(), llibre.destrueix()
//
// Motion: the leaf is cut into vertical strips nested in 3D, so it really curls (the free edge leads when lifted and
// trails as it falls) and lands with a small overshoot; the ribbon swings after it (follow-through). One rAF loop per
// turn, transforms only. Reduced motion (html[data-moviment="redueix"]): a 180 ms cross-fade, the cover simply opens.

import { ajust, escolta } from "./ajustos.js";

const reduit = () => document.documentElement.dataset.moviment === "redueix";
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const nou = (tag, cls, pare) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  pare?.append(e);
  return e;
};
const SVGNS = "http://www.w3.org/2000/svg";

export const LLENGUES_RTL = new Set(["ar", "ur"]);

/** Whether the book's turn controls should be mirrored for RTL (Arabic/Urdu profiles or explicit direction). */
export function esDireccioRtl({ llengua = "", direccio = "auto", cssDir = "ltr" } = {}) {
  if (direccio === "rtl") return true;
  if (direccio === "ltr") return false;
  const codi = String(llengua || "").trim().toLowerCase().split("-")[0];
  return LLENGUES_RTL.has(codi) || cssDir === "rtl";
}

/** Consistent corner classes and physical arrow shortcuts for previous (-1) and next (+1). */
export function controlsDireccio(rtl) {
  const r = Boolean(rtl);
  return {
    rtl: r,
    enrere: {
      cantonada: r ? "cantonada-dreta" : "cantonada-esquerra",
      tecla: r ? "ArrowRight" : "ArrowLeft",
    },
    endavant: {
      cantonada: r ? "cantonada-esquerra" : "cantonada-dreta",
      tecla: r ? "ArrowLeft" : "ArrowRight",
    },
  };
}

/** Map a physical arrow key to a logical turn direction (+1 next, -1 previous, 0 ignore). */
export function dirTecla(key, rtl) {
  if (key !== "ArrowLeft" && key !== "ArrowRight") return 0;
  const cap = key === "ArrowLeft" ? -1 : 1;
  return rtl ? -cap : cap;
}

/** Map a horizontal touch/pen swipe to a logical turn direction (+1 next, -1 previous, 0 ignore). */
export function dirLliscada(dx, dy, dtMs, rtl) {
  if (!(dtMs < 900) || Math.abs(dx) <= 56 || Math.abs(dx) <= Math.abs(dy) * 1.6) return 0;
  return (dx < 0 ? 1 : -1) * (rtl ? -1 : 1);
}

/** A static copy of a page for the turning leaf: no ids, not focusable, form values kept. */
function instantania(el) {
  const c = el.cloneNode(true);
  const originals = el.querySelectorAll("textarea, input");
  c.querySelectorAll("textarea, input").forEach((x, k) => {
    const o = originals[k];
    if (!o) return;
    if (x.tagName === "TEXTAREA") x.textContent = o.value;
    else x.setAttribute("value", o.value);
  });
  c.removeAttribute("id");
  for (const x of c.querySelectorAll("[id]")) x.removeAttribute("id");
  for (const x of c.querySelectorAll("[aria-live]")) x.removeAttribute("aria-live");
  return c;
}

// page-turn timing: slow lift, fast middle, lands past flat and settles (overshoot), all in ~0.8 s
const angleGir = (u) => {
  const s = u < 0.5 ? 2 * u * u : 1 - (-2 * u + 2) ** 2 / 2;
  const sobre = u > 0.62 ? Math.sin(Math.PI * clamp((u - 0.62) / 0.38, 0, 1)) * 5 : 0;
  return 180 * s + sobre;
};
// curl: the free edge leads while the hand lifts it, then trails while the sheet falls
const corbaGir = (u) => Math.sin(2 * Math.PI * u) * (1 - 0.35 * u);

/**
 * A turning leaf over `rect` (px inside the book body), hinged on `frontissa` ("esquerra" | "dreta").
 * `davant`/`darrere` are elements copied into every strip (the back is what the leaf shows once it has landed).
 */
function fulla(pare, { rect, frontissa, davant, darrere, n, classe = "" }) {
  const { x, y, w, h } = rect;
  const sw = w / n;
  const arrel = nou("div", `fulla ${classe}`, pare);
  arrel.setAttribute("aria-hidden", "true");
  arrel.inert = true;
  Object.assign(arrel.style, { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` });
  const tires = [];
  let cont = arrel;
  for (let k = 0; k < n; k++) {
    const t = nou("div", `tira ${frontissa}`, cont);
    Object.assign(t.style, { width: `${sw}px`, height: `${h}px` });
    if (k === 0) t.style[frontissa === "esquerra" ? "left" : "right"] = "0px";
    const cara = (quina, contingut, offset) => {
      const c = nou("div", `cara ${quina}`, t);
      const dins = nou("div", "dins", c);
      Object.assign(dins.style, { width: `${w}px`, height: `${h}px`, left: `${-offset}px` });
      if (contingut) dins.append(contingut.cloneNode(true));
      return { c, llum: nou("div", "llum", c) };
    };
    // front: strip k counted from the hinge; back: the same strip seen from the other side, mirrored
    const kd = frontissa === "esquerra" ? k : n - 1 - k;
    const kr = frontissa === "esquerra" ? n - 1 - k : k;
    const f = cara("davant", davant, kd * sw);
    const b = cara("darrere", darrere, kr * sw);
    tires.push({ t, f, b });
    cont = t;
  }
  // a = base angle (0…180), c = extra curl in degrees spread over the strips. Each strip is flat, so its light is a
  // gradient between the angles of its two joints: the leaf reads as one smooth curved sheet.
  const posa = (a, c) => {
    const sgn = frontissa === "esquerra" ? -1 : 1;
    const angles = tires.map((_, k) => (k === 0 ? a : c * (k / (n - 1 || 1)) * (2 / n)));
    const totals = [];
    angles.reduce((acc, x, k) => (totals[k] = acc + x), 0);
    const junta = (k) => (k <= 0 ? totals[0] : k >= n ? totals[n - 1] : (totals[k - 1] + totals[k]) / 2);
    const fosc = (t, cara) => (clamp(cara > 0 ? 1 - Math.cos((t * Math.PI) / 180) : 1 + Math.cos((t * Math.PI) / 180), 0, 1.6) * 0.3).toFixed(3);
    // gradients run from the hinge outwards in screen space; the back face is mirrored
    const cap = frontissa === "esquerra" ? 90 : 270;
    tires.forEach(({ t, f, b }, k) => {
      t.style.transform = `rotateY(${(sgn * angles[k]).toFixed(2)}deg)`;
      const t0 = junta(k), t1 = junta(k + 1);
      f.llum.style.background = `linear-gradient(${cap}deg, hsl(var(--ombra-color) / ${fosc(t0, 1)}), hsl(var(--ombra-color) / ${fosc(t1, 1)}))`;
      b.llum.style.background = `linear-gradient(${360 - cap}deg, hsl(var(--ombra-color) / ${fosc(t0, -1)}), hsl(var(--ombra-color) / ${fosc(t1, -1)}))`;
    });
  };
  posa(0, 0);
  return { arrel, posa };
}

export function muntaLlibre(el, { portada = null, etiqueta = "Llibre", onPassa = null, onBloquejat = null, onMida = null } = {}) {
  el.classList.add("llibre");
  el.replaceChildren();
  el.setAttribute("role", "region");
  el.setAttribute("aria-roledescription", "llibre");
  el.setAttribute("aria-label", etiqueta);

  const vol = nou("div", "llibre-vol", el);          // the FLIP wrapper (grows from the library's cover)
  const cos = nou("div", "llibre-cos", vol);          // the book body: boards, stacks, pages, spine
  nou("div", "tapa tapa-esquerra", cos);
  nou("div", "tapa tapa-dreta", cos);
  nou("div", "gruix gruix-esquerra", cos);
  nou("div", "gruix gruix-dreta", cos);
  const fullE = nou("div", "full full-esquerra", cos);
  const fullD = nou("div", "full full-dreta", cos);
  const paginaEsquerra = nou("div", "contingut", fullE);
  const paginaDreta = nou("div", "contingut", fullD);
  nou("div", "llom", cos).setAttribute("aria-hidden", "true");
  const ombraGir = nou("div", "ombra-gir", cos);
  ombraGir.setAttribute("aria-hidden", "true");
  const cinta = nou("div", "cinta", cos);
  cinta.setAttribute("aria-hidden", "true");
  // the turn buttons: the two lower page corners, over the pages, under the turning leaf
  const nav = nou("div", "llibre-nav", cos);
  const centre = nou("div", "llibre-centre", cos);
  const gir = nou("div", "escena-gir", cos);

  let tapa = null;
  if (portada) {
    tapa = nou("div", "portada-llibre", cos);
    tapa.setAttribute("role", "img");
    tapa.setAttribute("aria-label", `Portada: ${portada.titol || etiqueta}`);
    const marc = nou("div", "marc", tapa);
    if (portada.src) {
      const img = nou("img", "", marc);
      img.alt = "";
      img.decoding = "async";
      img.src = portada.src;
    }
    const t = nou("p", "titol-portada", tapa);
    t.textContent = portada.titol || "";
    if (portada.autor) {
      const a = nou("p", "autor-portada", tapa);
      a.textContent = portada.autor;
    }
  }
  cos.dataset.estat = portada ? "tancat" : "obert";

  // the corners: a curled page corner + a small chevron, always visible but quiet; a real <button> each
  const fletxa = (dir) => {
    const b = nou("button", `passa cantonada ${dir < 0 ? "enrere" : "endavant"}`, null);
    b.type = "button";
    b.setAttribute("aria-label", dir < 0 ? "Pàgina anterior" : "Pàgina següent");
    b.setAttribute("aria-keyshortcuts", dir < 0 ? "ArrowLeft" : "ArrowRight");
    const s = document.createElementNS(SVGNS, "svg");
    s.setAttribute("viewBox", "0 0 48 48");
    s.setAttribute("aria-hidden", "true");
    s.innerHTML = '<path class="plec-fletxa" d="M20 16 L28 24 L20 32" fill="none" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>';
    b.append(s);
    b.addEventListener("click", () => demana(dir));
    return b;
  };
  const enrere = fletxa(-1);
  const endavant = fletxa(1);
  nav.append(enrere, endavant);
  const esRtl = () => esDireccioRtl({
    llengua: ajust("llengua"),
    direccio: ajust("direccio"),
    cssDir: getComputedStyle(el).direction,
  });

  let permes = { enrere: false, endavant: false, bloquejat: Boolean(onBloquejat) };
  let ocupat = false;
  const explicaEndavant = () => Boolean(onBloquejat) && permes.bloquejat && !permes.endavant && !ocupat;
  const demana = (dir) => {
    if (ocupat || cos.dataset.estat !== "obert") return;
    if (dir < 0 ? !permes.enrere : !permes.endavant) {
      if (dir > 0 && explicaEndavant()) onBloquejat?.(dir);
      return;
    }
    onPassa?.(dir);
  };
  const pinta = () => {
    const obert = cos.dataset.estat === "obert";
    // RTL (Arabic, Urdu or explicit direction): forward is lower-left + ArrowLeft, previous is lower-right + ArrowRight
    const c = controlsDireccio(esRtl());
    el.dataset.rtl = c.rtl ? "1" : "0";
    enrere.classList.toggle("cantonada-esquerra", !c.rtl);
    enrere.classList.toggle("cantonada-dreta", c.rtl);
    endavant.classList.toggle("cantonada-dreta", !c.rtl);
    endavant.classList.toggle("cantonada-esquerra", c.rtl);
    enrere.setAttribute("aria-keyshortcuts", c.enrere.tecla);
    endavant.setAttribute("aria-keyshortcuts", c.endavant.tecla);
    for (const [b, ok] of [[enrere, permes.enrere], [endavant, permes.endavant]]) {
      // a forbidden forward turn the page can explain stays tappable (aria-disabled); otherwise the corner is off
      const explica = b === endavant && obert && explicaEndavant();
      b.disabled = !obert || (!ok && !explica);
      if (explica) b.setAttribute("aria-disabled", "true"); else b.removeAttribute("aria-disabled");
    }
  };
  const permet = (p) => { permes = { ...permes, ...p }; pinta(); };
  const deixaEscolta = escolta((_, canvis) => {
    if (!Object.keys(canvis).length || "llengua" in canvis || "direccio" in canvis) pinta();
  });
  const mo = new MutationObserver(() => pinta());
  mo.observe(el, { attributes: true, attributeFilter: ["dir"] });
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["dir", "data-direccio"] });

  // ←/→ when the child is not typing
  const tecla = (e) => {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const dir = dirTecla(e.key, esRtl());
    if (!dir) return;
    const t = e.target;
    if (t.isContentEditable || t.closest?.("input, textarea, select, [role=menu], [role=listbox], [role=slider], dialog")) return;
    e.preventDefault();
    demana(dir);
  };
  document.addEventListener("keydown", tecla);

  // swipe on the book (touch and pen): a clear horizontal drag turns the page
  let inici = null;
  cos.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse") return;
    inici = { x: e.clientX, y: e.clientY, t: performance.now() };
  });
  cos.addEventListener("pointerup", (e) => {
    if (!inici) return;
    const dx = e.clientX - inici.x, dy = e.clientY - inici.y;
    const dir = dirLliscada(dx, dy, performance.now() - inici.t, esRtl());
    inici = null;
    if (dir) demana(dir);
  });
  cos.addEventListener("pointercancel", () => { inici = null; });

  // tap the closed cover: open it now (alObrir(fn) lets the page run its own opening, e.g. the character's push)
  let obrint = null;
  const opcionsObre = {};
  tapa?.addEventListener("click", () => { if (cos.dataset.estat === "tancat") opcionsObre.peticio?.(); });

  // ── layout: the page gives the box, the book picks two pages (or one in portrait) that fit ──
  let una = false, pw = 0, ph = 0;
  const mida = () => {
    // #458: nothing under the book any more, the whole box is for the book
    const vora = Math.max(0, -cos.querySelector(".tapa-esquerra").offsetLeft); // the boards stick out of the pages
    const W = el.clientWidth - 2 * vora - 8;
    const H = el.clientHeight - 2 * vora - 8;
    if (!W || H <= 0) return;
    una = W < 600 && H > W * 0.9;
    if (una) {
      pw = W; ph = Math.min(H, W / 0.5);
    } else {
      const amp = W / 2;
      // a page between 0.66 and 0.95 wide per high; wider boxes keep the height, taller ones keep the width
      ph = Math.min(H, amp / 0.66);
      pw = Math.min(amp, ph * 0.95);
    }
    el.dataset.pagines = una ? "1" : "2";
    cos.style.setProperty("--pw", `${Math.floor(pw)}px`);
    cos.style.setProperty("--ph", `${Math.floor(ph)}px`);
    cos.style.width = `${Math.floor(una ? pw : pw * 2)}px`;
    cos.style.height = `${Math.floor(ph)}px`;
    pinta();
    onMida?.(geometria());
  };
  const geometria = () => ({
    cos: cos.getBoundingClientRect(),
    esquerra: fullE.getBoundingClientRect(),
    dreta: fullD.getBoundingClientRect(),
    portada: tapa?.getBoundingClientRect() ?? null,
    nav: nav.getBoundingClientRect(),
    unaPagina: una,
  });
  const ro = new ResizeObserver(() => mida());
  ro.observe(el);
  mida();

  const progres = (f) => {
    f = clamp(Number(f) || 0, 0, 1);
    cos.style.setProperty("--avancat", f.toFixed(3));
  };
  progres(0);

  // the ribbon swings after a turn (follow-through), the stacks shift
  const balanceja = (dir) => {
    if (reduit()) return;
    cinta.animate([{ transform: "rotate(0deg)" }, { transform: `rotate(${dir * -9}deg)` }, { transform: `rotate(${dir * 5}deg)` },
      { transform: `rotate(${dir * -2}deg)` }, { transform: "rotate(0deg)" }], { duration: 900, easing: "ease-out" });
  };

  // ── the animation loop of one turn ──
  const anima = (ms, cada) => new Promise((fet) => {
    const t0 = performance.now();
    const pas = (ara) => {
      const u = clamp((ara - t0) / ms, 0, 1);
      cada(u);
      if (u < 1) requestAnimationFrame(pas); else fet();
    };
    requestAnimationFrame(pas);
  });
  const rectLocal = (node) => {
    const c = cos.getBoundingClientRect(), r = node.getBoundingClientRect();
    const s = c.width / (cos.offsetWidth || 1) || 1; // the FLIP scale while growing
    return { x: (r.left - c.left) / s, y: (r.top - c.top) / s, w: r.width / s, h: r.height / s };
  };
  const tires = () => (cos.offsetWidth < 520 ? 4 : 6);

  /** Grow the closed book from a viewport rect (the cover the child chose in the library). */
  async function creixDes(rect) {
    if (!rect || !tapa || reduit()) return;
    const r = tapa.getBoundingClientRect();
    if (!r.width || !rect.width) return;
    const left = rect.left ?? rect.x, top = rect.top ?? rect.y;
    vol.style.transformOrigin = `${r.left - vol.getBoundingClientRect().left}px ${r.top - vol.getBoundingClientRect().top}px`;
    const sx = rect.width / r.width, sy = rect.height / r.height;
    const a = vol.animate([
      { transform: `translate(${left - r.left}px, ${top - r.top}px) scale(${sx}, ${sy})`, borderRadius: ".7rem" },
      { transform: "none" },
    ], { duration: 620, easing: "cubic-bezier(.34, 1.4, .64, 1)" });
    await a.finished.catch(() => {});
    vol.style.transformOrigin = "";
  }

  /** Open the cover. Resolves when the book lies open. */
  function obre() {
    if (cos.dataset.estat !== "tancat") return obrint || Promise.resolve();
    obrint = (async () => {
      cos.dataset.estat = "obrint";
      if (reduit() || !tapa) {
        tapa?.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 180, fill: "forwards" });
        await espera(reduit() ? 180 : 0);
        tapa?.remove();
        cos.dataset.estat = "obert";
        pinta();
        return;
      }
      const tr = rectLocal(tapa);
      const davant = instantania(tapa);
      const darrere = una ? null : instantania(fullE);
      // the cover is board: it bends a little, not like paper
      const f = fulla(gir, { rect: { x: tr.x, y: tr.y, w: tr.w, h: tr.h }, frontissa: "esquerra", davant, darrere,
        n: tires(), classe: "coberta" });
      tapa.style.visibility = "hidden";
      cos.classList.add("girant-tapa");
      await anima(una ? 820 : 980, (u) => {
        const a = angleGir(u);
        f.posa(Math.min(a, 180 + 4), corbaGir(u) * 12);
        if (una) f.arrel.style.opacity = String(clamp(1 - (a - 120) / 60, 0, 1));
        ombra(a, "esquerra");
      });
      ombra(0);
      f.arrel.remove();
      tapa.remove();
      cos.classList.remove("girant-tapa");
      cos.dataset.estat = "obert";
      pinta();
      balanceja(1);
    })();
    return obrint;
  }
  opcionsObre.peticio = () => obre();

  // a soft shadow cast by the moving leaf on the side it falls towards
  const ombra = (a, cap = "esquerra") => {
    const s = Math.sin((clamp(a, 0, 180) * Math.PI) / 180);
    ombraGir.dataset.cap = cap;
    ombraGir.style.opacity = (s * 0.55).toFixed(3);
  };

  /** Turn a leaf: dir +1 (next) or -1 (previous). `canvia()` swaps the pages' content underneath. */
  async function passa(dir, canvia) {
    if (ocupat) return;
    ocupat = true;
    pinta();
    try {
      if (reduit() || cos.dataset.estat !== "obert") {
        cos.classList.add("esvaint");
        await espera(170);
        await canvia?.();
        cos.classList.remove("esvaint");
        return;
      }
      const L0 = instantania(paginaEsquerra), R0 = instantania(paginaDreta);
      const rE = rectLocal(fullE), rD = rectLocal(fullD);
      await canvia?.();
      const L1 = instantania(paginaEsquerra), R1 = instantania(paginaDreta);
      // copies laid over the real pages so the old content stays where the leaf has not passed yet
      const tapaVella = (rect, contingut, classe) => {
        const c = nou("div", `copia full ${classe}`, gir);
        c.setAttribute("aria-hidden", "true");
        Object.assign(c.style, { left: `${rect.x}px`, top: `${rect.y}px`, width: `${rect.w}px`, height: `${rect.h}px` });
        nou("div", "contingut", c).append(contingut);
        return c;
      };
      const n = tires();
      let f, vella;
      if (una) {
        // one page: the whole sheet lifts away to the left (next) or comes back from the left (previous)
        const r = { x: 0, y: 0, w: cos.offsetWidth, h: cos.offsetHeight };
        const pila = (E, D) => {
          const s = nou("div", "una-copia", null);
          const e = nou("div", "full full-esquerra", s), d = nou("div", "full full-dreta", s);
          nou("div", "contingut", e).append(E);
          nou("div", "contingut", d).append(D);
          return s;
        };
        if (dir > 0) {
          f = fulla(gir, { rect: r, frontissa: "esquerra", davant: pila(L0, R0), darrere: null, n, classe: "paper una" });
        } else {
          vella = nou("div", "copia-una", gir);
          vella.append(pila(L0, R0));
          f = fulla(gir, { rect: r, frontissa: "esquerra", davant: pila(L1, R1), darrere: null, n, classe: "paper una" });
        }
        await anima(760, (u) => {
          const a = angleGir(dir > 0 ? u : 1 - u);
          f.posa(a, corbaGir(dir > 0 ? u : 1 - u) * 30);
          f.arrel.style.opacity = String(clamp(1 - (a - 110) / 60, 0, 1));
        });
      } else if (dir > 0) {
        vella = tapaVella(rE, L0, "full-esquerra");
        f = fulla(gir, { rect: rD, frontissa: "esquerra", davant: R0, darrere: L1, n, classe: "paper" });
        await anima(800, (u) => {
          const a = angleGir(u);
          f.posa(a, corbaGir(u) * 34);
          ombra(a, "esquerra");
        });
      } else {
        vella = tapaVella(rD, R0, "full-dreta");
        f = fulla(gir, { rect: rE, frontissa: "dreta", davant: L0, darrere: R1, n, classe: "paper" });
        await anima(800, (u) => {
          const a = angleGir(u);
          f.posa(a, corbaGir(u) * 34);
          ombra(a, "dreta");
        });
      }
      ombra(0);
      f.arrel.remove();
      vella?.remove();
      balanceja(dir);
    } finally {
      ocupat = false;
      pinta();
    }
  }

  pinta();
  return {
    element: el,
    cos,
    paginaEsquerra,
    paginaDreta,
    centre,
    fletxes: { enrere, endavant },
    creixDes,
    obre,
    passa,
    permet,
    progres,
    geometria,
    unaPagina: () => una,
    obert: () => cos.dataset.estat === "obert",
    ocupat: () => ocupat,
    alObrir(fn) { opcionsObre.peticio = fn; },
    destrueix() {
      ro.disconnect();
      mo.disconnect();
      deixaEscolta();
      document.removeEventListener("keydown", tecla);
      el.replaceChildren();
    },
  };
}
