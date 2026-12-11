"""Soundtrack for the AinaHack-style teaser, timed from src/aina/timeline.json.
Run: python3 scripts/make_audio_aina.py → public/audio/teaser_aina.wav
"""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from synth import Mixer, bass, bell, hat, hz, impact, kick, pad, ping, pluck, riser, snap, tick, whoosh  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TL = json.loads((ROOT / "src/aina/timeline.json").read_text())
FPS = TL["fps"]
BEAT = 60 / TL["bpm"]
BAR = 4 * BEAT
S = TL["scenes"]
mx = Mixer(TL["durationInFrames"] / FPS)
add = mx.add


def sec(scene, f=0):
    return (S[scene]["from"] + f) / FPS


# ── 1. the number: sparse low piano in A minor, a tick per point of the counter ─
m = S["xifra"]["marks"]
for i, (note, b) in enumerate([("A2", 0), ("E3", 1), ("C3", 2)]):
    add(pluck(hz(note), 2.2, 0.3), b * BAR + 0.1, 0.7, rev=0.4)
    add(pluck(hz(note) * 2, 2.0, 0.3), b * BAR + 0.1 + BEAT * 2, 0.35, rev=0.4)
for v in range(1, m["countTo"] + 1, 2):
    t = 1 - (1 - (v - 0.5) / m["countTo"]) ** (1 / 3)
    f = m["countStart"] + (m["countEnd"] - m["countStart"]) * t
    add(tick(), f / FPS, 0.45, pan=0.2)
add(kick(0.7, 70, 34, 0.8), sec("xifra", m["countEnd"]), rev=0.3)
add(pad([hz("A2"), hz("C3"), hz("E3")], 6.6, a=1.2, r=1.0, bright=3), 0.2, 0.35, rev=0.4)

# ── 2. why: one low note per line, the last one lands hard ───────────────────
m = S["perque"]["marks"]
for f, note in zip([m["l1"], m["l2"]], ["F2", "D3"]):
    add(pluck(hz(note), 1.6, 0.3), sec("perque", f), 0.6, rev=0.4)
add(kick(1.0, 80, 30, 1.0), sec("perque", m["l3"]), rev=0.4)
add(pad([hz("E2"), hz("B2"), hz("G3")], 1.8, a=0.05, r=0.6, bright=3), sec("perque", m["l3"]), 0.4, rev=0.4)

# ── 3. the turn: a suspended chord under the question, silence, the wipe, the name ─
m = S["gir"]["marks"]
add(pad([hz("D3"), hz("G3"), hz("C4")], (TL["wipes"][0] - S["gir"]["from"]) / FPS - 0.35, a=0.4, r=0.3), sec("gir"), 0.45, rev=0.4)
add(riser(1.2), TL["wipes"][0] / FPS - 1.3, 0.3)
add(whoosh(0.5), TL["wipes"][0] / FPS - 0.35, 0.6, pan=-0.3, rev=0.2)
add(impact(0.8), sec("gir", m["title"]), rev=0.5)
add(pad([hz("C3"), hz("G3"), hz("E4"), hz("D4")], 4.6, a=0.2, r=1.2), sec("gir", m["title"]), 0.55, rev=0.5)
add(bell(hz("G5")), sec("gir", m["tag"]), 0.3, rev=0.6)

# ── 4–6. how it works: a light groove in C, a sound for each event ────────────
c0 = S["trobar"]["from"] / FPS
c1 = (S["acompanyar"]["from"] + S["acompanyar"]["dur"]) / FPS
chords = [["C3", "E3", "G3"], ["B2", "D3", "G3"], ["A2", "C3", "E3"], ["F2", "A2", "C3"]]
roots = ["C2", "G1", "A1", "F1"]
arps = [["C5", "G4", "E5", "G4"], ["B4", "G4", "D5", "G4"], ["A4", "E4", "C5", "E4"], ["F4", "C4", "A4", "C4"]]
add(whoosh(0.5), c0 - 0.4, 0.6, pan=0.3, rev=0.2)
for b in range(round((c1 - c0) / BAR)):
    t0, k = c0 + b * BAR, b % 4
    add(pad([hz(n) for n in chords[k]], BAR + 0.2, a=0.2, r=0.3, bright=3), t0, 0.25, rev=0.3)
    add(bass(hz(roots[k]), BAR - 0.05), t0, 0.6)
    for beat in range(4):
        tb = t0 + beat * BEAT
        if beat in (0, 2):
            add(kick(0.65), tb)
        if beat in (1, 3):
            add(snap(), tb, 0.6, rev=0.2)
        add(hat(), tb + BEAT / 2, 0.6, pan=0.3)
        for h in (0, 1):
            add(pluck(hz(arps[k][(beat * 2 + h) % 4]), 0.5, 0.4), tb + h * BEAT / 2, 0.13, pan=-0.3 + 0.2 * h, rev=0.3)

