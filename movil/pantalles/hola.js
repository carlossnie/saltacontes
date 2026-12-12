// First run: the boy says hello, the child types a nickname (or skips), picks a colour and their home language.
// Only a nickname and a class code, kept on this phone (minors' privacy). The class code is the teacher's.
import { ajust, desa } from "../nucli/ajustos.js";
import { AVATARS } from "../motor/personatge.js";
import { LLENGUES } from "../nucli/llengues.js";
import { posaNen } from "../nucli/nen.js";
import { guia, h, icona, vesA, vibra } from "../nucli/ui.js";

const COLORS = ["taronja", "blau", "verd", "lila", "groc", "vermell", "rosa", "turquesa"];

export function munta(el) {
  const nenBox = h("div.inici-nen");
  const nom = h("input", { type: "text", id: "nom", autocomplete: "off", autocapitalize: "words", enterkeyhint: "next",
    maxlength: 24, placeholder: "El teu nom", value: ajust("alumne") || "" });
  const classe = h("input", { type: "text", id: "classe", autocomplete: "off", autocapitalize: "characters",
    maxlength: 16, placeholder: "DEMO", value: ajust("classe") === "DEMO" ? "" : ajust("classe") });
  let nen = null;

  const colors = h("div.colors", { role: "group", "aria-label": "Color de la samarreta" }, COLORS.map((c) =>
    h("button.color", { type: "button", "aria-label": c, "aria-pressed": String(ajust("avatar") === c),
      style: `background:${AVATARS[c].samarreta}`, onclick: (e) => {
        desa("avatar", c); vibra();
        colors.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === e.currentTarget)));
        nen?.celebra("puny");
      } })));

  const llengues = h("div.xips", { role: "group", "aria-label": "Llengua de casa" }, LLENGUES.map((l) =>
    h("button.xip", { type: "button", lang: l.codi, dir: l.dir || "ltr", "aria-pressed": String(ajust("llengua") === l.codi),
      onclick: (e) => { desa("llengua", l.codi); llengues.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === e.currentTarget))); } },
    l.nom)));

  const codi = h("details.targeta",
    h("summary", { style: "font-weight:700;min-height:2.6rem;display:flex;align-items:center;cursor:pointer" }, "Tinc un codi de classe"),
    h("label.camp", { style: "margin-top:.6rem" }, "Codi de la mestra", classe));

  const somhi = () => {
    const n = nom.value.trim().replace(/\s+/g, " ").slice(0, 24);
    desa({ alumne: n, classe: classe.value.trim().toUpperCase() || "DEMO", benvingut: true });
    vesA("#/");
  };

  el.append(
    h("div.cos", { style: "padding-top:calc(1rem + env(safe-area-inset-top))" },
      h("div.inici-cap", nenBox, h("p.bombolla", "Hola! Sóc en Salta. Com et dius?")),
      h("label.camp", "El teu nom", nom),
      h("div.grup", h("h2", "Tria el teu color"), colors),
      h("div.grup", h("h2", "Què parles a casa?"), llengues),
      codi,
      h("button.boto.principal.ample", { type: "button", onclick: somhi, style: "margin-top:auto;min-height:4rem;font-size:1.3rem" },
        icona("estrella"), "Som-hi!"),
    ));
  nom.addEventListener("keydown", (e) => { if (e.key === "Enter") nom.blur(); });
  requestAnimationFrame(() => { nen = posaNen(nenBox); nen.saluda(); });
  guia("Hola! Sóc en Salta. Com et dius?");
  return () => nen?.destrueix();
}
