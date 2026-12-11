# Contracts

Shared interfaces that several agents build against at the same time. Change one only in the same PR that changes the
code, and say "Contract change" in the PR body so the reviewer checks every caller.

| Contract | Where it lives |
| --- | --- |
| Scene script, catalogue, engine `pinta()`, tale format | `contracts/escena.md` |
| HTTP API (core endpoints and every feature's) | `docs/API.md` |
| Model layer: `ASR`, `LLM`, `MT`, `TTS`, `CatDecide`, `ModelError` | `backend/app/core/models/base.py`, `catdecide.py` |
| Feature contract: `router(ctx)`, `PAGE`, `heavy()`; layers core ← domain ← features | `backend/app/features/README.md` |
| Multi-agent queue: labels, markers, branch names | `docs/agents.md` |

New contracts that have no doc yet (a JSON schema, a module interface) go in this folder as one file each.
