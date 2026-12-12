// Ask for mono speech capture without making any hardware capability mandatory.
export const veu = { channelCount: { ideal: 1 }, echoCancellation: { ideal: true },
  noiseSuppression: { ideal: true }, autoGainControl: { ideal: true } };

// Tell comu/so.js while the microphone records, so no scene sound is captured as the child's voice (#283).
function avisaMicro(s, on) {
  if (!!s.avisat === on) return;
  s.avisat = on;
  try { globalThis.dispatchEvent?.(new CustomEvent("saltacontes:micro", { detail: on })); } catch { /* no DOM (tests) */ }
}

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

// Production spacing between preview request starts. The AINA gateway allows ~60 req/min and 20 concurrent per
// team (shared with the final `intent`, TTS, MT and every other reader), so one continuous reader at 1500 ms already
// uses 40 req/min. `opcions.cadenciaMs` is an experimental override for offline benchmarks and controlled trials
// only (#202); it is clamped to >= 750 ms and the pages never pass it.
const CADENCIA_MIN_MS = 1500;
const CADENCIA_EXPERIMENTAL_MIN_MS = 750;
// Preview backoff (#218): when `onProgres` resolves `{ ocupat: true, retryAfterMs? }` (HTTP 429 / Retry-After) the next
// preview waits for the server's Retry-After, else an exponential delay; any other answer resets it. The final
// recording is never delayed and a refused preview is never a reading mistake (the caller applies nothing).
const BACKOFF_BASE_MS = 3000;
const BACKOFF_MAX_MS = 20000;
export function esperaBackoff(fallades, retryAfterMs = null) {
  const exp = Math.min(BACKOFF_MAX_MS, BACKOFF_BASE_MS * 2 ** Math.max(0, fallades - 1));
  const demanada = Number.isFinite(retryAfterMs) && retryAfterMs > 0 ? Math.min(retryAfterMs, 60000) : 0;
  return Math.max(CADENCIA_MIN_MS, demanada || exp);
}
const SLICE_VAD_MS = 250;
const SLICE_SENSE_VAD_MS = 750;
const FINESTRA_INICIAL_MS = 750;
const FINESTRA_REPRESA_MS = 450;
const VAD_INTERVAL_MS = 40;
const FLUSH_STALE_MS = 40;
const FLUSH_FALLBACK_MS = 60;

