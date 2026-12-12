#!/usr/bin/env node
// Reproducible offline benchmark for Saltacontes live guided-reading scheduling, VAD and tracking.
// Drives the real `frontend/comu/micro.js` + `frontend/llegir/seguiment.js` against the real
// `backend/app/domain/alineacio.py` alignment using a deterministic virtual clock and synthetic
// speech envelopes. Note: synthetic transcripts validate scheduling and alignment only; they do
// not measure acoustic Whisper accuracy (run real gateway checks separately).

import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { mantenPerGravar } from "../frontend/comu/micro.js";
import { aplicaParcial, creaSeguiment, vistaSeguiment } from "../frontend/llegir/seguiment.js";
import { creaGuia, estatGuia, fotogramesRevelat, notaResposta, notaVeu, veuTotal } from "../frontend/llegir/guia.js";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PY = process.env.SALTACONTES_PYTHON || "python3";

const PRINCESS = "Una vegada era un príncep. Volia casar-se amb una princesa, però tenia de ser una princesa perfecta i veritable.";
const DRAC = "Hi havia una vegada un drac petit que vivia al bosc.";
const CURTA = "El drac vola.";
const REPETIDA = "Una princesa i una princesa volien una princesa.";
const GAT = "El gat camina al bosc. Un ocell canta al bosc.";

// Syllable-by-syllable reader: each word is spoken as ~2-letter-pair chunks with 220 ms gaps; the ground-truth word
// span covers all its chunks. Returns { events (VAD/transcript), truth (word spans) }.
function syllableTimeline(words, { onsetMs = 300, sylMs = 260, sylGapMs = 220, wordGapMs = 450 } = {}) {
  const events = [], truth = [];
  let t = onsetMs;
  for (const w of words) {
    const n = Math.max(1, Math.round(w.replace(/[^\p{L}]/gu, "").length / 3));
    const start = t;
    for (let k = 0; k < n; k++) {
      events.push({ startMs: t, endMs: t + sylMs, rms: 0.05, peak: 0.08, text: k === n - 1 ? w : null });
      t += sylMs + (k < n - 1 ? sylGapMs : 0);
    }
    truth.push({ startMs: start, endMs: t, text: w });
    t += wordGapMs;
  }
  return { events, truth };
}

// Batch-evaluate alignment in Python via the real `app.domain.alineacio.segueix` so every
// partial uses the exact production Catalan alignment rules without duplicating logic.
function evalAlignment(expected, heard) {
  const code = `
import json, sys
sys.path.insert(0, ${JSON.stringify(resolve(ROOT, "backend"))})
from app.domain.alineacio import segueix
inp = json.loads(sys.stdin.read())
print(json.dumps(segueix(inp["expected"], inp["heard"])))
`;
  const r = spawnSync(PY, ["-c", code], {
    input: JSON.stringify({ expected, heard }),
    encoding: "utf8",
  });
  if (r.status !== 0) {
    throw new Error(`Python alignment failed: ${r.stderr}`);
  }
  return JSON.parse(r.stdout);
}

// Memoize identical (expected, heard) calls so the full 20-scenario x 6-delay matrix runs in ~1s.
const alignCache = new Map();
function segueixCached(expected, heard) {
  const key = `${expected}\0${heard}`;
  if (!alignCache.has(key)) alignCache.set(key, evalAlignment(expected, heard));
  return alignCache.get(key);
}

// Build a word speech timeline from a sentence or explicit word list.
function buildTimeline(words, { onsetMs = 0, wordDurMs = 360, gapMs = 40, rms = 0.05, peak = 0.08, pauseAfter = {} } = {}) {
  const events = [];
  let t = onsetMs;
  for (let i = 0; i < words.length; i++) {
    const startMs = t;
    const endMs = t + wordDurMs;
    events.push({ startMs, endMs, rms, peak, text: words[i] });
    t = endMs + gapMs + (pauseAfter[i] || 0);
  }
  return events;
}

function wordsOf(sentence) {
  return sentence.split(/\s+/).filter(Boolean);
}

