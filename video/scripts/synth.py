"""Shared synthesiser for the video soundtracks: instruments, a stereo mixer with a reverb send, loudness normalisation.
Every sound is generated (no samples, no licences). Used by make_audio_aina.py.
"""

import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name: str) -> float:
    return midi(12 * (int(name[-1]) + 1) + NOTE[name[0]] + (1 if "#" in name else 0))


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


def swipe(d=0.32):
    """A highlighter on paper: band-limited noise with a quick rise and a soft tail."""
    t = tt(d)
    n = rng.standard_normal(len(t))
    n = lowpass(n, 4) - lowpass(n, 24)
    return n * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.6 * 0.7


def thump(gain=0.6):
    """A card landing: short, dry and low."""
    return kick(gain, 95, 48, 0.22)


# ── keynote palette: restrained sounds for a professional presentation (references/sound.md) ──
def felt(f, d=3.0, soft=0.25):
    """Felt piano: a soft hammer, few overtones, a long warm decay. The lead voice of the music."""
    t = tt(d)
    s = sum((soft ** (k - 1)) * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t) * np.exp(-t * (0.9 + 1.6 * k)) for k in range(1, 5))
    return lowpass(s, 3) * adsr(len(t), 0.012, 0.4) * 0.6


def warm(freqs, d, a=1.5, r=2.0):
    """Warm pad: two overtones only, slowly breathing. A bed, never a melody."""
    t = tt(d)
    s = np.zeros(len(t))
    for i, f in enumerate(freqs):
        for det in (-0.07, 0.07):
            ff = f * 2 ** (det / 12)
            s += np.sin(2 * np.pi * ff * t + i) + 0.22 * np.sin(2 * np.pi * 2 * ff * t + i)
    s *= 1 + 0.12 * np.sin(2 * np.pi * 0.11 * t)
    return lowpass(s, 2) / (len(freqs) * 2 * 1.2) * adsr(len(t), a, r)


def sub(f0=62, f1=40, d=1.8):
    """Felt more than heard: a low sine that drops and fades. For a landing or the name."""
    t = tt(d)
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 3)) / SR
    return np.sin(ph) * adsr(len(t), 0.03, 0.2) * np.exp(-t * 1.6) * 0.9


def air(d=1.2, peak=0.75, dark=12):
    """A dark swell of air that peaks at `peak` × d: camera moves and transitions, no hiss."""
    t = tt(d)
    n = rng.standard_normal(len(t))
    n = lowpass(n, dark) - lowpass(n, dark * 10)
    x = t / d
    env = np.where(x < peak, (x / peak) ** 2, np.exp(-(x - peak) / (1 - peak) * 4))
    return n * env * adsr(len(t), 0.0, 0.05) * 1.6


def glass(f, d=1.6):
    """A quiet sine tone with a soft attack: an interface confirming, not a toy."""
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.15 * np.sin(2 * np.pi * 2 * f * t)
    return s * adsr(len(t), 0.025, 0.3) * np.exp(-t * 2.2) * 0.35


def drone(f, d):
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 1.5 * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return s * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t)) * adsr(len(t), 2.5, 0.6) * 0.22


class Mixer:
    """Three buses: `fx` (effects), `music` (ducked under the voice) and `vo` (narration: dry, centred, on top)."""

    def __init__(self, dur: float):
        self.dur = dur
        shape = (int(dur * SR) + SR, 2)
        self.bus = {b: (np.zeros(shape), np.zeros(shape)) for b in ('fx', 'music')}
        self.dry, self.wet = self.bus['fx']
        self.vo = np.zeros(shape[0])
        self.spans = []

    def add(self, sig, t0, gain=1.0, pan=0.0, rev=0.15, bus='fx'):
        dry, wet = self.bus[bus]
        i = int(t0 * SR)
        if i >= len(dry) or i < 0:
            return
        sig = sig[: len(dry) - i]
        l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        st = np.stack([sig * l, sig * r], axis=1) * gain
        dry[i : i + len(sig)] += st
        wet[i : i + len(sig)] += st * rev

    def voice(self, path: Path, t0: float, gain=1.0):
        """Add a narration WAV (any rate, mono or stereo) at t0 and duck the music under it."""
        with wave.open(str(path)) as w:
            sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
            x = np.frombuffer(w.readframes(n), dtype='<i2').astype(float) / 32768
        x = x.reshape(-1, ch).mean(axis=1)
        if sr != SR:
            x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
        x = x / (np.abs(x).max() + 1e-9) * 0.9
        i = int(t0 * SR)
        x = x[: len(self.vo) - i]
        self.vo[i : i + len(x)] += x * gain
        self.spans.append((t0, t0 + len(x) / SR))

    def duck_env(self, db=-10, down=0.15, up=0.4):
        """Music gain: 1, dipping by `db` under each voice span (fade down before it, back up after)."""
        g = np.ones(len(self.vo))
        lo = 10 ** (db / 20)
        for a, b in self.spans:
            i0, i1 = int((a - down) * SR), int(b * SR)
            idx = np.arange(len(g))
            ramp_in = np.clip((idx - i0) / (down * SR), 0, 1)
            ramp_out = np.clip(1 - (idx - i1) / (up * SR), 0, 1)
            g = np.minimum(g, 1 - (1 - lo) * np.minimum(ramp_in, ramp_out))
        return g[:, None]

    def render(self, out: Path, lufs=-16, fade=1.0):
        ir_t = tt(2.2)
        ir = rng.standard_normal((len(ir_t), 2)) * np.exp(-ir_t * 2.8)[:, None]
        for ch in range(2):
            ir[:, ch] = lowpass(ir[:, ch], 3)
        n = len(self.wet) + len(ir)
        nfft = 1 << (n - 1).bit_length()

        def reverb(dry, wet):
            rev = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], nfft) * np.fft.rfft(ir[:, c], nfft), nfft)[: len(wet)] for c in range(2)], axis=1)
            return dry + rev * (np.abs(dry).max() / (np.abs(rev).max() + 1e-9)) * 0.3

        fx = reverb(*self.bus['fx'])
        music = reverb(*self.bus['music']) if np.abs(self.bus['music'][0]).max() > 0 else 0
        bed = fx + music * self.duck_env() if self.spans else fx + music
        bed = np.tanh(bed / (np.abs(bed).max() + 1e-9) * 1.4) / np.tanh(1.4)
        if self.spans:  # voice on top, untouched by the saturation; the bed sits about 6 dB under it
            mix = bed * 0.5 + np.stack([self.vo, self.vo], axis=1)
        else:
            mix = bed
        mix = mix[: int(self.dur * SR)]
        k = int(fade * SR)
        mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
        mix = mix / (np.abs(mix).max() + 1e-9) * 0.89
        out.parent.mkdir(parents=True, exist_ok=True)
        raw = out.with_suffix(".raw.wav")
        with wave.open(str(raw), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((mix * 32767).astype("<i2").tobytes())
        if shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"highpass=f=32,loudnorm=I={lufs}:TP=-1.5:LRA=11", "-ar", str(SR), str(out)], check=True)
            raw.unlink()
        else:
            raw.replace(out)
