"""Several LLM answers at once, and a vote: steadier replies for children without making them wait longer.

A child's input is messy (spelling by ear, one-word answers, Whisper mishearing a small voice), and one sample of
ALIA at a time is sometimes wrong in a way a second sample is not. The gateway is generous, so a call here asks the
same question `n` times **in parallel** with slightly different temperatures, validates each answer, and:

- **vote** (`clau`): every valid answer votes for its key (e.g. `encert` true/false). As soon as one key has a
  majority (`n // 2 + 1`) the call returns, without waiting for the slowest sample. Otherwise it returns the most
  voted key when the others stop arriving (`desempat` breaks ties, then the lowest temperature).
- **merge** (`fusiona`): the caller combines all valid answers (e.g. a vote per sentence of a story).
- **race** (`n` samples, `clau=None`, no `fusiona`): the first valid answer wins (best for slow, free-form
  generation, where a vote makes no sense and the fastest good answer is what a child wants).

Speed bounds: the tail after the first valid answer is at most `ESPERA_MIN`..`ESPERA_MAX` seconds (half the time the
first one took), so a vote costs a fraction of a second more than a single call and never the slowest sample's time.
The interactive deadline (`core.interactive`) reaches every worker thread, so a stuck call still ends on time.

Load bounds (the AINA gateway allows ~60 requests/min and 20 concurrent per team): with many calls in flight, or too
many extra samples in the last minute, a call silently drops to a single sample. With `n == 1` (mock, tests,
`LLM_CONSENS=1`) this is exactly `ask`/`ask_json`: same prompt, same fallback (`None` → the caller's rule path).
Nothing of the child's text is logged.
"""

from __future__ import annotations

import contextvars
import logging
import os
import threading
import time
from collections import Counter, deque
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from typing import Any, Callable, Hashable, Optional

from .llm import _objecte, ask
from .models import LLM

log = logging.getLogger(__name__)

ESPERA_MIN, ESPERA_MAX = 0.6, 2.5  # seconds a vote waits for more samples once the first valid answer is in
MAX_EN_VOL = 12  # in-flight samples above which a new call uses one sample (gateway: 20 concurrent per team)
EXTRES_PER_MINUT = int(os.environ.get("LLM_CONSENS_EXTRES_MIN", "24"))  # extra samples/min (gateway: ~60 req/min)
_POOL = ThreadPoolExecutor(max_workers=MAX_EN_VOL + 4, thread_name_prefix="consens")
_lock = threading.Lock()
_en_vol = 0
_extres: deque[float] = deque()


def mostres(llm: LLM, n: Optional[int] = None) -> int:
    """How many samples this call may use: the model's `consens` (set from `LLM_CONSENS` for real models, 1 for mock
    and tests), lowered to 1 when the gateway is busy or the extra-sample budget of the last minute is spent."""
    n = max(1, int(n if n is not None else getattr(llm, "consens", 1) or 1))
    if n == 1:
        return 1
    with _lock:
        ara = time.monotonic()
        while _extres and ara - _extres[0] > 60:
            _extres.popleft()
        if _en_vol + n > MAX_EN_VOL or len(_extres) + n - 1 > EXTRES_PER_MINUT:
            return 1
        _extres.extend([ara] * (n - 1))
    return n


def temperatures(base: float, n: int) -> list[float]:
    """The first sample at the caller's temperature, the others a little warmer for diversity (≤ 0.9)."""
    return [round(min(0.9, base + 0.25 * i), 2) for i in range(n)]


def _crida(llm, task, user, max_tokens, temperatura):
    global _en_vol
    with _lock:
        _en_vol += 1
    try:
        return ask(llm, task, user, max_tokens=max_tokens, temperature=temperatura)
    finally:
        with _lock:
            _en_vol -= 1


def consens(llm: LLM, task: str, user: str, *, analitza: Callable[[str], Any],
            clau: Optional[Callable[[Any], Hashable]] = None,
            fusiona: Optional[Callable[[list[Any]], Any]] = None,
            desempat: Optional[Callable[[Hashable], float]] = None,
            n: Optional[int] = None, max_tokens: int = 256, temperatura: float = 0.1) -> Any:
    """Ask `n` samples in parallel; `analitza(text)` turns one reply into a valid answer or None (invalid answers
    never vote). Returns the voted, merged or first valid answer, or None when no sample was valid."""
    n = mostres(llm, n)
    if n == 1:
        text = ask(llm, task, user, max_tokens=max_tokens, temperature=temperatura)
        res = analitza(text) if text else None
        return fusiona([res]) if fusiona and res is not None else res

    inici = time.monotonic()
    futurs: dict[Future, int] = {}
    for i, t in enumerate(temperatures(temperatura, n)):
        ctx = contextvars.copy_context()  # the interactive deadline reaches the worker (one copy per thread)
        futurs[_POOL.submit(ctx.run, _crida, llm, task, user, max_tokens, t)] = i
    valides: list[tuple[int, Any]] = []
    vots: Counter = Counter()
    quorum = n // 2 + 1
    pendents, limit = set(futurs), None
    while pendents:
        resta = None if limit is None else max(0.0, limit - time.monotonic())
        fets, pendents = wait(pendents, timeout=resta, return_when=FIRST_COMPLETED)
        if not fets:
            break  # the tail ran out: decide with what we have
        for f in fets:
            try:
                text = f.result()
                res = analitza(text) if text else None
            except Exception as e:  # noqa: BLE001 - one odd sample must not sink the others
                log.info("consens %s: sample failed (%s)", task, type(e).__name__)
                res = None
            if res is None:
                continue
            valides.append((futurs[f], res))
            if limit is None:
                primer = time.monotonic() - inici
                limit = time.monotonic() + min(ESPERA_MAX, max(ESPERA_MIN, primer / 2))
            if clau is not None:
                vots[clau(res)] += 1
        if clau is not None and vots and vots.most_common(1)[0][1] >= quorum:
            break
        if clau is None and fusiona is None and valides:
            break  # race: the first valid answer wins
    if not valides:
        log.info("consens %s: no valid sample of %d (%.2fs)", task, n, time.monotonic() - inici)
        return None
    log.info("consens %s: %d/%d valid, votes %s, %.2fs", task, len(valides), n,
             sorted(vots.values(), reverse=True) if vots else "-", time.monotonic() - inici)
    if fusiona is not None:
        return fusiona([r for _, r in sorted(valides, key=lambda x: x[0])])
    if clau is None:
        return valides[0][1]
    guanya = max(vots, key=lambda k: (vots[k], desempat(k) if desempat else 0.0,
                                      -min(i for i, r in valides if clau(r) == k)))
    return min((x for x in valides if clau(x[1]) == guanya), key=lambda x: x[0])[1]


def ask_json_consens(llm: LLM, task: str, user: str, *, required: tuple[str, ...] = (),
                     valid: Optional[Callable[[dict], bool]] = None, **kw) -> Optional[dict]:
    """`ask_json` with consensus: each reply must parse to a JSON object with the `required` keys and pass `valid`
    before it votes. Same contract as `ask_json`: None → the caller takes its rule path."""
    def analitza(text: str) -> Optional[dict]:
        data = _objecte(text)
        if not isinstance(data, dict) or any(k not in data for k in required):
            return None
        try:
            return data if valid is None or valid(data) else None
        except Exception:  # noqa: BLE001 - a validator surprised by odd JSON means "not valid"
            return None
    return consens(llm, task, user, analitza=analitza, **kw)
