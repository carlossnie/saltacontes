"""Partial guided-reading audit of the reader inventory (offline, mock, no audio).

For every sentence of every tale, a child who has correctly said only the first k words must see the cursor
(`segueix`, the live preview) stay inside what was said: recognised words lie in the spoken prefix and the next
target never skips ahead. Timing is covered by #135; complete texts by test_library_alignment.py.
"""

import pytest

from app.domain import contes
from app.domain.alineacio import segueix
from app.domain.text import normalitza


def _inventory():
    rows, seen = [], set()
    for item in contes.llista_tots():
        tale = contes.conte(item["id"])
        if tale is None or not tale.get("pagines") or not tale.get("frases"):
            continue
        for n, page in enumerate(tale["pagines"], start=1):
            for i in page["frases"]:
                text = tale["frases"][i]["text"]
                if (tale["id"], text) not in seen:
                    seen.add((tale["id"], text))
                    rows.append((tale["id"], n, text))
    return rows


INVENTORY = _inventory()


def _sample(rows):
    """Bounded runtime: every 4th sentence of each tale plus its first and last, so every level is covered."""
    by_tale = {}
    for row in rows:
        by_tale.setdefault(row[0], []).append(row)
    return [r for rs in by_tale.values() for j, r in enumerate(rs) if j % 4 == 0 or j == len(rs) - 1]


SAMPLE = _sample(INVENTORY)
IDS = [f"{t}#P{n}-{j}" for j, (t, n, _) in enumerate(SAMPLE)]


def _prefix_lengths(total):
    """Short and intermediate spoken prefixes, deterministic and distinct (never the whole sentence)."""
    return sorted({k for k in (1, 2, 3, total // 2, total - 1) if 0 < k < total})


def test_inventory_is_not_empty():
    assert len({t for t, *_ in INVENTORY}) >= 9 and len(INVENTORY) >= 20


@pytest.mark.parametrize("tale,page,text", SAMPLE, ids=IDS)
def test_exact_prefixes_do_not_jump_ahead(tale, page, text):
    words = [w for w in text.split() if normalitza(w)]
    for k in _prefix_lengths(len(words)):
        said = " ".join(words[:k])
        where = f"{tale}#P{page} prefix[{k}/{len(words)}]={said!r}"
        res = segueix(text, said)
        states = [w["estat"] for w in res["paraules"]]
        assert res["total"] == len(words), where
        assert res["actual"] <= k, f"next target skipped ahead: actual={res['actual']} {where}"
        assert not res["acabada"], f"marked finished: {where}"
        late = [i for i, s in enumerate(states) if s in ("ok", "aprox", "escolta") and i >= k]
        assert not late, f"recognised beyond the prefix at {late}: {where}"
