// node --test tests/micro.test.mjs (no browser, microphone or network).
import test from "node:test";
import assert from "node:assert/strict";
import { esperaBackoff, mantenPerGravar, mesura } from "../frontend/comu/micro.js";

globalThis.window = new EventTarget();
let samples = [0.01];
globalThis.OfflineAudioContext = class {
  async decodeAudioData() {
    return { numberOfChannels: 1, length: samples.length, getChannelData: () => samples };
  }
};
let recorder;
globalThis.MediaRecorder = class {
  constructor() { recorder = this; }
  start() { this.state = "recording"; }
  chunk(value) { this.ondataavailable({ data: new Blob([value]) }); }
  stop() { this.state = "inactive"; this.chunk("end"); this.done = this.onstop(); }
};

function stream() {
  const track = { stop() { this.stopped = true; } };
  return { track, getTracks: () => [track], getAudioTracks: () => [track] };
}
function setup(getUserMedia, preview, options) {
  Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
  const button = new EventTarget(), results = [], errors = [];
  button.classList = { add() {} };
  button.setAttribute = (_, value) => { button.pressed = value; };
  mantenPerGravar(button, async blob => results.push(await blob.text()), msg => errors.push(msg), preview, options);
  const fire = type => button.dispatchEvent(Object.assign(new Event(type), { pointerId: 1, button: 0 }));
  return { button, results, errors, down: () => fire("pointerdown"), up: () => fire("pointerup") };
}

test("late microphone permission cannot hijack a new recording", async () => {
  const first = Promise.withResolvers(), old = stream(), current = stream();
  let calls = 0;
  const ui = setup(() => ++calls === 1 ? first.promise : current);
  ui.down();
  assert.equal(ui.button.pressed, "false");
  ui.up();
  ui.down();
  await Promise.resolve();
  first.resolve(old);
  await Promise.resolve();
  assert.equal(old.track.stopped, true);
  assert.equal(ui.button.pressed, "true");
  ui.up();
  await recorder.done;
  assert.equal(current.track.stopped, true);
  assert.deepEqual(ui.results, ["end"]);
});

test("one preview in flight, release cancels it and retains every chunk", async () => {
  const signals = [];
  const ui = setup(stream, (_, signal) => {
    signals.push(signal);
    return new Promise(resolve => signal.addEventListener("abort", resolve));
  });
  ui.down();
  await Promise.resolve();
  recorder.chunk("first");
  recorder.chunk("second");
  ui.up();
  await recorder.done;
  assert.equal(signals.length, 1);
  assert.ok(signals[0].aborted);
  assert.deepEqual(ui.results, ["firstsecondend"]);
});

test("silence is not submitted, a quiet word surrounded by pauses is", async () => {
  samples = [0, 0, 0];
  const ui = setup(stream);
  ui.down();
  await Promise.resolve();
  ui.up();
  await recorder.done;
  assert.equal(ui.errors.length, 1);
  assert.deepEqual(ui.results, []);
  samples = new Float32Array(32000);
  samples[15000] = 0.001;
  ui.down();
  await Promise.resolve();
  ui.up();
  await recorder.done;
  assert.deepEqual(ui.results, ["end"]);
  delete globalThis.OfflineAudioContext;
  assert.equal(await mesura(new Blob()), null);
});

test("tap or Space toggles once, ignores repeat and Escape cancels", async () => {
  globalThis.document = new EventTarget();
  window.closest = () => null;
  const ui = setup(stream, null, { alterna: true });
  const key = (code, repeat = false) => window.dispatchEvent(Object.assign(new Event("keydown"), { code, key: code, repeat }));
  ui.down();
  ui.up();
  await Promise.resolve();
  assert.equal(ui.button.pressed, "true");
  ui.down();
  ui.up();
  await recorder.done;
  assert.deepEqual(ui.results, ["end"]);
  key("Space");
  await Promise.resolve();
  key("Space", true);
  assert.equal(ui.button.pressed, "true");
  key("Space");
  await recorder.done;
  assert.deepEqual(ui.results, ["end", "end"]);
  key("Space");
  await Promise.resolve();
  key("Escape");
  assert.equal(ui.button.pressed, "false");
  assert.equal(ui.results.length, 2);
});