// Deterministic virtual clock + simulated MediaRecorder + AudioContext/AnalyserNode.
async function runScenario(sc, { delayMs = 400, vadAvailable = true, failReqNums = new Set(), timeoutReqNums = new Set(), cadenciaMs, busyWindow = null, backoff = true } = {}) {
  let now = 0;
  let nextTimerId = 1;
  const timers = new Map(); // id -> { at, fn, interval }

  const origPerfNow = performance.now.bind(performance);
  const origSetTimeout = globalThis.setTimeout;
  const origClearTimeout = globalThis.clearTimeout;
  const origSetInterval = globalThis.setInterval;
  const origClearInterval = globalThis.clearInterval;
  const origWindow = globalThis.window;
  const origDocument = globalThis.document;
  const origAudioContext = globalThis.AudioContext;
  const origOfflineAudioContext = globalThis.OfflineAudioContext;
  const origMediaRecorder = globalThis.MediaRecorder;
  const origNav = navigator.mediaDevices;

  const schedule = (fn, ms, interval = 0) => {
    const id = nextTimerId++;
    timers.set(id, { at: now + Math.max(0, Number(ms) || 0), fn, interval });
    return id;
  };
  const cancel = (id) => { timers.delete(id); };

  performance.now = () => now;
  globalThis.setTimeout = (fn, ms = 0) => schedule(fn, ms, 0);
  globalThis.clearTimeout = cancel;
  globalThis.setInterval = (fn, ms = 0) => schedule(fn, ms, Math.max(1, Number(ms) || 1));
  globalThis.clearInterval = cancel;
  globalThis.window = new EventTarget();
  globalThis.document = new EventTarget();

  // Simulated audio chunk metadata keyed by Blob instance.
  const chunkMeta = new WeakMap();
  const speechEvents = sc.events;
  const noiseRms = sc.noiseRms ?? 0.0005;
  const noisePeak = sc.noisePeak ?? noiseRms * 1.4;
  const firstOnsetMs = speechEvents.length ? speechEvents[0].startMs : null;
  const lastEndMs = speechEvents.length ? speechEvents[speechEvents.length - 1].endMs : 2000;
  const stopMs = sc.stopMs ?? (lastEndMs + 450);

  function signalAt(t) {
    for (const ev of speechEvents) {
      if (t >= ev.startMs && t <= ev.endMs) {
        return { rms: Math.max(ev.rms, noiseRms), peak: Math.max(ev.peak, noisePeak) };
      }
    }
    return { rms: noiseRms, peak: noisePeak };
  }

  function transcriptUpTo(audioEndMs) {
    const heard = [];
    for (const ev of speechEvents) {
      const spoken = Math.max(0, Math.min(audioEndMs, ev.endMs) - ev.startMs);
      const frac = spoken / Math.max(1, ev.endMs - ev.startMs);
      if (frac >= 0.65 && ev.text) heard.push(ev.text);
    }
    return heard.join(" ");
  }

  // Track MediaRecorder and Blob chunks.
  let activeRecorder = null;
  let lastChunkAt = 0;
  const OrigBlob = globalThis.Blob;

  globalThis.Blob = class BenchBlob extends OrigBlob {
    constructor(parts = [], opts = {}) {
      super(parts, opts);
      let maxEnd = 0;
      let totalBytes = 0;
      for (const p of parts) {
        const m = chunkMeta.get(p);
        if (m) {
          if (m.endMs > maxEnd) maxEnd = m.endMs;
          totalBytes += m.bytes;
        }
      }
      if (totalBytes > 0) chunkMeta.set(this, { endMs: maxEnd, bytes: totalBytes });
    }
    get size() {
      const m = chunkMeta.get(this);
      return m ? m.bytes : super.size;
    }
    arrayBuffer() {
      return Promise.resolve(new ArrayBuffer(8));
    }
  };

  globalThis.MediaRecorder = class {
    constructor(stream, opts = {}) {
      this.stream = stream;
      this.mimeType = opts.mimeType || "audio/ogg;codecs=opus";
      this.state = "inactive";
      this._sliceTimer = null;
      activeRecorder = this;
    }
    static isTypeSupported(mime) {
      return mime === "audio/ogg;codecs=opus" || mime === "audio/webm;codecs=opus";
    }
    start(timeslice) {
      this.state = "recording";
      lastChunkAt = now;
      if (timeslice && timeslice > 0) {
        this._sliceTimer = schedule(() => this._emitChunk(), timeslice, timeslice);
      }
    }
    requestData() {
      if (this.state === "recording") this._emitChunk();
    }
    _emitChunk() {
      if (this.state !== "recording") return;
      const dur = Math.max(1, now - lastChunkAt);
      const bytes = Math.max(64, Math.round(dur * 4)); // ~32 kbps Opus
      const b = new globalThis.Blob([new Uint8Array(1)], { type: this.mimeType });
      chunkMeta.set(b, { endMs: now, bytes });
      lastChunkAt = now;
      this.ondataavailable?.({ data: b });
    }
    stop() {
      if (this._sliceTimer) cancel(this._sliceTimer);
      this._emitChunk();
      this.state = "inactive";
      this.done = this.onstop?.();
    }
  };

  if (vadAvailable) {
    globalThis.AudioContext = class {
      constructor() { this.state = "running"; }
      resume() { this.state = "running"; return Promise.resolve(); }
      createMediaStreamSource() { return { connect() {} }; }
      createAnalyser() {
        return {
          fftSize: 512,
          getFloatTimeDomainData(buf) {
            const { rms, peak } = signalAt(now);
            buf.fill(rms);
            if (buf.length > 0) buf[0] = peak;
          },
        };
      }
      close() { return Promise.resolve(); }
    };
  } else {
    delete globalThis.AudioContext;
  }

  let offlineDecodeCalls = 0;
  globalThis.OfflineAudioContext = class {
    async decodeAudioData() {
      offlineDecodeCalls++;
      // Simulate 45 ms offline decode cost on stop.
      await new Promise((r) => schedule(r, 45));
      const peak = speechEvents.length ? Math.max(...speechEvents.map((e) => e.peak)) : noisePeak;
      const arr = new Float32Array([peak]);
      return { numberOfChannels: 1, length: 1, getChannelData: () => arr };
    }
  };

  Object.defineProperty(navigator, "mediaDevices", {
    value: {
      async getUserMedia() {
        const track = { stop() {}, getSettings: () => ({ channelCount: 1, sampleRate: 48000 }) };
        return { getTracks: () => [track], getAudioTracks: () => [track] };
      },
    },
    configurable: true,
  });

  // Metrics
  let localFeedbackAt = null;
  let firstGreenAt = null;
  let resumedGreenAt = null;
  const advanceTimes = [];
  let reqCount = 0;
  let busyCount = 0; // previews answered 429 (#218)
  let emptyReqCount = 0;
  let totalBytes = 0;
  let cursorJumps = 0;
  let lostGreens = 0;
  let falsePositives = 0;
  let finalSentAt = null;
  let prevOk = 0;
  let prevActual = 0;

  let seguiment = creaSeguiment(sc.expected.split(" ").map((text) => ({ text })), { pronunciacio: Boolean(sc.pronunciacio) });
  let seq = 0;

  // #202 visual synchronization: provisional guide (guia.js) + staggered reveal, sampled every 40 ms against the
  // scripted word timing (synthetic ground truth). `baseline` = confirmed target shown immediately (pre-#202).
  const textos = sc.expected.split(" ");
  const guia = creaGuia();
  let mostrat = vistaSeguiment(seguiment); // what the page shows (after staggered reveal frames)
  let revelTok = 0;
  const sync = { samples: 0, lagBase: 0, lagGuia: 0, aheadMax: 0, aheadSamples: 0, behindBase: 0, behindGuia: 0,
    hintShown: 0, hintWrong: 0, hintDropped: 0, visUpdates: [], confUpdates: [] };
  const firstTouchBase = new Map(), firstTouchGuia = new Map();
  let prevHint = -1, prevVisKey = "";
  const truthAt = (t) => {
    let pos = 0;
    for (let k = 0; k < sc.truth.length; k++) {
      const ev = sc.truth[k];
      if (t >= ev.endMs) pos = k + 1;
      else if (t > ev.startMs) { pos = k + (t - ev.startMs) / (ev.endMs - ev.startMs); break; }
      else break;
    }
    return pos;
  };
  const shownTarget = () => {
    const k = mostrat.findIndex((w) => w.actual);
    return k < 0 ? mostrat.length : k;
  };
  function sample() {
    if (!sc.truth || now > stopMs) return;
    const truth = truthAt(now);
    const base = seguiment.actual;
    const target = shownTarget();
    const e = estatGuia(guia, now, textos, seguiment.actual);
    if (process.env.BENCH_NO_HINT) e.propera = -1; // ablation: within-word fill only
    const frac = e.idx === target ? e.fraccio : 0;
    const vis = target + frac;
    sync.samples++;
    sync.lagBase += Math.max(0, truth - base);
    sync.lagGuia += Math.max(0, truth - vis);
    if (truth - base > 0.5) sync.behindBase++;
    if (truth - vis > 0.5) sync.behindGuia++;
    if (vis > truth + 1e-9) { sync.aheadSamples++; sync.aheadMax = Math.max(sync.aheadMax, vis - truth); }
    // A word is "reached" once it is the blue target or confirmed behind it (guided: or carries the hint).
    for (let k = 0; k <= base; k++) if (!firstTouchBase.has(k)) firstTouchBase.set(k, now);
    for (let k = 0; k <= Math.max(target, e.propera); k++) if (!firstTouchGuia.has(k)) firstTouchGuia.set(k, now);
    if (e.propera >= 0) {
      sync.hintShown++;
      if (truth < e.propera) sync.hintWrong++; // hint on a word the reader has not started yet
    }
    if (prevHint >= 0 && e.propera !== prevHint && seguiment.actual < prevHint) sync.hintDropped++;
    prevHint = e.propera;
    const key = `${target}:${Math.floor(frac * 10)}:${e.propera}`;
    if (key !== prevVisKey) { sync.visUpdates.push(now); prevVisKey = key; }
  }
  schedule(function tick() { sample(); }, 40, 40);

  const button = new EventTarget();
  button.classList = { add() {} };
  button.setAttribute = () => {};

  const onProgres = (blob, signal) => {
    const reqNum = ++reqCount;
    const meta = chunkMeta.get(blob) || { endMs: now, bytes: blob.size };
    totalBytes += meta.bytes;
    const heard = transcriptUpTo(meta.endMs);
    if (!heard.trim()) emptyReqCount++;
    const mySeq = ++seq;
    const reqDelay = timeoutReqNums.has(reqNum) ? 5000 : delayMs;
    const veuEnviada = veuTotal(guia, now);
    const sentAt = now;

    return new Promise((resolve) => {
      if (signal.aborted) return resolve();
      const onAbort = () => { cancel(tid); resolve(); };
      signal.addEventListener("abort", onAbort, { once: true });
      const tid = schedule(() => {
        signal.removeEventListener("abort", onAbort);
        if (!signal.aborted && busyWindow && sentAt >= busyWindow.fromMs && sentAt < busyWindow.toMs) {
          busyCount++; // gateway 429: nothing is applied; a backing-off client is told, a naive one just sees a failure
          return resolve(backoff ? { ocupat: true, retryAfterMs: busyWindow.retryAfterMs ?? null } : undefined);
        }
        if (signal.aborted || failReqNums.has(reqNum) || timeoutReqNums.has(reqNum) || mySeq < seq) {
          return resolve();
        }
        const res = segueixCached(sc.expected, heard);
        const before = vistaSeguiment(seguiment);
        const nextSeg = aplicaParcial(seguiment, res);
        const after = vistaSeguiment(nextSeg);

        // Track regressions: lost greens or backward cursor jumps.
        const okBefore = before.filter((w) => w.estat === "ok" || w.estat === "aprox").length;
        const okAfter = after.filter((w) => w.estat === "ok" || w.estat === "aprox").length;
        if (okAfter < okBefore) lostGreens += (okBefore - okAfter);
        if (nextSeg.actual < seguiment.actual) cursorJumps++;

        // False positive check: confirmed word whose expected index was not yet spoken at audioEndMs.
        const spokenCount = heard ? wordsOf(heard).length : 0;
        if (okAfter > spokenCount) falsePositives += (okAfter - spokenCount);

        notaResposta(guia, { abans: seguiment.actual, actual: nextSeg.actual, paraules: textos, veuEnviada });
        seguiment = nextSeg;
        if (nextSeg.actual > before.findIndex((w) => w.actual) || okAfter > okBefore) sync.confUpdates.push(now);
        const tok = ++revelTok;
        for (const f of (process.env.BENCH_STAGGER ? fotogramesRevelat(before, after) : [{ ms: 0, vista: after }])) {
          if (f.ms === 0) mostrat = f.vista;
          else schedule(() => { if (tok === revelTok) mostrat = f.vista; }, f.ms);
        }
        if (okAfter > prevOk || nextSeg.actual > prevActual) {
          if (firstGreenAt === null && okAfter > 0) firstGreenAt = now;
          if (sc.resumeAtMs != null && resumedGreenAt === null && now > sc.resumeAtMs && okAfter > prevOk) {
            resumedGreenAt = now;
          }
          advanceTimes.push(now);
          prevOk = okAfter;
          prevActual = nextSeg.actual;
        }
        resolve();
      }, reqDelay);
    });
  };

  const onAudio = async (blob) => {
    finalSentAt = now;
    const meta = chunkMeta.get(blob) || { bytes: blob.size };
    totalBytes += meta.bytes;
  };

  mantenPerGravar(button, onAudio, () => {}, onProgres, {
    alterna: true,
    cadenciaMs,
    onVeu(v) {
      notaVeu(guia, v, now);
      if (v && localFeedbackAt === null && firstOnsetMs !== null && now >= firstOnsetMs) {
        localFeedbackAt = now;
      }
    },
  });

  // Trigger recording start at t = 0
  button.dispatchEvent(Object.assign(new Event("pointerdown"), { pointerId: 1, button: 0 }));
  await Promise.resolve();
  await Promise.resolve();

  // Schedule stop
  schedule(() => {
    button.dispatchEvent(Object.assign(new Event("pointerup"), { pointerId: 1, button: 0 }));
    if (activeRecorder?.state === "recording") {
      // If quick tap latched, click again to stop.
      button.dispatchEvent(Object.assign(new Event("pointerdown"), { pointerId: 1, button: 0 }));
    }
  }, stopMs);

  // Run virtual event loop
  let safety = 0;
  while (timers.size > 0 && now <= stopMs + 6000 && safety++ < 20000) {
    let bestId = null, bestAt = Infinity;
    for (const [id, t] of timers) {
      if (t.at < bestAt) { bestAt = t.at; bestId = id; }
    }
    if (bestId === null || bestAt > stopMs + 6000) break;
    const t = timers.get(bestId);
    timers.delete(bestId);
    now = t.at;
    if (t.interval > 0) {
      timers.set(bestId, { at: now + t.interval, fn: t.fn, interval: t.interval });
    }
    t.fn();
    // Flush microtasks so async preview/onstop continuations run at the exact virtual timestamp.
    for (let k = 0; k < 8; k++) await Promise.resolve();
  }

  // Restore globals
  performance.now = origPerfNow;
  globalThis.setTimeout = origSetTimeout;
  globalThis.clearTimeout = origClearTimeout;
  globalThis.setInterval = origSetInterval;
  globalThis.clearInterval = origClearInterval;
  globalThis.window = origWindow;
  globalThis.document = origDocument;
  globalThis.AudioContext = origAudioContext;
  globalThis.OfflineAudioContext = origOfflineAudioContext;
  globalThis.MediaRecorder = origMediaRecorder;
  globalThis.Blob = OrigBlob;
  Object.defineProperty(navigator, "mediaDevices", { value: origNav, configurable: true });

  const gaps = [];
  for (let i = 1; i < advanceTimes.length; i++) gaps.push(advanceTimes[i] - advanceTimes[i - 1]);
  const sortedGaps = [...gaps].sort((a, b) => a - b);
  const medGap = sortedGaps.length ? sortedGaps[Math.floor(sortedGaps.length / 2)] : null;
  const p95Gap = sortedGaps.length ? sortedGaps[Math.min(sortedGaps.length - 1, Math.floor(sortedGaps.length * 0.95))] : null;

  return {
    name: sc.name,
    delayMs,
    localFeedbackMs: localFeedbackAt != null && firstOnsetMs != null ? Math.round(localFeedbackAt - firstOnsetMs) : null,
    onsetToFirstGreenMs: firstGreenAt != null && firstOnsetMs != null ? Math.round(firstGreenAt - firstOnsetMs) : null,
    startToFirstGreenMs: firstGreenAt != null ? Math.round(firstGreenAt) : null,
    resumeToGreenMs: resumedGreenAt != null && sc.resumeAtMs != null ? Math.round(resumedGreenAt - sc.resumeAtMs) : null,
    medGapMs: medGap != null ? Math.round(medGap) : null,
    p95GapMs: p95Gap != null ? Math.round(p95Gap) : null,
    finalSubmitMs: finalSentAt != null ? Math.round(finalSentAt - stopMs) : null,
    reqCount,
    busyCount,
    emptyReqCount,
    totalKB: Number((totalBytes / 1024).toFixed(1)),
    confirmedWords: prevOk,
    falsePositives,
    cursorJumps,
    lostGreens,
    offlineDecodeCalls,
    reqPerMin: Number((reqCount / Math.max(1, stopMs) * 60000).toFixed(1)),
    sync: sc.truth ? summarizeSync(sync, firstTouchBase, firstTouchGuia, sc.truth) : null,
  };
}

