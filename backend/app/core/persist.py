"""Optional demo persistence (idea-agnostic): a few named parts saved to one JSON file, so a demo server keeps the
teacher's data across restarts. Off by default (`PERSIST=1` turns it on).

Each part registers a pair `(instantania, restaura)`: a function returning plain JSON-able data and one that takes it
back. Writes are atomic (temp file + `os.replace`); a missing or corrupt file means "start empty", never a crash.
Callers must only register data that is safe on disk: never tokens or sessions, never a child's audio or text.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path
from typing import Any, Callable

log = logging.getLogger("persist")


def escriu_atomic(path: Path, dades: Any) -> bytes:
    """Write `dades` as JSON through a temp file in the same folder, then swap it in; returns the bytes written."""
    cos = json.dumps(dades, ensure_ascii=False, sort_keys=True).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "wb") as f:
            f.write(cos)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    return cos


def llegeix(path: Path) -> dict:
    """The saved dict, or `{}` (with a warning) when the file is missing, unreadable or not a JSON object."""
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        log.warning("Persisted state %s ignored (%s): starting empty", path.name, type(e).__name__)
        return {}
    if not isinstance(d, dict):
        log.warning("Persisted state %s ignored (not an object): starting empty", path.name)
        return {}
    return d


class Persistencia:
    def __init__(self, path: Path, interval: float = 15.0) -> None:
        self.path = Path(path)
        self.interval = interval
        self.parts: dict[str, tuple[Callable[[], Any], Callable[[Any], None]]] = {}
        self._darrer: bytes = b""
        self._aturat = threading.Event()
        self._fil: threading.Thread | None = None
        self._lock = threading.Lock()

    def registra(self, nom: str, instantania: Callable[[], Any], restaura: Callable[[Any], None]) -> None:
        self.parts[nom] = (instantania, restaura)

    def carrega(self) -> None:
        dades = llegeix(self.path)
        for nom, (_, restaura) in self.parts.items():
            if nom in dades:
                try:
                    restaura(dades[nom])
                except Exception as e:  # a bad part must not stop the server nor the other parts
                    log.warning("Persisted part %r ignored (%s): starting empty", nom, type(e).__name__)

    def _instantania(self) -> dict:
        out = {}
        for nom, (f, _) in self.parts.items():
            for _ in range(3):  # another thread may change a dict while it is copied: just try again
                try:
                    out[nom] = f()
                    break
                except RuntimeError:
                    continue
        return out

    def desa(self, forca: bool = False) -> bool:
        """Save if anything changed since the last save; returns True when a file was written."""
        with self._lock:
            try:
                cos = json.dumps(self._instantania(), ensure_ascii=False, sort_keys=True).encode("utf-8")
                if cos == self._darrer and not forca:
                    return False
                self._darrer = escriu_atomic(self.path, json.loads(cos))
                return True
            except Exception as e:  # disk full, read-only folder…: keep serving
                log.warning("Could not save the demo state (%s)", type(e).__name__)
                return False

    def inicia(self) -> None:
        """Remember what is on disk now and save every `interval` seconds while something changes."""
        if self._fil is not None:
            return
        self.desa()
        self._aturat.clear()

        def bucle() -> None:
            while not self._aturat.wait(self.interval):
                self.desa()

        self._fil = threading.Thread(target=bucle, name="persist", daemon=True)
        self._fil.start()

    def atura(self) -> None:
        self._aturat.set()
        self.desa()
        self._fil = None


ACTUAL: Persistencia | None = None  # the one instance of this server, set by `activa` (None = persistence off)


def activa(path: Path, interval: float = 15.0) -> Persistencia:
    global ACTUAL
    ACTUAL = Persistencia(path, interval)
    return ACTUAL
