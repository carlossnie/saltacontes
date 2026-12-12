// node --test tests/frases.test.mjs (offline unit tests for the guided sentences of a page with 2+ sentences).
import test from "node:test";
import assert from "node:assert/strict";
import { guiaFrases, missatgeSeguent } from "../frontend/llegir/frases.js";

test("a page with one sentence shows no guide", () => {
  const g = guiaFrases([4], 4);
  assert.equal(g.visible, false);
  assert.equal(g.text, "");
});

test("two sentences: the first is current, then the second once the first is read", () => {
  const llegides = new Set();
  let g = guiaFrases([3, 4], 3, (j) => llegides.has(j));
  assert.equal(g.visible, true);
  assert.equal(g.text, "Frase 1 de 2");
  assert.deepEqual(g.punts.map((p) => p.estat), ["ara", "falta"]);
  llegides.add(3);
  g = guiaFrases([3, 4], 4, (j) => llegides.has(j));
  assert.equal(g.text, "Frase 2 de 2");
  assert.deepEqual(g.punts.map((p) => p.estat), ["feta", "ara"]);
  assert.deepEqual(g.punts.map((p) => p.num), [1, 2]);
});

test("exactly one sentence is current at a time", () => {
  const g = guiaFrases([0, 1, 2], 1, (j) => j === 0);
  assert.equal(g.punts.filter((p) => p.estat === "ara").length, 1);
  assert.deepEqual(g.punts.map((p) => p.estat), ["feta", "ara", "falta"]);
});

test("«Al meu aire» has no current sentence and no guide", () => {
  const g = guiaFrases([0, 1], 0, () => false, true);
  assert.equal(g.visible, false);
  assert.ok(g.punts.every((p) => p.estat !== "ara"));
});

test("a sentence that is not on the page never shows a guide", () => {
  assert.equal(guiaFrases([0, 1], 7).visible, false);
});

test("the message names the next sentence's number, and says when it is the last", () => {
  assert.equal(missatgeSeguent(2, 3), "Molt bé! Ara la frase número 2.");
  assert.equal(missatgeSeguent(2, 2), "Molt bé! Ara l'última frase, la número 2.");
});
