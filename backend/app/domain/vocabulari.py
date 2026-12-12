"""Game vocabulary (#203): `data/vocabulari.json`, everyday words with an emoji and pinned translations."""
from __future__ import annotations

import json
from functools import lru_cache

from ..core.config import DATA_DIR


@lru_cache(maxsize=1)
def paraules() -> tuple[dict, ...]:
    d = json.loads((DATA_DIR / "vocabulari.json").read_text(encoding="utf-8"))
    return tuple(d["paraules"])


def traduccio(paraula: dict, llengua: str) -> str | None:
    return paraula["traduccions"].get(llengua)
