# The current idea: Saltacontes

_Template: fill it in as soon as the idea is settled; agents and the master read it for product context. Keep it
short (one screen). Changing idea = rewrite this file, update `GOAL.md`, add a feature folder._

## In one sentence
_What it does, for whom, in Catalan if that is how we will pitch it._

## Problem and users
- Who has the problem:
- What they do today:
- Why AINA / Catalan matters here:

## Challenge
- AinaHack challenge it answers (`docs/event/challenges.md`):
- Closest example project of that challenge:

## Flow (what the demo shows)
1.
2.
3.

## AINA models per step
| Step | Model (gateway id) | Fallback without model |
| --- | --- | --- |
| Speech → text | `whisper-large-v3-ca` | type the text |
| Understanding / generation | `alia-40b` or `prelude-9b` | rules |
| Translation | `salamandra-ta-7b` | — |
| Decide (yes/no, pick one) | `catdecide-1` | rules or ask the user |
| Text → speech | `matxa-tts-ca` (central accent) | text only |

## Features and front ends
| Feature (`backend/app/features/`) | Page (`frontend/`) | Status |
| --- | --- | --- |
| `exemple` | `index.html` | Pattern to copy; drop it from `FEATURES` once the real one exists |

## Product rules specific to this idea
_Rules that bind like the ones in `AGENTS.md` (e.g. "the model never writes a figure without a source")._
-

## Data
_What data the product needs, where it comes from (open data portal, licence) and how it is pinned in the repo._

## Out of scope / parked
-
