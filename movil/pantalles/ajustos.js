// Settings: everything lives on this phone (localStorage), nothing new goes to the server.
// Big segmented choices and switches; each change applies at once (desa → aplica).
import { ajust, aplica, desa, esborraTot } from "../nucli/ajustos.js";
import { AVATARS } from "../motor/personatge.js";
import { LLENGUES } from "../nucli/llengues.js";
import { barra, full, h, icona, vesA, vibra } from "../nucli/ui.js";

const COLORS = ["taronja", "blau", "verd", "lila", "groc", "vermell", "rosa", "turquesa"];
const ESTILS = [["vectorial", "Vectorial"], ["drac_pintat", "Pintat"], ["dibuixat", "Dibuixat"], ["paper", "Paper"], ["plastilina", "Plastilina"], ["ombres", "Ombres"]];

/** A row of mutually exclusive buttons bound to one setting. */
function tria(clau, opcions, etiqueta) {
  const caixa = h("div.tria", { role: "group", "aria-label": etiqueta }, opcions.map(([v, text]) =>
    h("button", { type: "button", "aria-pressed": String(ajust(clau) === v), onclick: (e) => {
      desa(clau, v); vibra();
      caixa.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === e.currentTarget)));
    } }, text)));
  return caixa;
}

/** An on/off switch bound to one boolean setting. */
function interruptor(clau, text) {
  const b = h("button.interruptor", { type: "button", role: "switch", "aria-checked": String(!!ajust(clau)),
    onclick: () => { const v = !ajust(clau); desa(clau, v); vibra(); b.setAttribute("aria-checked", String(v)); } },
  h("span", text), h("span.llum", { "aria-hidden": "true" }));
  return b;
}

const grup = (titol, ...fills) => h("section.grup", h("h2", titol), ...fills);

export function munta(el) {
  const nom = h("input", { type: "text", autocomplete: "off", autocapitalize: "words", maxlength: 24, placeholder: "El teu nom", value: ajust("alumne") || "" });
  nom.addEventListener("change", () => desa("alumne", nom.value.trim().replace(/\s+/g, " ").slice(0, 24)));
  const classe = h("input", { type: "text", autocomplete: "off", autocapitalize: "characters", maxlength: 16, placeholder: "DEMO",
    value: ajust("classe") === "DEMO" ? "" : ajust("classe") });
  classe.addEventListener("change", () => desa("classe", classe.value.trim().toUpperCase() || "DEMO"));

  const colors = h("div.colors", { role: "group", "aria-label": "Color de la samarreta" }, COLORS.map((c) =>
    h("button.color", { type: "button", "aria-label": c, "aria-pressed": String(ajust("avatar") === c), style: `background:${AVATARS[c].samarreta}`,
      onclick: (e) => { desa("avatar", c); vibra(); colors.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === e.currentTarget))); } })));

  const llengues = h("div.xips", { role: "group", "aria-label": "Llengua de casa" }, LLENGUES.map((l) =>
    h("button.xip", { type: "button", lang: l.codi, dir: l.dir || "ltr", "aria-pressed": String(ajust("llengua") === l.codi),
      onclick: (e) => { desa("llengua", l.codi); llengues.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === e.currentTarget))); } },
    l.nom)));

  const esborra = () => {
    const f = full(h("h2", "Ho esborrem tot?"),
      h("p", "S'esborren el nom, els contes escrits i els punts guardats en aquest mòbil."),
      h("div.fila", { style: "flex-wrap:wrap" },
        h("button.boto.ample", { type: "button", onclick: () => f.tanca() }, "No, tornar"),
        h("button.boto.principal.ample", { type: "button", onclick: () => { esborraTot(); aplica(); f.tanca(); vesA("#/hola"); } }, "Sí, esborra-ho")));
    f.obre();
  };

  el.append(barra("Ajustos"), h("div.cos",
    grup("Qui ets", h("label.camp", "El teu nom", nom), colors),
    grup("Què parles a casa?", llengues),
    grup("Com es veu",
      h("div.camp", "Colors", tria("tema", [["clar", "☀️ Dia"], ["fosc", "🌙 Nit"], ["auto", "Auto"]], "Colors")),
      h("div.camp", "Mida de la lletra", tria("midaText", [[1, "A"], [2, "A+"], [3, "A++"]], "Mida de la lletra")),
      h("div.camp", "Dibuixos dels contes", h("div.xips", { role: "group", "aria-label": "Dibuixos" }, ESTILS.map(([v, text]) => {
        const b = h("button.xip", { type: "button", "aria-pressed": String(ajust("estil") === v), onclick: () => {
          desa("estil", v); b.parentNode.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        } }, text);
        return b;
      })))),
    grup("Com llegeixo",
      tria("mode", [["veu", "🎤 En veu alta"], ["lliure", "📖 Al meu aire"]], "Manera de llegir")),
    grup("Sons i ajuda",
      interruptor("so", "🔊 Sons"),
      interruptor("guia", "🗣️ En Salta em parla"),
      interruptor("personatge", "🧒 Veig en Salta"),
      interruptor("celebracions", "🎉 Celebracions")),
    h("details.targeta",
      h("summary", { style: "font-weight:700;min-height:2.6rem;display:flex;align-items:center;cursor:pointer" }, "Per a la mestra o la família"),
      h("label.camp", { style: "margin-top:.6rem" }, "Codi de classe", classe),
      h("p", { style: "margin-top:.6rem" }, "Saltacontes guarda el nom i el progrés només en aquest mòbil. L'àudio no es guarda mai."),
      h("button.boto.ample", { type: "button", onclick: esborra, style: "margin-top:.6rem" }, icona("tanca"), "Esborra-ho tot"),
      // which version this phone runs: if it differs from the laptop's, closing and opening the app updates it
      h("p.versio", { style: "margin-top:.8rem;color:var(--text-suau);font-size:.9rem" },
        `Versió de l'app: ${new URL(navigator.serviceWorker?.controller?.scriptURL || "x:/?v=").searchParams.get("v") || "sense instal·lar"}`)),
  ));
}
