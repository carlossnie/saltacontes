// Talking to the backend (/api only, docs/API.md) and to the phone's speaker and microphone.
// The AINA key never reaches the phone: every model is behind our /api.
import { reprodueix, posaSo } from "../motor/so.js";
import { ajust, escolta } from "./ajustos.js";

/** `api(path, {json|form|method})` → `{ ok, status, data, error }`, never throws. */
export async function api(path, { json, form, method, signal } = {}) {
  const opts = { method: method || (json || form ? "POST" : "GET"), signal };
  if (json) { opts.body = JSON.stringify(json); opts.headers = { "Content-Type": "application/json" }; }
  if (form) { const f = new FormData(); for (const [k, v] of Object.entries(form)) if (v != null) f.append(k, v); opts.body = f; }
  try {
    const r = await fetch(path, opts);
    const tipus = r.headers.get("content-type") || "";
    const data = tipus.includes("json") ? await r.json() : null;
    return { ok: r.ok, status: r.status, data, error: r.ok ? null : data?.detail || data?.error || `Error ${r.status}` };
  } catch (e) {
    if (e.name === "AbortError") return { ok: false, status: 0, data: null, error: "aturat" };
    return { ok: false, status: 0, data: null, error: "Sense connexió" };
  }
}

// GET answers that never change while the app is open (catalogue, tales): one request per path
const memo = new Map();
export function apiCau(path) {
  if (!memo.has(path)) memo.set(path, api(path).then((r) => { if (!r.ok) memo.delete(path); return r; }));
  return memo.get(path);
}

// ── voice (Matxa through /api/tts), cached per text for this session ──
const veus = new Map();
let parlant = null;
posaSo(ajust("so"));
escolta((a) => posaSo(a.so));

async function wav(text) {
  if (!veus.has(text)) {
    veus.set(text, fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, accent: ajust("accent") }) })
      .then((r) => (r.ok ? r.blob() : null)).then((b) => (b ? URL.createObjectURL(b) : null))
      .catch(() => null));
    if (veus.size > 80) veus.delete(veus.keys().next().value);
  }
  const url = await veus.get(text);
  if (!url) veus.delete(text);
  return url;
}

/** Say `text` aloud; resolves when it ends (or at once without sound or voice). Stops the previous sentence. */
export async function digues(text) {
  calla();
  if (!text || !ajust("so")) return;
  const url = await wav(text);
  if (!url) return;
  const a = new Audio(url);
  parlant = a;
  await reprodueix(a, 30);
  if (parlant === a) parlant = null;
}
export function calla() { if (parlant) { parlant.pause(); parlant = null; } }
/** Fetch a sentence's audio ahead so the tap answers at once. */
export const prepara = (text) => { if (text && ajust("so")) wav(text); };

// ── the microphone ──
function opcionsGravacio() {
  const opts = { audioBitsPerSecond: 32000 };
  if (typeof MediaRecorder?.isTypeSupported === "function") {
    for (const mime of ["audio/ogg;codecs=opus", "audio/webm;codecs=opus", "audio/mp4"]) {
      if (MediaRecorder.isTypeSupported(mime)) { opts.mimeType = mime; break; }
    }
  }
  return opts;
}

export const potGravar = () => !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);

/** Start recording; returns `{ atura() → Promise<{blob, ms}>, cancela() }`. Throws if the mic is refused. */
export async function grava({ maxMs = 60000, onNivell } = {}) {
  calla();
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
  const rec = new MediaRecorder(stream, opcionsGravacio());
  const parts = [];
  rec.ondataavailable = (e) => e.data.size && parts.push(e.data);
  const t0 = performance.now();
  rec.start(250);
  dispatchEvent(new CustomEvent("saltacontes:micro", { detail: true }));
  // a level meter so the child sees the mic hears them
  let raf = 0, ctx = null;
  if (onNivell) {
    try {
      ctx = new (window.AudioContext || window.webkitAudioContext)();
      const an = ctx.createAnalyser();
      an.fftSize = 256;
      ctx.createMediaStreamSource(stream).connect(an);
      const buf = new Uint8Array(an.fftSize);
      const pas = () => {
        an.getByteTimeDomainData(buf);
        let s = 0; for (const v of buf) s += (v - 128) ** 2;
        onNivell(Math.min(1, Math.sqrt(s / buf.length) / 40));
        raf = requestAnimationFrame(pas);
      };
      pas();
    } catch { /* no meter */ }
  }
  let fet = false;
  const tanca = () => {
    if (fet) return; fet = true;
    cancelAnimationFrame(raf); ctx?.close?.();
    stream.getTracks().forEach((t) => t.stop());
    dispatchEvent(new CustomEvent("saltacontes:micro", { detail: false }));
  };
  const limit = setTimeout(() => rec.state === "recording" && rec.stop(), maxMs);
  return {
    atura: () => new Promise((ok) => {
      clearTimeout(limit);
      const fi = () => { tanca(); ok({ blob: new Blob(parts, { type: rec.mimeType || "audio/webm" }), ms: Math.round(performance.now() - t0) }); };
      if (rec.state === "inactive") fi(); else { rec.onstop = fi; rec.stop(); }
    }),
    cancela: () => { clearTimeout(limit); try { rec.stop(); } catch { /* already */ } tanca(); },
  };
}

/** Speech to text (Whisper through /api/transcriu). */
export async function transcriu(blob) {
  const r = await api("/api/transcriu", { form: { audio: blob } });
  return r.ok ? (r.data?.text || "").trim() : null;
}
