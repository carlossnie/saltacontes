"""#420: Llegir endpoints and voice levelling never answer 500 on bad audio, bad parameters or overlapping calls."""
import asyncio
import io
import random
import struct
import wave

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core import audio_conv
from app.core.audio_conv import normalitza_veu
from app.core.models import ModelBusy, ModelError
from app.domain.progres import PROGRES
from app.main import app

client = TestClient(app)
C = "drac-petit"
VOICE = ("/api/llegir/intent", "/api/llegir/segueix")


def _wav(ch=1, sw=2, fr=16000, data=b"\x00\x10" * 2000) -> bytes:
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(sw)
        w.setframerate(fr)
        w.writeframes(data)
    return b.getvalue()


GOOD = _wav()


def _bad_rate(wav: bytes) -> bytes:
    b = bytearray(wav)
    b[24:28] = b"\0\0\0\0"
    return bytes(b)


AUDIOS = {
    "truncated": GOOD[:30],
    "header-only": GOOD[:44],
    "corrupt": bytes(random.Random(1).randrange(256) for _ in range(800)),
    "8-bit": _wav(sw=1, data=b"\x80" * 400),
    "24-bit": _wav(sw=3, data=b"\x00" * 600),
    "rate-0": _bad_rate(GOOD),
    "not-audio": b"<html>hola</html>",
}


@pytest.fixture
def no_disk_writes(monkeypatch):
    """Fail the test if anything opens a file for writing while a request runs (audio is never stored)."""
    import builtins
    real = builtins.open

    def guarded(file, mode="r", *a, **kw):
        if any(m in mode for m in "wax+"):
            raise AssertionError(f"wrote to disk: {file}")
        return real(file, mode, *a, **kw)

    monkeypatch.setattr(builtins, "open", guarded)


# ---- audio uploads ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("path", VOICE)
@pytest.mark.parametrize("kind", list(AUDIOS))
def test_odd_audio_never_500(path, kind, no_disk_writes):
    r = client.post(path, data={"conte": C, "frase": "0", "alumne": "h-odd", "classe": "H420"},
                    files={"audio": ("a.wav", AUDIOS[kind], "audio/wav")})
    assert r.status_code < 500 or r.status_code == 503 and "error" in r.json()


@pytest.mark.parametrize("path", VOICE)
def test_empty_audio_is_400(path):
    r = client.post(path, data={"conte": C, "frase": "0"}, files={"audio": ("a.webm", b"", "audio/webm")})
    assert r.status_code == 400


@pytest.mark.parametrize("path", VOICE)
def test_oversized_audio_is_413(path, monkeypatch):
    import app.core.api as api
    monkeypatch.setattr(api, "MAX_AUDIO", 1000)
    r = client.post(path, data={"conte": C, "frase": "0"}, files={"audio": ("a.webm", b"x" * 1001, "audio/webm")})
    assert r.status_code == 413


@pytest.mark.parametrize("path", VOICE + ("/api/llegir/practica",))
@pytest.mark.parametrize("exc", [ValueError("decoder"), RuntimeError("boom"), ModelError("down")])
def test_asr_crash_is_a_clean_503(path, exc, monkeypatch):
    monkeypatch.setattr("app.features.llegir.transcriu_async", lambda *a, **kw: _raise_async(exc))
    r = client.post(path, data={"conte": C, "frase": "0", "paraula_idx": "0"},
                    files={"audio": ("a.webm", b"webm", "audio/webm")})
    assert r.status_code == 503 and "error" in r.json()


async def _raise_async(exc):
    raise exc


def test_busy_asr_backs_off_on_preview_and_is_unavailable_on_final(monkeypatch):
    monkeypatch.setattr("app.features.llegir.transcriu_async",
                        lambda *a, **kw: _raise_async(ModelBusy("busy", status=429, retry_after=4)))
    files = {"audio": ("a.webm", b"webm", "audio/webm")}
    r = client.post("/api/llegir/segueix", data={"conte": C, "frase": "0"}, files=files)
    assert r.status_code == 429 and r.json()["ocupat"] and r.headers["Retry-After"] == "4"
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0"}, files=files)
    assert r.status_code == 503 and "ocupat" not in r.json()


# ---- normalitza_veu ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", list(AUDIOS) + ["empty"])
def test_normalitza_veu_returns_odd_input_unchanged(kind):
    data = AUDIOS.get(kind, b"")
    assert normalitza_veu(data) == data


def test_normalitza_veu_zero_length_pcm_and_silence():
    for wav in (_wav(data=b""), _wav(data=b"\x00\x00" * 4000)):
        assert normalitza_veu(wav) == wav


def test_normalitza_veu_extreme_peaks_stay_under_the_ceiling():
    out = normalitza_veu(_wav(data=struct.pack("<h", -32768) * 8000))
    with wave.open(io.BytesIO(out)) as w:
        raw = w.readframes(w.getnframes())
    s = struct.unpack(f"<{len(raw) // 2}h", raw)
    assert max(abs(x) for x in s) <= audio_conv.VEU_TOSTRE * 32767 + 1


def test_normalitza_veu_survives_header_fuzzing():
    rnd = random.Random(420)
    for _ in range(1500):
        b = bytearray(GOOD)
        for _ in range(3):
            b[rnd.randrange(60)] = rnd.randrange(256)
        assert isinstance(normalitza_veu(bytes(b)), bytes)


