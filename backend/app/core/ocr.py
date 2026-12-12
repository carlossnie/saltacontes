"""Text in a photo, read on this machine with Tesseract (Catalan data), the image kept in memory only.

Not an AINA model: there is no AINA vision model deployed, so the team chose a local OCR for the phone's photo button
(docs/decisiones.md, 12 Dec). The image goes to the `tesseract` process through a pipe and its text comes back
through another; nothing is written to disk or logged. Without Tesseract installed, `disponible()` is False and the
endpoint answers 503 so the app asks the child to type or dictate instead.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from functools import lru_cache

MAX_IMATGE = 8 * 1024 * 1024
TEMPS_S = 20.0
# Images we hand to Tesseract: JPEG, PNG, WebP (the phone sends a cleaned JPEG). Checked by magic bytes, not by name.
_MAGIQUES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"RIFF")


class OcrError(Exception):
    """Tesseract is missing, failed or took too long."""


@lru_cache(maxsize=1)
def _binari() -> str | None:
    return os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")


@lru_cache(maxsize=1)
def llengues() -> str:
    """`cat` when its data is installed (else `eng`, still Latin letters); `+eng` helps with stray print."""
    exe = _binari()
    if not exe:
        return ""
    try:
        sortida = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    tenim = {line.strip() for line in sortida.splitlines()[1:]}
    triades = [l for l in ("cat", "spa", "eng") if l in tenim]
    return "+".join(triades[:2]) or "eng"


def disponible() -> bool:
    return bool(_binari() and llengues())


def es_imatge(data: bytes) -> bool:
    return data.startswith(_MAGIQUES[:2]) or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")


def llegeix(data: bytes) -> str:
    """The text Tesseract sees in the image (lines kept), or OcrError."""
    exe = _binari()
    if not exe or not llengues():
        raise OcrError("Tesseract no és instal·lat")
    # --psm 6: one block of text (a notebook page); stdin → stdout, so the photo never touches the disk
    cmd = [exe, "stdin", "stdout", "-l", llengues(), "--psm", "6", "--oem", "1"]
    try:
        p = subprocess.run(cmd, input=data, capture_output=True, timeout=TEMPS_S)
    except subprocess.TimeoutExpired as e:
        raise OcrError("temps esgotat") from e
    except OSError as e:
        raise OcrError("no s'ha pogut executar") from e
    if p.returncode != 0:
        raise OcrError("Tesseract ha fallat")
    return p.stdout.decode("utf-8", "replace")
