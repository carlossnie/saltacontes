"""Perfect-reading audit of the reader inventory: every eligible page, read exactly, must align with no amber miss.

Offline: production `alinea`/`segueix` with the page's own text as the mock transcript. Not recordings.
"""

import pytest

from app.domain import contes
from app.domain.alineacio import alinea, segueix
from app.domain.text import normalitza


def _inventory():
    rows = []
    for item in contes.llista_tots():
        tale = contes.conte(item["id"])
        if tale is None or not tale.get("pagines") or not tale.get("frases"):
            continue
        for n, page in enumerate(tale["pagines"], start=1):
            rows.append((tale["id"], n, page["text"], [tale["frases"][i]["text"] for i in page["frases"]]))
    return rows


INVENTORY = _inventory()
IDS = [f"{t}#P{n}" for t, n, _, _ in INVENTORY]


def _perfect(text):
    res = alinea(text, text)
    bad = [w["text"] for w in res["paraules"] if w["estat"] != "ok"]
    assert res["total"] > 0 and not bad, bad
    assert res["encerts"] == res["total"] and res["llegida"] and not res["assistida"]
    live = segueix(text, text)
    assert live["acabada"] and live["actual"] == live["total"]
    assert all(w["estat"] == "ok" for w in live["paraules"])


def test_inventory_is_not_empty():
    assert len({t for t, *_ in INVENTORY}) >= 9 and len(INVENTORY) >= 9


@pytest.mark.parametrize("tale,page,text,sentences", INVENTORY, ids=IDS)
def test_perfect_page_and_sentences(tale, page, text, sentences):
    _perfect(text)
    for sentence in sentences:
        _perfect(sentence)


def test_negative_control_omitted_content_word():
    text = "El gat negre menja peix fresc al jardí."
    heard = "El gat negre menja fresc al jardí."
    res = alinea(text, heard)
    assert {w["text"]: w["estat"] for w in res["paraules"]}["peix"] == "falta"
    assert res["encerts"] == res["total"] - 1
    live = segueix(text, heard)
    assert [w["estat"] for w in live["paraules"]].count("escolta") == 1


def test_negative_control_on_real_pages():
    checked = 0
    for _, _, text, _ in INVENTORY[::10]:
        words = [w for w in text.split() if normalitza(w)]
        idx = [i for i, w in enumerate(words) if len(normalitza(w)) >= 4 and normalitza(w) not in
               {normalitza(x) for j, x in enumerate(words) if j != i}]
        if len(words) < 4 or not idx:
            continue
        i = idx[0]
        res = alinea(text, " ".join(words[:i] + words[i + 1:]))
        assert res["paraules"][i]["estat"] == "falta", (text, words[i])
        checked += 1
    assert checked >= 5
