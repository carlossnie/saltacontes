"""#283: Matxa voice level. Bounded speech-level normalisation of the TTS WAV, measured before/after on
identical non-silent samples (quiet and loud), plus the endpoint applying it. All offline."""
import io
import math
import wave
from array import array

from fastapi.testclient import TestClient

from app.core import audio_conv
from app.core.audio_conv import VEU_RMS_OBJECTIU, VEU_TOSTRE, nivell_veu, normalitza_veu
from app.core.models.mock import silence_wav
from app.main import app, ctx

RATE = 22050


def parla(nivell: float, segons: float = 2.0, rate: int = RATE, pic_espuri: float | None = None) -> bytes:
    """A speech-like WAV: syllables (harmonic tone under a 4 Hz envelope) separated by pauses, active RMS ≈ nivell."""
    f = []
    for i in range(int(segons * rate)):
        t = i / rate
        sil = 0.0 if (t % 0.5) > 0.35 else math.sin(math.pi * (t % 0.5) / 0.35)  # 0.35 s syllable, 0.15 s pause
        f.append(sil * sum(math.sin(2 * math.pi * 180 * k * t) / k for k in (1, 2, 3, 4)))
    actiu = [x for x in f if x]
    escala = nivell / math.sqrt(sum(x * x for x in actiu) / len(actiu)) * 32768
    s = array("h", (int(max(-32768, min(32767, round(x * escala)))) for x in f))
    if pic_espuri:
        s[len(s) // 3] = int(pic_espuri * 32767)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(s.tobytes())
    return buf.getvalue()


def mesura(wav: bytes) -> tuple[float, float]:
    with wave.open(io.BytesIO(wav)) as w:
        return nivell_veu(array("h", w.readframes(w.getnframes())))


def db(x: float) -> float:
    return 20 * math.log10(max(x, 1e-9))


def test_quiet_voice_gets_louder_and_loud_voice_stays_under_the_ceiling(capsys):
    files = []
    for nom, nivell in [("molt fluixa", 0.016), ("fluixa (Matxa típica)", 0.05), ("normal", 0.14), ("forta", 0.45)]:
        abans = mesura(parla(nivell))
        despres = mesura(normalitza_veu(parla(nivell)))
        files.append((nom, abans, despres))
        assert despres[1] <= VEU_TOSTRE + 1e-3, "never above -1 dBFS"
    # every level but the very quiet one lands on the same speech level (±1.5 dB): no jumps between sentences
    for nom, _, (rms, _) in files[1:]:
        assert abs(db(rms) - db(VEU_RMS_OBJECTIU)) < 1.5, nom
    # the very quiet one is lifted by the full bounded gain (+18 dB) and no more
    assert abs(db(files[0][2][0]) - db(files[0][1][0]) - 18) < 1.0
    with capsys.disabled():
        print("\n  veu Matxa              abans RMS/pic (dBFS)    després RMS/pic (dBFS)")
        for nom, (r0, p0), (r1, p1) in files:
            print(f"  {nom:22} {db(r0):6.1f} / {db(p0):5.1f}         {db(r1):6.1f} / {db(p1):5.1f}")


def test_silence_and_odd_input_are_left_alone():
    assert normalitza_veu(silence_wav()) == silence_wav()  # amplified silence would be hiss
    assert normalitza_veu(b"not a wav") == b"not a wav"
    assert normalitza_veu(b"RIFF....") == b"RIFF...."
    ja = parla(VEU_RMS_OBJECTIU)
    assert normalitza_veu(ja) == ja  # already at level: untouched, byte for byte


def test_a_stray_peak_does_not_keep_the_voice_quiet():
    abans = parla(0.05, pic_espuri=0.99)
    rms, pic = mesura(normalitza_veu(abans))
    assert db(rms) > db(mesura(abans)[0]) + 6
    assert pic <= VEU_TOSTRE + 1e-3


def test_format_is_preserved():
    with wave.open(io.BytesIO(normalitza_veu(parla(0.05, segons=0.5, rate=16000)))) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 16000, 8000)


def test_endpoint_serves_the_normalised_voice(monkeypatch):
    monkeypatch.setattr(ctx.models.tts, "synthesize", lambda text, accent="central", voice=None: parla(0.05))
    r = TestClient(app).post("/api/tts", json={"text": "Bon dia"})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert abs(db(mesura(r.content)[0]) - db(audio_conv.VEU_RMS_OBJECTIU)) < 1.5
