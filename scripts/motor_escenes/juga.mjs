// Plays tales through the real scene engine with no browser (jsdom), stepping the 240 Hz simulation by hand, and
// writes where every actor ends each page. Dev only: scripts/check_motor_escenes.py drives it.
//   node --import ./reg.mjs juga.mjs <contes.json> <out.json> <estil> <k> <n> [fotos_dir id:p,p …]
import { createRequire } from "node:module";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
const [contesF, out, estil, k, n, fotos, ...demanades] = process.argv.slice(2);
const req = createRequire(process.env.SIM_DEPS.replace(/\/?$/, "/"));
const { JSDOM } = req("jsdom");
const FRONT = new URL("../../frontend/", import.meta.url);

const dom = new JSDOM("<!doctype html><html><head></head><body></body></html>",
  { url: `http://localhost/static/galeria/index.html?moviment=ple&estil=${estil}` });
const w = dom.window;
for (const key of ["document", "DOMParser", "HTMLElement", "SVGElement", "Node", "location", "localStorage", "CustomEvent", "Event"])
  globalThis[key] = w[key];
for (const key of ["addEventListener", "removeEventListener", "dispatchEvent"]) globalThis[key] = w[key].bind(w);
globalThis.window = globalThis;
globalThis.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
globalThis.requestAnimationFrame = () => 0;
globalThis.Image = class { set src(v) {} };
globalThis.CSS = { escape: (s) => s };
globalThis.fetch = async (u) => ({ json: async () => JSON.parse(readFileSync(new URL(String(u).replace("/static/", ""), FRONT), "utf8")) });

const { pinta, escenaDe } = await import("/static/comu/escena.js");
const { W, H } = await import("/static/comu/motor/motor.js");
const errors = [];
console.error = (...a) => errors.push(a.map(String).join(" ").slice(0, 200));
const tick = () => new Promise((r) => setImmediate(r));

function estat(e) {
  const z = e.cam.z.x, hw = W / (2 * z), hh = H / (2 * z);
  return {
    cam: { x0: e.cam.x.x - hw, x1: e.cam.x.x + hw, y0: e.cam.y.x - hh, y1: e.cam.y.x + hh, z },
    actors: e.actors.map((a) => ({ id: a.id, x: +a.x.toFixed(1), y: +(a.y + a.alt).toFixed(1), h: +(a.alcada * a.s).toFixed(1), s: a.s,
      dir: a.dir, ocult: !!a.amagat || a.opacitat < 0.5, sobre: a.sobre?.id ?? null, dorm: !!a.dormint,
      deco: !!a.decorat, cel: !!a.cel, cr: !!a.criatura, m: +(a.mig ?? 0).toFixed(1) })),
  };
}
function foto(e, path) {
  const { Resvg } = req("@resvg/resvg-js"); // emoji show as black glyphs and some CSS is ignored: layout only
  const svg = e.svg.cloneNode(true);
  // resvg has no colour emoji: draw each emoji sticker as a labelled disc, so the layout still reads
  for (const g of svg.querySelectorAll('.actor[data-id^="extra:"] .generic')) {
    const t = g.querySelector("text");
    if (!t || /^[\p{L}\p{N} '·-]+$/u.test(t.textContent)) continue;
    const paraula = g.closest(".actor").dataset.id.slice(6);
    g.innerHTML = `<circle r="44" fill="#FFE9A8" stroke="#2B2118" stroke-width="4"/>` +
      `<text y="9" font-size="${paraula.length > 7 ? 17 : 22}" font-weight="700" text-anchor="middle" fill="#2B2118">${paraula.replace(/[<&]/g, "")}</text>`;
  }
  svg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  svg.setAttribute("width", "1200"); svg.setAttribute("height", "600");
  const s = svg.outerHTML.replace(/(<svg[^>]*>)/, `$1${e.estil.css ? `<style>${e.estil.css}</style>` : ""}`);
  writeFileSync(path, new Resvg(s, { fitTo: { mode: "width", value: +(process.env.FOTO_AMPLADA ?? 600) }, background: "#fff" }).render().asPng());
}
async function jugaConte(id, pagines, vull = null) {
  const el = document.createElement("div");
  document.body.appendChild(el);
  const res = [];
  for (const [i, p] of pagines.entries()) {
    if (vull && i > Math.max(...vull)) break;
    if (!p.escena) continue;
    let fet = false, err = null;
    pinta(el, p.escena, { text: true }).then(() => (fet = true), (x) => { err = String(x?.stack ?? x); fet = true; });
    await tick();
    const e = escenaDe(el);
    e.atura();
    const t0 = e.t;
    for (let s = 0; !fet && e.t - t0 < 30; s++) { e.pas(1 / 240); if (s % 4 === 0) await tick(); }
    for (let s = 0; s < 120; s++) e.pas(1 / 240); // springs settle
    e.pinta();
    res.push({ pagina: i, escena: p.escena, dur: +(e.t - t0).toFixed(2), timeout: !fet, err, final: estat(e) });
    if (vull?.includes(i)) foto(e, `${fotos}/${id}-${String(i).padStart(2, "0")}.png`);
  }
  el.remove();
  return res;
}

const contes = JSON.parse(readFileSync(contesF, "utf8"));
const res = {};
if (demanades.length) {
  mkdirSync(fotos, { recursive: true });
  for (const d of demanades) {
    const [id, ps] = d.split(":");
    res[id] = await jugaConte(id, contes[id], ps.split(",").map(Number));
  }
} else for (const [i, id] of Object.keys(contes).entries()) if (i % +n === +k) res[id] = await jugaConte(id, contes[id]);
writeFileSync(out, JSON.stringify({ res, errors }));
