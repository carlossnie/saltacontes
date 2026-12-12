"""Persistence must stay outside both static web roots."""

from app.core.config import FRONTEND_DIR, MOVIL_DIR, ROOT_DIR
from app.main import _ruta_estat


def test_demo_state_stays_outside_public_directories():
    for root in (FRONTEND_DIR, MOVIL_DIR):
        assert _ruta_estat(str(root / "state.json")) == ROOT_DIR / "estat-demo.json"
    assert _ruta_estat("private/state.json") == (ROOT_DIR / "private/state.json").resolve()
