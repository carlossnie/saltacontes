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

export function creaSeguiment(paraules, { pronunciacio = false, jaFetes = null } = {}) {
  const fetes = jaFetes ? new Set(jaFetes) : null;
  const llista = paraules.map((w) => ({
    text: typeof w === "string" ? w : w.text,
    frase: typeof w === "string" ? undefined : w.frase,
    estat: "",
    incert: false,
    incorrectaVistes: 0,
  }));
  const idx = indexosParaules(llista);
  let repas = false;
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

/** Decide after a failed reading attempt whether to ask only for the missed words (<50% missing) or the whole sentence (>=50% missing). */
export function decideixRepas(paraules, prevFetes = null) {
  const idx = indexosParaules(paraules);
  const total = idx.length;
  const fetes = new Set();
  const enRepas = Boolean(prevFetes && prevFetes.size > 0);
  if (enRepas) {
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
  if (!enRepas && total > 0 && pendents.length * 2 >= total) {
    return { mode: "frase", fetes: new Set(), pendents };
  }
  return { mode: "paraules", fetes, pendents };
}

/** Gentle limit (#458): after this many attempts at one sentence the child goes on even with words still pending,
 *  and after this many failed requests in a row (ASR/gateway down) the sentence counts as read. */
export const MAX_INTENTS = 4;
export const MAX_FALLADES = 2;

/**
 * The final decision for one reading attempt (#458), deterministic in the words alone: a sentence is read only when
 * every word is ok/aprox (now or in an earlier attempt). The backend's `llegida` (>= 70 % of the words) and
 * `assistida` flags no longer complete a sentence with words still missing: that is what made a word skipped in the
 * middle of a long sentence pass silently while the same skip in a short one was asked again. They only keep a mostly
 * read sentence in word-by-word retry instead of asking for the whole sentence. After `MAX_INTENTS` attempts the
 * child is never kept stuck (`forcada`).
 * Returns { completa, forcada, repas } where `repas` is the decideixRepas() result.
 */
export function decideixFinal(paraules, { prevFetes = null, llegida = false, assistida = false, intents = 1 } = {}) {
  let repas = decideixRepas(paraules, prevFetes);
  if (repas.mode === "completada") return { completa: true, forcada: false, repas };
  if (repas.mode === "frase" && (llegida || assistida)) {
    const pendents = new Set(repas.pendents);
    const idx = indexosParaules(paraules);
    const fetes = new Set();
    idx.forEach((k, b) => { if (!pendents.has(k)) fetes.add(b); });
    repas = { mode: "paraules", fetes, pendents: repas.pendents };
  }
  if (intents >= MAX_INTENTS) return { completa: true, forcada: true, repas };
  return { completa: false, forcada: false, repas };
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

  const m = mapa.length;
  const rawActual = Number.isInteger(resposta.actual) ? Math.max(0, Math.min(m, resposta.actual)) : 0;
  const inActual = rawActual < m ? mapa[rawActual] : n;
  let actual = Math.max(estat.actual, inActual);
  while (actual < n && (paraules[actual].estat || !esParaula(paraules[actual].text))) actual++;
  const acabada = Boolean(estat.acabada || resposta.acabada || (n > 0 && actual >= n));
  if (acabada) actual = n;

  return { ...estat, paraules, actual, acabada };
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
  if (!estat || !estat.acabada) return false;
  const idx = indexosParaules(estat.paraules);
  if (!idx.length) return false;
  const ok = (k) => estat.paraules[k].estat === "ok" || estat.paraules[k].estat === "aprox";
  if (!ok(idx[idx.length - 1])) return false;
  const cua = idx.slice(-Math.min(3, idx.length));
  if (cua.some((k) => !ok(k))) return false;
  return idx.filter(ok).length / idx.length >= 0.75;
}
