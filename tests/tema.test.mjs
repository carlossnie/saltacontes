// comu/tema.js: the web starts light whatever the device says, unless the child picks dark or "auto".
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../frontend/comu/tema.js", import.meta.url), "utf8");

function tema(desat, sistemaFosc) {
  const html = { dataset: {}, style: { setProperty() {} }, classList: { add() {}, contains: () => false }, hasAttribute: () => true };
  const store = desat ? { "saltacontes.ajustos": JSON.stringify(desat) } : {};
  const mm = (q) => ({ matches: q.includes("dark") ? sistemaFosc : false, addEventListener() {} });
  const ctx = {
    document: { documentElement: html, body: null, readyState: "loading", querySelector: () => null, addEventListener() {} },
    localStorage: { getItem: (k) => store[k] ?? null },
    sessionStorage: { getItem: () => null },
    addEventListener() {},
    setTimeout() {},
    JSON,
    String,
  };
  ctx.window = ctx;
  ctx.matchMedia = mm;
  vm.runInNewContext(SRC, ctx);
  return [html.dataset.tema, html.style.colorScheme];
}

test("no saved choice: light, even on a dark device", () => {
  assert.deepEqual(tema(null, true), ["clar", "light"]);
  assert.deepEqual(tema({}, false), ["clar", "light"]);
});

test("saved choices win; auto follows the device", () => {
  assert.deepEqual(tema({ tema: "fosc" }, false), ["fosc", "dark"]);
  assert.deepEqual(tema({ tema: "clar" }, true), ["clar", "light"]);
  assert.deepEqual(tema({ tema: "auto" }, true), ["fosc", "dark"]);
  assert.deepEqual(tema({ tema: "auto" }, false), ["clar", "light"]);
});
