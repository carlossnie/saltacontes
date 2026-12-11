"""Soundtrack of the map video (composition Efectes): effects, music and narration, timed from
src/mapa/timeline.json (absolute frames) and src/mapa/vo.json. Run make_vo.py first: it retimes the video.
Run: python3 scripts/make_audio_efectes.py → public/audio/efectes.wav
Guide: .claude/skills/demo-video/references/sound.md
Style: a keynote, not a cartoon. Music leads (warm pad, felt piano, a low pulse); a few quiet effects only
where something important happens (camera moves, landings, verdicts). No ticks, pings, bells or arpeggios.
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from synth import Mixer, air, felt, glass, hz, sub, warm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TL = json.loads((ROOT / "src/mapa/timeline.json").read_text())
VO = json.loads((ROOT / "src/mapa/vo.json").read_text())
FPS = TL["fps"]
BEAT = 60 / TL["bpm"]
BAR = 4 * BEAT
S = TL["scenes"]
M = {k: v["marks"] for k, v in S.items()}
mx = Mixer(TL["durationInFrames"] / FPS)
add = mx.add


def t(frame):
    return frame / FPS


def music(sig, t0, gain=1.0, pan=0.0, rev=0.3):
    add(sig, t0, gain, pan, rev, bus="music")


# ── Music: B minor under the problem, resolving to D major when the product answers ──
end_q = t(M["vol"]["town"])           # the camera lands on Tremp: the music opens up
end_m = t(M["final"]["title"]) - 0.6  # half a second of air before the name

# Hook: an open B minor colour and three slow piano notes
music(warm([hz("B2"), hz("F#3"), hz("C#4"), hz("D4")], t(M["pregunta"]["bubble"]) + 1.2, a=1.2, r=1.4), 0.0, 0.55)
for k, n in enumerate(["B3", "F#4", "D4"]):
    music(felt(hz(n), 3.5), 0.3 + k * BAR, 0.38, pan=-0.15 + 0.15 * k, rev=0.45)

# The question: a suspended chord that waits for an answer
q0 = t(M["pregunta"]["bubble"])
music(warm([hz("G2"), hz("D3"), hz("A3"), hz("E4")], end_q - q0 + 0.8, a=0.9, r=0.9), q0 - 0.3, 0.5)
music(felt(hz("A4"), 3.0), q0 + 0.2, 0.3, rev=0.5)

# The product: a slow four-bar cycle in D, piano motif, a soft low pulse on each downbeat
chords = [["D3", "A3", "E4", "F#4"], ["B2", "F#3", "A3", "D4"], ["G2", "D3", "F#3", "B3"], ["A2", "E3", "F#3", "B3"]]
roots = ["D2", "B1", "G1", "A1"]
motif = [["F#5", "A5", "E5"], ["D5", "F#5", "C#5"], ["B4", "D5", "F#5"], ["E5", "C#5", "A4"]]
b = 0
while end_q + b * BAR < end_m:
    t0, k = end_q + b * BAR, b % 4
    left = end_m - t0
    music(warm([hz(n) for n in chords[k]], min(BAR + 0.6, left + 0.6), a=0.5, r=0.8), t0, 0.42)
    music(felt(hz(roots[k]), min(BAR, left + 0.3), soft=0.15), t0, 0.38, rev=0.1)
    music(sub(hz(roots[k]) * 2, hz(roots[k]) * 2, 0.9), t0, 0.1, rev=0.0)
    for j, n in enumerate(motif[k]):
        tn = t0 + [0, 1.5, 2.5][j] * BEAT
        if tn < end_m - 0.2:
            music(felt(hz(n), 2.6), tn, 0.24, pan=0.2 - 0.2 * j, rev=0.5)
    b += 1

# The name: the cycle resolves on D major 9, held to the end
t_name = t(M["final"]["title"])
music(warm([hz("D2"), hz("A2"), hz("F#3"), hz("E4"), hz("A4")], mx.dur - t_name + 0.5, a=0.08, r=2.4), t_name, 0.6)
music(felt(hz("D5"), 4.0), t_name, 0.32, rev=0.6)
music(felt(hz("A5"), 4.0), t(M["final"]["motto"]), 0.22, rev=0.6)

# ── Effects: few, quiet, only where something important happens ──
add(air(2.2, 0.8), t(M["ganxo"]["draw"]), 0.32, rev=0.3)                       # the map appears
m = M["vol"]
add(air(t(m["fly"][1] - m["fly"][0]) + 0.2, 0.85), t(m["fly"][0]), 0.55, pan=-0.2, rev=0.25)  # the flight
add(sub(), t(m["fly"][1]), 0.75)                                                # the landing
m = M["resposta"]
add(air(0.45, 0.6, dark=8), t(m["card"]), 0.22, pan=0.4)                        # the card arrives
add(air(0.4, 0.3, dark=8), t(m["out"]), 0.14, pan=0.4)
m = M["accent"]
add(air(t(m["fly"][1] - m["fly"][0]), 0.85), t(m["fly"][0]), 0.4, pan=0.2, rev=0.25)
add(air(1.8, 0.7, dark=16), t(m["ripple"]), 0.22, rev=0.4)                      # the voice zones spread
m = M["verifica"]
add(air(0.45, 0.6, dark=8), t(m["card"]), 0.22, pan=-0.4)
verdict = [
    lambda t0: (add(glass(hz("D6")), t0, 0.32, rev=0.5), add(glass(hz("A6")), t0 + 0.08, 0.2, rev=0.5)),  # coincideix: an open fifth
    lambda t0: (add(glass(hz("F#5")), t0, 0.3, rev=0.4), add(glass(hz("F5")), t0 + 0.18, 0.26, rev=0.4)),  # difereix: a soft fall
    lambda t0: add(glass(hz("B4")), t0, 0.22, rev=0.4),                                                   # no verificable: neutral
]
for i, c in enumerate(m["claims"]):
    add(air(0.8, 0.8, dark=8), t(c + 14), 0.16, pan=0.5, rev=0.2)                # the arc to the town
    verdict[i](t(c + 44))
add(air(0.9, 0.9), t(M["final"]["title"]) - 0.9, 0.28, rev=0.3)                  # into the name
add(sub(58, 38, 2.4), t(M["final"]["title"]), 0.8)

# ── Narration (when make_vo.py produced audio): voice on top, music ducked under it ──
if VO.get("audio"):
    for c in VO["clips"]:
        mx.voice(ROOT / f"public/audio/vo/{c['id']}.wav", t(c["from"]))

out = ROOT / "public/audio/efectes.wav"
mx.render(out, fade=1.0)
print(f"wrote {out.relative_to(ROOT)} ({'with' if VO.get('audio') else 'without'} narration)")
