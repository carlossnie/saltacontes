// Auto-stop of a completed spoken sentence (#277). Pure timing logic, no DOM: the reader feeds it what it knows and
// it calls `atura()` once, after a short end-of-speech grace so the last syllable is never clipped.
// - `completa(true)`: fresh evidence says the sentence is fully read (see `lecturaCompleta`).
// - `veu(true|false)`: the mic hears speech (a repeated final word re-opens the grace).
// - `cancela()`: Escape, retry, navigation, hidden tab, manual stop or a new recording.
export const GRACIA_MS = 600;

export function creaAutoAtura(atura, { gracia = GRACIA_MS, setT = setTimeout, clearT = clearTimeout } = {}) {
  let completa = false, parlant = false, timer = null, fet = false;
  const para = () => { if (timer !== null) clearT(timer); timer = null; };
  function arma() {
    para();
    if (fet || !completa || parlant) return;
    timer = setT(() => { timer = null; if (!fet && completa && !parlant) { fet = true; atura(); } }, gracia);
  }
  return {
    completa(on) { completa = Boolean(on); arma(); },
    veu(on) { parlant = Boolean(on); arma(); },
    cancela() { para(); completa = false; parlant = false; fet = false; },
    pendent: () => timer !== null,
  };
}
