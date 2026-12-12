// Escriure: the child writes a book. Each finished sentence (. ! ? or Enter) becomes a scene at once (ALIA, or
// rules) and plays on the page's stage; more sentences add to the same scene, a new page starts a new one.
// The page sends the page's finished sentences to /api/escriure/escenes (so the place and the characters carry over)
// and plays only the new ones, matched by `escena.text`. The story lives in this page's memory only.
import { $, api, estat, perfil, veu } from "/static/comu/api.js";
import { pinta } from "/static/comu/escena.js";
import { botoLliura, enllacSaltacontes } from "/static/comu/classroom.js";
import { gravaConte, potGravar } from "/static/comu/gravacio.js";
import { posaSo, soActiu } from "/static/comu/so.js";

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
let gravant = false;
// stickers the model draws for words with no emoji (asked once per word; null keeps the sign)
const dibuixos = new Map();
const dibuixa = (paraula) => {
  if (!dibuixos.has(paraula)) dibuixos.set(paraula, api("/api/escriure/dibuix", { json: { paraula } }).then((r) => (r.ok ? r.data.svg : null)));
  return dibuixos.get(paraula);
};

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
    // nickname + class code + page id: the teacher's report counts words and sentences per page (never the text)
    const { alumne, classe } = perfil();
    pg.id ||= Math.random().toString(36).slice(2, 12);
    const r = await api("/api/escriure/escenes", { json: { text: fr.join("\n"), alumne, classe, pagina: pg.id } });
    if (gen !== generacio) return; // the child turned the page meanwhile
    if (!r.ok) {
      $("missatge").textContent = r.error;
      return;
    }
    $("missatge").textContent = r.data.no_entes?.length ? `Encara no sé animar: ${r.data.no_entes.join(", ")}.` : "";
    const disponibles = [...r.data.escenes];
    for (const f of noves) {
      const i = disponibles.findIndex((e) => mateixa(e, f));
      const escena = i >= 0 ? disponibles.splice(i, 1)[0] : null;
      pg.jugades.push(f);
      if (!escena) continue; // the sentence names nothing to draw: nothing moves, nothing is wrong
      pg.escenes.push(escena);
      // queues on the page's stage: characters stay, new ones enter (the sentence is already beside it);
      // the Matxa voice reads it as it plays (asked now, so it is ready when its turn comes)
      pinta($("escenari"), escena, { text: false, dibuixa, veu: soActiu() ? veu(escena.text) : null });
      $("video").disabled = gravant;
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
  $("video").disabled = gravant || !pagines.some((p) => p.escenes.length);
  nouEscenari();
  for (const e of pg.escenes) pinta($("escenari"), e, { text: false, dibuixa }); // the page's scene plays again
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
// sound and voice on/off (kept in this browser)
const botoSo = () => {
  $("so").setAttribute("aria-pressed", String(soActiu()));
  $("so").textContent = soActiu() ? "🔊 Veu i sons" : "🔇 Sense so";
};
$("so").addEventListener("click", () => {
  posaSo(!soActiu());
  botoSo();
});
botoSo();

// the finished tale as a video: every page plays again on the stage and is recorded (comu/gravacio.js)
$("video").addEventListener("click", async () => {
  const llibre = pagines.map((p) => p.escenes).filter((es) => es.length);
  if (!llibre.length || gravant) return;
  if (!potGravar()) {
    $("gravant").textContent = "Aquest navegador no pot fer vídeos. Prova-ho amb Chrome o Edge.";
    return;
  }
  gravant = true;
  document.body.classList.add("gravant");
  $("video").disabled = true;
  $("baixa").hidden = true;
  $("text").disabled = true;
  generacio++; // a sentence still being drawn for the page will not play over the recording
  $("gravant").textContent = "🎬 Gravant el teu conte… mira'l mentre es fa!";
  try {
    const r = await gravaConte(llibre, {
      escenari: $("escenari"), dibuixa,
      veu: soActiu() ? (text) => veu(text) : null,
      progres: (t) => ($("gravant").textContent = `🎬 Gravant… ${t}`),
    });
    if (r) {
      const url = URL.createObjectURL(r.blob);
      $("baixa").href = url;
      $("baixa").download = `el-meu-conte.${r.ext}`;
      $("baixa").hidden = false;
      $("gravant").textContent = "Ja està! El teu conte és un vídeo. 🎉";
    }
  } catch (err) {
    console.error(err);
    $("gravant").textContent = "No he pogut fer el vídeo. Torna-ho a provar.";
  } finally {
    gravant = false;
    document.body.classList.remove("gravant");
    $("text").disabled = false;
    $("video").disabled = false;
    mostra(); // back to the page the child was writing
  }
});

mostra();
estat($("estat"));
