"""Latency budgets and cache-isolation regression tests for backend hot paths (#335)."""

from __future__ import annotations

import statistics
import time

from fastapi.testclient import TestClient

from app.domain import alineacio, cataleg, contes
from app.main import app


def _median_ms(fn, n: int = 10, warmup: int = 2) -> float:
    for _ in range(warmup):
        fn()
    samples = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(samples)


# --- Cache isolation / immutability tests ---


def test_contes_llista_and_llista_tots_isolated_from_mutation():
    cur1 = contes.llista()
    orig_cur_len = len(cur1)
    orig_cur_title = cur1[0]["titol"]
    orig_cur_generes = list(cur1[0]["generes"])

    cur1[0]["titol"] = "MUTATED"
    cur1[0]["generes"].append("MUTATED")
    cur1.pop()

    cur2 = contes.llista()
    assert len(cur2) == orig_cur_len
    assert cur2[0]["titol"] == orig_cur_title
    assert cur2[0]["generes"] == orig_cur_generes

    all1 = contes.llista_tots()
    orig_all_len = len(all1)
    corpus_idx = next(i for i, c in enumerate(all1) if not c["destacat"])
    orig_corp_title = all1[corpus_idx]["titol"]
    orig_corp_generes = list(all1[corpus_idx]["generes"])

    all1[corpus_idx]["titol"] = "MUTATED"
    all1[corpus_idx]["generes"].append("MUTATED")
    all1.clear()

    all2 = contes.llista_tots()
    assert len(all2) == orig_all_len
    assert all2[corpus_idx]["titol"] == orig_corp_title
    assert all2[corpus_idx]["generes"] == orig_corp_generes


def test_contes_conte_isolated_from_mutation_curated_and_corpus():
    library = contes.llista_tots()
    corpus_id = next(c["id"] for c in library if not c["destacat"])

    for cid in ("drac-petit", corpus_id):
        c1 = contes.conte(cid)
        assert c1 is not None
        orig_title = c1["titol"]
        orig_first_text = c1["frases"][0]["text"]
        esc_idx = next((i for i, f in enumerate(c1["frases"]) if isinstance(f.get("escena"), dict)), None)
        orig_lloc = c1["frases"][esc_idx]["escena"].get("lloc") if esc_idx is not None else None
        orig_n_pages = len(c1["pagines"])

        # Aggressively mutate top-level and nested structures
        c1["titol"] = "MUTATED"
        c1["frases"][0]["text"] = "MUTATED"
        if esc_idx is not None:
            c1["frases"][esc_idx]["escena"]["lloc"] = "MUTATED"
        c1["pagines"].clear()
        c1["glossari"]["__mutated__"] = {"es": "x"}

        c2 = contes.conte(cid)
        assert c2 is not None
        assert c2["titol"] == orig_title
        assert c2["frases"][0]["text"] == orig_first_text
        if esc_idx is not None:
            assert c2["frases"][esc_idx]["escena"].get("lloc") == orig_lloc
        assert len(c2["pagines"]) == orig_n_pages
        assert "__mutated__" not in c2["glossari"]


def test_cataleg_ids_and_resum_isolated_from_mutation():
    p1 = cataleg.ids("personatges")
    orig = set(p1)
    p1.add("__mutated__")
    p1.discard(next(iter(orig)))

    p2 = cataleg.ids("personatges")
    assert p2 == orig
    assert "__mutated__" not in p2

    r1 = cataleg.resum()
    r2 = cataleg.resum()
    assert r1 == r2
    assert "personatges:" in r1


# --- Generous CI-safe latency budgets ---


def test_domain_hot_path_latency_budgets():
    library = contes.llista_tots()
    assert len(library) >= 200
    long_id = max((c for c in library if not c["destacat"]), key=lambda c: c["paraules"])["id"]
    long_tale = contes.conte(long_id)
    assert long_tale is not None
    long_sent = max((f["text"] for f in long_tale["frases"]), key=len)
    words = long_sent.split()
    half_sent = " ".join(words[: len(words) // 2])

    assert _median_ms(contes.llista_tots) < 25.0
    assert _median_ms(lambda: contes.conte("drac-petit")) < 20.0
    assert _median_ms(lambda: contes.conte(long_id)) < 50.0
    assert _median_ms(lambda: alineacio.segueix(long_sent, long_sent)) < 50.0
    assert _median_ms(lambda: alineacio.segueix(long_sent, half_sent)) < 50.0
    assert _median_ms(lambda: alineacio.alinea(long_sent, half_sent)) < 50.0


def test_http_demo_endpoint_latency_budgets():
    client = TestClient(app)
    library = contes.llista_tots()
    long_id = max((c for c in library if not c["destacat"]), key=lambda c: c["paraules"])["id"]
    long_tale = contes.conte(long_id)
    assert long_tale is not None
    long_idx = max(range(len(long_tale["frases"])), key=lambda i: len(long_tale["frases"][i]["text"]))
    long_sent = long_tale["frases"][long_idx]["text"]

    def _ok(resp):
        assert resp.status_code == 200
        return resp

    assert _median_ms(lambda: _ok(client.get("/api/llegir/contes")), n=8) < 250.0
    assert _median_ms(lambda: _ok(client.get("/api/llegir/contes/drac-petit")), n=8) < 100.0
    assert _median_ms(
        lambda: _ok(client.post("/api/llegir/segueix", data={"conte": "drac-petit", "frase": "0", "text": "Hi havia una vegada"})),
        n=8,
    ) < 100.0
    assert _median_ms(
        lambda: _ok(client.post("/api/llegir/segueix", data={"conte": long_id, "frase": str(long_idx), "text": long_sent})),
        n=8,
    ) < 150.0
    assert _median_ms(
        lambda: _ok(client.post("/api/escriure/escenes", json={"text": "Un drac petit vola al cel. Una princesa camina pel bosc. El gat dorm."})),
        n=8,
    ) < 150.0
