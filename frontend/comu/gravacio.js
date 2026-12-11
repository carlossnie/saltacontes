// Export a finished tale as a video (#132): every page plays again on a stage the child watches, each frame of the
// stage's SVG is drawn on a canvas with the sentence as a subtitle, and the canvas plus everything that sounds (Matxa
// narration and the scene sounds, comu/so.js) is recorded with MediaRecorder. All in the browser: nothing is uploaded.
import { pinta } from "/static/comu/escena.js";
import { flux } from "/static/comu/so.js";

const AMPLE = 1280;
const ALT = 720;
const ESCENA_ALT = 640; // the stage is 2:1; the band below carries the sentence

/** Whether this browser can record a video at all. */
export const potGravar = () => typeof MediaRecorder !== "undefined" && !!HTMLCanvasElement.prototype.captureStream;

function format() {
  for (const [mime, ext] of [["video/mp4;codecs=avc1.42E01E,mp4a.40.2", "mp4"], ["video/mp4", "mp4"],
    ["video/webm;codecs=vp9,opus", "webm"], ["video/webm", "webm"]]) {
    if (MediaRecorder.isTypeSupported(mime)) return { mime, ext };
  }
  return { mime: "", ext: "webm" };
}

/** The CSS the stage's SVG needs outside the page (which mouth and badge each face shows). */
function cssEscena() {
  let css = "text { font-family: Andika, system-ui, sans-serif; }";
  for (const full of document.styleSheets) {
    let regles;
    try { regles = full.cssRules; } catch { continue; }
    for (const r of regles) if (r.selectorText?.includes(".actor")) css += r.cssText;
  }
  return css;
}

function lines(c, text, max) {
  const out = [];
  let ara = "";
  for (const w of text.split(/\s+/)) {
    const prova = ara ? `${ara} ${w}` : w;
    if (c.measureText(prova).width > max && ara) {
      out.push(ara);
      ara = w;
    } else ara = prova;
  }
  if (ara) out.push(ara);
  return out.slice(0, 2);
}

/**
 * Record the tale. `pagines`: [[escena, …], …] (one list of scenes per page); `veu(text)` → Promise<audio|null>;
 * `dibuixa` as for pinta; `progres(text)` reports to the page. Resolves with {blob, ext} or null if cancelled.
 */
export async function gravaConte(pagines, { escenari, veu = null, dibuixa = null, titol = "", progres = () => {}, cancel = { fet: false } }) {
  const canvas = document.createElement("canvas");
  canvas.width = AMPLE;
  canvas.height = ALT;
  const c = canvas.getContext("2d");
  const bg = getComputedStyle(escenari).backgroundColor;
  const fons = !bg || bg === "rgba(0, 0, 0, 0)" ? "#fffdf6" : bg;
  const css = cssEscena();
  const ser = new XMLSerializer();
  let frase = titol;
  let viu = true;
  let ocupat = false;

  async function fotograma() {
    if (ocupat) return; // one frame at a time: a slow device records fewer frames, never a backlog
    ocupat = true;
    try {
      // decode the frame first, then paint everything at once: the recording must never catch a half-drawn canvas
      const svg = escenari.querySelector("svg");
      let img = null;
      if (svg) {
        const copia = svg.cloneNode(true);
        copia.setAttribute("xmlns", "http://www.w3.org/2000/svg");
        copia.setAttribute("width", AMPLE);
        copia.setAttribute("height", ESCENA_ALT);
        const st = document.createElementNS("http://www.w3.org/2000/svg", "style");
        st.textContent = css;
        copia.prepend(st);
        const url = URL.createObjectURL(new Blob([ser.serializeToString(copia)], { type: "image/svg+xml" }));
        try {
          img = new Image();
          img.src = url;
          await img.decode();
        } finally { URL.revokeObjectURL(url); }
      }
      c.fillStyle = fons;
      c.fillRect(0, 0, AMPLE, ALT);
      if (img) c.drawImage(img, 0, 0, AMPLE, ESCENA_ALT);
      // the sentence, like a picture book's text under the picture
      c.fillStyle = "#FFFDF6";
      c.fillRect(0, ESCENA_ALT - 60, AMPLE, ALT - ESCENA_ALT + 60);
      c.fillStyle = "#2B2118";
      c.font = "700 42px Andika, system-ui, sans-serif";
      c.textAlign = "center";
      c.textBaseline = "middle";
      const ls = lines(c, frase, AMPLE - 120);
      ls.forEach((l, i) => c.fillText(l, AMPLE / 2, ESCENA_ALT - 6 + (i - (ls.length - 1) / 2) * 48));
    } catch { /* a frame that fails to draw is skipped */ }
    ocupat = false;
  }

  const video = canvas.captureStream(30);
  const so = flux();
  for (const t of so?.getAudioTracks() ?? []) video.addTrack(t);
  const { mime, ext } = format();
  const rec = new MediaRecorder(video, mime ? { mimeType: mime, videoBitsPerSecond: 4_000_000 } : undefined);
  const trossos = [];
  rec.ondataavailable = (ev) => ev.data.size && trossos.push(ev.data);
  const acabat = new Promise((ok) => (rec.onstop = ok));

  const bucle = () => {
    if (!viu) return;
    fotograma();
    requestAnimationFrame(bucle);
  };
  rec.start(500);
  bucle();
  try {
    // a title card, then every page
    escenari.replaceChildren();
    await new Promise((ok) => setTimeout(ok, 1200));
    for (let p = 0; p < pagines.length && !cancel.fet; p++) {
      progres(`Pàgina ${p + 1} de ${pagines.length}…`);
      escenari.replaceChildren(); // a new page: a new stage, as in the book
      for (const e of pagines[p]) {
        if (cancel.fet) break;
        frase = e.text || "";
        await pinta(escenari, e, { text: false, dibuixa, veu: veu ? veu(frase) : null });
      }
      await new Promise((ok) => setTimeout(ok, 500));
    }
    frase = "Fi";
    await new Promise((ok) => setTimeout(ok, 1500));
  } finally {
    viu = false;
    rec.stop();
    await acabat;
    for (const t of video.getTracks()) t.stop();
  }
  if (cancel.fet) return null;
  return { blob: new Blob(trossos, { type: mime.split(";")[0] || "video/webm" }), ext };
}
