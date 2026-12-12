// Writer: the child writes (types, dictates or photographs their page) and «Fes-ho moure» turns each sentence into
// a scene (POST /api/escriure/escenes), then the boy points out kind spelling fixes (POST /api/escriure/revisa).
// The story stays on this phone (localStorage) and can have several pages.
// Phone only: the camera button reads the child's handwriting on the page they wrote (nucli/lletra.js, on device).
import { magatzem, qui } from "../nucli/ajustos.js";
import { api, avisaMicro, calla, digues, grava, potGravar, transcriu } from "../nucli/api.js";
import { avisa } from "../nucli/avis.js";
import { llegeix, prepara } from "../nucli/lletra.js";
import { barra, full, guia, h, icona, rodo, vibra } from "../nucli/ui.js";
import { pinta } from "../motor/escena.js";
import { so } from "../motor/so.js";

const desat = magatzem("escrit", { pagines: [""], pag: 0 });

export function munta(el) {
  const estat = desat.llegeix();
  if (!Array.isArray(estat.pagines) || !estat.pagines.length) estat.pagines = [""];
  let pag = Math.min(estat.pag || 0, estat.pagines.length - 1);
  let viu = true, gravant = null;
  const { alumne, classe } = qui();

  const escenari = h("div.escenari", { role: "img", "aria-label": "El teu conte en moviment" },
    h("div", { style: "position:absolute;inset:0;display:grid;place-items:center;text-align:center;padding:1rem;font-weight:700;color:var(--text-suau)" },
      "✨ Escriu i toca «Fes-ho moure»"));
  const area = h("textarea", { "aria-label": "El teu conte", rows: 4, spellcheck: false, autocapitalize: "sentences",
    placeholder: "El drac vola sobre el castell." });
  const avisos = h("div.grup");
  const numPag = h("span", { style: "font:400 1.5rem/1 var(--titol);text-align:center;flex:1 1 3rem;min-width:0" });
  const bAnt = rodo("enrere", "Pàgina anterior", () => vesPag(pag - 1));
  const bSeg = rodo("endavant", "Pàgina següent", () => vesPag(pag + 1));
  const bNova = rodo("mes", "Pàgina nova", () => { desa(); estat.pagines.push(""); vesPag(estat.pagines.length - 1); });

  // a <label> around the file input: the most reliable way to open the camera on every phone browser
  const foto = h("input.amagat-visual", { type: "file", accept: "image/*", capture: "environment", tabindex: "-1", onchange: () => llegeixFoto() });
  const bFoto = h("label.eina.foto", { role: "button", tabindex: "0", onclick: () => { vibra(); foto.value = ""; },
    onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); foto.value = ""; foto.click(); } } }, icona("camera"), "Fes una foto", foto);
  const bDicta = h("button.eina", { type: "button", onclick: () => dicta(), disabled: !potGravar() }, icona("micro"), "Dicta");
  const bEscolta = h("button.eina", { type: "button", onclick: () => { vibra(); digues(area.value.trim() || "Encara no has escrit res."); } }, icona("altaveu"), "Escolta");
  const bMou = h("button.boto.principal.ample", { type: "button", style: "min-height:4rem;font-size:1.3rem", onclick: () => mou() }, icona("moure"), "Fes-ho moure");

  el.classList.add("amb-controls");
  el.append(barra("El meu conte"), h("div.cos",
    h("div.duo", escenari, h("div.grup",
      h("div.full-ratllat", area),
      h("div.eines", bFoto, bDicta, bEscolta),
      avisos)),
    h("nav.accions", { "aria-label": "Pàgines i moure" }, h("div.grup", { style: "width:100%;gap:.6rem" },
      bMou, h("div.fila", { style: "justify-content:space-between" }, bAnt, numPag, bSeg, bNova)))));

  function desa() { estat.pagines[pag] = area.value; estat.pag = pag; desat.desa(estat); }
  area.addEventListener("input", () => { desa(); });
  function vesPag(n) {
    if (n < 0 || n >= estat.pagines.length) return;
    desa(); pag = n; area.value = estat.pagines[pag] || ""; avisos.replaceChildren();
    numPag.textContent = `${pag + 1} / ${estat.pagines.length}`;
    numPag.setAttribute("aria-label", `Pàgina ${pag + 1} de ${estat.pagines.length}`);
    bAnt.disabled = pag === 0; bSeg.disabled = pag >= estat.pagines.length - 1;
    desa();
  }
  vesPag(pag);

  const posa = (text) => {
    const ara = area.value.trim();
    area.value = ara ? `${ara} ${text.trim()}` : text.trim();
    desa();
  };

  // ── «Fes-ho moure» ──
  async function mou() {
    const text = area.value.trim();
    if (!text) { digues("Primer escriu una frase."); area.focus(); return; }
    vibra(20); calla();
    bMou.disabled = true;
    bMou.lastChild.textContent = "Pensant…";
    avisos.replaceChildren();
    const context = estat.pagines.slice(0, pag).join("\n").slice(-4000) || undefined;
    // the page's id is a string (the server's model is `pagina: str`; a number is refused as «Entrada no vàlida»),
    // random and kept per page like the web's, so the teacher's report counts each page once
    if (!Array.isArray(estat.ids)) estat.ids = [];
    const pagina = (estat.ids[pag] ||= Math.random().toString(36).slice(2, 12));
    const r = await api("/api/escriure/escenes", { json: { text, alumne, classe, pagina, context } });
    bMou.disabled = false;
    bMou.lastChild.textContent = "Fes-ho moure";
    if (!viu) return;
    if (!r.ok) {
      avisos.append(h("p.avis", "🙈 ", r.status === 422 && r.error ? r.error : "Ara no ho puc moure. Torna-ho a provar."));
      return;
    }
    const { escenes = [], no_entes: noEntes = [] } = r.data;
    if (!escenes.length) avisos.append(h("p.avis", "🤔 Encara no sé dibuixar això. Prova amb un drac, una nena, un gat, el bosc…"));
    if (noEntes.length) avisos.append(h("p.avis", "🎨 Encara no sé dibuixar: ", noEntes.join(", ")));
    revisa(text);
    escenari.replaceChildren();
    for (const e of escenes) {
      if (!viu) return;
      try { await pinta(escenari, e); } catch { /* next one */ }
    }
    if (escenes.length) so("espurna");
  }

  async function revisa(text) {
    const r = await api("/api/escriure/revisa", { json: { text } });
    if (!viu || !r.ok || !r.data.correccions?.length) return;
    const caixa = h("div.correccions");
    for (const c of r.data.correccions) {
      const b = h("button.correccio", { type: "button", title: c.per_que, onclick: () => {
        vibra();
        const v = area.value, i = c.inici != null && v.slice(c.inici, c.inici + c.original.length) === c.original ? c.inici : v.indexOf(c.original);
        if (i >= 0) { area.value = v.slice(0, i) + c.correcte + v.slice(i + c.original.length); desa(); }
        b.remove();
        digues(c.correcte);
      } }, h("s", c.original), " → ", c.correcte);
      caixa.append(b);
    }
    avisos.append(h("div.grup", h("p", { style: "font-weight:700" }, "✏️ ", r.data.missatge || "Toca per arreglar-ho:"), caixa));
  }

  // ── dictation (Whisper) for children who cannot write yet ──
  async function dicta() {
    if (gravant) {
      const g = gravant; gravant = null;
      bDicta.classList.remove("grava");
      bDicta.lastChild.textContent = "Escoltant…";
      const { blob } = await g.atura();
      const t = await transcriu(blob);
      bDicta.lastChild.textContent = "Dicta";
      if (!viu) return;
      if (t) { posa(t); so("pop"); } else if (t === "") { avisa("👂 No t'he sentit bé. Torna-ho a provar."); digues("No t'he sentit bé. Torna-ho a provar."); }
      return;
    }
    vibra(20);
    try { gravant = await grava({ maxMs: 30000 }); } catch (e) { avisaMicro(e); return; }
    bDicta.classList.add("grava");
    bDicta.lastChild.textContent = "Toca quan acabis";
  }

  // ── the photo of the child's page ──
  async function llegeixFoto() {
    const file = foto.files?.[0];
    if (!file) return;
    const vista = h("img.foto-vista", { alt: "La teva foto" });
    const url = URL.createObjectURL(file);
    vista.src = url;
    const estatFoto = h("p", { style: "font-weight:700;text-align:center" }, h("span.punts", "Llegint la teva lletra"));
    const text = h("textarea.foto-text", { "aria-label": "El que he llegit", hidden: true, spellcheck: false });
    const bPosa = h("button.boto.principal.ample", { type: "button", hidden: true, onclick: () => {
      if (text.value.trim()) { posa(text.value); so("pop"); }
      f.tanca();
      mou();
    } }, icona("ok"), "Posa-ho al conte");
    const f = full(h("h2", "La teva foto"), vista, estatFoto, text, bPosa,
      h("button.boto.ample", { type: "button", onclick: () => { f.tanca(); foto.value = ""; foto.click(); } }, icona("camera"), "Fes-ne una altra"));
    // (the sheet closes first, so the input behind it is no longer inert when it is clicked)
    f.dialog.addEventListener("close", () => URL.revokeObjectURL(url));
    f.obre();
    let res = null;
    try {
      const llenç = await prepara(file);
      vista.src = llenç.toDataURL("image/jpeg", 0.85); // show what the reader sees (clean black on white)
      res = await llegeix(llenç);
    } catch { res = { error: "No he pogut llegir la foto. Torna-ho a provar." }; }
    if (!viu || !f.dialog.open) return;
    if (res.error || !res.text?.trim()) {
      estatFoto.textContent = res.error || "No he trobat lletres. Prova amb més llum i la foto més a prop.";
      return;
    }
    estatFoto.textContent = "Això he llegit. Ho pots arreglar:";
    text.hidden = false; bPosa.hidden = false;
    text.value = res.text.trim();
  }

  guia("Escriu el teu conte, o fes una foto del que has escrit, i toca Fes-ho moure.");
  return () => { viu = false; gravant?.cancela(); desa(); };
}
