// Home: the boy greets the child by name, and four big doors (Llegir first and biggest).
import { ajust } from "../nucli/ajustos.js";
import { posaNen } from "../nucli/nen.js";
import { guia, h, rodo, vesA, vibra } from "../nucli/ui.js";

function salutacio(nom) {
  const hora = new Date().getHours();
  const hola = hora < 6 ? "Bona nit" : hora < 13 ? "Bon dia" : hora < 20 ? "Bona tarda" : "Bona nit";
  return nom ? `${hola}, ${nom}! Què vols fer?` : `${hola}! Què vols fer?`;
}

const PORTES = [
  { ruta: "#/biblioteca", nom: "Llegir", icona: "📖", cls: "r-llegir.gran", diu: "Llegir un conte" },
  { ruta: "#/escriure", nom: "Escriure", icona: "✏️", cls: "r-escriure", diu: "Escriure el teu conte" },
  { ruta: "#/jocs", nom: "Jugar", icona: "🧩", cls: "r-jocs", diu: "Jugar amb paraules" },
  { ruta: "#/parlar", nom: "Parlar", icona: "💬", cls: "r-parlar.gran", diu: "Parlar amb un personatge" },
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
  return () => nen?.destrueix();
}
