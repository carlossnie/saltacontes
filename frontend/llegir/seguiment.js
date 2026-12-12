// Per-recording live reading state: preserves confirmed greens and monotonic cursor
// across truncated, empty, revised, repeated and late partials, keeping uncertain words neutral.

const TE_LLETRA = /[\p{L}\p{N}]/u;

export const esParaula = (text) => TE_LLETRA.test(text || "");

function indexosParaules(paraules) {
  const idx = [];
  for (let k = 0; k < paraules.length; k++) {
    if (esParaula(paraules[k].text)) idx.push(k);
  }
  return idx;
}

export function creaSeguiment(paraules, { pronunciacio = false, jaFetes = null, enRepas = false } = {}) {
  const fetes = jaFetes ? new Set(jaFetes) : null;
  const llista = paraules.map((w) => ({
    text: typeof w === "string" ? w : w.text,
    frase: typeof w === "string" ? undefined : w.frase,
    estat: "",
    incert: false,
    incorrectaVistes: 0,
  }));
  const idx = indexosParaules(llista);
  let repas = Boolean(enRepas && !pronunciacio);
  if (fetes && fetes.size && !pronunciacio) {
    for (let b = 0; b < idx.length; b++) {
      if (fetes.has(b)) {
        llista[idx[b]].estat = "ok";
        repas = true;
      }
    }
  }
  const primera = idx.find((k) => !llista[k].estat);
  const acabada = repas && primera === undefined && idx.length > 0;
  return {
    paraules: llista,
    actual: primera !== undefined ? primera : (acabada ? llista.length : (idx.length ? idx[0] : 0)),
    acabada,
    pronunciacio: Boolean(pronunciacio),
    repas,
    rebutParcial: false,
  };
}

/** Word positions (0-based, words only) this recording's live state confirmed (ok/aprox). The final attempt keeps
 *  them (#445): a word the child saw turn green is never taken back because the final transcript lost it. */
export function confirmadesViu(estat) {
  const s = new Set();
  if (!estat || estat.pronunciacio) return s;
  indexosParaules(estat.paraules).forEach((k, b) => {
    const e = estat.paraules[k].estat;
    if (e === "ok" || e === "aprox") s.add(b);
  });
  return s;
}

/** Collect confirmed words and remaining pending words in reading order (#479: always preserve confirmed words,
 *  even when half or more of the sentence is missed, so one active target guides the child word by word). */
export function decideixRepas(paraules, prevFetes = null) {
  const idx = indexosParaules(paraules);
  const total = idx.length;
  const fetes = new Set();
  if (prevFetes && prevFetes.size > 0) {
    for (const b of prevFetes) if (b >= 0 && b < total) fetes.add(b);
  }
  for (let b = 0; b < total; b++) {
    const e = paraules[idx[b]]?.estat;
    if (e === "ok" || e === "aprox") fetes.add(b);
  }
  const pendents = [];
  for (let b = 0; b < total; b++) {
    if (!fetes.has(b)) pendents.push(idx[b]);
  }
  if (total > 0 && pendents.length === 0) {
    return { mode: "completada", fetes: new Set(), pendents: [] };
  }
  return { mode: "paraules", fetes, pendents };
}

/** Gentle limit (#458/#479): after this many stalled attempts (no newly confirmed word) the child goes on even with
 *  words still pending, and after MAX_FALLADES failed requests in a row (ASR/gateway down) the sentence counts as read. */
export const MAX_INTENTS = 4;
export const MAX_FALLADES = 2;

/**
 * The final decision for one reading attempt (#458/#479), deterministic in the words alone: a sentence is read only
 * when every word is ok/aprox (now or in an earlier attempt). The backend's `llegida` (>= 70 % of the words) and
 * `assistida` flags never complete a sentence with words still missing. Confirmed words are always preserved and
 * confirming any new pending word resets the stall budget (`estancats = 0`), allowing gradual corrections beyond
 * `MAX_INTENTS` turns while still letting the child move on (`forcada`) after `MAX_INTENTS` stalled turns.
 * Returns { completa, forcada, repas, progres, estancats }.
 */
export function decideixFinal(paraules, { prevFetes = null, llegida = false, assistida = false, intents = 1, estancats = null } = {}) {
  const repas = decideixRepas(paraules, prevFetes);
  if (repas.mode === "completada") return { completa: true, forcada: false, repas, progres: true, estancats: 0 };
  const progres = Boolean(prevFetes && repas.fetes.size > prevFetes.size);
  const nousEstancats = progres ? 0 : (estancats !== null && estancats !== undefined ? estancats + 1 : intents);
  if (nousEstancats >= MAX_INTENTS) return { completa: true, forcada: true, repas, progres, estancats: nousEstancats };
  return { completa: false, forcada: false, repas, progres, estancats: nousEstancats };
}

