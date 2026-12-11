// Home: the child's nickname, class code, language and accent (stored in this browser only), and the menu.
import { $, api, estat, perfil } from "/static/comu/api.js";

const ACCENTS = { central: "Central", balear: "Balear", "nord-occidental": "Nord-occidental", valencia: "Valencià" };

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
estat($("estat"));
