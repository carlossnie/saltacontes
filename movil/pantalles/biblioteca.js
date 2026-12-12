// Library: the teacher's tales first (a carousel), then every tale as big covers, filtered by age with one tap.
// Covers come in batches as the child scrolls (fast on old phones); titles always wrap, never clipped.
import { ajust, desa, magatzem, qui } from "../nucli/ajustos.js";
import { api } from "../nucli/api.js";
import { barra, guia, h, icona, imatge, rodo, vesA, vibra } from "../nucli/ui.js";

const EDATS = [
  { id: "tots", nom: "Tots" }, { id: "3", nom: "3-4 anys", min: 3, max: 4 },
  { id: "5", nom: "5-6 anys", min: 5, max: 6 }, { id: "7", nom: "7-8 anys", min: 7, max: 8 },
];
const LOT = 24;
const marcadors = magatzem("marcadors", {});
let cau = null; // the list for this session (the server keeps it in memory too)

/** `#/llegir/<id>` in the right mode: the teacher's mode for an assigned tale wins over the child's toggle. */
export function rutaConte(c) {
  const lliure = c.mode_assignat ? c.mode_assignat === "lliure" : ajust("mode") === "lliure";
  return `#/llegir/${encodeURIComponent(c.id)}${lliure ? "/lliure" : ""}`;
}

function portada(c, ansios = false) {
  const llegides = Math.min(c.pagines_llegides || 0, c.pagines || 0);
  const pag = marcadors.llegeix()[c.id];
  return h("button.portada", { type: "button", onclick: () => { vibra(); vesA(rutaConte(c)); } },
    h("span.img",
      imatge(c.portada, "", { ansios }),
      c.edat_min ? h("span.edat", `${c.edat_min}-${c.edat_max} anys`) : null,
      llegides && llegides >= c.pagines ? h("span.llegit", "✓ Llegit") : null,
      !llegides && pag ? h("span.barreta", h("i", { style: `width:${Math.round(100 * (pag + 1) / Math.max(1, c.pagines))}%` })) : null,
      llegides && llegides < c.pagines ? h("span.barreta", h("i", { style: `width:${Math.round(100 * llegides / c.pagines)}%` })) : null),
    h("span.titol", c.titol));
}

export async function munta(el) {
  let edat = sessionStorage.getItem("saltacontes.movil.edat") || "tots";
  let text = "";
  const cerca = h("input", { type: "search", placeholder: "Busca un conte", "aria-label": "Busca un conte", enterkeyhint: "search" });
  const cercaFila = h("div.cerca", { hidden: true }, cerca);
  const bCerca = rodo("cerca", "Busca", () => { cercaFila.hidden = !cercaFila.hidden; if (!cercaFila.hidden) cerca.focus(); });
  const mode = h("div.tria", { role: "group", "aria-label": "Com vols llegir" });
  const fesMode = () => mode.replaceChildren(
    ...[["veu", "🎤", "En veu alta"], ["lliure", "📖", "Al meu aire"]].map(([id, ic, nom]) =>
      h("button", { type: "button", "aria-pressed": String(ajust("mode") === id), onclick: () => { desa("mode", id); vibra(); fesMode(); guia(nom); } },
        h("span", { "aria-hidden": "true" }, ic), nom)));
  fesMode();
  const edats = h("div.xips", { role: "group", "aria-label": "Edat" });
  const mestra = h("section.grup", { hidden: true });
  const continua = h("section.grup", { hidden: true });
  const graella = h("div.graella");
  const sentinella = h("div.sentinella");
  const estat = h("div.carregant", h("span.punts", "Carregant contes"));

  el.append(barra("Tria un conte", { dreta: [bCerca] }),
    h("div.cos", mode, cercaFila, continua, mestra, h("section.grup", h("h2", "Tots els contes"), edats, graella, sentinella, estat)));
  guia("Tria un conte");

  if (!cau) {
    const { alumne, classe } = qui();
    const r = await api(`/api/llegir/biblioteca?alumne=${encodeURIComponent(alumne)}&classe=${encodeURIComponent(classe)}`);
    if (!r.ok) {
      estat.replaceChildren(h("p", "No hem pogut obrir la biblioteca."), h("button.boto", { type: "button", onclick: () => vesA("#/biblioteca") }, icona("repeteix"), "Torna-ho a provar"));
      return;
    }
    cau = r.data.contes;
    setTimeout(() => { cau = null; }, 120000); // pages read change: ask again after a while
  }
  if (!el.isConnected) return;
  estat.hidden = true;
  const contes = cau;

  const assignats = contes.filter((c) => c.assignat);
  if (assignats.length) {
    mestra.hidden = false;
    mestra.append(h("h2.secciotitol", "⭐ De la mestra"), h("div.graella", assignats.map((c) => portada(c, true))));
  }
  const m = marcadors.llegeix();
  const comencats = contes.filter((c) => m[c.id] != null && !(c.pagines_llegides >= c.pagines)).slice(0, 6);
  if (comencats.length) {
    continua.hidden = false;
    continua.append(h("h2", "Continua llegint"), h("div.graella", comencats.map((c) => portada(c, true))));
  }

  let llista = [], mostrats = 0;
  const obs = new IntersectionObserver((e) => { if (e[0].isIntersecting) mesLot(); }, { rootMargin: "600px" });
  function mesLot() {
    const frag = document.createDocumentFragment();
    for (const c of llista.slice(mostrats, mostrats + LOT)) frag.append(portada(c, mostrats < 6));
    mostrats = Math.min(llista.length, mostrats + LOT);
    graella.append(frag);
    if (mostrats >= llista.length) obs.disconnect();
  }
  const norm = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  function filtra() {
    const f = EDATS.find((e) => e.id === edat) || EDATS[0];
    const q = norm(text.trim());
    llista = contes.filter((c) => (!f.min || ((c.edat_min ?? 3) <= f.max && (c.edat_max ?? 8) >= f.min))
      && (!q || norm(c.titol).includes(q)));
    mostrats = 0;
    graella.replaceChildren();
    if (!llista.length) graella.append(h("p.suau", "Cap conte amb aquest nom."));
    mesLot();
    obs.disconnect();
    if (mostrats < llista.length) obs.observe(sentinella);
  }
  const fesEdats = () => edats.replaceChildren(...EDATS.map((e) =>
    h("button.xip", { type: "button", "aria-pressed": String(edat === e.id), onclick: () => {
      edat = e.id; sessionStorage.setItem("saltacontes.movil.edat", edat); vibra(); fesEdats(); filtra(); } }, e.nom)));
  fesEdats();
  let espera = 0;
  cerca.addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(() => { text = cerca.value; filtra(); }, 160); });
  filtra();
  return () => obs.disconnect();
}
