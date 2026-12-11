"""Every skill in .claude/skills has a valid header (name = folder, a description that says when to use it)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("skills", Path(__file__).resolve().parents[1] / "scripts" / "skills.py")
skills = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(skills)


def test_every_skill_is_valid():
    lista = skills.skills()
    assert lista, "no skills found"
    assert skills.errores(lista) == [], "run `python scripts/skills.py --check` and fix the SKILL.md headers"