function pct(xs, q) {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  return Math.round(s[Math.min(s.length - 1, Math.floor(s.length * q))]);
}
function gapsOf(ts) {
  const g = [];
  for (let i = 1; i < ts.length; i++) g.push(ts[i] - ts[i - 1]);
  return g;
}
// Per word k: when the display first "touched" k (became the blue target, or carried the hint), minus when the
// reader actually started saying k. Baseline touches only via the confirmed target.
function summarizeSync(sync, ftBase, ftGuia, truth) {
  const lagsBase = [], lagsGuia = [];
  for (let k = 1; k < truth.length; k++) {
    if (ftBase.has(k)) lagsBase.push(ftBase.get(k) - truth[k].startMs);
    if (ftGuia.has(k)) lagsGuia.push(ftGuia.get(k) - truth[k].startMs);
  }
  const mean = (xs) => (xs.length ? Math.round(xs.reduce((a, b) => a + b, 0) / xs.length) : null);
  const n = Math.max(1, sync.samples);
  return {
    meanLagWordsBase: Number((sync.lagBase / n).toFixed(2)),
    meanLagWordsGuia: Number((sync.lagGuia / n).toFixed(2)),
    behindPctBase: Math.round((100 * sync.behindBase) / n),
    behindPctGuia: Math.round((100 * sync.behindGuia) / n),
    aheadPct: Math.round((100 * sync.aheadSamples) / n),
    aheadMaxWords: Number(sync.aheadMax.toFixed(2)),
    touchLagMeanBase: mean(lagsBase),
    touchLagMeanGuia: mean(lagsGuia),
    touchLagP95Base: pct(lagsBase, 0.95),
    touchLagP95Guia: pct(lagsGuia, 0.95),
    hintSamples: sync.hintShown,
    hintWrongSamples: sync.hintWrong,
    hintDropped: sync.hintDropped,
    confGapMed: pct(gapsOf(sync.confUpdates), 0.5),
    visGapMed: pct(gapsOf(sync.visUpdates), 0.5),
  };
}

