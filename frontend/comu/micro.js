// Ask for mono speech capture without making any hardware capability mandatory.
export const veu = { channelCount: { ideal: 1 }, echoCancellation: { ideal: true },
  noiseSuppression: { ideal: true }, autoGainControl: { ideal: true } };

// Prefer compact mono Opus speech encoding; native OGG avoids backend webm->ogg remuxing when supported.
function opcionsGravacio() {
  const opts = { audioBitsPerSecond: 32000 };
  if (typeof MediaRecorder?.isTypeSupported === "function") {
    for (const mime of ["audio/ogg;codecs=opus", "audio/webm;codecs=opus"]) {
      if (MediaRecorder.isTypeSupported(mime)) {
        opts.mimeType = mime;
        break;
      }
    }
  }
  return opts;
}

function iniciaMonitorVeu(s, onVeu, onActivitat, onNivell) {
  const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
  if (!AC || !s.stream) return false;
  try {
    const ctx = s.audioCtx = new AC();
    const src = ctx.createMediaStreamSource(s.stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    src.connect(analyser);
    const buf = new Float32Array(analyser.fftSize);
    let parlant = false, darreraVeu = 0;
    s.vadTimer = setInterval(() => {
      if (s.control.signal.aborted) return;
      analyser.getFloatTimeDomainData(buf);
      let pic = 0, energia = 0;
      for (let k = 0; k < buf.length; k++) {
        const x = buf[k];
        const a = Math.abs(x);
        if (a > pic) pic = a;
        energia += x * x;
      }
      const rms = Math.sqrt(energia / buf.length);
      onNivell?.(rms);
      if (pic >= 0.004) onActivitat?.();
      const ara = performance.now();
      if (rms >= 0.012) darreraVeu = ara;
      const actiu = rms >= 0.012 || (parlant && ara - darreraVeu < 350);
      if (actiu !== parlant) {
        parlant = actiu;
        onVeu?.(parlant);
      }
    }, 80);
    return true;
  } catch {
    return false;
  }
}

// Measure the finished recording, not room noise during a pause. Never gate on average
// volume: slow readers can have long gaps. A missing decoder must not prevent ASR.
export async function mesura(blob) {
  try {
    const ctx = new OfflineAudioContext(1, 1, 16000);
    const audio = await ctx.decodeAudioData(await blob.arrayBuffer());
    let pic = 0, energia = 0;
    for (let c = 0; c < audio.numberOfChannels; c++) {
      const samples = audio.getChannelData(c);
      for (const x of samples) {
        pic = Math.max(pic, Math.abs(x));
        energia += x * x;
      }
    }
    const rms = Math.sqrt(energia / (audio.length * audio.numberOfChannels));
    return { pic, rms, silenci: pic < 0.0001 };
  } catch { return null; }
}

export function mantenPerGravar(boto, onAudio, onError, onProgres, opcions = {}) {
  const etiqueta = boto.textContent;
  let actual = null;
  function mostra(text, grava = false) {
    boto.textContent = text;
    boto.setAttribute("aria-pressed", String(grava));
  }
  function aturaMonitor(s) {
    clearInterval(s.vadTimer);
    s.vadTimer = null;
    if (s.audioCtx) {
      s.audioCtx.close?.().catch?.(() => {});
      s.audioCtx = null;
    }
    opcions.onVeu?.(false);
  }
  function allibera(s) {
    clearTimeout(s.timer);
    aturaMonitor(s);
    s.control.abort();
    s.stream?.getTracks().forEach(t => t.stop());
    if (actual === s) {
      actual = null;
      opcions.ocupat?.(false);
      mostra(etiqueta);
    }
  }
  async function comenca(e = null) {
    if (boto.disabled || boto.hidden || (e && (e.button !== 0 || e.isPrimary === false))) return;
    if (actual) {
      if (opcions.alterna && actual.id == null) acaba(actual);
      return;
    }
    e?.preventDefault();
    const s = actual = { id: e?.pointerId ?? null, control: new AbortController() };
    opcions.ocupat?.(true);
    if (s.id != null) {
      try { boto.setPointerCapture(e.pointerId); } catch { /* pointerleave fallback */ }
    }
    mostra("Preparant el micròfon…");
    try {
      s.stream = await navigator.mediaDevices.getUserMedia({ audio: opcions.audio?.() ?? veu });
    } catch {
      if (actual === s) {
        allibera(s);
        onError("Comprova el micròfon i el permís per fer-lo servir.");
      }
      return;
    }
    if (actual !== s) return allibera(s);
    try {
      let rec;
      try { rec = new MediaRecorder(s.stream, opcionsGravacio()); }
      catch { rec = new MediaRecorder(s.stream); }
      s.rec = rec;
      const parts = [], signal = s.control.signal;
      const blob = () => new Blob(parts, { type: rec.mimeType || parts[0]?.type || "audio/webm" });
      const { channelCount, sampleRate, noiseSuppression, echoCancellation, autoGainControl } =
        s.stream.getAudioTracks()[0].getSettings?.() || {};
      const settings = { channelCount, sampleRate, noiseSuppression, echoCancellation, autoGainControl };
      // Collect 750 ms slices so the first preview lands early and catch-up has fresh audio,
      // while strictly keeping >= 1.5 s between requests and skipping pure-silence pauses.
      let pending = false, next = 0, sentCount = 0, veuNova = true, timer;
      signal.addEventListener("abort", () => clearTimeout(timer), { once: true });
      const vadActiu = (onProgres || opcions.onVeu || opcions.onNivell)
        ? iniciaMonitorVeu(s, opcions.onVeu, () => {
          const abans = veuNova;
          veuNova = true;
          if (!abans && onProgres) preview();
        }, opcions.onNivell) // onNivell(rms): optional live level (the reader's mic ring breathes with it)
        : false;
      async function preview() {
        if (signal.aborted || pending || rec.state !== "recording") return;
        if (parts.length <= sentCount) return;
        if (sentCount > 0 && vadActiu && !veuNova) return;
        clearTimeout(timer);
        const delay = next - performance.now();
        if (delay > 0) {
          timer = setTimeout(preview, Math.ceil(delay));
          return;
        }
        pending = true;
        sentCount = parts.length;
        veuNova = false;
        next = performance.now() + 1500;
        try { await onProgres(blob(), signal); }
        catch { /* optional preview: the final attempt still runs */ }
        finally {
          pending = false;
          if (parts.length > sentCount) preview();
        }
      }
      rec.ondataavailable = ev => {
        if (!ev.data.size || actual !== s) return;
        parts.push(ev.data);
        if (onProgres) preview();
      };
      rec.onerror = () => {
        if (actual !== s) return;
        allibera(s);
        onError("No s’ha pogut gravar. Torna-ho a provar.");
      };
      rec.onstop = async () => {
        if (actual !== s) return;
        aturaMonitor(s);
        s.stream.getTracks().forEach(t => t.stop());
        s.control.abort();
        try {
          if (!s.final) return onError("S’ha interromput la gravació. Torna-ho a provar.");
          const audio = blob();
          if (!audio.size) return onError("No ha arribat cap so. Torna-ho a provar.");
          const nivell = await mesura(audio);
          if (actual !== s) return;
          if (nivell?.silenci) return onError("Gairebé no se sent res. Acosta el micròfon i torna-ho a provar.");
          await onAudio(audio, s.final - s.inici, { nivell, settings });
        } catch { onError("No s’ha pogut processar l’àudio. Torna-ho a provar."); }
        finally { allibera(s); }
      };
      rec.start(onProgres ? 750 : undefined);
      s.inici = performance.now();
      mostra(opcions.alterna ? "🟢 Parla · Prem per acabar" : "🎙 Ara sí, parla!", true);
      if (opcions.alterna) {
        opcions.inici?.();
        s.timer = setTimeout(() => acaba(s), 120000);
      }
    } catch {
      allibera(s);
      onError("No s’ha pogut iniciar la gravació. Prova un altre navegador.");
    }
  }
  function acaba(s) {
    if (s !== actual || s.final) return;
    if (!s.rec) return allibera(s);
    clearTimeout(s.timer);
    s.final = performance.now();
    s.control.abort();
    mostra("Escoltant…");
    if (s.rec.state === "recording") s.rec.stop();
  }
  function para(e) {
    const s = actual;
    if (!s || s.id !== e.pointerId || s.final) return;
    if (e.type === "pointercancel") return allibera(s);
    // A quick tap latches the mic. A deliberate hold still finishes on release.
    if (opcions.alterna && e.type === "pointerup" && (!s.rec || performance.now() - s.inici < 500)) {
      s.id = null;
      return;
    }
    acaba(s);
  }
  if (opcions.alterna) {
    const alterna = () => comenca();
    // Keyboard/assistive clicks have no pointerdown. Space on other controls keeps its native action.
    boto.addEventListener("click", e => { if (e.detail === 0) alterna(); });
    window.addEventListener("keydown", e => {
      if (e.defaultPrevented || e.isComposing || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
      if (e.key === "Escape" && actual && !actual.final) {
        allibera(actual);
        onError("Gravació cancel·lada.");
        return;
      }
      if (e.code !== "Space" || boto.hidden || boto.disabled) return;
      if (e.target !== boto && (e.target.isContentEditable ||
          e.target.closest("input,textarea,select,button,summary,a,[role=button]"))) return;
      e.preventDefault();
      if (!e.repeat) alterna();
    });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden && actual && !actual.final) {
        allibera(actual);
        onError("Gravació cancel·lada.");
      }
    });
  }
  boto.classList.add("mantenir");
  boto.addEventListener("pointerdown", comenca);
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) boto.addEventListener(event, para);
  boto.addEventListener("pointerleave", e => { if (!boto.hasPointerCapture?.(e.pointerId)) para(e); });
  boto.addEventListener("contextmenu", e => e.preventDefault());
  window.addEventListener("pagehide", () => { if (actual) allibera(actual); });
}