for scene, note in zip(["trobar", "arribar", "acompanyar"], ["C5", "E5", "G5"]):
    add(bell(hz(note), 1.6), sec(scene), 0.35, rev=0.5)

m = S["trobar"]["marks"]
for f in range(m["ask"], m["askEnd"], 3):
    add(tick(), sec("trobar", f), 0.1)
add(ping(1568), sec("trobar", m["hit"]), 1.0, pan=0.3, rev=0.5)
add(tick(), sec("trobar", m["label"]), 0.5)

m = S["arribar"]["marks"]
add(whoosh(0.3, up=False), sec("arribar", m["poster"]), 0.4)
add(tick(), sec("arribar", m["qr"]), 0.5)
for f, n in zip(m["langs"], ["E6", "G6"]):
    add(pluck(hz(n), 0.5, 0.5), sec("arribar", f), 0.3, rev=0.4)

m = S["acompanyar"]["marks"]
for f, n in [(m["said"], "E6"), (m["ask"], "C6"), (m["answer"], "E6")]:
    add(pluck(hz(n), 0.35, 0.3), sec("acompanyar", f), 0.3, rev=0.3)
add(bell(hz("C6"), 1.8), sec("acompanyar", m["result"]), 0.35, rev=0.5)
add(whoosh(0.3, up=False), sec("acompanyar", m["form"]) - 0.1, 0.3)
for f in m["fields"]:
    add(tick(), sec("acompanyar", f), 0.5)
add(bell(hz("G5"), 1.6), sec("acompanyar", m["button"]), 0.3, rev=0.5)
add(kick(0.8, 80, 40, 0.5), sec("acompanyar", m["last"]), rev=0.3)

# ── 7. made with Aina: the groove drops, one note per model ──────────────────
m = S["aina"]["marks"]
add(pad([hz("F2"), hz("C3"), hz("A3"), hz("E4")], 4.8, a=0.2, r=0.8), sec("aina"), 0.4, rev=0.4)
for i, f in enumerate(m["items"]):
    add(pluck(hz(["C5", "D5", "E5", "G5", "A5", "C6"][i]), 0.8, 0.5), sec("aina", f), 0.35, pan=-0.5 + 0.2 * i, rev=0.4)
add(riser(1.4), TL["wipes"][2] / FPS - 1.5, 0.3)
add(whoosh(0.5), TL["wipes"][2] / FPS - 0.35, 0.6, pan=0.3, rev=0.2)

# ── 8. promise: the full chord, two bells, let it ring ───────────────────────
m = S["final"]["marks"]
t = sec("final", m["title"])
add(impact(0.6), t, rev=0.6)
add(pad([hz("C2"), hz("G2"), hz("E3"), hz("D4"), hz("G4")], mx.dur - t + 0.5, a=0.05, r=2.6), t, 0.7, rev=0.6)
add(bell(hz("C6"), 3.0), t, 0.35, rev=0.7)
add(bell(hz("G5"), 3.0), sec("final", m["motto"]), 0.3, rev=0.7)
add(pluck(hz("C4"), 2.0, 0.3), sec("final", m["box"]), 0.4, rev=0.5)

out = ROOT / "public/audio/teaser_aina.wav"
mx.render(out, fade=1.2)
print(f"wrote {out.relative_to(ROOT)}")
