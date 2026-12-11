"""Synthesise the teaser soundtrack (music + sound effects) from src/teaser/timeline.json.

Nothing is sampled or downloaded: every sound is generated here, so there are no licence questions
and every hit lands exactly on the frame the picture uses. Run: python3 scripts/make_audio.py
Output: public/audio/teaser.wav (48 kHz stereo, loudness-normalised to -16 LUFS when ffmpeg is present).
"""

import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TL = json.loads((ROOT / "src/teaser/timeline.json").read_text())
SR = 48000
FPS = TL["fps"]
DUR = TL["durationInFrames"] / FPS
BEAT = 60 / TL["bpm"]
BAR = 4 * BEAT
S = TL["scenes"]
rng = np.random.default_rng(7)

dry = np.zeros((int(DUR * SR) + SR, 2))
wet = np.zeros_like(dry)  # reverb send


def sec(scene: str, local_frame: float) -> float:
    return (S[scene]["from"] + local_frame) / FPS


def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name: str) -> float:
    return midi(12 * (int(name[-1]) + 1) + NOTE[name[0]] + (1 if "#" in name else 0))


def add(sig: np.ndarray, t0: float, gain=1.0, pan=0.0, rev=0.15):
    i = int(t0 * SR)
    if i >= len(dry):
        return
    sig = sig[: len(dry) - i]
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    st = np.stack([sig * l, sig * r], axis=1) * gain
    dry[i : i + len(sig)] += st
    wet[i : i + len(sig)] += st * rev


def tt(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def lowpass(x: np.ndarray, width: int) -> np.ndarray:
    k = np.exp(-np.arange(width * 4) / width)
    return np.convolve(x, k / k.sum(), mode="same")


def adsr(n: int, a: float, r: float) -> np.ndarray:
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na) ** 2
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


# ── instruments ────────────────────────────────────────────────────────────────
def kick(gain=0.9, f0=110, f1=42, d=0.45):
    t = tt(d)
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 28)) / SR
    return np.sin(ph) * np.exp(-t * 7) * gain


def snap(d=0.16):
    t = tt(d)
    n = rng.standard_normal(len(t))
    n = n - lowpass(n, 6)
    return n * np.exp(-t * 32) * 0.35


def hat(d=0.06):
    t = tt(d)
    n = rng.standard_normal(len(t))
    n = n - lowpass(n, 2)
    return n * np.exp(-t * 90) * 0.18


def tick():
    t = tt(0.03)
    return np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 400) * 0.5


def pluck(f, d=0.7, bright=0.5):
    t = tt(d)
    s = sum((bright ** (k - 1)) / k * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (5 + 4 * k)) for k in range(1, 6))
    return s * adsr(len(t), 0.003, 0.05)


def bell(f, d=2.2):
    t = tt(d)
    parts = [(1, 1.0, 2.2), (2.76, 0.45, 4.0), (5.4, 0.25, 7.0), (8.93, 0.12, 10.0)]
    s = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * dec) for k, a, dec in parts)
    return s * adsr(len(t), 0.002, 0.2) * 0.5


def ping(f=1568, d=0.9):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t * 6) * adsr(len(t), 0.002, 0.1) * 0.35


def pad(freqs, d, a=0.9, r=1.2, bright=6):
    t = tt(d)
    s = np.zeros(len(t))
    for f in freqs:
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            s += sum(np.sin(2 * np.pi * ff * k * t + k) / (k**1.3) for k in range(1, bright + 1))
    s *= 1 + 0.08 * np.sin(2 * np.pi * 0.25 * t)
    return s / (len(freqs) * 2 * 2.2) * adsr(len(t), a, r)


def bass(f, d):
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return s * adsr(len(t), 0.02, 0.12) * 0.55


