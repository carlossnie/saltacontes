// Shared helpers of every page: API calls, model status, the child's profile, Matxa voice, hold-to-talk.
// Plain ES modules, no build. Inline scripts are blocked by the CSP: keep code in files.
export const $ = (id) => document.getElementById(id);

// A link shared in Google Classroom (comu/classroom.js) carries `?classe=CODE`: the child lands in that class.
const classeURL = new URLSearchParams(location.search).get("classe");
if (classeURL && /^[\p{L}\p{N}_-]{1,20}$/u.test(classeURL.trim())) localStorage.classe = classeURL.trim();

export function perfil() {
  return {
    alumne: localStorage.alumne || "anonim",
    classe: localStorage.classe || "DEMO",
    llengua: localStorage.llengua || "es",
    accent: localStorage.accent || "central",
    estil: localStorage.estil || "dibuixat", // how the tales are drawn (comu/escena.js reads it too)
  };
}

export async function api(path, { json, form } = {}) {
  const opts = json ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(json) }
    : form ? { method: "POST", body: form } : {};
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  return { ok: r.ok, status: r.status, data, error: data.detail || data.error || "Alguna cosa ha fallat." };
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

export async function digues(text, accent = perfil().accent) {
  const a = await veu(text, accent);
  if (!a) return;
  await a.play().catch(() => {});
  return new Promise((ok) => { a.onended = ok; a.onerror = ok; });
}

// Hold the button to record; on release calls onAudio(blob, durationMs).
// Works with mouse, pen and touch: the pointer is captured (a finger sliding off the button keeps recording), a
// long press opens no context menu, and releasing before the microphone is ready cancels the recording.
export function mantenPerGravar(boto, onAudio, onError, onProgres) {
  let rec = null, trossos = [], t0 = 0, premut = false;
  async function comenca(e) {
    if (e.button > 0 || premut) return;
    e.preventDefault();
    premut = true;
    try { boto.setPointerCapture(e.pointerId); } catch { /* old browsers: pointerleave still stops */ }
    boto.setAttribute("aria-pressed", "true");
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      premut = false;
      boto.setAttribute("aria-pressed", "false");
      onError && onError("Cal permís per fer servir el micròfon.");
      return;
    }
    if (!premut) { stream.getTracks().forEach((t) => t.stop()); return; } // released while asking for the mic
    trossos = []; t0 = performance.now();
    rec = new MediaRecorder(stream);
    rec.ondataavailable = (ev) => {
      trossos.push(ev.data);
      // live follow: the audio so far (chunks of one recording are not decodable alone)
      if (onProgres && rec.state === "recording") onProgres(new Blob(trossos, { type: rec.mimeType || "audio/webm" }), performance.now() - t0);
    };
    rec.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      onAudio(new Blob(trossos, { type: rec.mimeType || "audio/webm" }), performance.now() - t0);
    };
    rec.start(onProgres ? 1500 : undefined);
  }
  function para() {
    if (!premut) return;
    premut = false;
    if (rec && rec.state === "recording") rec.stop();
    boto.setAttribute("aria-pressed", "false");
  }
  boto.classList.add("mantenir");
  boto.addEventListener("pointerdown", comenca);
  boto.addEventListener("pointerup", para);
  boto.addEventListener("pointercancel", para);
  boto.addEventListener("lostpointercapture", para);
  boto.addEventListener("pointerleave", (e) => { if (!boto.hasPointerCapture?.(e.pointerId)) para(); });
  boto.addEventListener("contextmenu", (e) => e.preventDefault());
}
