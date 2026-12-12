// Login: a child enters with a nickname and the class code (no e-mail, no password: docs/idea.md, privacy).
// Google is for teachers and families and is not wired yet: the button says so instead of failing.
import { $, api, perfil } from "/static/comu/api.js";

// "drac" in each home language offered by /api/llegir/contes (the sticker shows the free word help)
const DRAC = { es: "dragón", en: "dragon", fr: "dragon", ar: "تنين", uk: "дракон", ro: "dragon", ru: "дракон",
  zh: "龙", pt: "dragão", ur: "اژدہا", am: "ዘንዶ" };

const p = perfil();
const params = new URLSearchParams(location.search);
$("alumne").value = p.alumne === "anonim" ? "" : p.alumne;
$("classe").value = (params.get("classe") || localStorage.classe || "").toUpperCase();
$("traduccio").textContent = DRAC[p.llengua] || DRAC.es;
$("traduccio").lang = p.llengua;

// three tales for the fan: the first three of the landing wall
fetch("/static/benvinguda/mur.json").then((r) => r.json()).then((ids) => {
  ids.slice(0, 3).forEach((id, i) => { $(`p${i}`).src = `/static/comu/portades/${id}.webp`; });
}).catch(() => {});

$("entra").addEventListener("submit", async (e) => {
  e.preventDefault();
  const alumne = $("alumne").value.trim();
  const classe = $("classe").value.trim().toUpperCase();
  if (!alumne || !classe) {
    $("avis").textContent = !alumne ? "Escriu el teu nom o sobrenom." : "Escriu el codi de la classe.";
    $(!alumne ? "alumne" : "classe").focus();
    return;
  }
  $("avis").textContent = "";
  $("boto-entra").disabled = true;
  localStorage.alumne = alumne;
  localStorage.classe = classe;
  localStorage.sessio = "1";
  await api("/api/llegir/perfil", { json: { alumne, classe, llengua: p.llengua, accent: p.accent } });
  location.href = "/";
});

$("google").addEventListener("click", () => {
  $("avis-google").textContent = "L'entrada amb Google per a mestres i famílies arriba aviat. Ara pots entrar amb el nom i el codi de la classe.";
});
