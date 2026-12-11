"""Are the AINA models wired and answering? Prints one line per piece; never prints the key.

    cp .env.example .env     # fill HELMCODE_API_KEY, set ASR_PROVIDER=aina LLM_PROVIDER=aina MT_PROVIDER=aina TTS_PROVIDER=aina
    python scripts/aina_check.py            # offline: shows which client each piece uses (no network)
    python scripts/aina_check.py --live     # calls GET /models and one tiny request per piece
Exit code 1 if a piece set to `aina` is still on the mock or a live call fails. Steps: docs/aina-models.md.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402

from app.core.config import DOTENV_LOADED, dotenv_path, get_settings  # noqa: E402
from app.core.models import ModelError, build_models  # noqa: E402
from app.core.models.mock import silence_wav  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="call the gateway (needs the key and network)")
    live = ap.parse_args().live
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # Windows consoles (cp1252) and model output with any character
    s = get_settings()
    env_path = dotenv_path()
    if DOTENV_LOADED:
        print(f".env: {env_path} ({len(DOTENV_LOADED)} settings read; real environment variables win)")
    elif env_path.is_file():
        print(f".env: {env_path} found but nothing new read (variables already set in the environment, or DOTENV=0)")
    else:
        print(f".env: none at {env_path} (cp .env.example .env, or Copy-Item .env.example .env in PowerShell)")
    m = build_models(s)
    bad = 0
    print(f"gateway: {s.helmcode_base_url}  key: {'set' if s.helmcode_api_key else 'MISSING'}")
    for piece, prov in (("asr", s.asr_provider), ("llm", s.llm_provider), ("mt", s.mt_provider), ("tts", s.tts_provider)):
        name = getattr(m, piece).name
        ok = not (prov == "aina" and name == "mock")
        bad += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {piece:4} provider={prov:5} -> {type(getattr(m, piece)).__name__} ({name})"
              + ("" if ok else "  <- set HELMCODE_API_KEY (and check *_PROVIDER)"))
    print(f"     decider -> {m.describe()['decisor']}")
    if not live:
        return 1 if bad else 0
    if not s.helmcode_api_key:
        print("FAIL --live needs HELMCODE_API_KEY")
        return 1
    try:
        r = httpx.get(s.helmcode_base_url.rstrip("/") + "/models", headers={"Authorization": f"Bearer {s.helmcode_api_key}"},
                      timeout=20)
        r.raise_for_status()
        ids = {x.get("id") for x in r.json().get("data", [])}
        for want in (s.gateway_asr_model, s.gateway_llm_model, s.gateway_mt_model, s.gateway_tts_model):
            ok = want in ids
            bad += not ok
            print(f"{'OK  ' if ok else 'FAIL'} model {want} {'available' if ok else 'NOT in GET /models: fix GATEWAY_*_MODEL'}")
        if s.gateway_decide_model and s.gateway_decide_model not in ids:
            print(f"WARN model {s.gateway_decide_model} not in GET /models: callers keep the rules' answer "
                  "(set GATEWAY_DECIDE_MODEL= to silence, or the right id)")
    except (httpx.HTTPError, ValueError) as e:
        bad += 1
        print(f"FAIL GET /models: {e}")
    probes = [("llm", lambda: m.llm.chat([{"role": "user", "content": "Respon només: ok"}], temperature=0, max_tokens=16)),
              ("mt", lambda: m.mt.translate("Bon dia", "ca", "es")),
              ("asr", lambda: m.asr.transcribe(silence_wav(1.0), "audio/wav")),
              ("tts", lambda: f"{len(m.tts.synthesize('Bon dia'))} bytes")]
    for piece, fn in probes:
        t = time.perf_counter()
        try:
            out = fn()
            print(f"OK   {piece:4} {(time.perf_counter() - t) * 1000:6.0f} ms  {str(out)[:60]!r}")
        except ModelError as e:
            bad += 1
            print(f"FAIL {piece:4} {e}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