test("a slow preview immediately catches up with the latest cumulative audio", async t => {
  let now = 100;
  t.mock.method(performance, "now", () => now);
  const first = Promise.withResolvers(), blobs = [];
  const ui = setup(stream, blob => {
    blobs.push(blob);
    if (blobs.length === 1) return first.promise;
  });
  ui.down();
  await Promise.resolve();
  recorder.chunk("one");
  now += 1500;
  recorder.chunk("two");
  now += 1500;
  recorder.chunk("three");
  assert.equal(blobs.length, 1);
  first.resolve();
  await Promise.resolve();
  assert.equal(blobs.length, 2);
  assert.equal(await blobs[1].text(), "onetwothree");
  ui.up();
  await recorder.done;
  assert.deepEqual(ui.results, ["onetwothreeend"]);
});

test("VAD emits provisional speech activity, avoids empty initial previews and waits for resumed speech", async t => {
  let now = 1000, level = 0;
  t.mock.method(performance, "now", () => now);
  let vadTick = null;
  t.mock.method(globalThis, "setInterval", (fn) => { vadTick = fn; return 1; });
  t.mock.method(globalThis, "clearInterval", () => { vadTick = null; });
  globalThis.AudioContext = class {
    createMediaStreamSource() { return { connect() {} }; }
    createAnalyser() {
      return {
        fftSize: 8,
        getFloatTimeDomainData(buf) { buf.fill(level); },
      };
    }
    close() { return Promise.resolve(); }
  };
  try {
    const blobs = [], veuEvents = [];
    const ui = setup(stream, blob => { blobs.push(blob); }, { onVeu: v => veuEvents.push(v) });
    ui.down();
    await Promise.resolve();

    // Pure silence before speech starts: no empty initial preview is sent.
    vadTick();
    now += 800;
    recorder.chunk("leading-silence");
    await Promise.resolve();
    assert.equal(blobs.length, 0);

    // Speech starts at t=1800 -> provisional onVeu(true) immediately, first preview after 750 ms of speech.
    level = 0.05;
    vadTick();
    assert.deepEqual(veuEvents, [true]);
    now += 300;
    recorder.chunk("partial");
    await Promise.resolve();
    assert.equal(blobs.length, 0);
    now += 450;
    recorder.chunk("first");
    await Promise.resolve();
    assert.equal(blobs.length, 1);

    // Pure silence across the next 1.5 s cadence window: no redundant preview sent, provisional indicator turns off.
    level = 0;
    now += 1600;
    vadTick();
    assert.equal(veuEvents.at(-1), false);
    recorder.chunk("silence");
    await Promise.resolve();
    assert.equal(blobs.length, 1);

    // Child resumes speaking -> provisional onVeu(true) immediately, waits 450 ms so resumed words are captured.
    level = 0.05;
    vadTick();
    await Promise.resolve();
    assert.equal(veuEvents.at(-1), true);
    assert.equal(blobs.length, 1);
    now += 450;
    recorder.chunk("resumed");
    await Promise.resolve();
    assert.equal(blobs.length, 2);
    assert.equal(await blobs[1].text(), "leading-silencepartialfirstsilenceresumed");

    ui.up();
    await recorder.done;
    assert.equal(veuEvents.at(-1), false);
  } finally {
    delete globalThis.AudioContext;
  }
});