function iniciaMonitorVeu(s, onVeu, onActivitat, onNivell) {
  const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
  if (!AC || !s.stream) return false;
  try {
    const ctx = s.audioCtx = new AC();
    if (ctx.state === "suspended") ctx.resume?.().catch?.(() => {});
    const src = ctx.createMediaStreamSource(s.stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    src.connect(analyser);
    const buf = new Float32Array(analyser.fftSize);
    let parlant = false, darreraVeu = 0, soroll = 0.003, prevRms = -1, ticks = 0;
    s.vadPicMax = 0;
    s.vadRmsMax = 0;
    s.vadTimer = setInterval(() => {
      if (s.control.signal.aborted) return;
      ticks++;
      analyser.getFloatTimeDomainData(buf);
      let pic = 0, energia = 0;
      for (let k = 0; k < buf.length; k++) {
        const x = buf[k];
        const a = Math.abs(x);
        if (a > pic) pic = a;
        energia += x * x;
      }
      const rms = Math.sqrt(energia / buf.length);
      onNivell?.(rms); // optional live level (the reader's mic ring breathes with it)
      if (pic > s.vadPicMax) s.vadPicMax = pic;
      if (rms > s.vadRmsMax) s.vadRmsMax = rms;
      // Track steady room noise conservatively so quiet voices (<0.010 RMS) are never suppressed
      // while constant background hum (0.010-0.025 RMS) does not hold speech activity permanently open.
      const estable = prevRms >= 0 && Math.abs(rms - prevRms) <= 0.002;
      prevRms = rms;
      if (rms < soroll) {
        soroll = Math.max(0.002, soroll * 0.7 + rms * 0.3);
      } else if (rms >= 0.01 && rms <= 0.025 && (ticks === 1 || estable)) {
        soroll = Math.min(0.022, ticks === 1 ? rms : soroll * 0.6 + rms * 0.4);
      }
      const llindarActivitat = Math.max(0.004, soroll * 1.8);
      const llindarVeu = Math.max(0.006, soroll * 2.2);
      const ara = performance.now();
      const teVeu = rms >= llindarVeu;
      if (pic >= llindarActivitat && (teVeu || soroll <= 0.005)) onActivitat?.(ara);
      if (teVeu) darreraVeu = ara;
      const actiu = teVeu || (parlant && ara - darreraVeu < 350);
      if (actiu !== parlant) {
        parlant = actiu;
        onVeu?.(parlant);
      }
    }, VAD_INTERVAL_MS);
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
  const cadencia = Number.isFinite(opcions.cadenciaMs)
    ? Math.max(CADENCIA_EXPERIMENTAL_MIN_MS, opcions.cadenciaMs)
    : CADENCIA_MIN_MS;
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
    avisaMicro(s, false);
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
    avisaMicro(s, true);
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
      // With VAD: collect 250 ms slices, defer the first preview until 750 ms of actual speech
      // (avoiding empty requests and short-clip hallucinations) and wait 450 ms after resumed
      // speech so the request contains the new words, while strictly keeping >= 1.5 s spacing.
      let pending = false, next = 0, sentCount = 0, timer, flushTimer, fallades = 0;
      let primeraVeuAt = null, represaAt = null, darrerChunkAt = 0, demanatFlush = false;
      const netejaTimers = () => { clearTimeout(timer); clearTimeout(flushTimer); };
      signal.addEventListener("abort", netejaTimers, { once: true });
      const vadActiu = (onProgres || opcions.onVeu || opcions.onNivell)
        ? iniciaMonitorVeu(s, opcions.onVeu, (ara = performance.now()) => {
          if (primeraVeuAt === null) {
            primeraVeuAt = ara;
            veuNova = true;
            if (onProgres) preview();
            return;
          }
          if (!veuNova) {
            veuNova = true;
            if (sentCount > 0) represaAt = ara;
            if (onProgres) preview();
          }
        }, opcions.onNivell)
        : false;
      let veuNova = !vadActiu;
      async function preview(despresFlush = false) {
        if (signal.aborted || pending || rec.state !== "recording") return;
        if (vadActiu && !veuNova) return;
        if (!despresFlush && parts.length <= sentCount && (!vadActiu || primeraVeuAt === null)) return;
        clearTimeout(timer);
        const ara = performance.now();
        let earliest = next;
        if (vadActiu) {
          if (sentCount === 0) earliest = Math.max(next, (primeraVeuAt ?? s.inici) + FINESTRA_INICIAL_MS);
          else if (represaAt !== null) earliest = Math.max(next, represaAt + FINESTRA_REPRESA_MS);
        }
        const delay = earliest - ara;
        if (delay > 0) {
          timer = setTimeout(preview, Math.ceil(delay));
          return;
        }
        // Flush fresh audio from MediaRecorder before sending so previews are never stale by a slice.
        if (!despresFlush && typeof rec.requestData === "function" && ara - darrerChunkAt >= FLUSH_STALE_MS) {
          if (!demanatFlush) {
            demanatFlush = true;
            clearTimeout(flushTimer);
            flushTimer = setTimeout(() => {
              demanatFlush = false;
              preview(true);
            }, FLUSH_FALLBACK_MS);
            try { rec.requestData(); return; }
            catch { demanatFlush = false; clearTimeout(flushTimer); }
          }
          return;
        }
        if (parts.length <= sentCount) return;
        demanatFlush = false;
        clearTimeout(flushTimer);
        pending = true;
        sentCount = parts.length;
        veuNova = !vadActiu;
        represaAt = null;
        next = performance.now() + cadencia;
        try {
          const res = await onProgres(blob(), signal);
          if (res?.ocupat && !signal.aborted) {
            fallades++;
            next = Math.max(next, performance.now() + esperaBackoff(fallades, res.retryAfterMs));
          } else if (!signal.aborted) fallades = 0;
        }
        catch { /* optional preview: the final attempt still runs */ }
        finally {
          pending = false;
          if (parts.length > sentCount || (vadActiu && veuNova)) preview();
        }
      }
      rec.ondataavailable = ev => {
        if (!ev.data.size || actual !== s) return;
        parts.push(ev.data);
        darrerChunkAt = performance.now();
        if (demanatFlush) {
          demanatFlush = false;
          clearTimeout(flushTimer);
          if (onProgres) preview(true);
          return;
        }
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
        avisaMicro(s, false);
        s.control.abort();
        try {
          if (!s.final) return onError("S’ha interromput la gravació. Torna-ho a provar.");
          const audio = blob();
          if (!audio.size) return onError("No ha arribat cap so. Torna-ho a provar.");
          // Skip redundant full-file OfflineAudioContext decode when live VAD already confirmed audio.
          const nivell = vadActiu && s.vadPicMax >= 0.004
            ? { pic: s.vadPicMax, rms: s.vadRmsMax, silenci: false }
            : await mesura(audio);
          if (actual !== s) return;
          if (nivell?.silenci) return onError("Gairebé no se sent res. Acosta el micròfon i torna-ho a provar.");
          await onAudio(audio, s.final - s.inici, { nivell, settings });
        } catch { onError("No s’ha pogut processar l’àudio. Torna-ho a provar."); }
        finally { allibera(s); }
      };
      rec.start(onProgres ? (vadActiu ? SLICE_VAD_MS : SLICE_SENSE_VAD_MS) : undefined);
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
  // Programmatic end of the running recording through the normal stop path (last chunk included). `token` is the
  // object `actual` held when the caller decided; a newer or already-finished recording is never touched.
  return {
    activa: () => (actual && !actual.final ? actual : null),
    acaba: (token) => { if (token && token === actual && !actual.final) { acaba(actual); return true; } return false; },
  };
}