# ---- parameters -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("conte", ["no-existeix", "../../etc/passwd", "a" * 5000, " ", "drac petit"])
def test_unknown_or_malformed_tale_is_404(conte):
    for path in VOICE + ("/api/llegir/practica",):
        r = client.post(path, data={"conte": conte, "frase": "0", "paraula_idx": "0", "text": "hola"})
        assert r.status_code == 404, path
    r = client.post("/api/llegir/pista", json={"conte": conte, "frase": 0, "text": "drac", "llengua": "es"})
    assert r.status_code == 404


@pytest.mark.parametrize("frase", ["-1", "9999", str(10 ** 30)])
def test_out_of_range_sentence_is_404(frase):
    for path in VOICE + ("/api/llegir/practica",):
        r = client.post(path, data={"conte": C, "frase": frase, "paraula_idx": "0", "text": "hola"})
        assert r.status_code == 404, path


@pytest.mark.parametrize("frase", ["abc", "1.5", ""])
def test_non_numeric_sentence_is_422(frase):
    for path in VOICE:
        assert client.post(path, data={"conte": C, "frase": frase, "text": "hola"}).status_code == 422


@pytest.mark.parametrize("idx", ["-1", "999"])
def test_bad_word_index_is_400(idx):
    r = client.post("/api/llegir/practica", data={"conte": C, "frase": "0", "paraula_idx": idx, "text": "hola"})
    assert r.status_code == 400


def test_negative_duration_counts_the_reading_without_speed():
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0", "text": "x", "durada_ms": "-5000",
                                                "alumne": "h-dur", "classe": "H420"})
    assert r.status_code == 200 and r.json()["ppm"] is None


def test_unknown_language_and_accent_are_400():
    assert client.post("/api/llegir/pista", json={"conte": C, "frase": 1, "text": "trist",
                                                  "llengua": "klingon"}).status_code == 400
    assert client.post("/api/llegir/perfil", json={"llengua": "xx"}).status_code == 400
    assert client.post("/api/llegir/perfil", json={"accent": "marcià"}).status_code == 400


def test_control_characters_and_huge_fields_are_rejected_before_the_feature():
    """core.security already answers 422 for control characters, markup and oversized fields."""
    assert client.post("/api/llegir/intent", data={"conte": "drac-petit\x00", "frase": "0", "text": "x"}).status_code == 422
    r = client.post("/api/llegir/pista", json={"conte": C, "frase": 1, "text": "trist " * 5000, "llengua": "es"})
    assert r.status_code == 422
    r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0", "text": "x", "alumne": "x" * 500})
    assert r.status_code == 422


def test_long_hint_text_is_bounded():
    r = client.post("/api/llegir/pista", json={"conte": C, "frase": 1, "text": "trist " * 1000, "llengua": "es"})
    assert r.status_code == 400


def test_malformed_pupil_names_are_normalized():
    weird = [("  ", "  "), ("x" * 120, "y" * 120), ("\t\nh-nom\n", " h420b "), ("anonim", "")]
    for alumne, classe in weird:
        r = client.post("/api/llegir/intent", data={"conte": C, "frase": "0", "text": "x", "alumne": alumne,
                                                    "classe": classe})
        assert r.status_code == 200
        r = client.post("/api/llegir/segueix", data={"conte": C, "frase": "0", "alumne": alumne, "classe": classe},
                        files={"audio": ("a.webm", b"webm", "audio/webm")})
        assert r.status_code in (200, 429)
        assert client.get("/api/llegir/biblioteca", params={"alumne": alumne, "classe": classe}).status_code == 200
        r = client.post("/api/llegir/perfil", json={"llengua": "es", "alumne": alumne, "classe": classe})
        assert r.status_code == 200
    assert PROGRES.busca("H420B", "h-nom") is not None
    assert all(len(k[0]) <= 20 and len(k[1]) <= 40 for k in list(PROGRES._d))


# ---- concurrency ------------------------------------------------------------------------------------------------

def test_concurrent_previews_finals_and_hints_keep_progress_consistent():
    alumne, classe, n = "h-conc", "H420C", 40
    files = {"audio": ("a.wav", GOOD, "audio/wav")}

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as ac:
            def final(i):
                return ac.post("/api/llegir/intent", data={"conte": C, "frase": str(i % 3), "alumne": alumne,
                                                           "classe": classe, "durada_ms": "4000"}, files=files)

            def preview(i):
                return ac.post("/api/llegir/segueix", data={"conte": C, "frase": str(i % 3), "alumne": alumne,
                                                            "classe": classe}, files=files)

            def hint(_):
                return ac.post("/api/llegir/pista", json={"conte": C, "frase": 1, "text": "trist", "llengua": "es",
                                                          "alumne": alumne, "classe": classe})

            calls = [f(i) for i in range(n) for f in (final, preview, hint)]
            return await asyncio.gather(*calls)

    rs = asyncio.run(run())
    assert all(r.status_code in (200, 429) for r in rs), {r.status_code for r in rs}
    a = PROGRES.busca(classe, alumne)
    assert len(a.lectures) == n
    assert a.pistes[C] == n
    assert {(C, i) for i in range(3)} <= a.intents
