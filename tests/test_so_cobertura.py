"""#283: every page of every book (curated + corpus) plays an audible effect when sound is on. Offline."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import so_cobertura  # noqa: E402


def test_no_silent_page_in_any_book():
    muts = [(c["id"], n) for c, n, k in so_cobertura.recorre(abans=False) if k]
    assert not muts, muts[:10]


def test_the_check_still_sees_the_old_silent_pages():
    # guards the checker itself: before #283 many pages were silent (no action, quiet actions, no scene)
    causes = {k.split(":")[0] for _, _, k in so_cobertura.recorre(abans=True) if k}
    assert {"cap acció i cap personatge nou", "acció sense so", "sense escena (es mostra la portada)"} <= causes


def test_every_catalogue_action_is_mapped():
    import json
    cat = json.loads((ROOT / "backend/app/data/cataleg.json").read_text(encoding="utf-8"))
    assert set(cat["accions"]) <= set(so_cobertura.SO_ACCIO)


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_node_sound_tests():
    r = subprocess.run(["node", "--test", "tests/so.test.mjs"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
