// Scene animation engine. Style-agnostic: a style pack (./estils/*.js) draws the parts, this file moves them.
// Plain ES module, no dependencies, works under the app's CSP (no inline scripts, no eval).
// Natural motion = springs (follow-through, overshoot) + tweens along arcs (deliberate travel) + procedural layers
// (breathing, blinking, gaze, cycles driven by distance). Skill: .claude/skills/animacio-escenes (references/moviment.md).
// ../escena.js turns a scene script into calls on this engine.

export const NS = "http://www.w3.org/2000/svg";
export const W = 1200;
export const H = 600;
export const TERRA = 500; // ground line in stage units
/** Size words of the scene script (`mida`): scale factors on the drawing's own size. */
export const MIDES = {gran: 1.55, petit: 0.6};

// ── maths ─────────────────────────────────────────────────────────────────────────────────────────
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const ease = {
  inOut: (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2),
  out: (t) => 1 - (1 - t) ** 3,
  in: (t) => t * t * t,
  lineal: (t) => t,
};
const hash = (n) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
/** Smooth 1D value noise in [-1, 1]. */
export const soroll = (x, seed = 0) => {
  const i = Math.floor(x);
  const f = x - i;
  const u = f * f * (3 - 2 * f);
  return (hash(i + seed * 57.3) * (1 - u) + hash(i + 1 + seed * 57.3) * u) * 2 - 1;
};
/** Point on a quadratic Bézier. */
export const bez = (p0, p1, p2, t) => {
  const m = 1 - t;
  return {
    x: m * m * p0[0] + 2 * m * t * p1[0] + t * t * p2[0],
    y: m * m * p0[1] + 2 * m * t * p1[1] + t * t * p2[1],
  };
};

/**
 * Damped spring, tuned by frequency (Hz) and damping ratio ζ (1 = no overshoot, 0.5 = one visible bounce,
 * 0.25 = jelly). Integrated with semi-implicit Euler at a fixed 240 Hz step, so it is stable and frame-rate independent.
 */
export class Molla {
  constructor(x = 0, f = 2, z = 0.6) {
    this.x = x;
    this.v = 0;
    this.t = x;
    this.ajusta(f, z);
  }
  ajusta(f, z) {
    const w = 2 * Math.PI * f;
    this.k = w * w;
    this.c = 2 * z * w;
    return this;
  }
  pas(dt) {
    this.v += (-this.k * (this.x - this.t) - this.c * this.v) * dt;
    this.x += this.v * dt;
  }
}

const TINTA = "#2B2118";
const GOTA = "M 0 -9 C 4 -3 6 1 6 4 A 6 6 0 0 1 -6 4 C -6 1 -4 -3 0 -9 Z";

// ── the stage ─────────────────────────────────────────────────────────────────────────────────────
export class Escena {
  /** @param {HTMLElement} el  @param {object} estil  a style pack (contract: animacio-escenes/references/estils.md) */
  constructor(el, estil, {moviment = "auto"} = {}) {
    this.el = el;
    this.estil = estil;
    // prefers-reduced-motion: travel becomes a short move, holds stay. "ple" forces full motion (review tools only)
    this.presa = 1; // holds scale: the scene player shortens them on a sentence that already ran long
    this.reduit = moviment === "reduit" || (moviment === "auto" && matchMedia("(prefers-reduced-motion: reduce)").matches);
    if (estil.css && !document.querySelector(`style[data-estil="${estil.id}"]`)) {
      const st = document.createElement("style"); // style-src allows inline <style>; scripts stay in files
      st.dataset.estil = estil.id;
      st.textContent = estil.css;
      document.head.appendChild(st);
    }
    el.replaceChildren();
    for (const c of [...el.classList]) if (c.startsWith("estil-")) el.classList.remove(c);
    el.classList.add("escenari", `estil-${estil.id}`);
    this.svg = document.createElementNS(NS, "svg");
    this.svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    this.svg.setAttribute("role", "img");
    // the world (place, sky life, actors, effects) sits inside a camera; rain and the mood light are screen space
    this.svg.innerHTML = `<defs>${estil.defs ?? ""}</defs><g class="camera"><g class="fons"></g><g class="cel"></g>` +
      `<g class="actors"></g><g class="davant"></g><g class="fx"></g></g><g class="pluja"></g>` +
      `<rect class="hora" x="-10" y="-10" width="${W + 20}" height="${H + 20}" fill="#1B2346" opacity="0" pointer-events="none"/>` +
      `<rect class="llum" x="-10" y="-10" width="${W + 20}" height="${H + 20}" fill="#000" opacity="0" pointer-events="none"/>`;
    el.appendChild(this.svg);
    this._capes = {};
    this.capa = (nom) => (this._capes[nom] ??= this.svg.querySelector(`.${nom}`));
    this.actors = [];
    this.tweens = [];
    this.t = 0;
    this.pas = this.pas.bind(this);
    // camera: critically damped springs follow a framing target (enfoca), so moves start and stop softly
    this.cam = {x: new Molla(W / 2, 1.1, 1), y: new Molla(H / 2, 1.1, 1), z: new Molla(1, 0.8, 1)};
    this.focus = null;
    this.sac = 0; // shake amplitude (px), decays
    this.ambientOn = estil.ambient !== false;
    this.mood = "neutre";
    this.gotes = [];
    this.ocells = [];
    this.fulles = [];
    if (this.ambientOn) this.cel();
    this.estil.prepara?.(this);
  }

  // ── camera ──
  /** Frame something: `fn()` returns {x, y, z} each step (null = the whole stage). Ignored with reduced motion. */
  enfoca(fn) {
    this.focus = this.reduit ? null : fn;
  }
  /**
   * A framing that keeps `actors` (and an optional box {x, cim, amplada}) in view, zoomed in at most `zmax`.
   * Anyone else on stage is either wholly in the frame or wholly out of it: a frame edge that would cut a
   * character in half widens to take it in (never half a cat at the border).
   */
  enquadra(actors, {caixa = null, zmax = 1.4} = {}) {
    return () => {
      const vius = actors.filter((a) => a && !a.amagat);
      if (!vius.length && !caixa) return null;
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity;
      const pren = (a) => {
        const h = a.alcada * a.s, w = Math.max(a.ample, 0.3 * h);
        x0 = Math.min(x0, a.x - w);
        x1 = Math.max(x1, a.x + w);
        y0 = Math.min(y0, a.y + a.alt - h);
      };
      vius.forEach(pren);
      if (caixa) {
        x0 = Math.min(x0, caixa.x - caixa.amplada / 2);
        x1 = Math.max(x1, caixa.x + caixa.amplada / 2);
        y0 = Math.min(y0, caixa.cim);
      }
      const marc = () => {
        const z = Math.max(1, Math.min(zmax, (W * 0.8) / Math.max(x1 - x0, 260), (H * 0.78) / Math.max(TERRA + 40 - (y0 - 50), 200)));
        const x = clamp((x0 + x1) / 2, W / (2 * z), W - W / (2 * z));
        return {x, z, a: x - W / (2 * z), b: x + W / (2 * z)};
      };
      for (let i = 0, m = marc(); i < 3; i++, m = marc()) { // widen for whoever the frame edge would cut
        const tallats = this.actors.filter((a) => !vius.includes(a) && !a.amagat && a.opacitat > 0.5 &&
          ((a.x - a.ample < m.a && a.x + a.ample > m.a) || (a.x - a.ample < m.b && a.x + a.ample > m.b)));
        if (!tallats.length) break;
        tallats.forEach(pren);
      }
      y0 -= 50; // headroom: a jump or a flight never touches the top of the frame
      const y1 = TERRA + 40;
      const z = Math.min(zmax, (W * 0.8) / Math.max(x1 - x0, 260), (H * 0.78) / Math.max(y1 - y0, 200));
      return {x: (x0 + x1) / 2, y: (y0 + y1) / 2 - 10, z: Math.max(1, z)};
    };
  }
  /** A small screen shake (landings, a fall). */
  sacseja(px = 5) {
    if (!this.reduit) this.sac = Math.max(this.sac, px);
  }

