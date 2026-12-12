// node --test tests/seguiment.test.mjs (offline unit tests for per-recording live reading state).
import test from "node:test";
import assert from "node:assert/strict";
import { aplicaParcial, confirmadesViu, creaSeguiment, decideixRepas, lecturaCompleta, vistaFinalPronunciacio, vistaSeguiment } from "../frontend/llegir/seguiment.js";

const FRASE =
  "Una vegada era un príncep. Volia casar-se amb una princesa, però tenia de ser una princesa perfecta i veritable.".split(" ");

function resposta(estats, actual, acabada = false) {
  return {
    paraules: FRASE.map((text, k) => ({ text, estat: estats[k] || "pendent" })),
    actual,
    acabada,
  };
}

test("initial state highlights first target on ready and skips leading punctuation", () => {
  const s = creaSeguiment(FRASE);
  assert.equal(s.actual, 0);
  assert.equal(vistaSeguiment(s)[0].actual, true);

  const dialeg = creaSeguiment("— No he aclucat l'ull".split(" "));
  assert.equal(dialeg.actual, 1);
  const v = vistaSeguiment(dialeg);
  assert.equal(v[0].actual, false);
  assert.equal(v[1].actual, true);
});

test("preserves confirmed greens and cursor across truncated, empty, revised and repeated partials", () => {
  let s = creaSeguiment(FRASE);
  // 4 confirmed greens
  s = aplicaParcial(s, resposta({ 0: "ok", 1: "ok", 2: "ok", 3: "aprox" }, 4));
  assert.equal(s.actual, 4);
  assert.deepEqual(s.paraules.slice(0, 4).map((w) => w.estat), ["ok", "ok", "ok", "aprox"]);

  // Truncated partial ("Una vegada") must NOT regress 4 -> 2 or lose greens
  s = aplicaParcial(s, resposta({ 0: "ok", 1: "ok" }, 2));
  assert.equal(s.actual, 4);
  assert.deepEqual(s.paraules.slice(0, 4).map((w) => w.estat), ["ok", "ok", "ok", "aprox"]);

  // Empty partial must preserve greens and cursor
  s = aplicaParcial(s, resposta({}, 0));
  assert.equal(s.actual, 4);
  assert.equal(s.paraules[3].estat, "aprox");

  // Revised partial upgrades aprox -> ok and keeps uncertain/escolta words neutral during previews
  s = aplicaParcial(s, resposta({ 0: "ok", 1: "ok", 2: "ok", 3: "ok", 4: "escolta", 5: "ok" }, 6));
  assert.equal(s.actual, 6);
  assert.equal(s.paraules[3].estat, "ok");
  assert.equal(s.paraules[4].estat, "");
  assert.equal(s.paraules[5].estat, "ok");

  // Repeated partial is idempotent
  const before = structuredClone(s);
  s = aplicaParcial(s, resposta({ 0: "ok", 1: "ok", 2: "ok", 3: "ok", 4: "escolta", 5: "ok" }, 6));
  assert.deepEqual(s, before);
});

test("both princesa occurrences advance cleanly and reset clears all state", () => {
  let s = creaSeguiment(FRASE);
  const upToFirst = Object.fromEntries(Array.from({ length: 10 }, (_, k) => [k, "ok"]));
  s = aplicaParcial(s, resposta(upToFirst, 10));
  assert.equal(s.actual, 10);
  assert.equal(vistaSeguiment(s)[10].actual, true);

  const upToSecond = Object.fromEntries(Array.from({ length: 16 }, (_, k) => [k, "ok"]));
  s = aplicaParcial(s, resposta(upToSecond, 16));
  assert.equal(s.actual, 16);
  assert.equal(vistaSeguiment(s)[16].actual, true);

  // Wrong final word stays unfinished at index 18
  const wrongEnd = Object.fromEntries(Array.from({ length: 18 }, (_, k) => [k, "ok"]));
  s = aplicaParcial(s, resposta(wrongEnd, 18, false));
  assert.equal(s.actual, 18);
  assert.equal(s.acabada, false);
  assert.equal(s.paraules[18].estat, "");

  // Reset (retry / cancel / phrase change) clears all confirmed greens and returns to word 0
  const fresh = creaSeguiment(FRASE);
  assert.equal(fresh.actual, 0);
  assert.equal(fresh.acabada, false);
  assert.ok(fresh.paraules.every((w) => w.estat === ""));

  // Mismatched-length late partial from another phrase is ignored
  const afterBad = aplicaParcial(fresh, { paraules: [{ text: "El", estat: "ok" }], actual: 1, acabada: true });
  assert.equal(afterBad, fresh);
});

