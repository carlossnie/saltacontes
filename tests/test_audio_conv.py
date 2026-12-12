"""T021: webm refused by the ASR -> remux to ogg and retry once."""

import shutil
import subprocess

import pytest

from backend.app.core import audio_conv
from backend.app.core.models import ModelError


class FakeASR:
    def __init__(self, refuse_webm=True):
        self.calls, self.refuse_webm = [], refuse_webm

    def transcribe(self, data, ctype):
        self.calls.append(ctype)
        if self.refuse_webm and "webm" in ctype:
            raise ModelError("HTTP 400")
        return "hola"


def test_retry_as_ogg(monkeypatch):
    monkeypatch.setattr(audio_conv, "webm_a_ogg", lambda d: b"ogg")
    a = FakeASR()
    assert audio_conv.transcriu(a, b"x", "audio/webm;codecs=opus") == "hola"
    assert a.calls == ["audio/webm;codecs=opus", "audio/ogg"]
    # Second webm call on the same ASR remuxes directly without a wasted webm round-trip.
    assert audio_conv.transcriu(a, b"y", "audio/webm;codecs=opus") == "hola"
    assert a.calls == ["audio/webm;codecs=opus", "audio/ogg", "audio/ogg"]


def test_no_retry_when_accepted_or_not_webm(monkeypatch):
    a = FakeASR(refuse_webm=False)
    audio_conv.transcriu(a, b"x", "audio/webm")
    assert a.calls == ["audio/webm"]


def test_other_type_error_propagates():
    class Bad:
        def transcribe(self, d, c):
            raise ModelError("boom")

    with pytest.raises(ModelError):
        audio_conv.transcriu(Bad(), b"x", "audio/mpeg")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")
def test_real_remux(tmp_path):
    src = tmp_path / "a.webm"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=1", "-c:a", "libopus", str(src)],
                       capture_output=True)
    if r.returncode != 0:
        pytest.skip("no libopus encoder")
    out = audio_conv.webm_a_ogg(src.read_bytes())
    assert out[:4] == b"OggS"


def test_iphone_mp4_refused_is_decoded_to_wav(monkeypatch):
    """iPhone Safari records audio/mp4 (AAC): when the ASR refuses it, decode to WAV in memory and retry once."""
    monkeypatch.setattr(audio_conv, "a_wav", lambda d: b"RIFFwav")

    class RefuseMp4:
        calls: list = []

        def transcribe(self, data, ctype):
            self.calls.append((data, ctype))
            if "mp4" in ctype:
                raise ModelError("HTTP 415")
            return "hola"

    a = RefuseMp4()
    assert audio_conv.transcriu(a, b"m4a", "audio/mp4") == "hola"
    assert a.calls == [(b"m4a", "audio/mp4"), (b"RIFFwav", "audio/wav")]


def test_native_formats_are_never_converted(monkeypatch):
    monkeypatch.setattr(audio_conv, "a_wav", lambda d: pytest.fail("a native format must not be converted"))

    class Refuse:
        def transcribe(self, data, ctype):
            raise ModelError("HTTP 400")

    for ct in ("audio/wav", "audio/mpeg", "audio/ogg;codecs=opus"):
        with pytest.raises(ModelError):
            audio_conv.transcriu(Refuse(), b"x", ct)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")
def test_real_mp4_to_wav(tmp_path):
    src = tmp_path / "a.mp4"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=1", "-c:a", "aac",
                        "-movflags", "frag_keyframe+empty_moov", str(src)], capture_output=True)
    if r.returncode != 0:
        pytest.skip("no aac encoder")
    out = audio_conv.a_wav(src.read_bytes())
    assert out[:4] == b"RIFF"