  // ── sky life and mood (styles opt out with `ambient: false`) ──
  cel() {
    const cel = this.capa("cel");
    const nuvol = (s) => this.estil.nuvol?.(s) ??
      `<g transform="scale(${s})"><path d="M -90 20 C -110 20 -112 -10 -88 -14 C -86 -44 -46 -50 -32 -30 C -22 -62 30 -62 38 -30 C 60 -44 96 -30 88 -6 C 112 -2 110 20 88 20 Z" fill="#FFFDF6" opacity=".9"/></g>`;
    this.nuvols = [[420, 70, 0.55, 7], [760, 135, 0.42, 5], [1060, 85, 0.62, 9]].map(([x, y, s, v]) => {
      const g = document.createElementNS(NS, "g");
      g.innerHTML = nuvol(s);
      cel.appendChild(g);
      return {g, x, y, v};
    });
    // the mood cloud: a grey one that slides over the sun when the scene turns sad or scary
    this.nuvolGris = document.createElementNS(NS, "g");
    this.nuvolGris.innerHTML = `<g transform="scale(1.15)"><path d="M -90 20 C -110 20 -112 -10 -88 -14 C -86 -44 -46 -50 -32 -30 C -22 -62 30 -62 38 -30 C 60 -44 96 -30 88 -6 C 112 -2 110 20 88 20 Z" fill="#9AA6B2" stroke="${this.estil.tinta ?? TINTA}" stroke-width="${this.estil.id === "dibuixat" || this.estil.id === "drac_pintat" ? 3.5 : 0}"/></g>`;
    this.nuvolGris.setAttribute("opacity", "0");
    cel.appendChild(this.nuvolGris);
    this.gris = {x: -200, o: 0};
  }

  /** The light, sky and weather follow the strongest emotion of the sentence (mood, not an extra character). */
  ambient(nom) {
    if (!this.ambientOn || nom === this.mood) return;
    this.mood = nom;
    const LLUM = {neutre: ["#000", 0], content: ["#FFC94D", 0.1], trist: ["#34507A", 0.17], espantat: ["#2A1D44", 0.24],
      enfadat: ["#C2402F", 0.1], cansat: ["#6B4C8A", 0.2], sorpres: ["#FFF3C4", 0.06]};
    const [color, o0llum] = LLUM[nom] ?? LLUM.neutre;
    const o = o0llum * (this.estil.llum ?? 1); // a style on white paper asks for a lighter tint (estil.llum)
    const llum = this.capa("llum");
    const o0 = +llum.getAttribute("opacity");
    if (o > 0) llum.setAttribute("fill", color);
    this.anima(1.1, (e) => llum.setAttribute("opacity", lerp(o0, o, e).toFixed(3)));
    const fosc = nom === "trist" || nom === "espantat";
    const g0 = {...this.gris};
    this.anima(1.6, (e) => {
      this.gris.x = lerp(g0.x, fosc ? 160 : -220, e);
      this.gris.o = lerp(g0.o, fosc ? 1 : 0, e);
    });
    this.pluja(nom === "trist" || this.plou);
    if (nom === "content") this.volen();
  }

  /** Time of day and weather the sentence names (#132): `{hora: nit|vespre|dia|null, temps: pluja|neu|vent|sol|null}`.
   * They stay until a later sentence changes them (a new page starts a new stage). */
  temps({hora = null, temps = null} = {}) {
    if (hora) {
      const [color, o] = {nit: ["#1B2346", 0.42], vespre: ["#E07A3F", 0.2], dia: ["#000", 0]}[hora];
      const r = this.capa("hora");
      const o0 = +r.getAttribute("opacity");
      if (o) r.setAttribute("fill", color);
      this.anima(1.4, (e) => r.setAttribute("opacity", lerp(o0, o, e).toFixed(3)));
      this.estrelles(hora === "nit");
    }
    if (temps) {
      this.plou = temps === "pluja";
      this.pluja(this.plou);
      this.neva(temps === "neu");
      this.vent = temps === "vent" ? 4 : 1;
      if (temps === "vent") this.fullesAmbient(true);
      if (temps === "sol") this.volen();
    }
  }