test("maps backend word indices cleanly onto sentences with standalone punctuation", () => {
  const tokens = "— No he aclucat l'ull — va dir.".split(" ");
  let s = creaSeguiment(tokens);
  // Backend omits both "—" tokens (6 real words instead of 8 display tokens)
  s = aplicaParcial(s, {
    paraules: [
      { text: "No", estat: "ok" },
      { text: "he", estat: "ok" },
      { text: "aclucat", estat: "pendent" },
      { text: "l'ull", estat: "pendent" },
      { text: "va", estat: "pendent" },
      { text: "dir.", estat: "pendent" },
    ],
    actual: 2,
    acabada: false,
  });
  assert.equal(s.paraules[0].estat, "");
  assert.equal(s.paraules[1].estat, "ok");
  assert.equal(s.paraules[2].estat, "ok");
  assert.equal(s.actual, 3); // "aclucat"
});

test("pronunciation mode: stability, 5 visual states, self-correction and invisible uncertainty", () => {
  const words = "El gat juga amb la pilota.".split(" ");
  let s = creaSeguiment(words, { pronunciacio: true });
  assert.equal(vistaSeguiment(s).filter((w) => w.actual).length, 1);
  assert.equal(vistaSeguiment(s)[0].actual, true);

  // Single unstable partial with incorrecta must NOT flash red immediately
  const p1 = {
    paraules: words.map((text, k) => ({ text, estat: k === 0 || k === 2 ? "ok" : k === 1 ? "escolta" : "pendent" })),
    classificacio: [
      { text: "El", categoria: "correcta", estat_visual: "ok", incert: false },
      { text: "gat", categoria: "substituida", estat_visual: "incorrecta", incert: false },
      { text: "juga", categoria: "correcta", estat_visual: "ok", incert: false },
      { text: "amb", categoria: "incerta", estat_visual: "pendent", incert: true },
      { text: "la", categoria: "pendent", estat_visual: "pendent", incert: false },
      { text: "pilota.", categoria: "pendent", estat_visual: "pendent", incert: false },
    ],
    actual: 3,
    acabada: false,
  };
  s = aplicaParcial(s, p1);
  assert.equal(s.paraules[0].estat, "ok");
  assert.equal(s.paraules[1].estat, ""); // not red after 1 unstable partial
  assert.equal(s.paraules[2].estat, "ok");
  // Uncertain word internally retains incert=true but renders identically to pending ("")
  assert.equal(s.paraules[3].incert, true);
  assert.equal(s.paraules[3].estat, "");
  assert.equal(vistaSeguiment(s).filter((w) => w.actual).length, 1);

  // Second consecutive partial confirming incorrecta stabilizes soft red
  s = aplicaParcial(s, p1);
  assert.equal(s.paraules[1].estat, "incorrecta");

  // Self-correction promotes red incorrecta (and orange aprox) to green ok
  s = aplicaParcial(s, {
    ...p1,
    classificacio: p1.classificacio.map((c, k) =>
      k === 1 ? { ...c, categoria: "autocorregida", estat_visual: "ok" }
      : k === 3 ? { ...c, categoria: "pronunciacio_possible", estat_visual: "aprox", incert: false }
      : c
    ),
    actual: 4,
  });
  assert.equal(s.paraules[1].estat, "ok");
  assert.equal(s.paraules[3].estat, "aprox");

  // Truncated/empty partial never loses confirmed greens or orange
  s = aplicaParcial(s, { paraules: words.map((text) => ({ text, estat: "pendent" })), actual: 0, acabada: false });
  assert.equal(s.paraules[0].estat, "ok");
  assert.equal(s.paraules[1].estat, "ok");
  assert.equal(s.paraules[3].estat, "aprox");

  // Final pronunciation view maps uncertain identically to pending ("")
  const fin = vistaFinalPronunciacio(
    words.map((text) => ({ text, estat: "falta" })),
    [
      { text: "El", categoria: "correcta", estat_visual: "ok", incert: false },
      { text: "gat", categoria: "pronunciacio_possible", estat_visual: "aprox", incert: false },
      { text: "juga", categoria: "substituida", estat_visual: "incorrecta", incert: false },
      { text: "amb", categoria: "incerta", estat_visual: "pendent", incert: true },
      { text: "la", categoria: "pendent", estat_visual: "pendent", incert: false },
      { text: "pilota.", categoria: "pendent", estat_visual: "pendent", incert: false },
    ],
  );
  assert.deepEqual(fin.map((w) => w.estat), ["ok", "aprox", "incorrecta", "", "", ""]);
  assert.equal(fin[3].incert, true);
  assert.equal(fin[3].estat, fin[4].estat);
});