def whoosh(d=0.6, up=True):
    t = tt(d)
    n = rng.standard_normal(len(t))
    n = lowpass(n, 3) - lowpass(n, 40)
    env = (t / d) ** 2.5 if up else np.exp(-t * 6)
    return n * env * adsr(len(t), 0.0, 0.04) * 0.9


def impact(big=1.0):
    t = tt(2.5)
    ph = 2 * np.pi * np.cumsum(32 + 50 * np.exp(-t * 6)) / SR
    boom = np.sin(ph) * np.exp(-t * 2.2)
    n = rng.standard_normal(len(t))
    crack = lowpass(n, 8) * np.exp(-t * 14) * 0.8
    return (boom + crack) * big


def riser(d=1.5):
    t = tt(d)
    f = 200 + 1400 * (t / d) ** 2
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.15
    n = rng.standard_normal(len(t))
    n = n - lowpass(n, 4)
    return (s + n * 0.12) * (t / d) ** 2


def drone(f, d):
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 1.5 * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return s * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t)) * adsr(len(t), 2.5, 0.6) * 0.22


# ── 1. hook: drone, heartbeat, a counter tick per household that flips ────────
h = S["hook"]["marks"]
add(drone(hz("A1"), sec("gap", 0) + 0.4), 0.0, 1.0, rev=0.3)
for b in range(3):
    for beat in (0, 2):
        t0 = b * BAR + beat * BEAT + 0.2
        add(kick(0.55, 80, 40, 0.3), t0, rev=0.25)
        add(kick(0.35, 80, 40, 0.3), t0 + 0.2, rev=0.25)
for i in range(h["countTo"]):
    tl = 1 - (1 - (i + 0.5) / h["countTo"]) ** (1 / 3)
    f = h["countStart"] + (h["countEnd"] - h["countStart"]) * tl
    add(tick(), f / FPS, 0.5, pan=-0.3 + 0.6 * (i % 10) / 9, rev=0.05)
add(pluck(hz("A5"), 1.2, 0.3), sec("hook", h["text"]), 0.25, rev=0.4)

# ── 2. gap: a minor pad, a thud on "No arriben", then silence before the title ─
g = S["gap"]["marks"]
t_gap = sec("gap", 0)
t_no = sec("gap", g["line2"])
add(pad([hz("A2"), hz("C3"), hz("E3"), hz("A3")], t_no - t_gap + 0.2, a=0.6, r=0.4), t_gap, 0.55, rev=0.35)
add(kick(1.0, 70, 32, 0.9), t_no, rev=0.4)
add(pad([hz("F2"), hz("A2"), hz("C3"), hz("E3")], sec("title", 0) - t_no - 0.45, a=0.05, r=0.8, bright=3), t_no, 0.4, rev=0.4)
add(riser(1.0), sec("title", 0) - 1.0, 0.35, rev=0.2)

# ── 3. title: impact, a major chord, one sonar ping per dot the beam finds ────
ti = S["title"]["marks"]
add(impact(0.9), sec("title", 0), rev=0.5)
add(pad([hz("C3"), hz("G3"), hz("D4"), hz("E4")], 5.2, a=0.3, r=1.5), sec("title", 0), 0.6, rev=0.5)
add(bass(hz("C2"), 4.6), sec("title", 0), 0.6)
for a, r in S["title"]["radarDots"]:
    pf = ti["hit"] + round(a / 360 * ti["radarPeriod"])
    add(ping(1568 if r > 0.6 else 1760), sec("title", pf), 1.0, pan=math.sin(math.radians(a)) * 0.7, rev=0.6)
add(bell(hz("G5")), sec("title", ti["tagline"]), 0.25, rev=0.6)