const SCENARIOS = [
  { name: "immediate_0ms", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 0 }) },
  { name: "delayed_300ms", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 300 }) },
  { name: "delayed_800ms", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 800 }) },
  { name: "delayed_1500ms", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 1500 }) },
  { name: "delayed_3000ms", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 3000 }) },
  { name: "quiet_speech", expected: DRAC, events: buildTimeline(wordsOf(DRAC), { onsetMs: 500, rms: 0.008, peak: 0.011 }) },
  { name: "fast_reading", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 100, wordDurMs: 190, gapMs: 25 }) },
  { name: "slow_reading", expected: DRAC, events: buildTimeline(wordsOf(DRAC), { onsetMs: 400, wordDurMs: 700, gapMs: 450 }) },
  { name: "short_sentence", expected: CURTA, events: buildTimeline(wordsOf(CURTA), { onsetMs: 400 }) },
  { name: "repeated_words", expected: REPETIDA, events: buildTimeline(wordsOf(REPETIDA), { onsetMs: 200 }) },
  { name: "hesitation_pause", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 200, pauseAfter: { 3: 1100 } }) },
  { name: "silence_and_resume", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 100, pauseAfter: { 2: 2600 } }), resumeAtMs: 100 + 3 * 400 + 2600 },
  { name: "restart_sentence", expected: DRAC, events: buildTimeline(["Hi", "havia", ...wordsOf(DRAC)], { onsetMs: 300, pauseAfter: { 1: 700 } }) },
  { name: "self_correction", expected: DRAC, events: buildTimeline(["Hi", "havia", "una", "vegada", "un", "gat", "drac", "petit", "que", "vivia", "al", "bosc."], { onsetMs: 200 }), pronunciacio: true },
  { name: "background_noise", expected: DRAC, events: buildTimeline(wordsOf(DRAC), { onsetMs: 1200, rms: 0.055, peak: 0.09 }), noiseRms: 0.015, noisePeak: 0.02 },
];

