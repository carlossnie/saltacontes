// Games for 3-8 year olds, no reading needed: "Troba" (hear a word, tap its picture) and "Parelles" (memory pairs,
// the word is said aloud on each match). Words come from /api/jocs/vocabulari; the score goes to /api/jocs/partida.
import { api, apiCau, calla, digues } from "../nucli/api.js";
import { ajust, qui } from "../nucli/ajustos.js";
import { so } from "../motor/so.js";
import { posaNen } from "../nucli/nen.js";
import { barra, guia, h, icona, rodo, vesA, vibra } from "../nucli/ui.js";

const RONDES = 6;
const PARELLES = 6;
const barreja = (a) => { const b = [...a]; for (let i = b.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [b[i], b[j]] = [b[j], b[i]]; } return b; };

async function vocabulari() {
  const { alumne, classe } = qui();
  const r = await apiCau(`/api/jocs/vocabulari?llengua=${encodeURIComponent(ajust("llengua"))}&alumne=${encodeURIComponent(alumne)}&classe=${encodeURIComponent(classe)}`);
  const paraules = (r.ok ? r.data.paraules : []).filter((p) => p.emoji);
  // words the child got stuck on come first, so practice goes where it helps
  return [...barreja(paraules.filter((p) => p.repassar)), ...barreja(paraules.filter((p) => !p.repassar))];
}

const desaPartida = (joc, encerts, intents, paraules) =>
  api("/api/jocs/partida", { json: { joc, encerts, intents, paraules: paraules.slice(0, 20), ...qui() } });

export function munta(el, [joc] = []) {
  let viu = true, nen = null;
  const neteja = () => { viu = false; calla(); nen?.destrueix(); };

  function final(titol, n, tornar) {
    const caixa = h("div.nen-gran");
    el.replaceChildren(barra("Molt bé!", { enrere: "#/jocs" }), h("div.cos", h("section.final",
      h("p.estrelles", { "aria-label": `${n} estrelles` }, "⭐".repeat(n)), caixa, h("h2", titol),
      h("div.fila", { style: "width:100%" },
        h("button.boto.principal", { type: "button", onclick: tornar }, icona("repeteix"), "Torna a jugar"),
        h("button.boto", { type: "button", onclick: () => vesA("#/jocs") }, "🧩 Un altre joc")))));
    requestAnimationFrame(() => { if (viu) { nen = posaNen(caixa); nen.celebra(); } });
    so("musica");
    guia(titol);
  }

  // ── hub: two big doors ──
  if (!joc) {
    el.append(barra("Jocs"), h("div.cos.jocs-inici",
      h("nav.rajoles", { "aria-label": "Tria un joc" },
        h("button.rajola.r-jocs", { type: "button", onclick: () => vesA("#/jocs/troba") }, h("span.icona", { "aria-hidden": "true" }, "👂"), h("span.nom", "Troba-ho")),
        h("button.rajola.r-parlar", { type: "button", onclick: () => vesA("#/jocs/parelles") }, h("span.icona", { "aria-hidden": "true" }, "🃏"), h("span.nom", "Parelles")))));
    guia("Tria un joc.");
    return neteja;
  }

  // ── Troba: hear the word, tap its picture ──
  async function troba() {
    const paraules = await vocabulari();
    if (!viu) return;
    if (paraules.length < 4) { el.replaceChildren(barra("Troba-ho", { enrere: "#/jocs" }), h("div.cos", h("p.avis", "Ara no puc carregar les paraules. Torna-ho a provar."))); return; }
    const rondes = paraules.slice(0, RONDES);
    let ronda = 0, encerts = 0, intents = 0;
    const progres = h("div.progres", h("i"));
    const repeteix = rodo("altaveu", "Escolta la paraula", () => digues(rondes[ronda].paraula), "gran.accio");
    const ajuda = h("p.ajuda-llengua", { dir: "auto" });
    const opcions = h("div.opcions");
    el.replaceChildren(barra("Troba-ho", { enrere: "#/jocs" }), h("div.cos",
      progres, h("div.pregunta-joc", repeteix, h("div", h("h2", "On és…?"), ajuda)), opcions));

    function mostra() {
      const objectiu = rondes[ronda];
      progres.firstChild.style.width = `${(100 * ronda) / rondes.length}%`;
      ajuda.textContent = objectiu.traduccio || "";
      const altres = barreja(paraules.filter((p) => p.paraula !== objectiu.paraula && p.emoji !== objectiu.emoji)).slice(0, 3);
      let fallat = false;
      opcions.replaceChildren(...barreja([objectiu, ...altres]).map((p) => {
        const b = h("button.opcio", { type: "button", "aria-label": p.paraula, onclick: () => {
          if (b.classList.contains("no") || opcions.dataset.fet) return;
          intents++;
          if (p === objectiu) {
            if (!fallat) encerts++;
            opcions.dataset.fet = "1"; b.classList.add("be"); so("espurna"); vibra(20); digues(`Molt bé! ${p.paraula}`);
            setTimeout(() => { if (!viu) return; delete opcions.dataset.fet; ronda++; ronda < rondes.length ? mostra() : acaba(); }, 1100);
          } else { fallat = true; b.classList.add("no"); so("pop"); digues(p.paraula); }
        } }, p.emoji);
        return b;
      }));
      digues(objectiu.paraula);
    }
    function acaba() {
      desaPartida("troba", encerts, intents, rondes.map((p) => p.paraula));
      final(`Has trobat ${encerts} de ${rondes.length} a la primera!`, Math.max(1, Math.round((3 * encerts) / rondes.length)), troba);
    }
    mostra();
  }

  // ── Parelles: memory with pictures; the word is said on every match ──
  async function parelles() {
    const paraules = (await vocabulari()).slice(0, PARELLES);
    if (!viu) return;
    if (paraules.length < 3) { el.replaceChildren(barra("Parelles", { enrere: "#/jocs" }), h("div.cos", h("p.avis", "Ara no puc carregar les paraules. Torna-ho a provar."))); return; }
    let oberta = null, bloc = false, fetes = 0, intents = 0;
    const cartes = barreja([...paraules, ...paraules]).map((p) => {
      const c = h("button.carta", { type: "button", "aria-label": "Carta tapada", onclick: () => {
        if (bloc || c.classList.contains("girada")) return;
        c.classList.add("girada"); c.textContent = p.emoji; c.setAttribute("aria-label", p.paraula); so("pagina");
        if (!oberta) { oberta = { c, p }; return; }
        intents++;
        const a = oberta; oberta = null;
        if (a.p === p) {
          a.c.classList.add("feta"); c.classList.add("feta"); fetes++; so("espurna"); vibra(20); digues(p.paraula);
          if (fetes === paraules.length) setTimeout(() => {
            if (!viu) return;
            desaPartida("memory", fetes, intents, paraules.map((x) => x.paraula));
            final("Has trobat totes les parelles!", intents <= paraules.length + 2 ? 3 : intents <= paraules.length * 2 ? 2 : 1, parelles);
          }, 900);
        } else {
          bloc = true;
          setTimeout(() => { for (const x of [a.c, c]) { x.classList.remove("girada"); x.textContent = "?"; x.setAttribute("aria-label", "Carta tapada"); } bloc = false; }, 900);
        }
      } }, "?");
      return c;
    });
    el.replaceChildren(barra("Parelles", { enrere: "#/jocs" }), h("div.cos", h("p.consell", "Gira dues cartes iguals."), h("div.cartes", cartes)));
    guia("Gira dues cartes iguals.");
  }

  joc === "parelles" ? parelles() : troba();
  return neteja;
}
