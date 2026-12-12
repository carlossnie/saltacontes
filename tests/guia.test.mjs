// node --test tests/guia.test.mjs (offline unit tests for provisional visual guidance, #202).
import test from "node:test";
import assert from "node:assert/strict";
import { creaGuia, estatGuia, fotogramesRevelat, notaResposta, notaVeu, pesParaula, veuTotal } from "../frontend/llegir/guia.js";
import { aplicaParcial, creaSeguiment, vistaSeguiment } from "../frontend/llegir/seguiment.js";

const DRAC = "Hi havia una vegada un drac petit que vivia al bosc.".split(" ");

test("word weight follows length and punctuation; punctuation-only tokens weigh nothing", () => {
  assert.equal(pesParaula("—"), 0);
  assert.ok(pesParaula("princesa") > pesParaula("un"));
  assert.equal(pesParaula("bosc.") - pesParaula("bosc"), 3);
});

test("silence never moves the underline and the underline never completes a word", () => {
  const g = creaGuia();
  assert.equal(estatGuia(g, 0, DRAC, 0).fraccio, 0);
  assert.equal(estatGuia(g, 5000, DRAC, 0).fraccio, 0, "no speech, no progress");
  notaVeu(g, true, 5000);
  const a = estatGuia(g, 5200, DRAC, 0).fraccio;
  assert.ok(a > 0 && a < 0.9);
  notaVeu(g, false, 5200);
  assert.equal(estatGuia(g, 9000, DRAC, 0).fraccio, a, "frozen during silence");
  notaVeu(g, true, 9000);
  assert.equal(estatGuia(g, 60000, DRAC, 0).fraccio, 0.9, "capped below the end of the word");
});

test("no next-word hint before evidence of flow, while stuck, or during silence", () => {
  const g = creaGuia();
  notaVeu(g, true, 0);
  assert.equal(estatGuia(g, 10000, DRAC, 0).propera, -1, "no measured pace yet");
  notaResposta(g, { abans: 0, actual: 2, paraules: DRAC, veuEnviada: 900 });
  estatGuia(g, 10000, DRAC, 2); // target changes: underline restarts on word 2
  assert.equal(estatGuia(g, 10050, DRAC, 2).propera, -1, "too early in the word");
  assert.equal(estatGuia(g, 12000, DRAC, 2).propera, 3, "one word ahead at most");
  notaResposta(g, { abans: 2, actual: 2, paraules: DRAC, veuEnviada: 2000 });
  assert.equal(estatGuia(g, 13000, DRAC, 2).propera, -1, "a response without advance means struggling");
  notaResposta(g, { abans: 2, actual: 3, paraules: DRAC, veuEnviada: 2500 });
  estatGuia(g, 13000, DRAC, 3);
  notaVeu(g, false, 16000);
  assert.equal(estatGuia(g, 16000, DRAC, 3).propera, -1, "silence drops the hint");
});

test("pace adapts to slow and fast readers but rejects abnormal jumps", () => {
  const lent = creaGuia(), rapid = creaGuia();
  notaResposta(lent, { abans: 0, actual: 3, paraules: DRAC, veuEnviada: 6000 });
  notaResposta(rapid, { abans: 0, actual: 3, paraules: DRAC, veuEnviada: 600 });
  assert.ok(lent.ritme > 3 * rapid.ritme);
  const r = rapid.ritme;
  notaResposta(rapid, { abans: 3, actual: 4, paraules: DRAC, veuEnviada: 60000 }); // absurd sample
  assert.ok(rapid.ritme <= r * 1.4 + 1e-9, "one sample moves the EMA by at most 0.4 x (2x clamp)");
});

test("speech time accumulates only while the VAD hears voice", () => {
  const g = creaGuia();
  notaVeu(g, true, 100);
  notaVeu(g, false, 400);
  notaVeu(g, true, 1400);
  assert.equal(veuTotal(g, 1500), 400);
});

test("batch reveal walks newly confirmed words in order, capped at 200 ms, ending on the authoritative view", () => {
  let s = creaSeguiment(DRAC);
  const abans = vistaSeguiment(s);
  s = aplicaParcial(s, { paraules: DRAC.map((text, k) => ({ text, estat: k < 4 ? "ok" : "pendent" })), actual: 4 });
  const despres = vistaSeguiment(s);
  const f = fotogramesRevelat(abans, despres);
  assert.equal(f.length, 4);
  assert.deepEqual(f.at(-1).vista, despres);
  assert.ok(f.at(-1).ms <= 200);
  assert.ok(f[1].ms - f[0].ms >= 40 && f[1].ms - f[0].ms <= 80);
  for (let j = 0; j < f.length; j++) {
    const v = f[j].vista;
    assert.equal(v.filter((w) => w.actual).length, 1, "exactly one blue target per frame");
    assert.equal(v.filter((w) => w.estat === "ok").length, j + 1, "greens appear in reading order");
    for (const w of v) assert.ok(w.estat === "" || despres[v.indexOf(w)].estat === w.estat, "no state the ASR did not confirm");
  }
  assert.equal(fotogramesRevelat(despres, despres).length, 1, "nothing new: immediate");
  const una = vistaSeguiment(aplicaParcial(creaSeguiment(DRAC), { paraules: DRAC.map((text, k) => ({ text, estat: k < 1 ? "ok" : "pendent" })), actual: 1 }));
  assert.equal(fotogramesRevelat(abans, una).length, 1, "a single word is shown immediately");
  const totes = vistaSeguiment(aplicaParcial(creaSeguiment(DRAC), { paraules: DRAC.map((text) => ({ text, estat: "ok" })), actual: DRAC.length, acabada: true }));
  assert.ok(fotogramesRevelat(abans, totes).at(-1).ms <= 200, "big batches accelerate");
});

test("guidance never changes recognition state", () => {
  const s = creaSeguiment(DRAC);
  const abans = structuredClone(s);
  const g = creaGuia();
  notaVeu(g, true, 0);
  notaResposta(g, { abans: 0, actual: 2, paraules: DRAC, veuEnviada: 800 });
  estatGuia(g, 5000, DRAC, s.actual);
  assert.deepEqual(s, abans);
});