for (const sc of SCENARIOS) {
  if (!sc.truth && sc.events.length === sc.expected.split(" ").length) sc.truth = sc.events;
}
const SYL = syllableTimeline(wordsOf(DRAC));
SCENARIOS.push(
  { name: "syllable_by_syllable", expected: DRAC, events: SYL.events, truth: SYL.truth },
  { name: "punctuation_pauses", expected: PRINCESS, events: buildTimeline(wordsOf(PRINCESS), { onsetMs: 200, pauseAfter: { 4: 600, 9: 350 } }) },
  { name: "gat_al_bosc_normal", expected: GAT, events: buildTimeline(wordsOf(GAT), { onsetMs: 300, pauseAfter: { 4: 500 } }) },
  { name: "long_pause_4s", expected: DRAC, events: buildTimeline(wordsOf(DRAC), { onsetMs: 200, pauseAfter: { 4: 4000 } }) },
  { name: "skipped_word", expected: DRAC, events: buildTimeline(wordsOf(DRAC).filter((_, k) => k !== 5), { onsetMs: 200 }) },
);
for (const sc of SCENARIOS.slice(-4)) {
  if (!sc.truth && sc.events.length === sc.expected.split(" ").length) sc.truth = sc.events;
}

function printSync(rows) {
  console.log("scenario                 | delay | lagW base->guia | behind% base->guia | ahead% max | touch mean base->guia (p95) | hint wrong/shown drop | gap conf/vis");
  for (const r of rows) {
    const y = r.sync;
    if (!y) continue;
    console.log(`${r.name.padEnd(24)} | ${String(r.delayMs).padStart(5)} | ${String(y.meanLagWordsBase).padStart(5)} -> ${String(y.meanLagWordsGuia).padEnd(5)} | ${String(y.behindPctBase).padStart(6)} -> ${String(y.behindPctGuia).padEnd(6)} | ${String(y.aheadPct).padStart(3)} ${String(y.aheadMaxWords).padStart(5)} | ${String(y.touchLagMeanBase).padStart(5)} -> ${String(y.touchLagMeanGuia).padStart(5)} (${y.touchLagP95Base} -> ${y.touchLagP95Guia}) | ${y.hintWrongSamples}/${y.hintSamples} ${y.hintDropped} | ${y.confGapMed}/${y.visGapMed}`);
  }
}

