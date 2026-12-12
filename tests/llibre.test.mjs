import { describe, it } from "node:test";
import assert from "node:assert/strict";

// ajustos.js registers a top-level storage listener when imported in browsers
if (typeof globalThis.addEventListener !== "function") {
  globalThis.addEventListener = () => {};
}

const {
  LLENGUES_RTL,
  esDireccioRtl,
  controlsDireccio,
  dirTecla,
  dirLliscada,
} = await import("../frontend/comu/llibre.js");

describe("llibre RTL direction resolution", () => {
  it("recognises Arabic and Urdu profiles as RTL under auto direction", () => {
    assert.equal(LLENGUES_RTL.has("ar"), true);
    assert.equal(LLENGUES_RTL.has("ur"), true);
    assert.equal(esDireccioRtl({ llengua: "ar", direccio: "auto", cssDir: "ltr" }), true);
    assert.equal(esDireccioRtl({ llengua: "ur", direccio: "auto", cssDir: "ltr" }), true);
    assert.equal(esDireccioRtl({ llengua: "ar-MA", direccio: "auto", cssDir: "ltr" }), true);
    assert.equal(esDireccioRtl({ llengua: "UR", direccio: "", cssDir: "ltr" }), true);
  });

  it("keeps LTR languages LTR under auto direction unless CSS direction is rtl", () => {
    for (const lang of ["ca", "es", "en", "fr", "uk", "ru", "ro", "pt", "zh", "am", ""]) {
      assert.equal(esDireccioRtl({ llengua: lang, direccio: "auto", cssDir: "ltr" }), false, lang);
    }
    assert.equal(esDireccioRtl({ llengua: "es", direccio: "auto", cssDir: "rtl" }), true);
  });

  it("honours explicit direccio overrides (rtl / ltr)", () => {
    assert.equal(esDireccioRtl({ llengua: "es", direccio: "rtl", cssDir: "ltr" }), true);
    assert.equal(esDireccioRtl({ llengua: "ar", direccio: "ltr", cssDir: "ltr" }), false);
    assert.equal(esDireccioRtl({ llengua: "ur", direccio: "ltr", cssDir: "rtl" }), false);
  });
});

describe("llibre physical controls agreement (corners, shortcuts, keys, swipe)", () => {
  it("LTR: lower-left/ArrowLeft/swipe-right = previous (-1); lower-right/ArrowRight/swipe-left = next (+1)", () => {
    const c = controlsDireccio(false);
    assert.equal(c.rtl, false);
    assert.deepEqual(c.enrere, { cantonada: "cantonada-esquerra", tecla: "ArrowLeft" });
    assert.deepEqual(c.endavant, { cantonada: "cantonada-dreta", tecla: "ArrowRight" });
    assert.equal(dirTecla(c.enrere.tecla, false), -1);
    assert.equal(dirTecla(c.endavant.tecla, false), 1);
    assert.equal(dirLliscada(100, 5, 250, false), -1);
    assert.equal(dirLliscada(-100, 5, 250, false), 1);
  });

  it("RTL: lower-right/ArrowRight/swipe-left = previous (-1); lower-left/ArrowLeft/swipe-right = next (+1)", () => {
    const c = controlsDireccio(true);
    assert.equal(c.rtl, true);
    assert.deepEqual(c.enrere, { cantonada: "cantonada-dreta", tecla: "ArrowRight" });
    assert.deepEqual(c.endavant, { cantonada: "cantonada-esquerra", tecla: "ArrowLeft" });
    assert.equal(dirTecla(c.enrere.tecla, true), -1);
    assert.equal(dirTecla(c.endavant.tecla, true), 1);
    assert.equal(dirLliscada(-100, 5, 250, true), -1);
    assert.equal(dirLliscada(100, 5, 250, true), 1);
  });

  it("ignores non-arrow keys and slow/short/vertical swipes", () => {
    assert.equal(dirTecla("ArrowUp", false), 0);
    assert.equal(dirTecla("Enter", true), 0);
    assert.equal(dirLliscada(50, 0, 200, true), 0);
    assert.equal(dirLliscada(120, 100, 200, true), 0);
    assert.equal(dirLliscada(120, 0, 950, false), 0);
  });
});
