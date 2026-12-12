"""In-process token bucket for live-preview requests (`/api/llegir/segueix`, #218).

It protects the AINA gateway budget from many readers on **one server process** by dropping previews first (the
final `intent` never passes through here). It is local to one deployment: it knows nothing about other processes,
other teams' agents or the gateway's real counters, so it is NOT a team-wide guarantee. The client backoff
(`frontend/comu/micro.js`) is the real adaptive part.
"""

from __future__ import annotations

import os
import threading
import time


# A reader who asked for a preview in the last 15 s is reading now (VAD-gated previews only come while speaking).
ACTIU_S = 15.0


class PreviewLimiter:
    def __init__(self, per_min: float, burst: float, clock=time.monotonic):
        self.rate, self.burst, self.clock = per_min / 60.0, burst, clock
        self.tokens, self.t = burst, clock()
        self.lock = threading.Lock()
        self.vistos: dict[str, float] = {}  # reader -> last preview asked
        self.darrer: dict[str, float] = {}  # reader -> last preview let through

    def take(self, lector: str = "") -> float:
        """0.0 when a preview may go on, else the seconds to wait before the next token is available.

        `lector` (class + nickname) shares the budget fairly: with N readers active in the last `ACTIU_S` seconds each
        gets at most rate/N, so one fast reader cannot leave the rest of the class without live highlighting."""
        if self.rate <= 0:
            return 0.0  # disabled
        with self.lock:
            now = self.clock()
            if lector:
                self.vistos[lector] = now
                for k in [k for k, t in self.vistos.items() if now - t > ACTIU_S]:
                    del self.vistos[k]
                    self.darrer.pop(k, None)
                if len(self.vistos) > 1:  # alone, the bucket is the only limit
                    torn = len(self.vistos) / self.rate  # this reader's fair spacing, in seconds
                    if (espera := self.darrer.get(lector, -1e9) + torn - now) > 0:
                        return espera
            self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate)
            self.t = now
            if self.tokens >= 1:
                self.tokens -= 1
                if lector:
                    self.darrer[lector] = now
                return 0.0
            return (1 - self.tokens) / self.rate


def desde_entorn(asr=None) -> PreviewLimiter:
    """`LLEGIR_PREVIEWS_PER_MIN` (0 disables), burst 8. Unset: 40 for a real ASR (the team's gateway quota is 60
    requests/min for everything, docs/aina-models.md: previews keep 40 so final readings, the voice and hints still get
    through) and off for the mock ASR, which spends no quota."""
    per_defecte = "0" if getattr(asr, "name", "") == "mock" else "40"
    try:
        per_min = float(os.environ.get("LLEGIR_PREVIEWS_PER_MIN", per_defecte))
    except ValueError:
        per_min = float(per_defecte)
    return PreviewLimiter(per_min, burst=8)
