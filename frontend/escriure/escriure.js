// Escriure: the child writes a book. Each finished sentence (. ! ? or Enter) becomes a scene at once (ALIA, or
// rules) and plays on the page's stage; more sentences add to the same scene, a new page starts a new one.
// The page sends the page's finished sentences to /api/escriure/escenes (so the place and the characters carry over)
// and plays only the new ones, matched by `escena.text`. The story lives in this page's memory only.
import { $, api, estat } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, enllacSaltacontes } from "/static/comu/classroom.js";

const PAUSA_MS = 800; // after the child stops typing, a sentence that ends with . ! ? counts as finished
const MAX_FRASES = 12; // per page, as the backend
const FINAL = /[.!?…]["»”')]*$/;

/** @type {{text: string, jugades: string[], escenes: object[]}[]} jugades = finished sentences already animated */
// A story handed in to Classroom comes back as `?pagina=…` (one per page): it is written again here and plays.
const rebudes = new URLSearchParams(location.search).getAll("pagina").map((t) => t.slice(0, 2000)).filter((t) => t.trim()).slice(0, 30);
const pagines = (rebudes.length ? rebudes : [""]).map((text) => ({ text, jugades: [], escenes: [] }));
let actual = 0;
let generacio = 0; // bumps on every page change, so a late answer for another page is dropped
let ocupat = false;
let pendent = false;
let rellotge = null;

/** Finished sentences, split as the backend does (after . ! ? + space, or at a line break). */
function acabades(text) {
  const trossos = text.split(/(?<=[.!?…]["»”')]*)\s+|\n+/).map((f) => f.trim()).filter(Boolean);
  const fi = /\s$/.test(text) || FINAL.test(text.trim()); // the last piece is done if punctuated (or followed by a break)
  return trossos.filter((f, i) => i < trossos.length - 1 || (fi && FINAL.test(f))).slice(0, MAX_FRASES);
}

const esPrefix = (a, b) => a.length <= b.length && a.every((f, i) => f === b[i]);
const mateixa = (escena, frase) => (escena.text || "").trim() === frase.slice(0, 300);

function nouEscenari() {
  $("escenari").replaceChildren(); // a new stage (and a new scene) for this page
}

async function processa() {
  if (ocupat) {
    pendent = true;
    return;
  }
  const pg = pagines[actual];
  const fr = acabades(pg.text);
  if (!esPrefix(pg.jugades, fr)) {
    // an earlier sentence changed: the page's scene is rebuilt from the start
    nouEscenari();
    pg.jugades = [];
    pg.escenes = [];
  }
  const noves = fr.slice(pg.jugades.length);
  if (!noves.length) return;
  ocupat = true;
  const gen = generacio;
  $("pensant").textContent = "✏️ Dibuixant la teva frase…";
  try {
    const r = await api("/api/escriure/escenes", { json: { text: fr.join("\n") } });
    if (gen !== generacio) return; // the child turned the page meanwhile
    if (!r.ok) {
      $("missatge").textContent = r.error;
      return;
    }
    $("missatge").textContent = r.data.no_entes?.length ? `Encara no sé dibuixar: ${r.data.no_entes.join(", ")}.` : "";
    const disponibles = [...r.data.escenes];
    for (const f of noves) {
      const i = disponibles.findIndex((e) => mateixa(e, f));
      const escena = i >= 0 ? disponibles.splice(i, 1)[0] : null;
      pg.jugades.push(f);
      if (!escena) continue; // the sentence names nothing to draw: nothing moves, nothing is wrong
      pg.escenes.push(escena);
      pinta($("escenari"), escena, { text: false }); // queues on the page's stage: characters stay, new ones enter (the sentence is already beside it)
    }
  } finally {
    $("pensant").textContent = "";
    ocupat = false;
    lliura();
    if (pendent) {
      pendent = false;
      processa();
    }
  }
}

function mostra() {
  generacio++;
  const pg = pagines[actual];
  $("text").value = pg.text;
  $("text").setAttribute("aria-label", `La teva història, pàgina ${actual + 1}`);
  $("numero").textContent = `Pàgina ${actual + 1} de ${pagines.length}`;
  $("enrere").disabled = actual === 0;
  $("nova").textContent = actual === pagines.length - 1 ? "Pàgina nova ▶" : "Següent ▶";
  $("missatge").textContent = "";
  $("pensant").textContent = "";
  nouEscenari();
  for (const e of pg.escenes) pinta($("escenari"), e, { text: false }); // the page's scene plays again
  processa(); // a page received in the link is drawn the first time it is shown
  lliura();
}

$("text").addEventListener("input", () => {
  pagines[actual].text = $("text").value;
  clearTimeout(rellotge);
  // a sentence followed by a space or a line break is finished now; one that just got its full stop waits a moment
  rellotge = setTimeout(processa, /\s$/.test($("text").value) ? 0 : PAUSA_MS);
});

$("text").addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter" || ev.shiftKey || ev.isComposing) return;
  ev.preventDefault(); // Enter ends the sentence: add the full stop the child forgot, then a new line
  const t = $("text");
  const net = t.value.replace(/\s+$/, "");
  if (!net) return;
  t.value = (FINAL.test(net) ? net : `${net}.`) + "\n";
  pagines[actual].text = t.value;
  clearTimeout(rellotge);
  processa();
});

$("nova").addEventListener("click", () => {
  const pg = pagines[actual];
  if (actual === pagines.length - 1) {
    if (!pg.jugades.length) {
      $("missatge").textContent = "Escriu almenys una frase en aquesta pàgina abans de passar-la.";
      $("text").focus();
      return;
    }
    pagines.push({ text: "", jugades: [], escenes: [] });
  }
  actual++;
  mostra();
  $("text").focus();
});

$("enrere").addEventListener("click", () => {
  if (actual === 0) return;
  actual--;
  mostra();
});

// «Lliura a Classroom» once the story has a finished sentence: the story itself travels in the link (built at click
// time, so it is always the latest text). Nothing is stored on our server.
function lliura() {
  const c = $("classroom");
  const te = pagines.some((pg) => pg.jugades.length);
  c.hidden = !te;
  if (te && !c.firstChild) {
    c.append(botoLliura(() => ({
      url: enllacSaltacontes("/static/escriure/index.html", { pagina: pagines.map((pg) => pg.text.trim()).filter(Boolean) }),
      titol: "La meva història", text: "He escrit una història a Saltacontes. Obre l'enllaç i mira com es mou!",
    })));
  }
}

mostra();
estat($("estat"));
