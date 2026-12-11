"""Build backend/app/data/emoji_ca.json: Catalan word -> emoji, from Unicode CLDR's Catalan annotations.

Repeatable (dev only, needs npm): `npm pack cldr-annotations-full` and pass the unpacked folder:
    python scripts/emoji_ca.py /path/to/package
The result is pinned in the repo (no live dependency in the demo). Escriure uses it to draw words the scene
catalogue does not know (`domain/dibuixos.py`). Emoji a children's story never shows are left out (BLOC).
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "backend/app/data/emoji_ca.json"

# Never shown to a child, whatever the word: weapons, drugs, alcohol, gestures, bodily or scary things, flags.
BLOC = set("🔫💣🧨🔪🩸💉💊🚬🚭🍺🍻🍷🍸🍹🍾🥂🥃🍶🧉🖕🍆🍑💩☠💀👹👺👻👽👾🤡🤬😈👿🪦⚰⚱🔞🧟🧛🩲🩱👙💋🤮🤢🦠🪳🪰🦟🧻🚽🪠🫃🫄🤰🤱💏💑")


# The picture a children's story expects for common words, where CLDR's names pick another one.
PREFERIT = {
    "pilota": "⚽", "llibre": "📖", "espasa": "⚔️", "cotxe": "🚗", "lluna": "🌙", "arbre": "🌳", "poma": "🍎",
    "lleo": "🦁", "pingui": "🐧", "ou": "🥚", "os": "🐻", "platan": "🍌", "rei": "🤴", "reina": "👸", "flor": "🌸",
    "barret": "👒", "estel": "🪁", "cotxet": "🚗", "regal": "🎁", "pastis": "🎂", "caramel": "🍬", "vaixell": "⛵",
    "tortuga": "🐢", "serp": "🐍", "pop": "🐙", "tauro": "🦈", "dofi": "🐬", "ratoli": "🐭", "porc": "🐷",
    "gallina": "🐔", "ovella": "🐑", "zebra": "🦓", "girafa": "🦒", "tigre": "🐯", "panda": "🐼", "guineu": "🦊",
}


def normalitza(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return " ".join("".join(ch for ch in w if ch.isalnum()) for w in s.replace("’", " ").replace("'", " ").replace("-", " ").split() if w)


def bloquejat(e: str) -> bool:
    """Blocklisted, a flag, or not a pictograph at all (CLDR also names "^" "barret")."""
    if any(c in BLOC for c in e) or any(0x1F1E6 <= ord(c) <= 0x1F1FF for c in e):
        return True
    return ord(e[0]) < 0x2190 or unicodedata.category(e[0]) != "So"


def main(pkg: Path) -> None:
    ann = json.loads((pkg / "annotations/ca/annotations.json").read_text(encoding="utf-8"))["annotations"]["annotations"]
    # word -> (score, emoji): its exact name wins, then a name that starts with the word, then a keyword;
    # on a tie the shortest name (the most generic picture: "pastís" -> 🎂 over a fish cake)
    best: dict[str, tuple[tuple[int, int], str]] = {}

    def posa(clau: str, pes: int, nom: str, emoji: str) -> None:
        score = (pes, -len(nom))
        if clau and (clau not in best or best[clau][0] < score):
            best[clau] = (score, emoji)

    for emoji, d in ann.items():
        if bloquejat(emoji):
            continue
        noms = [normalitza(n) for n in d.get("tts", [])]
        nom = noms[0] if noms else ""
        for n in noms:
            posa(n, 4, n, emoji)  # its name: "barret de copa", "unicorn"
            cap = n.split(" ")[0]
            if " " in n and len(cap) > 2:
                posa(cap, 3, n, emoji)  # the head noun of a longer name: "pilota" (de futbol)
        for kw in d.get("default", []):
            posa(normalitza(kw), 2, nom, emoji)
    out = {k: v for k, (_, v) in sorted(best.items()) if len(k) > 2}
    out.update(PREFERIT)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    print(f"{len(out)} words -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
