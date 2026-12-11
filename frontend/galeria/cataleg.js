// Review page (not a feature): every catalogue character and place, drawn still, in one style (?estil=, default
// dibuixat). Characters the style does not draw show the borrowed «Conte dibuixat» drawing, as the engine does.
import { $ } from "/static/comu/api.js";
import { ESTILS } from "/static/comu/escena.js";

const NS = "http://www.w3.org/2000/svg";
const estil = ESTILS[new URLSearchParams(location.search).get("estil")] ?? ESTILS.drac_pintat;
const base = ESTILS.dibuixat;
const EMOCIONS = ["neutre", "content", "trist", "sorpres"];

function figura(pare, nom, viewBox, svg, classe = "") {
  const f = document.createElement("figure");
  f.className = `estil-${estil.id}`;
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", viewBox);
  s.innerHTML = `<defs>${estil.defs ?? ""}</defs><g class="${classe}">${svg}</g>`; // our own constant drawings
  const c = document.createElement("figcaption");
  c.textContent = nom;
  f.append(s, c);
  pare.appendChild(f);
}

if (estil.css && !document.querySelector(`style[data-estil="${estil.id}"]`)) {
  const st = document.createElement("style");
  st.dataset.estil = estil.id;
  st.textContent = estil.css;
  document.head.appendChild(st);
}
for (const id of Object.keys(base.personatges)) {
  const propi = estil.personatges?.[id];
  const dib = propi ? estil.personatge(id) : `<g class="generic">${base.personatge(id)}</g>`;
  // the drawing at full size, then its four faces (neutre, content, trist, sorpres)
  const cares = EMOCIONS.map((emo, i) => `<g class="actor" data-emocio="${emo}" transform="translate(${-195 + i * 130} 0) scale(.45)">${dib}</g>`).join("");
  figura($("personatges"), id, "-260 -300 520 450", `<g class="actor" data-emocio="neutre" transform="translate(-20 0)">${dib}</g><g transform="translate(0 140)">${cares}</g>`);
}
for (const id of base.llocs) {
  const svg = estil.llocs?.includes(id) ? estil.fons(id) : estil.fons(id) + `<g class="prop">${base.objecte(id)}</g>`;
  figura($("llocs"), id, "0 0 1200 600", svg);
}
