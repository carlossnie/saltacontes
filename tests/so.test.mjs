// node --test tests/so.test.mjs (#283): every catalogue action and every scene has an audible, fitting sound. Offline.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { NOMS_SONS, SO_ACCIO, escenaSona, soAccio } from "../frontend/comu/so_accions.js";

const llegeix = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const cataleg = JSON.parse(llegeix("../backend/app/data/cataleg.json"));

test("every catalogue action has a sound that so.js can make", () => {
  for (const fa of Object.keys(cataleg.accions)) {
    assert.ok(SO_ACCIO[fa], `no sound for «${fa}»`);
    assert.ok(NOMS_SONS.includes(SO_ACCIO[fa]), `«${fa}» → unknown sound ${SO_ACCIO[fa]}`);
  }
});

test("the synthesiser makes exactly the sounds named in so_accions.js", () => {
  const cos = llegeix("../frontend/comu/so.js").match(/const SONS = \{([\s\S]*?)\n\};/)[1];
  const fets = [...cos.matchAll(/^\s{2}(\w+): \(c\) =>/gm)].map((m) => m[1]);
  assert.deepEqual([...fets].sort(), [...NOMS_SONS].sort());
});

test("a negated action shakes its head; an unknown one sparkles only with an icon", () => {
  assert.equal(soAccio({ fa: "volar", no: true }), "nega");
  assert.equal(soAccio({ fa: "volar" }), "vola");
  assert.equal(soAccio({ fa: "inventada" }), null);
  assert.equal(soAccio({ fa: "inventada" }, true), "espurna");
});

test("a scene with nobody new and no sounding action asks for the page cue", () => {
  assert.equal(escenaSona({ accions: [] }), false);
  assert.equal(escenaSona({ accions: [] }, 1), true); // a character pops in
  assert.equal(escenaSona({ accions: [{ qui: "drac", fa: "parlar" }] }), true);
  assert.equal(escenaSona(null), false);
});

test("the page cue and the quiet sounds stay soft (under the voice)", () => {
  const cos = llegeix("../frontend/comu/so.js");
  for (const nom of ["pagina", "parla", "mira", "espera"]) {
    const linia = cos.split("\n").find((l) => l.trimStart().startsWith(`${nom}: (c) =>`));
    const vols = [...linia.matchAll(/vol: ([\d.]+)/g)].map((m) => Number(m[1]));
    assert.ok(vols.length && Math.max(...vols) <= 0.1, `${nom} too loud: ${vols}`);
  }
});
