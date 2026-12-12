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


class PreviewLimiter:
    def __init__(self, per_min: float, burst: float, clock=time.monotonic):
        self.rate, self.burst, self.clock = per_min / 60.0, burst, clock
        self.tokens, self.t = burst, clock()
        self.lock = threading.Lock()

    def take(self) -> float:
        """0.0 when a preview may go on, else the seconds to wait before the next token is available."""
        if self.rate <= 0:
            return 0.0  # disabled
        with self.lock:
            now = self.clock()
            self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate)
            self.t = now
            if self.tokens >= 1:
                self.tokens -= 1
                return 0.0
            return (1 - self.tokens) / self.rate


def desde_entorn() -> PreviewLimiter:
    """`LLEGIR_PREVIEWS_PER_MIN` (default 90 = one reader at 1500 ms is ~40; 0 disables), burst 8."""
    try:
        per_min = float(os.environ.get("LLEGIR_PREVIEWS_PER_MIN", "90"))
    except ValueError:
        per_min = 90.0
    return PreviewLimiter(per_min, burst=8)
