// Landing: fills the cover wall from the catalogue, the home-language picker and the class code.
import { $, api, perfil } from "/static/comu/api.js";

// letters of the logo jump one after another (CSS reads --i)
document.querySelectorAll(".logo span").forEach((s, i) => s.style.setProperty("--i", i));

const p = perfil();
if (localStorage.classe) $("classe").value = p.classe;

// The wall: covers drawn by the tales' own illustrators (scraped sources), in a fixed shuffled order
// (mur.json, made from corpus_contes.json entries with portada_font_url). Generated flat covers stay out.
const ids = await fetch("/static/benvinguda/mur.json").then((r) => (r.ok ? r.json() : [])).catch(() => []);
const columnes = matchMedia("(max-width: 720px)").matches ? 9 : 15;
const total = columnes * 9;
const mur = $("mur");
for (let i = 0; i < total && ids.length; i++) {
  const img = new Image();
  img.src = `/static/comu/portades/${ids[i % ids.length]}.webp`;
  img.alt = "";
  img.decoding = "async";
  img.loading = i < columnes * 6 ? "eager" : "lazy";
  mur.append(img);
}

const { ok, data } = await api("/api/llegir/contes");

// Home language: what the help on any word is translated into
const sel = $("llengua");
if (ok && data.llengues) {
  sel.replaceChildren();
  for (const [codi, nom] of Object.entries(data.llengues)) sel.add(new Option(nom, codi, false, codi === p.llengua));
}
sel.addEventListener("change", () => { localStorage.llengua = sel.value; });

$("codi").addEventListener("submit", () => { localStorage.classe = $("classe").value.trim().toUpperCase(); });
