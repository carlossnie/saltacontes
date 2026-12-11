// Ask for mono speech capture without making any hardware capability mandatory.
export const veu = { channelCount: { ideal: 1 }, echoCancellation: { ideal: true },
  noiseSuppression: { ideal: true }, autoGainControl: { ideal: true } };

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
  function allibera(s) {
    s.control.abort();
    s.stream?.getTracks().forEach(t => t.stop());
    if (actual === s) {
      actual = null;
      mostra(etiqueta);
    }
  }
  async function comenca(e) {
    if (e.button !== 0 || actual) return;
    e.preventDefault();
    const s = actual = { id: e.pointerId, control: new AbortController() };
    try { boto.setPointerCapture(e.pointerId); } catch { /* pointerleave fallback */ }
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
      const rec = s.rec = new MediaRecorder(s.stream);
      const parts = [], signal = s.control.signal;
      const blob = () => new Blob(parts, { type: rec.mimeType || parts[0]?.type || "audio/webm" });
      const { channelCount, sampleRate, noiseSuppression, echoCancellation, autoGainControl } =
        s.stream.getAudioTracks()[0].getSettings?.() || {};
      const settings = { channelCount, sampleRate, noiseSuppression, echoCancellation, autoGainControl };
      rec.ondataavailable = async ev => {
        if (!ev.data.size || actual !== s) return;
        parts.push(ev.data);
        if (!onProgres || signal.aborted || s.pending || rec.state !== "recording") return;
        s.pending = true;
        try { await onProgres(blob(), signal); }
        catch { /* optional preview: the final attempt still runs */ }
        finally { s.pending = false; }
      };
      rec.onerror = () => {
        if (actual !== s) return;
        allibera(s);
        onError("No s’ha pogut gravar. Torna-ho a provar.");
      };
      rec.onstop = async () => {
        if (actual !== s) return;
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
      rec.start(onProgres ? 1500 : undefined);
      s.inici = performance.now();
      mostra("🎙 Ara sí, parla!", true);
    } catch {
      allibera(s);
      onError("No s’ha pogut iniciar la gravació. Prova un altre navegador.");
    }
  }
  function para(e) {
    const s = actual;
    if (!s || s.id !== e.pointerId || s.final) return;
    if (!s.rec || e.type === "pointercancel") return allibera(s);
    s.final = performance.now();
    s.control.abort();
    mostra("Escoltant…");
    if (s.rec.state === "recording") s.rec.stop();
  }
  boto.classList.add("mantenir");
  boto.addEventListener("pointerdown", comenca);
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) boto.addEventListener(event, para);
  boto.addEventListener("pointerleave", e => { if (!boto.hasPointerCapture?.(e.pointerId)) para(e); });
  boto.addEventListener("contextmenu", e => e.preventDefault());
  window.addEventListener("pagehide", () => { if (actual) allibera(actual); });
}