test("decideixRepas always preserves confirmed words and lists pending words in reading order, even at >=50% missed", () => {
  const frase6 = "El drac petit vola pel cel.".split(" ");
  // 2 of 6 missed (33%) -> targeted word retry
  const vista2 = frase6.map((text, k) => ({ text, estat: k === 2 || k === 5 ? "falta" : "ok" }));
  const r1 = decideixRepas(vista2);
  assert.equal(r1.mode, "paraules");
  assert.deepEqual([...r1.fetes].sort((a, b) => a - b), [0, 1, 3, 4]);
  assert.deepEqual(r1.pendents, [2, 5]);

  // Answering only 1 of the 2 missed words updates fetes and keeps only the remaining word pending
  const vistaParcial = frase6.map((text, k) => ({ text, estat: k === 2 ? "ok" : "falta" }));
  const r2 = decideixRepas(vistaParcial, r1.fetes);
  assert.equal(r2.mode, "paraules");
  assert.deepEqual([...r2.fetes].sort((a, b) => a - b), [0, 1, 2, 3, 4]);
  assert.deepEqual(r2.pendents, [5]);

  // Answering the last missed word completes the sentence
  const vistaFinal = frase6.map((text, k) => ({ text, estat: k === 5 ? "ok" : "falta" }));
  const r3 = decideixRepas(vistaFinal, r2.fetes);
  assert.equal(r3.mode, "completada");
  assert.equal(r3.fetes.size, 0);
  assert.deepEqual(r3.pendents, []);

  // 3 of 6 missed (50% >= 50%) -> still preserves confirmed words [0,1,2] and keeps [3,4,5] pending in order (#479)
  const vistaMeitat = frase6.map((text, k) => ({ text, estat: k < 3 ? "ok" : "falta" }));
  const r4 = decideixRepas(vistaMeitat);
  assert.equal(r4.mode, "paraules");
  assert.deepEqual([...r4.fetes].sort((a, b) => a - b), [0, 1, 2]);
  assert.deepEqual(r4.pendents, [3, 4, 5]);
});

test("creaSeguiment with jaFetes starts cursor on first missed word and auto-completes when missed words are said", () => {
  const frase6 = "El drac petit vola pel cel.".split(" ");
  let s = creaSeguiment(frase6, { jaFetes: new Set([0, 1, 3, 4]) });
  assert.equal(s.actual, 2);
  assert.equal(s.acabada, false);
  const v0 = vistaSeguiment(s);
  assert.equal(v0[0].estat, "ok");
  assert.equal(v0[2].actual, true);
  assert.equal(v0[2].estat, "falta");
  assert.equal(v0[5].estat, "falta");

  // First missed word heard -> cursor jumps over already-done words straight to index 5
  s = aplicaParcial(s, {
    paraules: frase6.map((text, k) => ({ text, estat: k === 5 ? "pendent" : "ok" })),
    actual: 5,
    acabada: false,
  });
  assert.equal(s.actual, 5);
  assert.equal(s.acabada, false);
  assert.equal(lecturaCompleta(s), false);

  // Last missed word heard -> acabada & lecturaCompleta become true
  s = aplicaParcial(s, {
    paraules: frase6.map((text) => ({ text, estat: "ok" })),
    actual: 6,
    acabada: true,
  });
  assert.equal(s.acabada, true);
  assert.equal(lecturaCompleta(s), true);
});