  /** Stars and a moon in the sky layer (screen space, above the night tint so they shine). */
  estrelles(on) {
    this.svg.querySelector(".estrelles")?.remove();
    if (!on) return;
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "estrelles");
    g.setAttribute("pointer-events", "none");
    let s = `<path transform="translate(${W - 150} 95)" d="M 10 -44 A 44 44 0 1 0 10 44 A 34 34 0 1 1 10 -44 Z" fill="#FFF6D5" stroke="#E8D9A0" stroke-width="2"/>`;
    for (let i = 0; i < 22; i++) {
      const x = hash(i + 31) * W, y = 20 + hash(i + 47) * 260, r = 1.6 + 2.4 * hash(i + 53);
      s += `<path d="M ${x} ${y - r * 2} L ${x + r * 0.6} ${y} L ${x} ${y + r * 2} L ${x - r * 0.6} ${y} Z M ${x - r * 2} ${y} L ${x} ${y - r * 0.6} L ${x + r * 2} ${y} L ${x} ${y + r * 0.6} Z" fill="#FFF3B0" opacity="${(0.55 + 0.45 * hash(i + 61)).toFixed(2)}"/>`;
    }
    g.innerHTML = s;
    this.capa("hora").after(g);
  }

  neva(on) {
    this.flocs?.forEach((f) => f.el.remove());
    this.flocs = [];
    if (!on || this.reduit) return;
    const capa = this.capa("pluja");
    for (let i = 0; i < 34; i++) {
      const el = document.createElementNS(NS, "circle");
      el.setAttribute("r", (3 + 4 * hash(i + 71)).toFixed(1));
      el.setAttribute("fill", "#FFFFFF");
      el.setAttribute("stroke", "#8FA6BF");
      el.setAttribute("stroke-width", "2");
      capa.appendChild(el);
      this.flocs.push({el, x: hash(i + 73) * W, y: hash(i + 79) * H - H, v: 45 + 40 * hash(i + 83), ph: i * 0.7});
    }
  }

  pluja(on) {
    const capa = this.capa("pluja");
    if (!on || this.reduit) {
      this.gotes.forEach((g) => g.el.remove());
      this.gotes = [];
      return;
    }
    if (this.gotes.length) return;
    for (let i = 0; i < 16; i++) {
      const el = document.createElementNS(NS, "path");
      el.setAttribute("d", "M 0 0 L -4 18");
      el.setAttribute("stroke", this.estil.plujaColor ?? "#7FB7D9");
      el.setAttribute("stroke-width", "3");
      el.setAttribute("stroke-linecap", "round");
      el.setAttribute("opacity", ".7");
      capa.appendChild(el);
      this.gotes.push({el, x: hash(i + 1) * W, y: hash(i + 7) * H - H, v: 380 + 120 * hash(i + 3)});
    }
  }

  volen() {
    if (this.reduit) return;
    const cel = this.capa("cel");
    for (let i = 0; i < 3; i++) {
      const el = document.createElementNS(NS, "path");
      el.setAttribute("d", "M -14 0 Q -7 -8 0 0 Q 7 -8 14 0");
      el.setAttribute("fill", "none");
      el.setAttribute("stroke", this.estil.tinta ?? TINTA);
      el.setAttribute("stroke-width", "3.5");
      el.setAttribute("stroke-linecap", "round");
      cel.appendChild(el);
      this.ocells.push({el, x: -60 - i * 55, y: 120 + i * 28 - (i === 1 ? 40 : 0), v: 120 + 15 * i, f: hash(i + 5) * 6});
    }
  }

  /** Draw a place; `extra` is SVG the caller adds (a fallback prop for places the style does not draw). */
  lloc(id, extra = "") {
    const fons = this.estil.fons(id);
    this.capa("fons").innerHTML = `<g class="fons-viu">${fons}</g>` + extra;
    this.fonsCau(fons);
    this.capa("davant").innerHTML = this.estil.davant?.(id) ?? "";
    this.fullesAmbient(id === "bosc");
  }

  /**
   * A background drawn through an SVG filter (the boiling-ink feDisplacementMap) is rasterised once into a bitmap
   * <image>: camera pans/zooms then move cached pixels instead of re-running the filter every frame. The live SVG
   * shows until the bitmap is ready (and stays if the browser cannot rasterise it). Unfiltered backgrounds stay live.
   */
  fonsCau(svg) {
    const capa = this.capa("fons");
    if (!/filter="url\(#/.test(svg) || typeof document === "undefined") return;
    const m = 40, k = 2; // margin: backgrounds overdraw the viewBox; k: pixel density so zooms stay sharp
    const w = W + 2 * m, h = H + 2 * m;
    const doc = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-m} ${-m} ${w} ${h}" width="${w * k}" height="${h * k}">` +
      `<defs>${this.estil.defs ?? ""}</defs>${svg}</svg>`;
    const torn = (this._fonsTorn = (this._fonsTorn ?? 0) + 1);
    const img = new Image();
    img.onload = () => {
      if (torn !== this._fonsTorn) return; // a newer place was drawn meanwhile
      try {
        const cv = document.createElement("canvas");
        cv.width = w * k; cv.height = h * k;
        cv.getContext("2d").drawImage(img, 0, 0);
        cv.toBlob((blob) => {
          if (!blob || torn !== this._fonsTorn) return;
          const url = URL.createObjectURL(blob);
          const el = document.createElementNS(NS, "image");
          for (const [a, v] of [["x", -m], ["y", -m], ["width", w], ["height", h], ["preserveAspectRatio", "none"], ["href", url]]) el.setAttribute(a, v);
          const posa = () => {
            if (torn !== this._fonsTorn) return URL.revokeObjectURL(url);
            const viu = capa.querySelector(":scope > .fons-viu");
            if (viu) viu.replaceWith(el);
            if (this._fonsUrl) URL.revokeObjectURL(this._fonsUrl);
            this._fonsUrl = url;
          };
          const pre = new Image(); // decode the bitmap off-DOM first so the swap is seamless
          pre.onload = posa;
          pre.src = url;
        });
      } catch { /* tainted canvas: keep the live SVG */ }
    };
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(doc)}`;
  }

  /** Subtle drifting leaves in forest scenes (ambient life only, paused under reduced motion). */
  fullesAmbient(on) {
    this.fulles.forEach((f) => f.el.remove());
    this.fulles = [];
    if (!on || !this.ambientOn || this.reduit) return;
    const cel = this.capa("cel");
    const cols = ["#88BD70", "#C6DEB0", "#D97838"];
    for (let i = 0; i < 6; i++) {
      const el = document.createElementNS(NS, "ellipse");
      el.setAttribute("rx", "9");
      el.setAttribute("ry", "4.5");
      el.setAttribute("fill", cols[i % cols.length]);
      el.setAttribute("opacity", ".72");
      cel.appendChild(el);
      this.fulles.push({el, x: hash(i + 11) * W, y: hash(i + 19) * 440, vx: 22 + 16 * hash(i + 23), vy: 18 + 14 * hash(i + 29), ph: i * 1.3});
    }
  }

  afegeix(id, opts) {
    const a = new Actor(this, id, opts);
    this.actors.push(a);
    return a;
  }
  treu(a) {
    this.actors.splice(this.actors.indexOf(a), 1);
    a.g.remove();
  }

  /** Tween over `dur` seconds of simulation time; resolves when done. */
  anima(dur, fn, e = ease.inOut) {
    if (this.reduit) dur = Math.min(dur, 0.15);
    return new Promise((ok) => this.tweens.push({t0: this.t, dur, fn, e, ok}));
  }
  /** A hold: kept even with reduced motion (the eye still needs time to read the pose), scaled by `presa`. */
  espera(s) {
    return new Promise((ok) => this.tweens.push({t0: this.t, dur: s * this.presa, fn: () => {}, e: ease.lineal, ok}));
  }

  // fixed-step simulation, then one render per animation frame
  engega() {
    const STEP = 1 / 240;
    let prev = performance.now();
    let acc = 0;
    const frame = (now) => {
      if (this.aturat) return;
      if (!this.svg.isConnected) return this.atura(); // the page emptied or dropped the stage
      acc += Math.min(0.05, (now - prev) / 1000); // a hidden tab resumes without a jump
      prev = now;
      while (acc >= STEP) {
        this.pas(STEP);
        acc -= STEP;
      }
      this.pinta();
      requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  }
  atura() {
    this.aturat = true;
  }

  pas(dt) {
    this.t += dt;
    for (const tw of [...this.tweens]) {
      const k = clamp((this.t - tw.t0) / tw.dur, 0, 1);
      tw.fn(tw.e(k), k);
      if (k >= 1) {
        this.tweens.splice(this.tweens.indexOf(tw), 1);
        tw.ok();
      }
    }
    for (const a of this.actors) a.pas(dt);
    // camera target: the framing function, clamped so the view never leaves the drawn world
    const f = this.focus?.() ?? {x: W / 2, y: H / 2, z: 1};
    const z = clamp(f.z, 1, 1.6);
    this.cam.z.t = z;
    this.cam.x.t = clamp(f.x, W / (2 * z), W - W / (2 * z));
    this.cam.y.t = clamp(f.y, H / (2 * z), H - H / (2 * z));
    for (const m of Object.values(this.cam)) m.pas(dt);
    this.sac *= Math.exp(-dt * 7);
    if (this.ambientOn && !this.reduit) {
      for (const n of this.nuvols) n.x = n.x > W + 140 ? -140 : n.x + n.v * (this.vent ?? 1) * dt;
      for (const f of this.flocs ?? []) {
        f.y += f.v * dt;
        f.x += Math.sin(this.t * 1.3 + f.ph) * 22 * dt;
        if (f.y > H + 10) {
          f.y = -12;
          f.x = Math.random() * W;
        }
      }
      for (const g of this.gotes) {
        g.y += g.v * dt;
        g.x -= g.v * 0.2 * dt;
        if (g.y > H + 20) {
          g.y = -30;
          g.x = Math.random() * (W + 100);
        }
      }
      for (const o of this.ocells) o.x += o.v * dt;
      this.ocells = this.ocells.filter((o) => (o.x < W + 80 ? true : (o.el.remove(), false)));
      for (const f of this.fulles) {
        f.x = f.x > W + 30 ? -30 : f.x + (f.vx * (this.vent ?? 1) + Math.sin(this.t * 2 + f.ph) * 14) * dt;
        f.y = f.y > TERRA + 20 ? -20 : f.y + f.vy * dt;
      }
    }
  }

  pintaCamera() {
    const z = this.cam.z.x;
    const half = W / (2 * z), halfH = H / (2 * z);
    const cx = clamp(this.cam.x.x, half, W - half);
    const cy = clamp(this.cam.y.x, halfH, H - halfH);
    const sx = this.sac ? this.sac * soroll(this.t * 30, 3) : 0;
    const sy = this.sac ? this.sac * soroll(this.t * 30, 8) : 0;
    const tr = `translate(${W / 2} ${H / 2}) scale(${z.toFixed(4)}) translate(${(-cx + sx).toFixed(2)} ${(-cy + sy).toFixed(2)})`;
    if (tr !== this._cam) {
      this._cam = tr;
      this.capa("camera").setAttribute("transform", tr);
    }
    if (!this.ambientOn) return;
    // sky life: far layer, so it drifts at half the camera's pan (parallax)
    const px = (cx - W / 2) * 0.5, py = (cy - H / 2) * 0.5;
    for (const n of this.nuvols) n.g.setAttribute("transform", `translate(${(n.x + px).toFixed(1)} ${(n.y + py).toFixed(1)})`);
    const go = this.gris.o.toFixed(3);
    if (go !== "0.000" || this._grisO !== "0.000") {
      this._grisO = go;
      this.nuvolGris.setAttribute("transform", `translate(${(this.gris.x + px).toFixed(1)} ${(105 + py).toFixed(1)})`);
      this.nuvolGris.setAttribute("opacity", go);
    }
    for (const g of this.gotes) g.el.setAttribute("transform", `translate(${g.x.toFixed(1)} ${g.y.toFixed(1)})`);
    for (const f of this.flocs ?? []) f.el.setAttribute("transform", `translate(${f.x.toFixed(1)} ${f.y.toFixed(1)})`);
    for (const o of this.ocells) {
      const ala = 0.55 + 0.45 * Math.sin(this.t * 2 * Math.PI * 2.6 + o.f);
      o.el.setAttribute("transform", `translate(${(o.x + px).toFixed(1)} ${(o.y + py + 6 * Math.sin(this.t * 2 + o.f)).toFixed(1)}) scale(1 ${ala.toFixed(3)})`);
    }
    for (const f of this.fulles) {
      const fx = (f.x + px * 0.6).toFixed(1), fy = (f.y + py * 0.6).toFixed(1);
      f.el.setAttribute("transform", `translate(${fx} ${fy}) rotate(${((this.t * 45 + f.ph * 50) % 360).toFixed(0)})`);
    }
  }

  pinta() {
    this.pintaCamera(); // the camera moves smoothly even in stop-motion styles
    // stop-motion styles render "on twos/threes": the simulation stays smooth, only the drawing is quantised
    const n = this.estil.passos;
    if (n) {
      const q = Math.floor(this.t * n);
      if (q === this.q) return;
      this.q = q;
    }
    for (const a of this.actors) a.pinta();
    this.estil.tick?.(this);
  }

  /** Short celebratory burst drawn by the style (stars, paper confetti, clay dots, sparks of light). */
  espurnes(x, y, n = 7) {
    if (this.reduit) return;
    const fx = this.capa("fx");
    for (let i = 0; i < n; i++) {
      const g = document.createElementNS(NS, "g");
      g.innerHTML = this.estil.espurna(i);
      fx.appendChild(g);
      const a = (i / n) * Math.PI * 2 + hash(i) * 0.6;
      const d = 70 + 60 * hash(i + 9);
      this.anima(0.7 + 0.2 * hash(i + 3), (e, k) => {
        const s = Math.sin(Math.PI * Math.min(1, k * 1.2));
        g.setAttribute("transform", `translate(${x + Math.cos(a) * d * e} ${y + Math.sin(a) * d * e - 30 * k}) rotate(${k * 160}) scale(${s})`);
        if (k >= 1) g.remove();
      }, ease.out);
    }
  }

  /** A floating mark (z, ♪, !, ♥…): plain text set with textContent, rises and fades. */
  marca(x, y, text, {color = this.estil.tinta ?? TINTA, mida = 44, dx = 0, dy = -70, dur = 1.2} = {}) {
    const t = document.createElementNS(NS, "text");
    t.textContent = text;
    t.setAttribute("text-anchor", "middle");
    t.setAttribute("font-size", mida);
    t.setAttribute("font-weight", "700");
    t.setAttribute("fill", color);
    this.capa("fx").appendChild(t);
    return this.anima(dur, (e, k) => {
      t.setAttribute("transform", `translate(${(x + dx * e).toFixed(1)} ${(y + dy * e).toFixed(1)}) scale(${(0.6 + 0.4 * Math.min(1, k * 4)).toFixed(3)})`);
      t.setAttribute("opacity", (k < 0.7 ? 1 : 1 - (k - 0.7) / 0.3).toFixed(3));
      if (k >= 1) t.remove();
    }, ease.out);
  }

  /** A falling drop (tear, splash). */
  gota(x, y, color = "#7FB7D9") {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", GOTA);
    p.setAttribute("fill", color);
    this.capa("fx").appendChild(p);
    return this.anima(0.7, (e, k) => {
      p.setAttribute("transform", `translate(${x.toFixed(1)} ${(y + 70 * e).toFixed(1)})`);
      p.setAttribute("opacity", (1 - k * k).toFixed(3));
      if (k >= 1) p.remove();
    }, ease.in);
  }

  /** Secondary-action dust puffs on takeoff, landing, skid, or fall (Disney Principle 8). */
  pols(x, y, n = 4) {
    if (this.reduit) return;
    const fx = this.capa("fx");
    for (let i = 0; i < n; i++) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("fill", "#FFFDF6");
      c.setAttribute("stroke", this.estil.tinta ?? TINTA);
      c.setAttribute("stroke-width", this.estil.id === "drac_pintat" || this.estil.id === "dibuixat" ? "2" : "0");
      fx.appendChild(c);
      const dx = (i - (n - 1) / 2) * 32 + (hash(i + x) - 0.5) * 16;
      this.anima(0.48 + 0.14 * hash(i + 5), (e, k) => {
        c.setAttribute("cx", (x + dx * e).toFixed(1));
        c.setAttribute("cy", (y - 16 * e).toFixed(1));
        c.setAttribute("r", (6 + 11 * e).toFixed(1));
        c.setAttribute("opacity", ((1 - k) * 0.72).toFixed(3));
        if (k >= 1) c.remove();
      }, ease.out);
    }
  }

  /** Gentle visible sigh / nostril puff (trist, cansat). */
  sospir(x, y, dir = 1) {
    if (this.reduit) return;
    const g = document.createElementNS(NS, "g");
    g.innerHTML = `<circle cx="0" cy="0" r="8" fill="#FFFDF6" stroke="${this.estil.tinta ?? TINTA}" stroke-width="1.8"/><circle cx="${12 * dir}" cy="-5" r="11" fill="#FFFDF6" stroke="${this.estil.tinta ?? TINTA}" stroke-width="1.6"/>`;
    this.capa("fx").appendChild(g);
    this.anima(1.1, (e, k) => {
      g.setAttribute("transform", `translate(${(x + 48 * dir * e).toFixed(1)} ${(y - 24 * e).toFixed(1)}) scale(${(0.55 + 0.65 * e).toFixed(2)})`);
      g.setAttribute("opacity", ((1 - k) * 0.75).toFixed(3));
      if (k >= 1) g.remove();
    }, ease.out);
  }
}

// ── an actor: a rig of parts with springs ─────────────────────────────────────────────────────────
const DEFECTE = {f: 2.4, z: 0.45};

export class Actor {
  /**
   * @param {string} id catalogue id. `svg` overrides the style's drawing (the fallback puppet);
   * `alcada` is the drawing's height at scale 1, used to place marks, bubbles, rods and relation targets.
   */
  constructor(escena, id, {x = 200, y = TERRA, s = 1, dir = 1, svg, alcada = 240} = {}) {
    this.e = escena;
    this.id = id;
    this.x = x;
    this.y = y;
    this.s = s;
    this.dir = dir;
    this.alcada = alcada;
    this.alt = 0; // hop height (negative = up)
    this.inclina = 0; // extra lean (degrees) for poses: dancing, falling, sleeping
    this.tremola = 0; // tremble amplitude (px): scared
    this.parpellaMax = 1; // eyelid opening: 1 open, .45 tired, .08 asleep
    this.opacitat = 1;
    this.seed = hash(x + id.length * 7.7) * 100;
    const est = escena.estil;
    this.g = document.createElementNS(NS, "g");
    this.g.classList.add("actor");
    this.g.dataset.id = id;
    this.g.dataset.emocio = this.emo = "neutre";
    this.g.innerHTML = `<g class="arrel">${svg ?? est.personatge(id)}</g>`;
    escena.capa("actors").appendChild(this.g);
    this.arrel = this.g.querySelector(".arrel");
    this.teBoca = !!this.g.querySelector(".boca");
    this.parts = {};
    for (const el of this.g.querySelectorAll("[data-part]")) {
      const [px, py] = el.dataset.pivot.split(" ").map(Number);
      const cfg = est.molles?.[el.dataset.part] ?? DEFECTE;
      this.parts[el.dataset.part] = {el, px, py, rot: new Molla(0, cfg.f, cfg.z), base: 0};
    }
    this.ulls = [...this.g.querySelectorAll("[data-ull]")].map((el) => ({el, c: el.dataset.ull.split(" ").map(Number)}));
    this.nines = [...this.g.querySelectorAll(".nina")]; // optional pupils that follow the gaze
    const cos = est.molles?.cos ?? {f: 3, z: 0.35};
    this.sx = new Molla(1, cos.f, cos.z);
    this.sy = new Molla(1, cos.f, cos.z);
    this.rot = new Molla(0, 1.6, 0.7);
    this.mira = new Molla(0, 2.5, 0.8); // gaze -1 … 1
    this.fase = 0; // walk cycle, advanced by distance so feet never slide
    this.camina = false;
    this.corre = false;
    this.vola = false;
    this.dormint = false;
    this.parpella = 1;
    this.properParpelleig = 1 + 3 * hash(this.seed);
    this.properaZ = 0;
    this.px = x;
    this.py = y;
    this.vx = 0;
    this.vy = 0;
    this.centre = est.centre ?? 85; // body centre height, pivot of the lean
    this.adorns = []; // things it wears or holds (escena.extres): {paraula, el, on, k}
    this.mig0 = 0.4 * alcada; // half footprint at scale 1 (escena.js sets the measured one: motor/escenografia.js)
    this.fins = null; // where a move under way ends: staging reserves that spot, not the one it is passing
  }

  /** Half the ground this actor covers now (its size follows «gegant» / «petit»). */
  get mig() {
    return this.mig0 * this.s;
  }
  /** Half the whole drawing's width (wings, tail): what a camera frame must not cut. */
  get ample() {
    return (this.mig0 * this.s) / 0.8 + 10;
  }

  /** Wear or hold something (an SVG element drawn at 100 units, centred on 0 0): pops onto the head, body or hand. */
  porta(paraula, el, on = "ma") {
    if (this.adorns.some((a) => a.paraula === paraula)) return null;
    const g = document.createElementNS(NS, "g");
    g.classList.add("adorn");
    g.appendChild(el);
    this.g.appendChild(g);
    const a = {paraula, el: g, on, k: 0};
    this.adorns.push(a);
    this.e.anima(0.45, (e, k) => (a.k = k < 1 ? 1.12 * Math.sin((Math.PI / 2) * Math.min(1, k * 1.25)) : 1), ease.lineal);
    this.sy.v += 2;
    return a;
  }

  /** Top of the head, in stage units (marks, bubbles and «per sobre» targets start here). */
  get cap() {
    return [this.x + 0.18 * this.alcada * this.s * this.dir, this.y + this.alt - this.alcada * this.s];
  }

  pas(dt) {
    const t = this.e.t;
    // riding: standing on another actor, carried wherever it goes («la nena puja al drac i el drac vola»)
    if (this.sobre) {
      const b = this.sobre;
      if (!b.g.isConnected || b.amagat) this.sobre = null;
      else {
        this.x = b.x + (this.sobreDx ?? 0);
        this.y = b.y + b.alt - b.alcada * b.s * 0.72;
      }
    }
    // velocity (smoothed) drives the secondary motion
    const ax = (this.x - this.px) / dt;
    const ay = (this.y + this.alt - this.py) / dt;
    this.vx = lerp(this.vx, ax, 0.08);
    this.vy = lerp(this.vy, ay, 0.08);
    this.px = this.x;
    this.py = this.y + this.alt;
    const P = this.parts;
    const fwd = this.vx * this.dir;
    // ── gait: a real step cycle, not a sine. Each leg has its own phase u (0…1): a stance, where the hip sweeps
    // back at ground speed so the foot stays planted, then a quicker swing forward with the knee folded.
    // Bipeds alternate (0, ½); quadrupeds that draw far legs walk the four-beat lateral sequence
    // (hind, fore, other hind, other fore) and trot on diagonals when running.
    const cicle = this.cicle ??= this.mesuraPassa();
    if (this.camina) this.fase += ((Math.abs(ax) * dt) / (this.corre ? cicle.passa * 1.5 : cicle.passa)) * 2 * Math.PI;
    const u0 = ((this.fase / (2 * Math.PI)) % 1 + 1) % 1;
    const A = this.corre ? cicle.A * 1.35 : cicle.A, S = this.corre ? 0.42 : 0.62, B = this.corre ? 70 : 48;
    const pas = (desfase) => {
      const u = (u0 + desfase) % 1;
      if (u < S) { // stance: planted foot, a small give of the knee as the weight lands
        const k = u / S;
        return { cuixa: lerp(-A, A, k), genoll: 0.18 * B * Math.sin(Math.PI * k) };
      }
      const k = (u - S) / (1 - S), e = k * k * (3 - 2 * k); // swing: lift, carry forward, reach
      return { cuixa: lerp(A, -A * 1.05, e), genoll: B * Math.sin(Math.PI * Math.min(1, k * 1.15)) };
    };
    const set = (nom, v) => P[nom] && (P[nom].rot.t = P[nom].base + v);
    const fixa = (nom, v) => { // kinematic while walking: the leg must follow the cycle exactly, or the foot slides
      const p = P[nom];
      if (!p) return;
      p.rot.t = p.base + v;
      p.rot.x = p.rot.t;
      p.rot.v = 0;
    };
    const salta = !this.vola && this.alt < -6; // airborne in a hop: legs tuck, arms rise
    const quad = !!P["pota-e2"];
    const DESFASE = quad ? (this.corre ? { "pota-e": 0, "pota-d2": 0, "pota-d": 0.5, "pota-e2": 0.5 } : { "pota-e": 0, "pota-d": 0.25, "pota-e2": 0.5, "pota-d2": 0.75 })
      : { "pota-e": 0, "pota-d": 0.5 };
    for (const [cama, d] of Object.entries(DESFASE)) {
      if (!P[cama]) continue;
      if (this.camina) {
        const g = pas(d);
        fixa(cama, g.cuixa);
        fixa(`${cama}-baix`, g.genoll);
      } else if (this.vola) { // flying: legs trail back and hang, knees folded
        set(cama, cama.includes("e") ? -24 : -14);
        set(`${cama}-baix`, 34);
      } else if (salta) {
        set(cama, -22);
        set(`${cama}-baix`, 50);
      } else {
        set(cama, 1.5 * soroll(t * 0.25, this.seed + cama.length)); // weight shifting while standing
        set(`${cama}-baix`, 0);
      }
    }
    // arms swing against the legs (left arm with the right leg), elbows of a run held higher; up in a hop
    const gE = pas(DESFASE["pota-d"] ?? 0.5), gD = pas(DESFASE["pota-e"] ?? 0);
    const bracos = this.corre ? 1.2 : 0.75;
    set("braç-e", this.camina ? -gE.cuixa * bracos : salta ? -55 : 3 * soroll(t * 0.3, this.seed + 4));
    set("braç-d", this.camina ? -gD.cuixa * bracos : salta ? -65 : -3 * soroll(t * 0.3, this.seed + 5));
    // wings: a fast power downstroke and a slower recovery; held open to glide when coming down
    this.batec = (this.batec ?? 0) + dt * (this.vola ? (this.vy < -40 ? 3.6 : 2.8) : 0);
    const w = this.batec % 1, glide = this.vola && this.vy > 60;
    const ala = w < 0.38 ? lerp(32, -48, ease.inOut(w / 0.38)) : lerp(-48, 32, ease.inOut((w - 0.38) / 0.62));
    set("ala", this.vola ? (glide ? -8 + 4 * Math.sin(t * 3) : ala) : 4 * soroll(t * 0.35, this.seed + 2) + (this.camina ? 3 * Math.sin(this.fase) : 0));
    // far wing (styles that draw it): the same beat a touch later, so the pair never moves as one flat piece
    const w2 = (this.batec + 0.06) % 1, ala2 = w2 < 0.38 ? lerp(28, -42, ease.inOut(w2 / 0.38)) : lerp(-42, 28, ease.inOut((w2 - 0.38) / 0.62));
    set("ala-d", this.vola ? (glide ? -6 + 3 * Math.sin(t * 3 - 0.7) : ala2) : 4 * soroll(t * 0.35, this.seed + 3));
    // tail: lags behind motion, wags with the stride (twice per cycle), lifts in a hop, streams out in flight
    set("cua", clamp(-fwd * 0.05 + this.vy * 0.03, -35, 35) + 7 * soroll(t * 0.45, this.seed) +
      (this.camina ? (this.corre ? 9 : 6) * Math.sin(this.fase * 2 + 1) : 0) + (salta ? -12 : 0) + (this.vola ? 4 * Math.sin(this.batec * 2 * Math.PI + 2) : 0));
    // body: leans into the walk, pitches with the flight path; the head counters the body so the eyes stay level,
    // nods with each step and looks where it goes
    const marxa = this.camina ? (this.corre ? 10 : 4) * this.dir : 0;
    this.rot.t = (this.vola ? clamp((Math.atan2(this.vy, Math.abs(this.vx) + 1) * 180) / Math.PI, -40, 40) * 0.45 : marxa) + this.inclina;
    set("cap", this.mira.x * 6 - this.rot.x * this.dir * 0.55 + clamp(this.vy * 0.012, -10, 10) +
      (this.camina ? (this.corre ? 4 : 2.5) * Math.sin(this.fase * 2) : 0) + (this.vola ? 3 * Math.sin(this.batec * 2 * Math.PI + 1) : 0));
    // secondary parts (optional, styles that draw them): they react to their parent's motion through their own
    // springs, which gives overlap and follow-through instead of rigid pieces
    const vel = (nom) => P[nom]?.rot.v ?? 0;
    const cos = clamp(-this.vy * 0.04, -12, 12) - fwd * 0.015; // body drag: up/down and forward speed
    for (const [b, g] of [["braç-e-baix", gE], ["braç-d-baix", gD]]) // elbows bend more as the arm swings forward
      set(b, this.camina ? -(this.corre ? 70 : 12 + 0.7 * Math.max(0, g.cuixa * bracos)) : salta ? -25 : -6 + 2 * soroll(t * 0.3, this.seed + b.length));
    set("testa", P.cap ? -(P.cap.rot.x - P.cap.base) * 0.7 + (this.camina ? 2 * Math.sin(this.fase * 2 + 0.6) : 0) + 2 * soroll(t * 0.4, this.seed + 7) : 0);
    set("cua-punta", clamp(-vel("cua") * 0.14, -32, 32) + 6 * soroll(t * 0.6, this.seed + 3));
    set("cabell", clamp(-vel("cap") * 0.18 + cos * 1.4, -28, 28));
    set("cabell2", clamp(-vel("cap") * 0.15 + cos * 1.2, -24, 24));
    for (const p of Object.values(P)) p.rot.pas(dt);
    this.sx.pas(dt);
    this.sy.pas(dt);
    this.rot.pas(dt);
    this.mira.pas(dt);
    // blink: random interval 2–5 s, sometimes a double blink
    if (t > this.properParpelleig) {
      const k = (t - this.properParpelleig) / 0.16;
      this.parpella = k < 1 ? Math.abs(1 - 2 * k) : 1;
      if (k >= 1) this.properParpelleig = t + 2 + 3 * hash(t) - (hash(t + 1) < 0.2 ? 1.8 : 0);
    }
    if (this.dormint && t > this.properaZ && !this.e.reduit) {
      this.properaZ = t + 1.3;
      const [hx, hy] = this.cap;
      this.e.marca(hx + 20 * this.dir, hy + 10, "z", {mida: 34, dx: 30 * this.dir, dy: -60, dur: 1.6});
    }
  }

  /** Stride for feet that do not slide: chord of the hip swing (2·L·sin A) over the stance share. */
  mesuraPassa() {
    const p = this.parts["pota-e"] ?? this.parts["pota-d"];
    const L = Math.max(30, Math.abs(p?.py ?? 60)) * this.s, A = 24;
    return { A, passa: clamp((2 * L * Math.sin((A * Math.PI) / 180)) / 0.62, 55, 120) };
  }

  pinta() {
    const t = this.e.t;
    const resp = 1 + (this.dormint ? 0.04 : 0.022) * Math.sin(t * 2 * Math.PI * (this.dormint ? 0.2 : 0.32) + this.seed);
    const bob = this.camina ? -(0.5 - 0.5 * Math.cos(this.fase * 2)) * (this.corre ? 12 : 6)
      : this.vola ? 7 * Math.cos(((this.batec ?? 0) % 1) * 2 * Math.PI) : 0;
    const tr = this.tremola ? this.tremola * soroll(t * 24, this.seed + 9) : 0;
    const c = this.centre * this.s;
    const gTr = `translate(${(this.x + tr).toFixed(1)} ${(this.y + this.alt + bob).toFixed(1)})`;
    if (gTr !== this._gTr) { this._gTr = gTr; this.g.setAttribute("transform", gTr); }
    const op = String(this.opacitat);
    if (op !== this._op) { this._op = op; this.g.setAttribute("opacity", op); }
    const arTr = `translate(0 ${-c}) rotate(${(this.rot.x * this.dir).toFixed(2)}) translate(0 ${c}) scale(${(this.dir * this.s * this.sx.x).toFixed(4)} ${(this.s * this.sy.x * resp).toFixed(4)})`;
    if (arTr !== this._arTr) { this._arTr = arTr; this.arrel.setAttribute("transform", arTr); }
    for (const p of Object.values(this.parts)) {
      const pTr = `rotate(${p.rot.x.toFixed(2)} ${p.px} ${p.py})`;
      if (pTr !== p._tr) { p._tr = pTr; p.el.setAttribute("transform", pTr); }
    }
    if (this.adorns.length) {
      const h = this.alcada * this.s * this.sy.x;
      for (const a of this.adorns) {
        const [x, y, mida] = {cap: [0.17 * h * this.dir, -0.98 * h, 0.34 * h], cos: [0, -0.42 * h, 0.3 * h], ma: [0.38 * h * this.dir, -0.38 * h, 0.28 * h]}[a.on] ?? [0, -0.5 * h, 0.3 * h];
        const aTr = `translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${((mida / 100) * a.k).toFixed(4)})`;
        if (aTr !== a._tr) { a._tr = aTr; a.el.setAttribute("transform", aTr); }
      }
    }
    const ull = Math.min(this.parpella, this.parpellaMax).toFixed(3);
    if (ull !== this._ull) {
      this._ull = ull;
      for (const u of this.ulls) u.el.setAttribute("transform", `translate(${u.c[0]} ${u.c[1]}) scale(1 ${ull}) translate(${-u.c[0]} ${-u.c[1]})`);
    }
    if (this.nines.length) {
      const nx = `translate(${(this.mira.x * 2.6).toFixed(2)} ${(-Math.abs(this.mira.x) * 0.8).toFixed(2)})`;
      if (nx !== this._nx) {
        this._nx = nx;
        for (const n of this.nines) n.setAttribute("transform", nx);
      }
    }
  }

  // ── building blocks ──
  async apareix() {
    this.sx.x = this.sy.x = 0.2;
    this.sx.t = this.sy.t = 1;
    this.opacitat = 1;
    await this.e.espera(0.35);
  }
  async desapareix() {
    this.sx.t = this.sy.t = 0.1;
    await this.e.anima(0.3, (e) => (this.opacitat = +(1 - e).toFixed(2)));
  }
  desperta() {
    if (!this.dormint) return;
    this.dormint = false;
    this.parpellaMax = 1;
    this.inclina = 0;
    this.sy.t = 1;
  }
  /** Flap the mouth by switching faces (every style draws «sorpres» as an open mouth). */
  boca(oberta) {
    if (this.teBoca) this.g.dataset.emocio = oberta ? "sorpres" : this.emo;
  }
  base(part, v) {
    if (this.parts[part]) this.parts[part].base = v;
  }

  async caminaFins(x, {vel = 170, corre = false} = {}) {
    if (!this.rotul) this.dir = Math.sign(x - this.x) || this.dir; // a word sign never mirrors its letters
    if (Math.abs(x - this.x) < 2) return;
    this.camina = true;
    this.corre = corre;
    this.fins = x;
    const x0 = this.x;
    const v = this.e.presa < 1 ? vel * 1.5 : vel; // a sentence that already ran long walks briskly
    await this.e.anima(Math.abs(x - x0) / v + 0.3, (e) => (this.x = lerp(x0, x, e)));
    this.camina = this.corre = false;
    this.fins = null;
    if (corre) {
      this.inclina = -8; // skid: lean back, then settle
      this.sy.v -= 4;
      this.sx.v += 3;
      this.e.pols(this.x, this.y, 4);
      await this.e.espera(0.18);
      this.inclina = 0;
    } else this.sy.v -= 1.2; // a small settle as it stops
  }

  async salta(h = 130, dx = 0) {
    this.sy.t = 0.76; // Disney anticipation: volume-preserving crouch
    this.sx.t = 1 / Math.sqrt(0.76);
    await this.e.espera(0.16);
    this.sy.t = this.sx.t = 1;
    this.sy.v += 5.4; // stretch on take-off
    this.e.pols(this.x, this.y, 3);
    const x0 = this.x;
    if (dx && !this.rotul) this.dir = Math.sign(dx);
    if (dx) this.fins = x0 + dx;
    await this.e.anima(0.35 + h / 500, (e, k) => {
      this.alt = -h * 4 * k * (1 - k);
      this.x = x0 + dx * k;
    }, ease.lineal);
    this.alt = 0;
    this.fins = null;
    this.sy.v -= 7; // squash on landing, the spring wobbles it back
    this.sx.v += 5;
    this.e.pols(this.x, this.y, 4);
    if (h >= 120) this.e.sacseja(3 + h / 80);
  }

  /** Fly along an arc from here to `fins`, through `control` (the relation planner chooses it). */
  async volaPer(control, fins, dur = 2.4) {
    this.sy.t = 0.8;
    this.sx.t = 1 / Math.sqrt(0.8);
    await this.e.espera(0.16);
    this.sy.t = this.sx.t = 1;
    this.sy.v += 4.5;
    if (this.y >= TERRA - 10) this.e.pols(this.x, this.y, 4);
    this.vola = true;
    this.fins = fins[0];
    const p0 = [this.x, this.y];
    this.dir = Math.sign(fins[0] - this.x) || this.dir;
    await this.e.anima(dur, (e) => {
      const p = bez(p0, control, fins, e);
      this.x = p.x;
      this.y = p.y;
    });
    this.vola = false;
    this.fins = null;
    if (this.y >= TERRA - 1) {
      this.sy.v -= 6;
      this.sx.v += 4;
      this.e.pols(this.x, this.y, 4);
      this.e.sacseja(3);
    }
  }

  /** Hop along an arc to a point (onto something, or down to the ground), no wings: crouch, arc, squash. */
  async saltaA(x, y, amunt = 90) {
    this.sy.t = 0.76;
    this.sx.t = 1 / Math.sqrt(0.76);
    await this.e.espera(0.16);
    this.sy.t = this.sx.t = 1;
    this.sy.v += 5;
    const p0 = [this.x, this.y];
    this.dir = Math.sign(x - this.x) || this.dir;
    const cim = Math.min(p0[1], y) - amunt;
    const control = [(p0[0] + x) / 2, 2 * cim - (p0[1] + y) / 2];
    this.fins = x;
    await this.e.anima(0.45 + Math.abs(x - p0[0]) / 900, (e) => {
      const p = bez(p0, control, [x, y], e);
      this.x = p.x;
      this.y = p.y;
    });
    this.fins = null;
    this.sy.v -= 6;
    this.sx.v += 4;
    this.e.pols?.(this.x, this.y, 3);
  }

  async seu() {
    this.assegut = true;
    this.sy.t = 0.82;
    this.sx.t = 1.1;
    this.sy.v -= 3;
    await this.e.espera(0.9);
  }
  aixeca() {
    if (!this.assegut) return;
    this.assegut = false;
    this.sy.t = this.sx.t = 1;
    this.sy.v += 3;
  }

  async saluda() {
    const [hx, hy] = this.cap;
    this.e.marca(hx + 34 * this.dir, hy + 10, "👋", {mida: 46, dx: 10 * this.dir, dy: -30, dur: 1.3});
    const braç = this.parts["braç-d"] ? "braç-d" : this.parts["ala"] ? "ala" : null;
    await this.e.anima(1.3, (e, k) => {
      const w = Math.sin(k * Math.PI * 2 * 3);
      if (braç) this.base(braç, -140 + 25 * w);
      else this.inclina = 8 * w;
    }, ease.lineal);
    if (braç) this.base(braç, 0);
    this.inclina = 0;
  }

  async pensa() {
    const [hx, hy] = this.cap;
    this.base("cap", -12);
    this.e.marca(hx + 26 * this.dir, hy, "💭", {mida: 54, dx: 20 * this.dir, dy: -50, dur: 1.6});
    await this.e.espera(0.8);
    this.e.marca(hx + 30 * this.dir, hy - 20, "?", {mida: 44, dy: -40, dur: 1});
    await this.e.espera(0.8);
    this.base("cap", 0);
  }

  /** «El drac no vola»: it shakes its head instead of doing it (a calm no, never a scolding). */
  async nega() {
    const [hx, hy] = this.cap;
    this.e.marca(hx + 30 * this.dir, hy, "✋", {mida: 40, dx: 10 * this.dir, dy: -40, dur: 1.2});
    await this.e.anima(1.1, (e, k) => {
      const w = Math.sin(k * Math.PI * 2 * 3) * (1 - k);
      this.base("cap", 16 * w);
      this.inclina = 4 * w;
    }, ease.lineal);
    this.base("cap", 0);
    this.inclina = 0;
  }

  /** Colour from the sentence («un gat blau»): a luminance tint, so ink lines stay dark and paper takes the colour. */
  tenyeix(color, el = this.arrel) {
    if (!/^#[0-9A-Fa-f]{6}$/.test(color ?? "")) return;
    const id = `tint-${color.slice(1).toLowerCase()}`;
    if (!this.e.svg.getElementById(id)) {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16) / 255);
      const fila = (c) => `${(c * 0.3 * 1.15).toFixed(3)} ${(c * 0.59 * 1.15).toFixed(3)} ${(c * 0.11 * 1.15).toFixed(3)} 0 0`;
      const f = document.createElementNS(NS, "filter");
      f.setAttribute("id", id);
      f.setAttribute("color-interpolation-filters", "sRGB");
      f.innerHTML = `<feColorMatrix type="matrix" values="${fila(r)} ${fila(g)} ${fila(b)} 0 0 0 1 0"/>`;
      this.e.svg.querySelector("defs").appendChild(f);
    }
    el.setAttribute("filter", `url(#${id})`);
  }

  /** Size from the sentence («un drac gegant», «un gat petit»): grows or shrinks with a springy pop. */
  async mida(quina) {
    const f = MIDES[quina];
    if (!f) return;
    this.s0 ??= this.s;
    const s0 = this.s, s1 = this.s0 * f;
    if (Math.abs(s1 - s0) < 0.01) return;
    await this.e.anima(0.5, (e) => (this.s = lerp(s0, s1, e)));
    this.sy.v += f > 1 ? 4 : -3;
  }

  async esperaQuiet() {
    await this.e.anima(1.6, (e, k) => (this.sy.t = 1 + 0.025 * Math.sin(k * Math.PI * 2 * 3)), ease.lineal);
    this.sy.t = 1;
  }

  /** Doing something with an icon (reading 📖, painting 🎨, cooking 🍳…): busy wiggle and icons rising. */
  async activitat(icona) {
    const marques = [0, 0.6, 1.2].map((d) => this.e.espera(d).then(() => {
      const [hx, hy] = this.cap;
      this.e.marca(hx + 36 * this.dir, hy + 30, icona, {mida: 42, dx: 24 * this.dir, dy: -60, dur: 1.2});
    }));
    await this.e.anima(1.8, (e, k) => {
      this.inclina = 5 * Math.sin(k * Math.PI * 2 * 2.5);
      this.base("cap", 8 + 6 * Math.sin(k * Math.PI * 2 * 1.2));
    }, ease.lineal);
    await Promise.all(marques);
    this.inclina = 0;
    this.base("cap", 0);
  }

  async nedaFins(x) {
    this.dir = Math.sign(x - this.x) || this.dir;
    const x0 = this.x;
    const d = Math.abs(x - x0) || 200;
    this.fins = x;
    await this.e.anima(d / 140 + 0.4, (e, k) => {
      this.x = lerp(x0, x, e);
      this.alt = 8 * Math.sin(k * Math.PI * 2 * (d / 120));
      this.inclina = 7 * Math.sin(k * Math.PI * 2 * (d / 120) + 1);
      this.base("cua", 22 * Math.sin(k * Math.PI * 2 * (d / 60)));
    });
    this.alt = this.inclina = 0;
    this.base("cua", 0);
    this.fins = null;
  }

  // ── catalogue verbs without travel (animacio-escenes/references/accions.md) ──
  async dorm() {
    this.sy.t = 0.86;
    this.sx.t = 1.06;
    this.inclina = 6;
    await this.e.anima(0.8, (e) => (this.parpellaMax = 1 - 0.92 * e));
    this.dormint = true;
    this.properaZ = this.e.t;
    await this.e.espera(1);
  }

  async menja() {
    const [hx, hy] = this.cap;
    await this.e.anima(1.4, (e, k) => {
      const m = Math.abs(Math.sin(k * Math.PI * 4));
      this.base("cap", 16 * m);
      this.sy.t = 1 - 0.04 * m;
      this.boca(m > 0.5);
    }, ease.lineal);
    this.base("cap", 0);
    this.sy.t = 1;
    this.boca(false);
    this.e.espurnes(hx, hy + 40, 4);
  }

  async parla() {
    const [hx, hy] = this.cap;
    const b = document.createElementNS(NS, "g");
    const x = clamp(hx + 50 * this.dir, 80, W - 80);
    const y = Math.max(60, hy - 30);
    b.innerHTML = `<path d="M -54 -36 h 108 a 18 18 0 0 1 18 18 v 18 a 18 18 0 0 1 -18 18 h -70 l -22 20 l 4 -20 h -20 a 18 18 0 0 1 -18 -18 v -18 a 18 18 0 0 1 18 -18 Z" fill="#fff" stroke="${this.e.estil.tinta ?? TINTA}" stroke-width="3.5"/>`;
    const t = document.createElementNS(NS, "text");
    t.textContent = "…";
    t.setAttribute("text-anchor", "middle");
    t.setAttribute("y", "4");
    t.setAttribute("font-size", "44");
    t.setAttribute("fill", this.e.estil.tinta ?? TINTA);
    b.appendChild(t);
    this.e.capa("fx").appendChild(b);
    await this.e.anima(1.4, (e, k) => {
      b.setAttribute("transform", `translate(${x} ${y}) scale(${Math.min(1, k * 6).toFixed(3)})`);
      b.setAttribute("opacity", (k < 0.85 ? 1 : (1 - k) / 0.15).toFixed(3));
      this.boca(Math.sin(k * Math.PI * 2 * 9) > 0);
      this.sy.t = 1 + 0.03 * Math.sin(k * Math.PI * 2 * 9);
    }, ease.lineal);
    b.remove();
    this.boca(false);
    this.sy.t = 1;
  }

  async canta() {
    const notes = [0, 0.5, 1].map((d) => this.e.espera(d).then(() => {
      const [hx, hy] = this.cap;
      this.e.marca(hx + 30 * this.dir, hy + 20, d === 0.5 ? "♫" : "♪", {dx: 40 * this.dir, dy: -80, dur: 1.3});
    }));
    await this.e.anima(1.8, (e, k) => {
      this.inclina = 8 * Math.sin(k * Math.PI * 2 * 1.8);
      this.boca(Math.sin(k * Math.PI * 2 * 3.6) > -0.2);
    }, ease.lineal);
    await Promise.all(notes);
    this.inclina = 0;
    this.boca(false);
  }

  async balla() {
    this.base("braç-e", -140);
    this.base("braç-d", 140);
    for (let i = 0; i < 4; i++) {
      this.inclina = i % 2 ? -12 : 12;
      if (i === 2) this.dir = -this.dir; // a turn halfway
      await this.salta(48);
    }
    this.inclina = 0;
    this.base("braç-e", 0);
    this.base("braç-d", 0);
    this.dir = -this.dir;
  }

  async riu() {
    this.emocio("content");
    this.base("cap", -10);
    await this.e.anima(1.2, (e, k) => {
      this.tremola = 3 * (1 - k);
      this.sy.t = 1 + 0.05 * Math.sin(k * Math.PI * 2 * 8);
      this.boca(Math.sin(k * Math.PI * 2 * 5) > 0);
    }, ease.lineal);
    this.tremola = 0;
    this.sy.t = 1;
    this.base("cap", 0);
    this.boca(false);
  }

  async plora() {
    this.emocio("trist");
    const [hx, hy] = this.cap;
    const gotes = [0, 0.45, 0.9].map((d, i) => this.e.espera(d).then(() => this.e.gota(hx + (i % 2 ? 14 : -6) * this.dir, hy + 0.3 * this.alcada * this.s)));
    await this.e.anima(1.6, (e, k) => (this.sy.t = 0.94 + 0.03 * Math.sin(k * Math.PI * 2 * 2.4)), ease.lineal);
    await Promise.all(gotes);
  }

  async miraA(x) {
    this.dir = Math.sign(x - this.x) || this.dir;
    this.mira.t = 0.8;
    this.sy.v += 2;
    await this.e.espera(0.8);
  }

  async amaga(x) {
    if (x != null) await this.caminaFins(x);
    this.sy.t = 0.82;
    await this.e.anima(0.5, (e) => (this.opacitat = +(1 - 0.55 * e).toFixed(2)));
    this.amagat = true;
    this.dir = -this.dir; // peek
    await this.e.espera(0.35);
    this.dir = -this.dir;
  }

  async abraca(altre) {
    const costat = Math.sign(this.x - altre.x) || -1;
    await this.caminaFins(altre.x + costat * 0.32 * (this.alcada * this.s + altre.alcada * altre.s) * 0.5);
    this.dir = -costat;
    altre.dir = costat;
    this.sx.v += 3;
    altre.sx.v += 3;
    this.inclina = 6;
    altre.inclina = 6;
    const [hx, hy] = this.cap;
    this.e.marca((hx + altre.cap[0]) / 2, Math.min(hy, altre.cap[1]) - 10, "♥", {color: "#E06F8C", mida: 52, dur: 1.4});
    await this.e.espera(1.2);
    this.inclina = altre.inclina = 0;
  }

  async cau() {
    const [hx, hy] = this.cap;
    this.e.marca(hx, hy, "!", {mida: 52, dy: -40, dur: 0.6});
    const y0 = this.alt;
    await this.e.anima(0.25, (e) => (this.alt = y0 - 40 * e), ease.out);
    await this.e.anima(0.4, (e) => {
      this.alt = lerp(y0 - 40, 0, e);
      this.inclina = 60 * e;
    }, ease.in);
    this.alt = 0;
    this.sy.v -= 8;
    this.sx.v += 6;
    this.e.pols(this.x, this.y, 5);
    this.e.sacseja(7);
    for (let i = 0; i < 3; i++) this.e.marca(hx + (i - 1) * 30, hy + 30, "✦", {color: "#F3B33D", mida: 28, dx: (i - 1) * 20, dy: -40, dur: 1});
    await this.e.espera(0.6);
    this.inclina = 8; // sits up, a bit dizzy but fine
    await this.e.espera(0.4);
    this.inclina = 0;
  }

  /** Face + body language. Faces come from CSS on data-emocio; this adds the body. */
  emocio(nom) {
    if (nom === this.emo) return;
    if (nom !== "cansat") this.desperta();
    this.emo = nom;
    this.g.dataset.emocio = nom;
    this.base("cap", 0);
    this.base("ala", 0);
    this.base("cua", 0);
    this.sy.t = this.sx.t = 1;
    this.tremola = 0;
    this.parpellaMax = this.dormint ? this.parpellaMax : 1;
    this.e.estil.onEmocio?.(this.e, nom);
    const [hx, hy] = this.cap;
    if (nom === "content") {
      this.sy.v += 3;
      this.mira.t = 0.6;
      this.e.espurnes(hx, hy + 20, 4);
    }
    if (nom === "trist") {
      this.base("cap", 14);
      this.base("ala", -24);
      this.base("cua", -18);
      this.sy.t = 0.93;
      this.e.gota(hx, hy + 0.3 * this.alcada * this.s);
      this.e.sospir(hx + 24 * this.dir, hy + 0.36 * this.alcada * this.s, this.dir);
    }
    if (nom === "sorpres") {
      this.sy.v += 4;
      this.e.marca(hx + 10 * this.dir, hy, "!", {mida: 52, dy: -50, dur: 0.9});
    }
    if (nom === "enfadat") {
      this.sy.v -= 5;
      this.sx.t = 1.04;
    }
    if (nom === "espantat") {
      this.tremola = 1.5;
      this.sx.t = this.sy.t = 0.94;
    }
    if (nom === "cansat") {
      this.parpellaMax = 0.45;
      this.base("cap", 8);
      this.sy.t = 0.95;
      this.e.sospir(hx + 24 * this.dir, hy + 0.36 * this.alcada * this.s, this.dir);
    }
  }
}