test("adaptive VAD detects quiet voices, ignores steady background hum and skips redundant final decode", async t => {
  let now = 1000, level = 0.015;
  t.mock.method(performance, "now", () => now);
  let vadTick = null;
  t.mock.method(globalThis, "setInterval", (fn) => { vadTick = fn; return 1; });
  t.mock.method(globalThis, "clearInterval", () => { vadTick = null; });
  let decodeCalls = 0;
  const origOffline = globalThis.OfflineAudioContext;
  globalThis.OfflineAudioContext = class {
    async decodeAudioData() {
      decodeCalls++;
      return { numberOfChannels: 1, length: 1, getChannelData: () => new Float32Array([0.05]) };
    }
  };
  globalThis.AudioContext = class {
    createMediaStreamSource() { return { connect() {} }; }
    createAnalyser() {
      return {
        fftSize: 8,
        getFloatTimeDomainData(buf) { buf.fill(level); },
      };
    }
    close() { return Promise.resolve(); }
  };
  try {
    // 1) Steady room hum (0.015 RMS) does not trigger empty previews; real speech above it does.
    const blobs = [], veuEvents = [];
    const ui = setup(stream, blob => { blobs.push(blob); }, { onVeu: v => veuEvents.push(v) });
    ui.down();
    await Promise.resolve();
    vadTick();
    now += 800;
    vadTick();
    recorder.chunk("hum");
    await Promise.resolve();
    assert.equal(blobs.length, 0);
    assert.deepEqual(veuEvents, []);

    level = 0.055;
    vadTick();
    assert.deepEqual(veuEvents, [true]);
    now += 750;
    recorder.chunk("speech");
    await Promise.resolve();
    assert.equal(blobs.length, 1);

    ui.up();
    await recorder.done;
    assert.equal(decodeCalls, 0, "live VAD already confirmed non-silent audio");

    // 2) Quiet voice (0.008 RMS) in a quiet room still triggers local feedback and previews.
    level = 0.0005;
    const quietBlobs = [], quietVeu = [];
    const ui2 = setup(stream, blob => { quietBlobs.push(blob); }, { onVeu: v => quietVeu.push(v) });
    ui2.down();
    await Promise.resolve();
    vadTick();
    now += 400;
    level = 0.008;
    vadTick();
    assert.deepEqual(quietVeu, [true]);
    now += 750;
    recorder.chunk("quiet");
    await Promise.resolve();
    assert.equal(quietBlobs.length, 1);
    ui2.up();
    await recorder.done;
  } finally {
    delete globalThis.AudioContext;
    globalThis.OfflineAudioContext = origOffline;
  }
});

test("backoff delays are exponential, honour Retry-After and never go below the 1500 ms cadence", () => {
  assert.equal(esperaBackoff(1), 3000);
  assert.equal(esperaBackoff(2), 6000);
  assert.equal(esperaBackoff(3), 12000);
  assert.equal(esperaBackoff(9), 20000);
  assert.equal(esperaBackoff(1, 8000), 8000);
  assert.equal(esperaBackoff(4, 500), 1500);
  assert.equal(esperaBackoff(1, 1e9), 60000);
  assert.equal(esperaBackoff(2, null), 6000);
});

test("a busy preview backs off by Retry-After, keeps one in flight, resets on success and never blocks the final", async t => {
  let now = 100;
  t.mock.method(performance, "now", () => now);
  const timers = [];
  t.mock.method(globalThis, "setTimeout", (fn, ms) => { timers.push({ fn, at: now + ms }); return timers.length; });
  t.mock.method(globalThis, "clearTimeout", id => { if (timers[id - 1]) timers[id - 1].fn = null; });
  const answers = [{ ocupat: true, retryAfterMs: 8000 }, { ocupat: true }, undefined], blobs = [];
  const ui = setup(stream, blob => { blobs.push(now); return answers[blobs.length - 1]; });
  const run = () => { for (const tm of timers) if (tm.fn && tm.at <= now) { const f = tm.fn; tm.fn = null; f(); } };
  ui.down();
  await Promise.resolve();
  recorder.chunk("a");
  await Promise.resolve(); await Promise.resolve();
  assert.deepEqual(blobs, [100]);
  now += 1600; recorder.chunk("b"); run();           // inside the 8 s Retry-After: nothing is sent
  now += 6000; recorder.chunk("c"); run();
  assert.equal(blobs.length, 1);
  now += 1000; recorder.chunk("d"); run();           // 8.6 s after the 429
  await Promise.resolve(); await Promise.resolve();
  assert.equal(blobs.length, 2);
  now += 2500; recorder.chunk("e"); run();           // second 429 without header: exponential 6 s
  assert.equal(blobs.length, 2);
  now += 4000; recorder.chunk("f"); run();
  await Promise.resolve(); await Promise.resolve();
  assert.equal(blobs.length, 3);
  now += 1500; recorder.chunk("g"); run();           // success reset: back at the normal cadence
  await Promise.resolve(); await Promise.resolve();
  assert.equal(blobs.length, 4);
  ui.up();
  await recorder.done;
  assert.deepEqual(ui.results, ["abcdefgend"]);       // final recording keeps every chunk, never delayed
});
