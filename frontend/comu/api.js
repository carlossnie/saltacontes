// Shared helpers of every page: API calls, model status, the child's profile, Matxa voice, hold-to-talk.
// Plain ES modules, no build. Inline scripts are blocked by the CSP: keep code in files.
export const $ = (id) => document.getElementById(id);

const CLASSE_RE = /^[\p{L}\p{N}_-]{1,20}$/u;
const CTRL_HTML_RE = /[\x00-\x1f\x7f<>]/g;

function llegeixLS(clau) {
  try { return localStorage.getItem(clau) || ""; } catch { return ""; }
}

function desaLS(clau, valor) {
  try { localStorage.setItem(clau, valor); } catch { /* private mode */ }
}

export function parametreSegur(nom, { regex = null, max = 64, defecte = "", search = typeof location !== "undefined" ? location.search : "" } = {}) {
  const brut = new URLSearchParams(search).get(nom);
  if (brut == null) return defecte;
  const net = brut.replace(CTRL_HTML_RE, "").trim().slice(0, max);
  if (!net || (regex && !regex.test(net))) return defecte;
  return net;
}

// A link shared in Google Classroom (comu/classroom.js) carries `?classe=CODE`: the child lands in that class.
const classeURL = parametreSegur("classe", { regex: CLASSE_RE, max: 20 });
if (classeURL) desaLS("classe", classeURL);

export function perfil() {
  const alumne = llegeixLS("alumne").replace(CTRL_HTML_RE, "").trim().slice(0, 40) || "anonim";
  const classeBrut = llegeixLS("classe").trim();
  const classe = CLASSE_RE.test(classeBrut) ? classeBrut : "DEMO";
  const llenguaBrut = llegeixLS("llengua").trim();
  const llengua = /^[a-z]{2,8}$/i.test(llenguaBrut) ? llenguaBrut : "es";
  const accentBrut = llegeixLS("accent").trim();
  const accent = /^[a-z-]{2,20}$/i.test(accentBrut) ? accentBrut : "central";
  const estilBrut = llegeixLS("estil").trim();
  const estil = /^[a-z0-9_-]{1,30}$/i.test(estilBrut) ? estilBrut : "drac_pintat";
  return {
    alumne,
    classe,
    llengua,
    accent,
    estil, // how the tales are drawn (comu/escena.js reads it too)
  };
}

export async function api(path, { json, form, signal, timeout } = {}) {
  if (typeof path !== "string" || !path.trim()) throw new TypeError("Ruta d'API no vàlida");
  if (typeof location !== "undefined" && location?.origin) {
    const dest = new URL(path, location.origin);
    if (dest.origin !== location.origin || !["http:", "https:"].includes(dest.protocol)) {
      throw new TypeError("Ruta d'API no vàlida");
    }
  }
  const opts = json ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(json) }
    : form ? { method: "POST", body: form } : {};
  const control = new AbortController();
  const cancel = () => control.abort();
  if (signal?.aborted) cancel();
  signal?.addEventListener("abort", cancel, { once: true });
  const timer = timeout && setTimeout(cancel, timeout);
  try {
    const r = await fetch(path, { ...opts, signal: control.signal });
    const data = await r.json().catch(() => ({}));
    if (control.signal.aborted) throw new Error("Temps esgotat");
    const retryAfter = Number(r.headers.get("Retry-After")); // seconds; NaN/absent -> null
    return { ok: r.ok, status: r.status, data, retryAfter: Number.isFinite(retryAfter) && r.headers.has("Retry-After") ? retryAfter : null, error: data.detail || data.error || "Alguna cosa ha fallat." };
  } catch (error) {
    if (!timeout) throw error;
    return { ok: false, status: 0, error: "No hem rebut la resposta. Torna-ho a provar o escriu el text." };
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", cancel);
  }
}

export async function estat(el) {
  try {
    const { data } = await api("/api/estat");
    const proves = Object.values(data.models).includes("mock");
    el.textContent = proves ? "Models de proves" : "Models AINA";
    el.className = "estat " + (proves ? "proves" : "reals");
  } catch { el.textContent = "Sense servidor"; }
}

// Matxa voice for a text: an <audio> with its metadata loaded, or null when the voice is down.
export async function veu(text, accent = perfil().accent) {
  try {
    const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, accent }) });
    if (!r.ok) return null;
    const url = URL.createObjectURL(await r.blob());
    const a = new Audio(url);
    a.addEventListener("ended", () => URL.revokeObjectURL(url));
    await new Promise((ok) => { a.onloadedmetadata = ok; a.onerror = ok; });
    if (a.error) { URL.revokeObjectURL(url); return null; }
    return a;
  } catch { return null; }
}

// Say a text with the Matxa voice through the shared mixer (voice volume, mute, limiter: comu/so.js, #283).
export async function digues(text, accent = perfil().accent) {
  const a = await veu(text, accent);
  if (!a) return;
  const { reprodueix } = await import("./so.js");
  return reprodueix(a);
}

export { mantenPerGravar } from "./micro.js";
