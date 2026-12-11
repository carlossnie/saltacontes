"""Saltacontes domain: what every feature of the idea shares, built on core.

Layers: core (idea-agnostic) <- domain (this idea) <- features (one screen/flow each). Domain imports core, never a
feature; features import core and domain, never each other.

- `text`: normalise Catalan words, split words and sentences.
- `cataleg`: the scene library (data/cataleg.json): characters, places, actions, emotions, relations.
- `escena`: scene scripts (contracts/escena.md): `regles` (no model), `valida` (cleans a model's answer).
- `alineacio`: compare what was heard with the expected sentence (tolerant), words correct per minute.
- `contes`: the pinned tales (data/contes/*.json) and the hint languages.
- `progres`: per-child progress, in memory only (never persisted).
"""
