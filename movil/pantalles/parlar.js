// Parlar: the child tells the tale back to its main character by voice (or typing), then answers 2-3 of its questions.
// Audio goes to /api/parlar/* and is transcribed and dropped by the backend; nothing is kept on the phone.
import { api, apiCau, avisaMicro, calla, digues, grava, motiuOida, potGravar } from "../nucli/api.js";
import { avisa } from "../nucli/avis.js";
import { qui } from "../nucli/ajustos.js";
import { pinta } from "../motor/escena.js";
import { so } from "../motor/so.js";
import { posaNen } from "../nucli/nen.js";
import { barra, guia, h, icona, imatge, rodo, vesA, vibra } from "../nucli/ui.js";

export function munta(el, [id] = []) {
  let viu = true, nen = null, gravant = null, ocupat = false;
  const neteja = () => { viu = false; gravant?.cancela(); calla(); nen?.destrueix(); };

  // ── no tale chosen: pick one (covers only, no reading needed) ──
  if (!id) {
    const graella = h("div.graella");
    el.append(barra("Parla amb el conte"), h("div.cos", h("p.consell", "Tria un conte i explica'l."), graella));
    const { alumne, classe } = qui();
    apiCau(`/api/llegir/biblioteca?alumne=${encodeURIComponent(alumne)}&classe=${encodeURIComponent(classe)}`).then((r) => {
      if (!viu) return;
      if (!r.ok) { graella.append(h("p", "No hem pogut obrir els contes.")); return; }
      graella.append(...(r.data.contes || r.data).slice(0, 24).map((c, i) =>
        h("button.portada", { type: "button", onclick: () => { vibra(); vesA(`#/parlar/${encodeURIComponent(c.id)}`); } },
          h("span.img", imatge(c.portada, "", { ansios: i < 6 })), h("span.titol", c.titol))));
    });
    guia("Tria un conte i explica'l.");
    return neteja;
  }

  const escenari = h("div.escenari", { role: "img", "aria-label": "El personatge del conte" });
  const xat = h("div.xat", { "aria-live": "polite" });
  const micro = h("button.rodo.gran.accio.micro", { type: "button", "aria-label": "Parla" }, h("span.ona"), icona("micro"));
  const etiqueta = h("span.etiqueta", "Toca i parla");
  const escriu = h("input", { type: "text", maxlength: 300, enterkeyhint: "send", placeholder: "Escriu aquí", "aria-label": "Escriu la resposta" });
  const bEnvia = rodo("endavant", "Envia", () => enviaText(), "accio");
  const filaText = h("form.fila", { style: "flex-wrap:nowrap", onsubmit: (e) => { e.preventDefault(); enviaText(); } },
    h("label.camp", { style: "flex:1;min-width:0" }, escriu), bEnvia);
  // voice by default; the pencil swaps the bar to a text field (and back), so nothing hides behind the bar
  let escrivint = !potGravar();
  const canvia = rodo("llapis", "Escriu-ho", () => posaMode(!escrivint));
  const accions = h("div.accions");
  function posaMode(text) {
    escrivint = text && true;
    if (escrivint) {
      canvia.setAttribute("aria-label", "Parla"); canvia.replaceChildren(icona("micro"));
      accions.replaceChildren(filaText, potGravar() ? canvia : null);
      escriu.focus({ preventScroll: true });
    } else {
      canvia.setAttribute("aria-label", "Escriu-ho"); canvia.replaceChildren(icona("llapis"));
      accions.replaceChildren(h("span", { style: "width:var(--toc)" }), h("div.mig", micro, etiqueta), canvia);
    }
  }
  filaText.style.flex = "1";
  posaMode(escrivint);
  let personatge = "el conte", preguntes = [], pas = -1, encerts = 0;

  const diu = (text, qui = "ell") => { xat.append(h(`p.${qui}`, text)); xat.lastChild.scrollIntoView?.({ block: "nearest", behavior: "smooth" }); };
  const juga = (escena) => { if (escena) pinta(escenari, escena).catch(() => {}); };

  async function envia(form) {
    ocupat = true;
    micro.classList.add("pensa"); etiqueta.textContent = "Escoltant…";
    const ruta = pas < 0 ? "/api/parlar/explica" : "/api/parlar/respon";
    const res = await api(ruta, { form: { conte: id, ...(pas >= 0 ? { pregunta: String(preguntes[pas].n) } : {}), ...form } });
    ocupat = false; micro.classList.remove("pensa");
    if (!viu) return;
    if (!res.ok) { etiqueta.textContent = "Torna-ho a provar"; avisa(form.audio ? await motiuOida(res) : "Ara no et puc respondre. Torna-ho a provar."); return; }
    const r = res.data;
    if (r.sentit && form.audio) diu(r.sentit, "jo");
    diu(r.resposta); juga(r.escena); digues(r.resposta);
    if (r.repeteix) { posaMode(true); etiqueta.textContent = "Torna-ho a provar"; return; }
    if (pas < 0) preguntes = r.preguntes || [];
    else if (r.encert) { encerts++; so("espurna"); }
    pas++;
    if (pas < preguntes.length) {
      const q = preguntes[pas].pregunta;
      setTimeout(() => { if (viu) { diu(q); digues(q); etiqueta.textContent = "Toca i respon"; } }, 1800);
    } else setTimeout(() => viu && final(), 2600);
  }

  function enviaText() {
    const t = escriu.value.trim();
    if (!t || ocupat) return;
    escriu.value = ""; diu(t, "jo"); calla(); envia({ text: t });
  }

  micro.addEventListener("click", async () => {
    if (ocupat) return;
    if (gravant) {
      const g = gravant; gravant = null;
      micro.classList.remove("grava"); micro.replaceChildren(h("span.ona"), icona("micro"));
      const { blob } = await g.atura();
      return envia({ audio: blob });
    }
    calla(); vibra(20);
    try { gravant = await grava({ maxMs: 60000, onNivell: (v) => micro.style.setProperty("--nivell", v.toFixed(2)) }); }
    catch (e) { avisaMicro(e); posaMode(true); return; }
    micro.classList.add("grava"); micro.replaceChildren(h("span.ona"), icona("atura")); etiqueta.textContent = "Toca quan acabis";
  });

  function final() {
    const caixa = h("div.nen-gran");
    const n = preguntes.length ? Math.max(1, Math.round((3 * encerts) / preguntes.length)) : 3;
    el.replaceChildren(barra("Molt bé!", { enrere: "#/" }), h("div.cos", h("section.final",
      h("p.estrelles", { "aria-label": `${n} estrelles` }, "⭐".repeat(n)), caixa, h("h2", `Has parlat amb ${personatge}!`),
      h("div.fila", { style: "width:100%" },
        h("button.boto.principal", { type: "button", onclick: () => vesA("#/biblioteca") }, icona("llibre"), "Un altre conte"),
        h("button.boto", { type: "button", onclick: () => vesA("#/jocs") }, "🧩 Juga")))));
    requestAnimationFrame(() => { if (viu) { nen = posaNen(caixa); nen.celebra(); } });
    so("musica");
  }

  (async () => {
    const r = await api(`/api/parlar/${encodeURIComponent(id)}`);
    if (!viu) return;
    if (!r.ok) {
      el.replaceChildren(barra("Parla amb el conte", { enrere: "#/parlar" }), h("div.cos",
        h("p.avis", r.status === 404 ? "Aquest conte encara no té preguntes. Tria'n un altre." : "Ara no puc obrir aquest conte."),
        h("button.boto.principal.ample", { type: "button", onclick: () => vesA("#/parlar") }, icona("llibre"), "Tria un altre conte")));
      return;
    }
    personatge = r.data.personatge?.nom || "el conte";
    if (r.data.portada) escenari.style.setProperty("--fons-portada", `url("${r.data.portada}")`), escenari.classList.add("amb-portada");
    el.replaceChildren(barra(r.data.titol, { enrere: "#/parlar" }), h("div.cos",
      h("div.duo", escenari, h("div", xat)), accions));
    el.classList.add("amb-controls");
    juga(r.data.escena);
    diu(r.data.salutacio); digues(r.data.salutacio);
  })();
  return neteja;
}
