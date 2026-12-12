// node --test tests/escenografia.test.mjs: staging on the ground line (frontend/comu/motor/escenografia.js), so
// characters never end up on top of each other. Pure functions, offline. The whole-engine check over every tale is
// scripts/check_motor_escenes.mjs (dev only, needs jsdom).
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { ABAST, AMPLADA, AMPLADA_ESTIL, aplega, lliure, mig, solapament, solapats } from "../frontend/comu/motor/escenografia.js";

const cataleg = JSON.parse(readFileSync(new URL("../backend/app/data/cataleg.json", import.meta.url), "utf8"));

test("every catalogue character has a measured width, in every style that overrides one", () => {
  for (const id of Object.keys(cataleg.personatges)) assert.ok(AMPLADA[id] > 40, `no width for «${id}»`);
  for (const [estil, t] of Object.entries(AMPLADA_ESTIL))
    for (const id of Object.keys(t)) assert.ok(id in AMPLADA, `${estil} measures an unknown id «${id}»`);
});

test("footprints follow the drawing, the size and the style; copies and stickers included", () => {
  assert.ok(mig("drac", 0.72) > 2 * mig("nena", 0.86), "a dragon takes more ground than a girl");
  assert.equal(mig("gat#2", 0.8), mig("gat", 0.8));
  assert.ok(mig("llop", 1, 160, "vectorial") > mig("llop", 1, 160));
  assert.ok(mig("extra:pilota", 1.3) > 0);
  assert.ok(mig("desconegut", 1, 160) > 0, "an unmeasured puppet still takes room");
});

test("overlap is a share of the narrower footprint", () => {
  assert.equal(solapament({ x: 0, mig: 50 }, { x: 200, mig: 50 }), 0);
  assert.equal(solapament({ x: 0, mig: 50 }, { x: 0, mig: 20 }), 1);
  assert.ok(Math.abs(solapament({ x: 0, mig: 50 }, { x: 50, mig: 50 }) - 0.5) < 1e-9);
});

test("a free spot is the nearest one that covers nobody", () => {
  const ocupats = [{ x: 400, mig: 60 }];
  const x = lliure(400, ocupats, 40);
  assert.ok(Math.abs(x - 400) >= 100, `stands on top: ${x}`);
  assert.equal(solapats([...ocupats, { x, mig: 40 }], 0).length, 0);
  assert.equal(lliure(700, ocupats, 40), 700, "an already free spot is kept");
});

test("ties go to the side the actor comes from, and edges are respected", () => {
  const ocupats = [{ x: 600, mig: 50 }];
  assert.ok(lliure(600, ocupats, 50, { costat: -1 }) < 600);
  assert.ok(lliure(600, ocupats, 50, { costat: 1 }) > 600);
  const x = lliure(120, [{ x: 140, mig: 60 }], 50, { vora: [100, 1100] });
  assert.ok(x >= 100 && x <= 1100);
  assert.equal(solapats([{ x: 140, mig: 60 }, { x, mig: 50 }], 0).length, 0);
});

test("a crowded stage still gives the spot that covers least, never throws", () => {
  const ple = Array.from({ length: 9 }, (_, i) => ({ x: 100 + i * 120, mig: 70 }));
  const x = lliure(600, ple, 60, { vora: [90, 1110] });
  assert.ok(Number.isFinite(x) && x >= 90 && x <= 1110);
});

test("a cast entering one by one never overlaps", () => {
  const cast = [];
  for (const id of ["drac", "nena", "llop", "gat", "princesa"]) {
    const m = mig(id, 0.85);
    const centre = cast.length ? cast.reduce((t, o) => t + o.x, 0) / cast.length : 420;
    cast.push({ x: lliure(centre, cast, m, { vora: [m + 10, 1190 - m] }), mig: m });
  }
  assert.deepEqual(solapats(cast, 0.05), []);
});

test("soft obstacles make a spot dearer, never rule it out", () => {
  // a castle (soft) between the cast and the free far side: stand a little in front of it, not across the stage
  const ocupats = [{ x: 200, mig: 50 }, { x: 320, mig: 50 }, { x: 440, mig: 50 }];
  const castell = [{ x: 620, mig: 90 }];
  const x = lliure(320, ocupats, 50, { tous: castell });
  assert.ok(x > 440 && x < 620, `went across the stage: ${x}`);
  assert.equal(solapats([...ocupats, { x, mig: 50 }], 0.05).length, 0);
  // with room on the near side, the soft obstacle is stood clear of
  assert.ok(lliure(500, [{ x: 300, mig: 50 }], 40, { tous: [{ x: 520, mig: 60 }] }) < 430);
});

test("a spread cast is pulled together; whoever the sentence placed stays", () => {
  const peces = [{ x: 150, mig: 45, fix: false }, { x: 400, mig: 45, fix: true }, { x: 520, mig: 45, fix: true }, { x: 1050, mig: 45, fix: false }];
  const xs = aplega(peces);
  assert.equal(xs[1], 400);
  assert.equal(xs[2], 520);
  assert.equal(xs[0], 150, "already inside the window: stays");
  assert.ok(Math.max(...xs) - Math.min(...xs) <= ABAST + 1e-6, `still spread: ${xs}`);
  assert.deepEqual(solapats(xs.map((x, i) => ({ x, mig: peces[i].mig })), 0.05), []);
});

test("nothing moves when the cast is close enough or the text set them apart", () => {
  const junts = [{ x: 300, mig: 40, fix: false }, { x: 600, mig: 40, fix: false }];
  assert.deepEqual(aplega(junts), [300, 600]);
  const lluny = [{ x: 120, mig: 40, fix: true }, { x: 1080, mig: 40, fix: true }, { x: 600, mig: 40, fix: false }];
  assert.deepEqual(aplega(lluny), [120, 1080, 600]);
});

test("a loose one with no room in the group's window keeps its place", () => {
  const ple = [100, 220, 340, 460, 580, 700].map((x) => ({ x, mig: 55, fix: true }));
  const xs = aplega([...ple.map((p) => ({ ...p, x: p.x + 20 })), { x: 1080, mig: 55, fix: false }], { abast: 640 });
  assert.equal(xs.at(-1), 1080);
});

test("with nobody placed by the sentence, the loose ones gather around the middle", () => {
  const peces = [108, 324, 455, 581, 680, 951].map((x) => ({ x, mig: 45, fix: false }));
  const xs = aplega(peces);
  assert.ok(Math.max(...xs) - Math.min(...xs) <= ABAST + 1e-6, `still spread: ${xs}`);
  assert.deepEqual(solapats(xs.map((x) => ({ x, mig: 45 })), 0.05), []);
});