async function main() {
  const jsonMode = process.argv.includes("--json");
  const rows = [];

  // Core scenario sweep at 400 ms simulated gateway latency
  for (const sc of SCENARIOS) {
    rows.push(await runScenario(sc, { delayMs: 400 }));
  }
  // No-VAD fallback check
  rows.push({ ...(await runScenario(SCENARIOS[2], { delayMs: 400, vadAvailable: false })), name: "delayed_800ms_no_vad" });
  // Failed & timed-out request resilience
  rows.push({ ...(await runScenario(SCENARIOS[0], { delayMs: 400, failReqNums: new Set([1]) })), name: "failed_req1" });
  rows.push({ ...(await runScenario(SCENARIOS[0], { delayMs: 400, timeoutReqNums: new Set([1]) })), name: "timeout_req1" });

  // #218 gateway 429 burst (2 s .. 12 s of a slow reader): naive client (no backoff) vs backoff with Retry-After 4 s
  const busySweep = [];
  for (const name of ["slow_reading", "gat_al_bosc_normal"]) {
    const sc = SCENARIOS.find((x) => x.name === name);
    const busyWindow = { fromMs: 2000, toMs: 12000, retryAfterMs: 4000 };
    busySweep.push({ ...(await runScenario(sc, { delayMs: 400, busyWindow, backoff: false })), name: `${name}+429 naive` });
    busySweep.push({ ...(await runScenario(sc, { delayMs: 400, busyWindow })), name: `${name}+429 backoff` });
  }

  // Latency sweep on delayed_800ms (0, 200, 400, 800, 1500, 3000 ms)
  const latencySweep = [];
  for (const d of [0, 200, 400, 800, 1500, 3000]) {
    latencySweep.push(await runScenario(SCENARIOS[2], { delayMs: d }));
  }

  // Visual sync across gateway delays on representative tales
  const syncSweep = [];
  for (const name of ["immediate_0ms", "gat_al_bosc_normal", "slow_reading", "fast_reading", "syllable_by_syllable"]) {
    const sc = SCENARIOS.find((x) => x.name === name);
    for (const d of [0, 200, 400, 800, 1500, 3000]) syncSweep.push(await runScenario(sc, { delayMs: d }));
  }

  // Experimental request spacing (offline only; production stays 1500 ms): latency vs request budget
  const cadSweep = [];
  for (const name of ["immediate_0ms", "slow_reading", "fast_reading"]) {
    const sc = SCENARIOS.find((x) => x.name === name);
    for (const c of [1500, 1250, 1100, 1000, 900, 750]) {
      for (const d of [400, 800]) cadSweep.push({ ...(await runScenario(sc, { delayMs: d, cadenciaMs: c })), cadenciaMs: c });
    }
  }

  if (jsonMode) {
    console.log(JSON.stringify({ rows, latencySweep, syncSweep, cadSweep, busySweep }, null, 2));
    return;
  }

  console.log("=== Live Reading Offline Benchmark (400 ms simulated gateway) ===");
  console.log("scenario                 | local | onset->1st | start->1st | res->grn | medGap | p95Gap | finSub | req(empty) | KB    | ok | fp/jmp/lost");
  for (const r of rows) {
    const f = (v) => (v == null ? "-" : String(v)).padStart(5);
    console.log(
      `${r.name.padEnd(24)} | ${f(r.localFeedbackMs)} | ${String(r.onsetToFirstGreenMs ?? "-").padStart(10)} | ${String(r.startToFirstGreenMs ?? "-").padStart(10)} | ${String(r.resumeToGreenMs ?? "-").padStart(8)} | ${String(r.medGapMs ?? "-").padStart(6)} | ${String(r.p95GapMs ?? "-").padStart(6)} | ${String(r.finalSubmitMs ?? "-").padStart(6)} | ${String(r.reqCount).padStart(3)}(${String(r.emptyReqCount).padStart(2)})    | ${String(r.totalKB).padStart(5)} | ${String(r.confirmedWords).padStart(2)} | ${r.falsePositives}/${r.cursorJumps}/${r.lostGreens}`
    );
  }
  console.log("\n=== Gateway 429 burst 2-12 s (Retry-After 4 s): naive vs backoff (#218) ===");
  console.log("scenario                      | req | 429s | ok | fp/jmp/lost | finSub");
  for (const r of busySweep) {
    console.log(`${r.name.padEnd(29)} | ${String(r.reqCount).padStart(3)} | ${String(r.busyCount).padStart(4)} | ${String(r.confirmedWords).padStart(2)} | ${r.falsePositives}/${r.cursorJumps}/${r.lostGreens} | ${r.finalSubmitMs}`);
  }
  console.log("\n=== Gateway Delay Sweep (delayed_800ms) ===");
  console.log("delayMs | onset->1st | start->1st | medGap | req(empty) | ok | fp/jmp/lost");
  for (const r of latencySweep) {
    console.log(
      `${String(r.delayMs).padStart(7)} | ${String(r.onsetToFirstGreenMs ?? "-").padStart(10)} | ${String(r.startToFirstGreenMs ?? "-").padStart(10)} | ${String(r.medGapMs ?? "-").padStart(6)} | ${String(r.reqCount).padStart(3)}(${String(r.emptyReqCount).padStart(2)})    | ${String(r.confirmedWords).padStart(2)} | ${r.falsePositives}/${r.cursorJumps}/${r.lostGreens}`
    );
  }
  console.log("\n=== Visual synchronization vs scripted word timing (synthetic ground truth) ===");
  printSync(rows);
  console.log("\n--- delay sweep ---");
  printSync(syncSweep);
  console.log("\n=== Experimental request spacing (offline; production = 1500 ms) ===");
  console.log("scenario                 | cad  | delay | onset->1st | medGap | req/min | 3 readers | ok | fp/jmp/lost | lagW guia");
  for (const r of cadSweep) {
    console.log(`${r.name.padEnd(24)} | ${String(r.cadenciaMs).padStart(4)} | ${String(r.delayMs).padStart(5)} | ${String(r.onsetToFirstGreenMs ?? "-").padStart(10)} | ${String(r.medGapMs ?? "-").padStart(6)} | ${String(r.reqPerMin).padStart(7)} | ${String(Math.round(r.reqPerMin * 3)).padStart(9)} | ${String(r.confirmedWords).padStart(2)} | ${r.falsePositives}/${r.cursorJumps}/${r.lostGreens} | ${r.sync?.meanLagWordsGuia ?? "-"}`);
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