export function aplicaParcial(estat, resposta) {
  if (!estat || !resposta || !Array.isArray(resposta.paraules)) return estat;
  const n = estat.paraules.length;
  const idx = indexosParaules(estat.paraules);
  let mapa;
  if (resposta.paraules.length === n) {
    mapa = Array.from({ length: n }, (_, k) => k);
  } else if (resposta.paraules.length === idx.length) {
    mapa = idx;
  } else {
    return estat;
  }

  const cls = Array.isArray(resposta.classificacio) && resposta.classificacio.length === mapa.length
    ? resposta.classificacio
    : null;
  const paraules = estat.paraules.slice();
  for (let b = 0; b < mapa.length; b++) {
    const d = mapa[b];
    const prev = paraules[d];
    const inc = resposta.paraules[b]?.estat;
    const c = cls ? cls[b] : null;
    if (!estat.pronunciacio) {
      let nou = prev.estat;
      if (prev.estat === "ok") {
        nou = "ok";
      } else if (prev.estat === "aprox") {
        nou = inc === "ok" ? "ok" : "aprox";
      } else if (inc === "ok" || inc === "aprox") {
        nou = inc;
      } else {
        nou = "";
      }
      if (nou !== prev.estat) paraules[d] = { ...prev, estat: nou };
      continue;
    }

    // Pronunciation practice mode: 5 visual states (pending/uncertain, blue actual, green ok, orange aprox, soft red incorrecta).
    // Uncertain words always render as "" (visually identical to pending) while retaining `incert` internally.
    const vis = c ? c.estat_visual : (inc === "ok" || inc === "aprox" ? inc : "pendent");
    const esIncert = Boolean(c?.incert);
    let nou = prev.estat;
    let vistes = prev.incorrectaVistes || 0;

    if (prev.estat === "ok") {
      nou = "ok";
      vistes = 0;
    } else if (vis === "ok") {
      // Self-correction promotes aprox/incorrecta directly to green ok.
      nou = "ok";
      vistes = 0;
    } else if (prev.estat === "aprox") {
      nou = "aprox";
      vistes = 0;
    } else if (vis === "aprox") {
      nou = "aprox";
      vistes = 0;
    } else if (vis === "incorrecta") {
      // Require 2 consecutive partials agreeing before showing soft red live (prevents flicker on unstable partials).
      vistes += 1;
      nou = prev.estat === "incorrecta" || vistes >= 2 ? "incorrecta" : "";
    } else {
      vistes = 0;
      if (prev.estat !== "incorrecta") nou = "";
    }

    if (nou !== prev.estat || esIncert !== prev.incert || vistes !== (prev.incorrectaVistes || 0)) {
      paraules[d] = { ...prev, estat: nou, incert: esIncert, incorrectaVistes: vistes };
    }
  }

  if (estat.repas) {
    // In retry mode the single active target is always the first still-pending word in reading order,
    // and the sentence finishes only once every pending word has been confirmed.
    const primeraPendent = idx.find((k) => !paraules[k].estat);
    const actual = primeraPendent !== undefined ? primeraPendent : n;
    const acabada = idx.length > 0 && primeraPendent === undefined;
    return { ...estat, paraules, actual, acabada, rebutParcial: true };
  }

  const m = mapa.length;
  const rawActual = Number.isInteger(resposta.actual) ? Math.max(0, Math.min(m, resposta.actual)) : 0;
  const inActual = rawActual < m ? mapa[rawActual] : n;
  let actual = Math.max(estat.actual, inActual);
  while (actual < n && (paraules[actual].estat || !esParaula(paraules[actual].text))) actual++;
  const acabada = Boolean(estat.acabada || resposta.acabada || (n > 0 && actual >= n));
  if (acabada) actual = n;

  return { ...estat, paraules, actual, acabada, rebutParcial: true };
}

export function vistaSeguiment(estat) {
  return estat.paraules.map((w, k) => {
    const esActual = k === estat.actual && !estat.acabada;
    const pendentRepas = estat.repas && !w.estat && esParaula(w.text);
    return {
      text: w.text,
      estat: esActual ? (pendentRepas ? "falta" : "") : (pendentRepas ? "falta" : w.estat),
      actual: esActual,
      frase: w.frase,
    };
  });
}

export function vistaFinalPronunciacio(paraules, classificacio) {
  const cls = Array.isArray(classificacio) && classificacio.length === paraules.length ? classificacio : null;
  return paraules.map((w, k) => {
    const c = cls ? cls[k] : null;
    let vis = "";
    if (c) {
      vis = c.incert || c.estat_visual === "pendent" ? "" : c.estat_visual;
    } else if (w.estat === "ok" || w.estat === "aprox") {
      vis = w.estat;
    }
    return {
      text: w.text,
      estat: vis,
      actual: false,
      frase: w.frase,
      categoria: c?.categoria || "",
      incert: Boolean(c?.incert),
    };
  });
}

// Reliable end of a spoken sentence, from the live state only (never the visual guide, never silence alone):
// the server marked the sentence finished in this very recording, the last word was actually heard (ok/aprox, not a
// guess) and so were the words right before it (no distant isolated final word), and most of the sentence was
// confirmed. Slow speech, pauses and repeats do not matter: it only ever becomes true once and stays true.
export function lecturaCompleta(estat) {
  if (!estat || !estat.acabada || !estat.rebutParcial) return false;
  const idx = indexosParaules(estat.paraules);
  if (!idx.length) return false;
  const ok = (k) => estat.paraules[k].estat === "ok" || estat.paraules[k].estat === "aprox";
  if (estat.repas) return idx.every(ok);
  if (!ok(idx[idx.length - 1])) return false;
  const cua = idx.slice(-Math.min(3, idx.length));
  if (cua.some((k) => !ok(k))) return false;
  return idx.filter(ok).length / idx.length >= 0.75;
}
