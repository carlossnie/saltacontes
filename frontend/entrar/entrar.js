// Login: a child enters with a nickname and the class code (no e-mail, no password: docs/idea.md, privacy).
// «Entra com a docent» (#docent) shows the teacher sign-in: e-mail or user name + password, forgotten password and
// Google. There are no teacher accounts on the server yet: it opens the teacher page and never stores the password.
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
$("traduccio").dir = p.llengua === "ar" || p.llengua === "ur" ? "rtl" : "ltr";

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

// ── student / teacher panels, kept in the URL hash so Back works ──
function mostraPanell() {
  const docent = location.hash === "#docent";
  const [vist, amagat] = docent ? ["panell-docent", "panell-alumne"] : ["panell-alumne", "panell-docent"];
  if (!$(vist).hidden) return;
  $(amagat).hidden = true;
  $(vist).hidden = false;
  $(vist).classList.remove("arriba");
  void $(vist).offsetWidth; // restart the entrance
  $(vist).classList.add("arriba");
  $(vist).querySelector("input").focus();
}
addEventListener("hashchange", mostraPanell);
$("a-alumne").addEventListener("click", (e) => {
  e.preventDefault();
  history.pushState(null, "", location.pathname + location.search);
  mostraPanell();
});
if (location.hash === "#docent") { $("panell-alumne").hidden = true; $("panell-docent").hidden = false; }

$("mostra").addEventListener("click", () => {
  const visible = $("contrasenya").type === "password";
  $("contrasenya").type = visible ? "text" : "password";
  $("mostra").textContent = visible ? "Amaga" : "Mostra";
  $("mostra").setAttribute("aria-pressed", String(visible));
});

$("oblit").addEventListener("click", (e) => {
  e.preventDefault();
  $("avis-docent").textContent = "Demana una contrasenya nova a la persona que gestiona Saltacontes al teu centre.";
});

$("entra-docent").addEventListener("submit", (e) => {
  e.preventDefault();
  const correu = $("correu").value.trim();
  if (!correu || !$("contrasenya").value) {
    $("avis-docent").textContent = !correu ? "Escriu el teu correu o nom d'usuari." : "Escriu la contrasenya.";
    $(!correu ? "correu" : "contrasenya").focus();
    return;
  }
  $("contrasenya").value = ""; // never kept
  localStorage.docent = "1";
  location.href = "/static/mestre/index.html";
});

// One click: Google signs the teacher in and connects Classroom (the server redirects there and back to mestre/)
$("google").addEventListener("click", async () => {
  const r = await api("/api/classroom/estat");
  if (r.ok && r.data.proveidor === "google" && !r.data.configurat) {
    $("avis-google").textContent = "L'entrada amb Google encara no està activada en aquesta instal·lació. Pots entrar amb el correu i la contrasenya.";
    return;
  }
  localStorage.docent = "1";
  location.href = "/api/docent/google";
});
if (params.has("google_error")) {
  $("avis-google").textContent = "No hem pogut entrar amb Google. Torna-ho a provar quan vulguis o entra amb el correu i la contrasenya.";
}