test("#445 live-confirmed words survive a final transcript that lost them", () => {
  const frase6 = "El drac petit vola pel cel.".split(" ");
  // targeted retry: the child says the two missed words, the live follow turns them green
  let s = creaSeguiment(frase6, { jaFetes: new Set([0, 1, 3, 4]) });
  s = aplicaParcial(s, { paraules: frase6.map((text) => ({ text, estat: "ok" })), actual: 6, acabada: true });
  const viu = confirmadesViu(s);
  assert.deepEqual([...viu].sort(), [0, 1, 2, 3, 4, 5]);
  // the final transcript of the short clip came back empty: every missed word is "falta" again...
  const final = frase6.map((text, k) => ({ text, estat: [2, 5].includes(k) ? "falta" : "ok" }));
  // ...but merged with what the child was seen saying, the sentence is complete (page unlocks)
  const fusio = final.map((w, k) => (viu.has(k) && w.estat === "falta" ? { ...w, estat: "ok" } : w));
  assert.equal(decideixRepas(fusio, new Set([0, 1, 3, 4])).mode, "completada");
  // pronunciation mode never carries live words over
  assert.equal(confirmadesViu(creaSeguiment(frase6, { pronunciacio: true })).size, 0);
  assert.equal(confirmadesViu(null).size, 0);
});

// #458: a missed word is always asked again, whatever the backend tolerance said
import { decideixFinal, MAX_INTENTS } from "../frontend/llegir/seguiment.js";

const vistaAmb = (text, falten) => text.split(" ").map((t, k) => ({ text: t, estat: falten.includes(k) ? "falta" : "ok" }));

test("decideixFinal: a word missed in the middle is asked again even when the backend says llegida", () => {
  const llarga = vistaAmb("El drac petit vola molt alt pel cel blau.", [3]); // 1 of 9 missing: backend llegida (>= 70 %)
  const d = decideixFinal(llarga, { llegida: true, intents: 1 });
  assert.equal(d.completa, false);
  assert.equal(d.repas.mode, "paraules");
  assert.deepEqual(d.repas.pendents, [3]);
  // the same skip in a short sentence behaves the same (it used to be the only case asked again)
  const curta = vistaAmb("El drac vola.", [1]);
  const c = decideixFinal(curta, { llegida: false, intents: 1 });
  assert.equal(c.completa, false);
  assert.deepEqual(c.repas.pendents, [1]);
});

test("decideixFinal: several missed words are kept one retry list; completes once all are said", () => {
  const v = vistaAmb("La nena corre pel bosc amb el seu gos petit.", [2, 5, 8]);
  const d1 = decideixFinal(v, { llegida: true, intents: 1 });
  assert.equal(d1.completa, false);
  assert.deepEqual(d1.repas.pendents, [2, 5, 8]);
  // retry: only «corre» said right
  const v2 = vistaAmb("La nena corre pel bosc amb el seu gos petit.", [5, 8]);
  const d2 = decideixFinal(v2, { prevFetes: d1.repas.fetes, intents: 2 });
  assert.equal(d2.completa, false);
  assert.deepEqual(d2.repas.pendents, [5, 8]);
  const v3 = vistaAmb("La nena corre pel bosc amb el seu gos petit.", [0, 1, 2, 3, 4, 6, 7, 9]); // only the pending ones heard
  const d3 = decideixFinal(v3, { prevFetes: d2.repas.fetes, intents: 3 });
  assert.equal(d3.completa, true);
  assert.equal(d3.forcada, false);
});

test("decideixFinal: the same word missed twice stays pending, then the gentle limit lets the child go on", () => {
  const v = vistaAmb("El gat dorm al sofà vermell.", [4]);
  let prev = null;
  for (let n = 1; n < MAX_INTENTS; n++) {
    const d = decideixFinal(v, { prevFetes: prev, llegida: true, intents: n });
    assert.equal(d.completa, false, `attempt ${n}`);
    assert.deepEqual(d.repas.pendents, [4]);
    prev = d.repas.fetes;
  }
  const fi = decideixFinal(v, { prevFetes: prev, intents: MAX_INTENTS });
  assert.equal(fi.completa, true);
  assert.equal(fi.forcada, true);
});

