#!/usr/bin/env python3
"""Repeatable offline benchmark for Saltacontes backend cold-start and hot-path latency.

Measures cold-start library/catalogue loading and p50/p95 latencies for:
- Library listing (`GET /api/llegir/contes` and `contes.llista_tots()`)
- Single-tale fetch (`GET /api/llegir/contes/{id}` across curated, short corpus, and long corpus tales)
- Live reading alignment (`POST /api/llegir/segueix` and `alineacio.segueix`/`alinea`)
- Rule-based scene parsing (`POST /api/escriure/escenes` on mock LLM fallback)

Always runs strictly offline (`DOTENV=0`, mock models). Usage:
    python scripts/bench_backend.py [--iterations 30] [--json]
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

# Force offline mock mode before importing app modules.
os.environ["DOTENV"] = "0"
for _var in ("ASR_PROVIDER", "LLM_PROVIDER", "MT_PROVIDER", "TTS_PROVIDER", "CATDECIDE_PROVIDER"):
    os.environ[_var] = "mock"

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(len(sorted_vals) * pct))
    return sorted_vals[idx]


def _measure(fn: Callable[[], Any], iterations: int, warmup: int = 2) -> dict[str, float]:
    for _ in range(warmup):
        res = fn()
        if hasattr(res, "status_code"):
            assert res.status_code == 200, f"Unexpected HTTP {res.status_code}"
    samples: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        res = fn()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if hasattr(res, "status_code"):
            assert res.status_code == 200, f"Unexpected HTTP {res.status_code}"
        samples.append(elapsed_ms)
    samples.sort()
    return {
        "p50_ms": round(_percentile(samples, 0.50), 3),
        "p95_ms": round(_percentile(samples, 0.95), 3),
        "max_ms": round(samples[-1], 3),
        "n": iterations,
    }


def run_benchmark(iterations: int = 30) -> dict[str, Any]:
    logging.disable(logging.CRITICAL)

    # 1. Cold-start measurement (fresh import + catalogue + curated + corpus + listing)
    cold: dict[str, float] = {}
    t_start = time.perf_counter()

    from fastapi.testclient import TestClient
    from app.domain import alineacio, cataleg, contes, corpus
    from app.main import app

    t_import = time.perf_counter()
    cold["import_app_ms"] = round((t_import - t_start) * 1000.0, 2)

    cataleg.cataleg()
    cataleg.formes()
    t_cat = time.perf_counter()
    cold["cataleg_load_ms"] = round((t_cat - t_import) * 1000.0, 2)

    contes._tots()
    t_cur = time.perf_counter()
    cold["curated_tales_ms"] = round((t_cur - t_cat) * 1000.0, 2)

    corpus._dades()
    t_corp = time.perf_counter()
    cold["corpus_load_ms"] = round((t_corp - t_cur) * 1000.0, 2)

    library = contes.llista_tots()
    t_list = time.perf_counter()
    cold["llista_tots_cold_ms"] = round((t_list - t_corp) * 1000.0, 2)
    cold["total_cold_start_ms"] = round((t_list - t_start) * 1000.0, 2)

    # Select representative tales
    curated_id = "drac-petit"
    corpus_short_id = next(c["id"] for c in library if not c["destacat"] and c["frases"] <= 15)
    corpus_long_id = max((c for c in library if not c["destacat"]), key=lambda c: c["paraules"])["id"]

    client = TestClient(app)

    # Measure first-time corpus hydration of the longest tale
    t_hyd = time.perf_counter()
    r_long = client.get(f"/api/llegir/contes/{corpus_long_id}")
    assert r_long.status_code == 200
    cold["cold_hydrate_longest_corpus_ms"] = round((time.perf_counter() - t_hyd) * 1000.0, 2)

    # Prepare representative sentences for alignment
    curated_tale = contes.conte(curated_id)
    assert curated_tale is not None
    curated_sent = curated_tale["frases"][0]["text"]
    curated_half = " ".join(curated_sent.split()[: max(1, len(curated_sent.split()) // 2)])

    long_tale = contes.conte(corpus_long_id)
    assert long_tale is not None
    long_idx = max(range(len(long_tale["frases"])), key=lambda i: len(long_tale["frases"][i]["text"]))
    long_sent = long_tale["frases"][long_idx]["text"]
    long_words = long_sent.split()
    long_half = " ".join(long_words[: len(long_words) // 2])
    long_noisy = "un altre text completament diferent amb paraules noves " + long_half

    story_3 = "Un drac petit vola al cel. Una princesa contenta camina pel bosc. El gat dorm a casa."
    story_6 = (
        "Un drac petit vola al cel. Una princesa contenta camina pel bosc. "
        "El gat dorm a casa. El gos corre per la platja amb un conill. "
        "La bruixa riu a la muntanya. L'ocell canta sobre el riu."
    )

    # 2. Domain hot-path microbenchmarks
    domain_results = {
        "contes.llista_tots (226 tales)": _measure(contes.llista_tots, iterations),
        f"contes.conte ({curated_id})": _measure(lambda: contes.conte(curated_id), iterations),
        f"contes.conte ({corpus_long_id})": _measure(lambda: contes.conte(corpus_long_id), iterations),
        "cataleg.resum": _measure(cataleg.resum, iterations),
        "alineacio.segueix (curated)": _measure(lambda: alineacio.segueix(curated_sent, curated_half), iterations),
        "alineacio.segueix (long/half)": _measure(lambda: alineacio.segueix(long_sent, long_half), iterations),
        "alineacio.segueix (long/full)": _measure(lambda: alineacio.segueix(long_sent, long_sent), iterations),
        "alineacio.segueix (long/noisy)": _measure(lambda: alineacio.segueix(long_sent, long_noisy), iterations),
        "alineacio.alinea (long/noisy)": _measure(lambda: alineacio.alinea(long_sent, long_noisy), iterations),
    }

    # 3. HTTP endpoint latencies
    http_results = {
        "GET /api/llegir/contes": _measure(lambda: client.get("/api/llegir/contes"), iterations),
        f"GET /api/llegir/contes/{curated_id}": _measure(
            lambda: client.get(f"/api/llegir/contes/{curated_id}"), iterations
        ),
        f"GET /api/llegir/contes/{corpus_short_id}": _measure(
            lambda: client.get(f"/api/llegir/contes/{corpus_short_id}"), iterations
        ),
        f"GET /api/llegir/contes/{corpus_long_id}": _measure(
            lambda: client.get(f"/api/llegir/contes/{corpus_long_id}"), iterations
        ),
        "POST /api/llegir/segueix (curated)": _measure(
            lambda: client.post(
                "/api/llegir/segueix",
                data={"conte": curated_id, "frase": "0", "text": curated_half},
            ),
            iterations,
        ),
        "POST /api/llegir/segueix (long/half)": _measure(
            lambda: client.post(
                "/api/llegir/segueix",
                data={"conte": corpus_long_id, "frase": str(long_idx), "text": long_half},
            ),
            iterations,
        ),
        "POST /api/llegir/segueix (long/full)": _measure(
            lambda: client.post(
                "/api/llegir/segueix",
                data={"conte": corpus_long_id, "frase": str(long_idx), "text": long_sent},
            ),
            iterations,
        ),
        "POST /api/escriure/escenes (3 sent)": _measure(
            lambda: client.post("/api/escriure/escenes", json={"text": story_3}),
            iterations,
        ),
        "POST /api/escriure/escenes (6 sent)": _measure(
            lambda: client.post("/api/escriure/escenes", json={"text": story_6}),
            iterations,
        ),
    }

    return {
        "library_count": len(library),
        "representative_tales": {
            "curated": curated_id,
            "corpus_short": corpus_short_id,
            "corpus_long": corpus_long_id,
            "long_sentence_words": len(long_words),
        },
        "cold_start": cold,
        "domain": domain_results,
        "http": http_results,
    }


def _print_report(report: dict[str, Any]) -> None:
    print(f"Saltacontes Backend Benchmark (library={report['library_count']} tales, mock models)")
    tales = report["representative_tales"]
    print(
        f"Tales: curated={tales['curated']}, short={tales['corpus_short']}, "
        f"long={tales['corpus_long']} ({tales['long_sentence_words']} words in longest sentence)"
    )
    print("\n--- Cold start ---")
    for k, v in report["cold_start"].items():
        print(f"  {k:36s}: {v:8.2f} ms")

    for section, title in (("domain", "Domain hot paths"), ("http", "HTTP endpoints")):
        print(f"\n--- {title} ---")
        for name, stats in report[section].items():
            print(
                f"  {name:48s}  p50={stats['p50_ms']:7.3f} ms  "
                f"p95={stats['p95_ms']:7.3f} ms  max={stats['max_ms']:7.3f} ms"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Saltacontes backend cold-start and hot-path latency.")
    parser.add_argument("--iterations", type=int, default=30, help="Measured iterations per benchmark (default: 30)")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of human-readable table")
    args = parser.parse_args()

    report = run_benchmark(iterations=max(5, args.iterations))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        _print_report(report)


if __name__ == "__main__":
    main()
