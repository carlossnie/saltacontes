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

export function creaSeguiment(paraules) {
  const llista = paraules.map((w) => ({
    text: typeof w === "string" ? w : w.text,
    frase: typeof w === "string" ? undefined : w.frase,
    estat: "",
  }));
  const idx = indexosParaules(llista);
  return {
    paraules: llista,
    actual: idx.length ? idx[0] : 0,
    acabada: false,
  };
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

  const paraules = estat.paraules.slice();
  for (let b = 0; b < mapa.length; b++) {
    const d = mapa[b];
    const prev = paraules[d];
    const inc = resposta.paraules[b]?.estat;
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
  }

  const m = mapa.length;
  const rawActual = Number.isInteger(resposta.actual) ? Math.max(0, Math.min(m, resposta.actual)) : 0;
  const inActual = rawActual < m ? mapa[rawActual] : n;
  let actual = Math.max(estat.actual, inActual);
  while (actual < n && (paraules[actual].estat || !esParaula(paraules[actual].text))) actual++;
  const acabada = Boolean(estat.acabada || resposta.acabada || (n > 0 && actual >= n));
  if (acabada) actual = n;

  return { paraules, actual, acabada };
}

export function vistaSeguiment(estat) {
  return estat.paraules.map((w, k) => ({
    text: w.text,
    estat: w.estat,
    actual: k === estat.actual && !estat.acabada,
    frase: w.frase,
  }));
}