test("decideixFinal: half or more missed preserves confirmed words; empty transcript never blocks", () => {
  const v = vistaAmb("Un dia de sol al mar.", [3, 4, 5]); // half missing: confirmed [0,1,2] preserved (#479)
  const half = decideixFinal(v, { estancats: 0 });
  assert.equal(half.completa, false);
  assert.equal(half.repas.mode, "paraules");
  assert.deepEqual([...half.repas.fetes].sort((a, b) => a - b), [0, 1, 2]);
  assert.deepEqual(half.repas.pendents, [3, 4, 5]);

  const a = decideixFinal(v, { assistida: true, estancats: 0 });
  assert.equal(a.completa, false);
  assert.equal(a.repas.mode, "paraules");
  assert.deepEqual(a.repas.pendents, [3, 4, 5]);

  // the ASR hears nothing every time: 4 stalled attempts open the emergency exit without giving credit
  const buida = vistaAmb("Un dia de sol al mar.", [0, 1, 2, 3, 4, 5]);
  let prev = null, st = 0;
  for (let n = 1; n < MAX_INTENTS; n++) {
    const d = decideixFinal(buida, { prevFetes: prev, estancats: st });
    assert.equal(d.completa, false, `empty attempt ${n}`);
    assert.equal(d.repas.fetes.size, 0);
    prev = d.repas.fetes;
    st = d.estancats;
  }
  const fi = decideixFinal(buida, { prevFetes: prev, estancats: st });
  assert.equal(fi.completa, true);
  assert.equal(fi.forcada, true);
  assert.equal(fi.repas.fetes.size, 0);
});

test("#479 gradual corrections beyond four turns reset the stall budget on every confirmed word", () => {
  const text = "El drac petit vola molt alt pel cel blau."; // 9 words
  const allMissed = [2, 3, 4, 5, 6, 7]; // 6 of 9 missed (>= 50%)
  // Turn 1: only 3 words confirmed
  let d = decideixFinal(vistaAmb(text, allMissed), { prevFetes: null, estancats: 0 });
  assert.equal(d.completa, false);
  assert.equal(d.estancats, 1);
  assert.deepEqual(d.repas.pendents, allMissed);

  // Turns 2..6: child corrects 1 pending word per turn -> 5 more turns (6 total > MAX_INTENTS=4), never forced!
  for (let step = 0; step < allMissed.length - 1; step++) {
    const remaining = allMissed.slice(step + 1);
    d = decideixFinal(vistaAmb(text, remaining), { prevFetes: d.repas.fetes, estancats: d.estancats });
    assert.equal(d.completa, false, `turn ${step + 2} should stay in retry`);
    assert.equal(d.progres, true);
    assert.equal(d.estancats, 0, "stall budget resets on every confirmed word");
    assert.deepEqual(d.repas.pendents, remaining);
  }

  // Turn 7: last word confirmed -> clean completion (not forced)
  d = decideixFinal(vistaAmb(text, []), { prevFetes: d.repas.fetes, estancats: d.estancats });
  assert.equal(d.completa, true);
  assert.equal(d.forcada, false);
});

test("#479 retry live follow keeps active target in reading order and never credits unheard words", () => {
  const frase = "La nena corre pel bosc amb el seu gos.".split(" ");
  // Pending words: 2 ("corre"), 5 ("amb"), 8 ("gos.")
  let s = creaSeguiment(frase, { jaFetes: new Set([0, 1, 3, 4, 6, 7]), enRepas: true });
  assert.equal(s.actual, 2);
  assert.equal(s.acabada, false);

  // Partial hears word 5 ("amb") and claims actual=6, acabada=true, while word 2 is still unheard:
  // word 5 turns green, but active target MUST stay on word 2 and acabada MUST stay false!
  s = aplicaParcial(s, {
    paraules: frase.map((text, k) => ({ text, estat: k === 2 || k === 8 ? "pendent" : "ok" })),
    actual: 6,
    acabada: true,
  });
  assert.equal(s.paraules[5].estat, "ok");
  assert.equal(s.paraules[2].estat, "");
  assert.equal(s.actual, 2);
  assert.equal(s.acabada, false);

  // Confirming word 2 clears it immediately and jumps over already-confirmed 5 straight to 8
  s = aplicaParcial(s, {
    paraules: frase.map((text, k) => ({ text, estat: k === 8 ? "pendent" : "ok" })),
    actual: 3,
    acabada: false,
  });
  assert.equal(s.paraules[2].estat, "ok");
  assert.equal(s.actual, 8);
  assert.equal(s.acabada, false);

  // 0-confirmed-words retry (enRepas: true, empty jaFetes) still marks pending words and starts at word 0
  let s0 = creaSeguiment(frase, { jaFetes: new Set(), enRepas: true });
  assert.equal(s0.repas, true);
  assert.equal(s0.actual, 0);
  assert.equal(vistaSeguiment(s0)[0].estat, "falta");
  assert.equal(vistaSeguiment(s0)[0].actual, true);
});

