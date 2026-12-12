// node --test tests/autoatura.test.mjs (no browser, microphone or network).
import test from "node:test";
import assert from "node:assert/strict";
import { creaAutoAtura } from "../frontend/llegir/autoatura.js";
import { aplicaParcial, creaSeguiment, lecturaCompleta } from "../frontend/llegir/seguiment.js";
import { mantenPerGravar } from "../frontend/comu/micro.js";

const FRASE = ["El", "gat", "puja", "a", "l'arbre."];
const resp = (estats, extra = {}) => ({
  paraules: FRASE.map((_, k) => ({ estat: estats[k] || "" })),
  actual: estats.filter(Boolean).length, acabada: estats.filter(Boolean).length === FRASE.length, ...extra,
});
const ok = (n) => Array.from({ length: n }, () => "ok");

test("lecturaCompleta: full reading yes; last word missing, isolated final word, stale/partial no", () => {
  const nou = () => creaSeguiment(FRASE);
  assert.equal(lecturaCompleta(aplicaParcial(nou(), resp(ok(5)))), true);
  assert.equal(lecturaCompleta(aplicaParcial(nou(), resp(ok(4)))), false); // last word missing
  const aillada = aplicaParcial(nou(), { paraules: FRASE.map((_, k) => ({ estat: k === 4 ? "ok" : "" })), actual: 0, acabada: true });
  assert.equal(lecturaCompleta(aillada), false); // distant isolated final word, server says "done"
  assert.equal(lecturaCompleta(aplicaParcial(nou(), resp(["ok", "ok", "", "ok", "ok"], { acabada: true }))), false);
  assert.equal(lecturaCompleta(null), false);
});

test("repeated final word and self-correction keep it complete (sticky)", () => {
  let s = aplicaParcial(creaSeguiment(FRASE), resp(ok(5)));
  s = aplicaParcial(s, resp(ok(4))); // later shorter partial must not undo
  assert.equal(lecturaCompleta(s), true);
});

function rellotge() {
  let t = 0, id = 0; const q = new Map();
  return {
    setT: (f, ms) => { q.set(++id, [t + ms, f]); return id; },
    clearT: (i) => q.delete(i),
    avanca(ms) { t += ms; for (const [i, [at, f]] of [...q]) if (at <= t) { q.delete(i); f(); } },
  };
}

test("stops once after the grace, not before", () => {
  const r = rellotge(); let n = 0;
  const a = creaAutoAtura(() => n++, { gracia: 600, ...r });
  a.completa(true); r.avanca(599); assert.equal(n, 0);
  r.avanca(1); assert.equal(n, 1);
  a.completa(true); a.veu(false); r.avanca(5000); assert.equal(n, 1);
});

test("speech during the grace (repeated final word) restarts it; mid-sentence silence never stops", () => {
  const r = rellotge(); let n = 0;
  const a = creaAutoAtura(() => n++, { gracia: 600, ...r });
  r.avanca(60000); assert.equal(n, 0); // long silence, nothing complete
  a.completa(true); r.avanca(400); a.veu(true); r.avanca(5000); assert.equal(n, 0);
  a.veu(false); r.avanca(599); assert.equal(n, 0); r.avanca(1); assert.equal(n, 1);
});

test("cancellation (Escape, retry, hidden tab, manual stop) prevents any stop", () => {
  const r = rellotge(); let n = 0;
  const a = creaAutoAtura(() => n++, { gracia: 600, ...r });
  a.completa(true); a.cancela(); r.avanca(5000); assert.equal(n, 0);
  assert.equal(a.pendent(), false);
});

// ── integration with the real recorder ───────────────────────────────────────────────────────────────────────────
globalThis.window = new EventTarget();
globalThis.navigator ??= {}; // Node < 21 has no navigator
globalThis.document = new EventTarget();
let recorder;
globalThis.MediaRecorder = class {
  constructor() { recorder = this; }
  start() { this.state = "recording"; }
  chunk(v) { this.ondataavailable({ data: new Blob([v]) }); }
  stop() { this.state = "inactive"; this.chunk("end"); this.done = this.onstop(); }
};
function monta() {
  const track = { stop() { this.stopped = true; } };
  Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: async () => ({ getTracks: () => [track], getAudioTracks: () => [track] }) }, configurable: true });
  const boto = new EventTarget(), results = [], errors = [];
  boto.classList = { add() {} }; boto.setAttribute = () => {};
  const ctl = mantenPerGravar(boto, async (b) => results.push(await b.text()), (m) => errors.push(m), null, { alterna: true });
  const key = (code) => window.dispatchEvent(Object.assign(new Event("keydown"), { code, key: code }));
  return { ctl, results, errors, track, key, down: () => boto.dispatchEvent(Object.assign(new Event("pointerdown"), { pointerId: 1, button: 0 })) };
}

