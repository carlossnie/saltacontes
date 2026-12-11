"""Shared objects every feature receives: settings and models."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from .config import Settings, get_settings
from .models import Models, build_models


@dataclass
class Context:
    settings: Settings
    models: Models


@lru_cache(maxsize=1)
def get_context() -> Context:
    settings = get_settings()
    return Context(settings=settings, models=build_models(settings))