# ── 4–7. the cycle: a light groove in C, one chime per step, sound on each event ─
cyc0 = S["troba"]["from"] / FPS
cyc1 = (S["acompanya"]["from"] + S["acompanya"]["dur"]) / FPS
prog = [["C3", "E3", "G3"], ["B2", "D3", "G3"], ["A2", "C3", "E3"], ["F2", "A2", "C3"]]
roots = ["C2", "G1", "A1", "F1"]
arps = [["C4", "E4", "G4", "C5"], ["B3", "D4", "G4", "D5"], ["A3", "C4", "E4", "A4"], ["F3", "A3", "C4", "F4"]]
nbars = round((cyc1 - cyc0) / BAR)
for b in range(nbars):
    t0 = cyc0 + b * BAR
    k = b % 4
    add(pad([hz(n) for n in prog[k]], BAR + 0.3, a=0.25, r=0.35, bright=4), t0, 0.32, rev=0.3)
    add(bass(hz(roots[k]), BAR - 0.05), t0, 0.7, rev=0.05)
    for beat in range(4):
        tb = t0 + beat * BEAT
        if beat in (0, 2):
            add(kick(0.75), tb, rev=0.05)
        if beat in (1, 3) and b >= 1:
            add(snap(), tb, 0.8, pan=0.1, rev=0.25)
        for half in (0, 1):
            if b >= 1:
                add(hat(), tb + half * BEAT / 2, 0.9 if half else 0.5, pan=0.35, rev=0.05)
            note = arps[k][(beat * 2 + half) % 4]
            add(pluck(hz(note) * 2, 0.45, 0.45), tb + half * BEAT / 2, 0.16, pan=-0.4 + 0.8 * ((beat * 2 + half) % 4) / 3, rev=0.3)

for scene, note in zip(["troba", "explica", "arriba", "acompanya"], ["C5", "E5", "G5", "C6"]):
    t0 = sec(scene, 0)
    add(whoosh(0.55), t0 - 0.55, 0.5, pan=-0.5, rev=0.2)
    add(bell(hz(note), 1.8), t0, 0.45, rev=0.5)

tr = S["troba"]["marks"]
add(pluck(hz("E6"), 0.3, 0.2), sec("troba", tr["voice"]), 0.3)
for i in range(3):
    add(pluck(hz("A3"), 0.5, 0.3), sec("troba", tr["flags"] + i * 6), 0.45, rev=0.3)
for i in range(3):
    add(tick(), sec("troba", tr["list"] + i * 8), 0.6)

ex = S["explica"]["marks"]
for i in range(round(ex["type"]), round(ex["typeEnd"]), 2):
    add(tick(), sec("explica", i), 0.12, pan=0.3, rev=0.0)
for i, f in enumerate(ex["slots"]):
    add(pluck(hz(["G5", "C6", "E6"][i]), 0.5, 0.6), sec("explica", f), 0.4, pan=0.3, rev=0.3)

ar = S["arriba"]["marks"]
for i in range(3):
    add(whoosh(0.22, up=False), sec("arriba", ar["fan"]) + i * 0.05, 0.4, pan=(i - 1) * 0.6, rev=0.1)
for i in range(3):
    add(tick(), sec("arriba", ar["qr"] + i * 5), 0.5, pan=(i - 1) * 0.6)

ac = S["acompanya"]["marks"]
add(pluck(hz("E6"), 0.3, 0.2), sec("acompanya", ac["voice"]), 0.3)
for i, f in enumerate(ac["facts"]):
    add(pluck(hz(["C6", "E6", "A4"][i]), 0.4, 0.4), sec("acompanya", f), 0.35, rev=0.3)
add(pluck(hz("E5"), 0.35), sec("acompanya", ac["ask"]), 0.35, rev=0.3)
add(pluck(hz("A5"), 0.6), sec("acompanya", ac["ask"]) + 0.16, 0.35, rev=0.3)
for i, f in enumerate(ac["rows"]):
    add(bell(hz(["G5", "D5"][i]), 1.2), sec("acompanya", f), 0.25, rev=0.4)
add(whoosh(0.3, up=False), sec("acompanya", ac["form"]) - 0.1, 0.3, rev=0.2)
for f in ac["fields"]:
    add(tick(), sec("acompanya", f), 0.6)
