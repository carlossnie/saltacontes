"""Every vocabulary word has a drawing in frontend/comu/dibuixos.js (the memory cards show it, not an emoji)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_vocabulary_word_has_a_drawing():
    src = (ROOT / "frontend/comu/dibuixos.js").read_text(encoding="utf-8")
    personatges = set(json.loads((ROOT / "backend/app/data/cataleg.json").read_text(encoding="utf-8"))["personatges"])
    drawn = set(re.findall(r"^\s+(?:\"([^\"]+)\"|([a-zàèéíòóúç]+)): \(\) =>", src, re.M))
    drawn = {a or b for a, b in drawn}
    for bloc in ("OBJECTE = new Set\\(\\[([^\\]]*)\\]", "PAISATGE = \\{([^}]*)\\}"):
        m = re.search(bloc, src)
        drawn |= set(re.findall(r"\"?([a-zàèéíòóúç]+)\"?\s*[,:]", m.group(1) + ","))
    paraules = json.loads((ROOT / "backend/app/data/vocabulari.json").read_text(encoding="utf-8"))["paraules"]
    missing = [w["paraula"] for w in paraules if w["paraula"] not in drawn and w["paraula"] not in personatges]
    assert not missing, f"no drawing for {missing}"


def test_games_show_no_emoji_on_covers_titles_or_bridge():
    html = (ROOT / "frontend/jocs/index.html").read_text(encoding="utf-8")
    js = (ROOT / "frontend/jocs/jocs.js").read_text(encoding="utf-8")
    assert 'class="icona"' not in html
    assert not re.search(r'\["[^"\w]+ ', js.split("const JOCS")[1].split(";")[0]), "a game title starts with an emoji"
    assert "esq[i].emoji" not in js