test("#487 lecturaCompleta during missed-word and full-sentence retries requires all pending words in this recording", () => {
  const frase = "Hi havia una vegada un drac petit que vivia al bosc.".split(" ");

  // 1) Previously confirmed words alone never trigger lecturaCompleta before a fresh partial arrives
  const jaTot = creaSeguiment(frase, { jaFetes: new Set(frase.map((_, k) => k)), enRepas: true });
  assert.equal(lecturaCompleta(jaTot), false);

  // 2) Single missed middle word (index 5: "drac"): incomplete/stale partials stay false; hearing "drac" completes
  let mid = creaSeguiment(frase, { jaFetes: new Set([0, 1, 2, 3, 4, 6, 7, 8, 9, 10]), enRepas: true });
  assert.equal(lecturaCompleta(mid), false);
  mid = aplicaParcial(mid, {
    paraules: frase.map((text, k) => ({ text, estat: k === 5 ? "pendent" : "ok" })),
    actual: 5,
    acabada: true, // even a bogus acabada=true must not trigger before word 5 is heard
  });
  assert.equal(mid.acabada, false);
  assert.equal(lecturaCompleta(mid), false);

  mid = aplicaParcial(mid, {
    paraules: frase.map((text) => ({ text, estat: "ok" })),
    actual: frase.length,
    acabada: true,
  });
  assert.equal(mid.acabada, true);
  assert.equal(lecturaCompleta(mid), true);
  // Sticky across a later truncated partial
  mid = aplicaParcial(mid, {
    paraules: frase.map((text, k) => ({ text, estat: k === 5 ? "pendent" : "ok" })),
    actual: 5,
    acabada: false,
  });
  assert.equal(lecturaCompleta(mid), true);

  // 3) Multiple missed words (indices 2, 5, 8) confirmed across partials out of order
  let multi = creaSeguiment(frase, { jaFetes: new Set([0, 1, 3, 4, 6, 7, 9, 10]), enRepas: true });
  multi = aplicaParcial(multi, {
    paraules: frase.map((text, k) => ({ text, estat: k === 2 || k === 5 ? "pendent" : "ok" })),
    actual: 2,
    acabada: false,
  });
  assert.equal(lecturaCompleta(multi), false);
  multi = aplicaParcial(multi, {
    paraules: frase.map((text, k) => ({ text, estat: k === 2 ? "pendent" : "ok" })),
    actual: 2,
    acabada: false,
  });
  assert.equal(lecturaCompleta(multi), false);
  multi = aplicaParcial(multi, {
    paraules: frase.map((text, k) => ({ text, estat: k === 2 ? "aprox" : "pendent" })),
    actual: 3,
    acabada: false,
  });
  assert.equal(multi.acabada, true);
  assert.equal(lecturaCompleta(multi), true);

  // 4) Full-sentence retry (0 confirmed words, enRepas: true): skipping a middle word stays false even with acabada=true
  let full = creaSeguiment(frase, { jaFetes: new Set(), enRepas: true });
  assert.equal(lecturaCompleta(full), false);
  full = aplicaParcial(full, {
    paraules: frase.map((text, k) => ({ text, estat: k === 5 ? "escolta" : "ok" })),
    actual: frase.length,
    acabada: true,
  });
  assert.equal(full.acabada, false);
  assert.equal(full.actual, 5);
  assert.equal(lecturaCompleta(full), false);

  full = aplicaParcial(full, {
    paraules: frase.map((text) => ({ text, estat: "ok" })),
    actual: frase.length,
    acabada: true,
  });
  assert.equal(full.acabada, true);
  assert.equal(lecturaCompleta(full), true);
});
