// node --test tests/seguiment.test.mjs (offline unit tests for per-recording live reading state).
import test from "node:test";
import assert from "node:assert/strict";
import { aplicaParcial, creaSeguiment, vistaSeguiment } from "../frontend/llegir/seguiment.js";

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