add(bell(hz("C6"), 1.6), sec("acompanya", ac["button"]), 0.3, rev=0.5)

# ── 8. aina: the groove drops, one pluck per model ────────────────────────────
ai = S["aina"]["marks"]
add(pad([hz("F2"), hz("C3"), hz("A3"), hz("E4")], 4.9, a=0.2, r=1.0), sec("aina", 0), 0.45, rev=0.4)
add(kick(0.6), sec("aina", 0))
for i, f in enumerate(ai["chips"]):
    add(pluck(hz(["C5", "D5", "E5", "G5", "A5", "C6"][i]), 0.9, 0.5), sec("aina", f), 0.4, pan=-0.5 + 0.2 * i, rev=0.4)
add(pad([hz("G2"), hz("D3"), hz("B3"), hz("D4")], 2.6, a=0.4, r=0.6), sec("aina", ai["line"]), 0.4, rev=0.4)
add(riser(1.4), sec("close", 0) - 1.4, 0.3, rev=0.2)

# ── 9. close: a sparkle as each household is reached, the final chord on the name ─
cl = S["close"]["marks"]
seen = set()
for i in range(h["countTo"]):
    r, c = divmod(i, 10)
    d = math.hypot(r - 4.5, c - 4.5) / math.hypot(4.5, 4.5)
    f = round(cl["wave"] + d * cl["waveDur"])
    if f in seen:
        continue
    seen.add(f)
    note = ["C6", "D6", "E6", "G6", "A6"][len(seen) % 5]
    add(pluck(hz(note), 0.5, 0.3), sec("close", f), 0.12, pan=(c - 4.5) / 6, rev=0.5)
add(pad([hz("C3"), hz("E3"), hz("G3"), hz("B3")], sec("close", cl["logo"]) - sec("close", 0) + 0.2, a=0.6, r=0.3), sec("close", 0), 0.35, rev=0.4)
add(impact(0.5), sec("close", cl["logo"]), rev=0.6)
end_len = DUR - sec("close", cl["logo"]) + 0.5
add(pad([hz("C2"), hz("G2"), hz("E3"), hz("D4"), hz("G4")], end_len, a=0.05, r=2.5), sec("close", cl["logo"]), 0.75, rev=0.6)
add(bell(hz("C6"), 3.5), sec("close", cl["logo"]), 0.4, rev=0.7)
add(bell(hz("G5"), 3.0), sec("close", cl["motto"]), 0.25, rev=0.7)

# ── mix: reverb (synthetic impulse response), glue, fade, normalise ───────────
ir_t = tt(2.4)
ir = rng.standard_normal((len(ir_t), 2)) * np.exp(-ir_t * 2.6)[:, None]
ir[:, 0] = lowpass(ir[:, 0], 3)
ir[:, 1] = lowpass(ir[:, 1], 3)
n = len(wet) + len(ir)
nfft = 1 << (n - 1).bit_length()
rev = np.stack([np.fft.irfft(np.fft.rfft(wet[:, ch], nfft) * np.fft.rfft(ir[:, ch], nfft), nfft)[: len(wet)] for ch in range(2)], axis=1)
mix = dry + rev * (np.abs(dry).max() / (np.abs(rev).max() + 1e-9)) * 0.35
mix = mix[: int(DUR * SR)]
fade = int(1.0 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
mix = np.tanh(mix / np.abs(mix).max() * 1.6) / np.tanh(1.6) * 0.89

out = ROOT / "public/audio/teaser.wav"
out.parent.mkdir(parents=True, exist_ok=True)
raw = out.with_suffix(".raw.wav")
with wave.open(str(raw), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())

if shutil.which("ffmpeg"):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), str(out)],
        check=True,
    )
    raw.unlink()
else:
    raw.replace(out)
print(f"wrote {out.relative_to(ROOT)} ({DUR:.1f} s)")