test("auto-stop ends the recording once: mic released, one final attempt with the last chunk; manual race adds none", async () => {
  const ui = monta(); ui.down();
  await new Promise((r) => setTimeout(r, 0));
  const token = ui.ctl.activa(); assert.ok(token);
  recorder.chunk("a");
  assert.equal(ui.ctl.acaba(token), true);
  assert.equal(ui.ctl.acaba(token), false); // simultaneous manual/auto stop: ignored
  await recorder.done;
  assert.equal(ui.track.stopped, true);
  assert.deepEqual(ui.results, ["aend"]);
  assert.equal(ui.ctl.activa(), null);
  assert.equal(ui.ctl.acaba(token), false); // stale token cannot hit a later recording
});

test("Escape cancels: no final attempt, a late auto-stop does nothing", async () => {
  const ui = monta(); ui.down();
  await new Promise((r) => setTimeout(r, 0));
  const token = ui.ctl.activa();
  ui.key("Escape");
  assert.equal(ui.track.stopped, true);
  assert.equal(ui.ctl.acaba(token), false);
  assert.deepEqual(ui.results, []);
  assert.deepEqual(ui.errors, ["Gravació cancel·lada."]);
});

test("#487 missed-word retry auto-stops recording once after grace when pending middle word is heard", async () => {
  const r = rellotge();
  const ui = monta(); ui.down();
  await new Promise((resolve) => setTimeout(resolve, 0));
  let token = null;
  const auto = creaAutoAtura(() => { if (token) ui.ctl.acaba(token); }, { gracia: 600, ...r });

  // Word 2 ("puja") is the only pending word; previously confirmed words [0,1,3,4] must not trigger auto-stop
  let s = creaSeguiment(FRASE, { jaFetes: new Set([0, 1, 3, 4]), enRepas: true });
  assert.equal(lecturaCompleta(s), false);
  s = aplicaParcial(s, { paraules: FRASE.map((_, k) => ({ estat: k === 2 ? "pendent" : "ok" })), actual: 2, acabada: true });
  assert.equal(lecturaCompleta(s), false);
  r.avanca(5000);
  assert.equal(ui.track.stopped, undefined);

  // Child speaks the pending word: speech keeps grace open until end-of-speech
  auto.veu(true);
  recorder.chunk("puja");
  s = aplicaParcial(s, { paraules: FRASE.map(() => ({ estat: "ok" })), actual: 5, acabada: true });
  assert.equal(lecturaCompleta(s), true);
  token = ui.ctl.activa();
  auto.completa(Boolean(token));
  r.avanca(2000);
  assert.equal(ui.track.stopped, undefined); // still speaking: last syllable never clipped

  // End of speech: 599 ms still recording, 600 ms auto-stops cleanly once
  auto.veu(false);
  r.avanca(599);
  assert.equal(ui.track.stopped, undefined);
  r.avanca(1);
  await recorder.done;
  assert.equal(ui.track.stopped, true);
  assert.deepEqual(ui.results, ["pujaend"]);
});

test("#487 full-sentence retry auto-stops only once every pending word is confirmed", async () => {
  const r = rellotge();
  const ui = monta(); ui.down();
  await new Promise((resolve) => setTimeout(resolve, 0));
  let token = null;
  const auto = creaAutoAtura(() => { if (token) ui.ctl.acaba(token); }, { gracia: 600, ...r });

  let s = creaSeguiment(FRASE, { jaFetes: new Set(), enRepas: true });
  // Skipped middle word ("puja") must not trigger auto-stop even when server marks acabada=true
  s = aplicaParcial(s, { paraules: FRASE.map((_, k) => ({ estat: k === 2 ? "escolta" : "ok" })), actual: 5, acabada: true });
  assert.equal(lecturaCompleta(s), false);
  r.avanca(5000);
  assert.equal(ui.track.stopped, undefined);

  // Once the skipped word is also confirmed, auto-stop fires after grace
  recorder.chunk("tot");
  s = aplicaParcial(s, { paraules: FRASE.map(() => ({ estat: "ok" })), actual: 5, acabada: true });
  assert.equal(lecturaCompleta(s), true);
  token = ui.ctl.activa();
  auto.completa(Boolean(token));
  r.avanca(600);
  await recorder.done;
  assert.equal(ui.track.stopped, true);
  assert.deepEqual(ui.results, ["totend"]);
});
