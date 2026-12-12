// Home: the boy greets the child by name, and four big doors (Llegir first and biggest).
import { ajust } from "../nucli/ajustos.js";
import { serveis } from "../nucli/api.js";
import { posaNen } from "../nucli/nen.js";
import { guia, h, rodo, vesA, vibra } from "../nucli/ui.js";

function salutacio(nom) {
  const hora = new Date().getHours();
  const hola = hora < 6 ? "Bona nit" : hora < 13 ? "Bon dia" : hora < 20 ? "Bona tarda" : "Bona nit";
  return nom ? `${hola}, ${nom}! Què vols fer?` : `${hola}! Què vols fer?`;
}

// two doors only (Carlos, 12 Dec): Jocs and Parlar are reached from the end of a tale
const PORTES = [
  { ruta: "#/biblioteca", nom: "Llegir", icona: "📖", cls: "r-llegir", diu: "Llegir un conte" },
  { ruta: "#/escriure", nom: "Escriure", icona: "✏️", cls: "r-escriure", diu: "Escriure el teu conte" },
];

export function munta(el) {
  const nenBox = h("div.inici-nen");
  const text = salutacio(ajust("alumne"));
  let nen = null;
  el.append(
    rodo("ajustos", "Ajustos", () => vesA("#/ajustos"), "ajustos"),
    h("div.cos",
      h("div.inici-cap", nenBox, h("h1.bombolla", { style: "font:inherit;font-weight:700;font-size:1.15rem" }, text)),
      h("nav.rajoles", { "aria-label": "Què vols fer" }, PORTES.map((p) =>
        h(`button.rajola.${p.cls}`, { type: "button", "aria-label": p.diu, onclick: () => { vibra(); nen?.salta?.(); vesA(p.ruta); } },
          h("span.icona", { "aria-hidden": "true" }, p.icona), h("span.nom", p.nom))))));
  requestAnimationFrame(() => { nen = posaNen(nenBox); nen.saluda(); });
  guia(text);
  // for the adult who set it up: say plainly what the laptop's server is missing (nothing fails in silence)
  serveis().then((s) => {
    const falta = !s ? ["El mòbil no arriba al portàtil: mira que el servidor i el túnel estiguin oberts."] : [
      !(s.veu && s.oida && s.model) && "No té els models AINA: sense veu, sense escoltar la lectura i sense respostes. Posa la clau a .env i reinicia el servidor.",
      !s.ffmpeg && "Li falta ffmpeg: pot fallar escoltar les gravacions del mòbil.",
      !s.ocr && "Li falta Tesseract: la foto no podrà llegir el text.",
    ].filter(Boolean);
    if (falta.length && el.isConnected) {
      el.querySelector(".cos")?.append(h("div.avis-adult", { role: "note" }, h("strong", "Per a l'adult: al portàtil"), ...falta.map((t) => h("p", t))));
    }
  });
  return () => nen?.destrueix();
}
