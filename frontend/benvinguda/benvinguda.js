// Landing: fills the cover wall from the catalogue, the home-language picker and the class code.
import { $, api, perfil } from "/static/comu/api.js";
import { botoTema } from "/static/comu/boto-tema.js";

$("llengua").closest(".llengua").before(botoTema("tema-boto"));

// letters of the logo jump one after another (CSS reads --i)
document.querySelectorAll(".logo span").forEach((s, i) => s.style.setProperty("--i", i));

const p = perfil();
if (localStorage.classe) $("classe").value = p.classe;

// The wall: covers drawn by the tales' own illustrators (scraped sources), in a fixed shuffled order
// (mur.json, made from corpus_contes.json entries with portada_font_url). Generated flat covers stay out.
const ids = await fetch("/static/benvinguda/mur.json").then((r) => (r.ok ? r.json() : [])).catch(() => []);
// Rows of covers that drift sideways, each the opposite way from the one above, very slowly (a calm backdrop, not
// something to watch). Each row holds its covers twice so the loop never shows a seam; reduced motion: still.
const columnes = matchMedia("(max-width: 720px)").matches ? 9 : 15;
const files = 9;
const mur = $("mur");
for (let f = 0; f < files && ids.length; f++) {
  const fila = document.createElement("div");
  fila.className = "mur-fila";
  fila.style.setProperty("--durada", `${150 + (f % 3) * 25}s`); // slightly different speeds: no marching band
  fila.style.setProperty("--inici", `${-((f * 37) % 100)}s`); // each row starts somewhere else in its loop
  if (f % 2) fila.classList.add("enrere");
  const tira = document.createElement("div");
  tira.className = "mur-tira";
  const carrega = f < 6 ? "eager" : "lazy";
  for (let copia = 0; copia < 2; copia++) {
    for (let c = 0; c < columnes; c++) {
      const img = new Image();
      img.src = `/static/comu/portades/${ids[(f * columnes + c) % ids.length]}.webp`;
      img.alt = "";
      img.decoding = "async";
      img.loading = carrega;
      tira.append(img);
    }
  }
  fila.append(tira);
  mur.append(fila);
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
