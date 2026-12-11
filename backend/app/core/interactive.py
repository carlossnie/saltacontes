"""Bound interactive model work without blocking FastAPI's event loop."""
import asyncio
import time
from contextvars import ContextVar

from .models.base import ModelError

deadline = ContextVar("interactive_deadline", default=None)


async def interactiu(seconds, fn, *args):
    # to_thread copies the deadline into the worker. Cancelling the await cannot
    # stop synchronous HTTP, so the transport also observes the remaining budget.
    token = deadline.set(time.monotonic() + seconds)
    try:
        return await asyncio.wait_for(asyncio.to_thread(fn, *args), timeout=seconds)
    except TimeoutError as e:
        raise ModelError("Temps d'espera esgotat") from e
    finally:
        deadline.reset(token)
