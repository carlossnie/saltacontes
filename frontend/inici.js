// Home: the child's nickname, class code, language and accent (stored in this browser only), and the menu.
import { $, api, estat, perfil } from "/static/comu/api.js";
import { pinta, triaEstil } from "/static/comu/escena.js";

const ACCENTS = { central: "Central", balear: "Balear", "nord-occidental": "Nord-occidental", valencia: "Valencià" };
// Styles offered to children (default: «Drac pintat»; «Plastilina» stays in the gallery only)
const ESTILS_APP = { vectorial: "Món vectorial", drac_pintat: "Drac pintat", dibuixat: "Conte dibuixat", paper: "Paper retallat", ombres: "Ombres xineses" };

const p = perfil();
$("alumne").value = p.alumne === "anonim" ? "" : p.alumne;
$("classe").value = p.classe;
const { data } = await api("/api/llegir/contes");
for (const [codi, nom] of Object.entries(data.llengues || {})) $("llengua").add(new Option(nom, codi, false, codi === p.llengua));
for (const [codi, nom] of Object.entries(ACCENTS)) $("accent").add(new Option(nom, codi, false, codi === p.accent));
for (const id of ["alumne", "classe", "llengua", "accent"]) $(id).addEventListener("change", () => {
  localStorage[id] = $(id).value.trim();
  api("/api/llegir/perfil", {
    json: {
      llengua: $("llengua").value,
      accent: $("accent").value,
      alumne: $("alumne").value.trim() || "anonim",
      classe: $("classe").value.trim() || "DEMO",
    },
  });
});

// style: stored in this browser, previewed with the little dragon
const estilActual = ESTILS_APP[p.estil] ? p.estil : "vectorial";
for (const [codi, nom] of Object.entries(ESTILS_APP)) $("estil").add(new Option(nom, codi, false, codi === estilActual));
const MOSTRA = { text: "El drac salta content.", lloc: "bosc", personatges: [{ id: "drac", emocio: "content" }], accions: [{ qui: "drac", fa: "saltar" }] };
async function mostra() {
  triaEstil($("estil").value);
  $("mostra-estil").replaceChildren(); // a new stage, in the chosen style
  await pinta($("mostra-estil"), MOSTRA);
}
$("estil").addEventListener("change", () => {
  localStorage.estil = $("estil").value;
  mostra();
});
mostra();
estat($("estat"));
