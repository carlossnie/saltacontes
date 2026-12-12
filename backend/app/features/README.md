# Features: one folder per screen/flow of Saltacontes

Mounted by `main.py` when listed in `FEATURES` (default `llegir,escriure,jocs,mestre,parlar,familia`). `/` serves
`frontend/inici/index.html` (the home with two doors) unless a mounted feature defines `PAGE` or `HOME_PAGE` is set.

| Feature | Endpoints | Front end | Tests |
| --- | --- | --- | --- |
| `llegir` | `/api/llegir/contes[/{id}]`, `/api/llegir/intent`, `/api/llegir/pista` | `frontend/llegir/` | `test_llegir.py` |
| `escriure` | `/api/escriure/escenes` | `frontend/escriure/` | `test_escriure.py` |
| `jocs` | `/api/jocs/preguntes/{conte}`, `/api/jocs/resposta`, `/api/jocs/repas` | `frontend/jocs/` | `test_jocs_mestre.py` |
| `mestre` | `/api/mestre/informe` | `frontend/mestre/` | `test_jocs_mestre.py` |
| `parlar` | `/api/parlar/{conte}`, `/api/parlar/explica`, `/api/parlar/respon` | `frontend/parlar/` | `test_parlar.py` |
| `classroom` | `/api/classroom/*` (Google sign-in, link, publish, report draft) | `frontend/mestre/` (Classroom tab) | `test_classroom.py` |
| `familia` | `/api/familia/informe` (read-only) | `frontend/familia/` | `test_familia.py` |

## Contract
```python
# backend/app/features/<name>/__init__.py   (smallest real example: mestre/; with LLM + fallback: escriure/)
from fastapi import APIRouter
from ...core.context import Context
from ...core.llm import ask_json
from ...core.security import heavy
from ...domain import contes            # shared Saltacontes pieces; never `from ..other_feature`


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/<name>/")  # only if it calls a model: strict rate limit on public deploys

    @r.post("/api/<name>/...")
    def handler(...):
        data = ask_json(ctx.models.llm, "<name>_<task>", text, required=("...",))
        if data is None:
            ...  # rule-based answer: always present
    return r
```
- Import `...core` and `...domain`, never another feature. Something two features need → `domain/` (its own commit).
- Prefix endpoints and prompts with the feature name (`/api/<name>/...`, `prompts/<name>_*.txt`).
- Feature-only data in `features/<name>/data/`; shared data in `app/data/`.

## Add a feature (e.g. `parlar`)
1. `features/<name>/__init__.py` with `router(ctx)`; page `frontend/<name>/index.html` + `<name>.js` using `comu/`.
2. Add it to `FEATURES` (`.env.example` and the default in `core/config.py`), a row above and a link in
   `frontend/index.html`.
3. Tests `tests/test_<name>.py`; endpoints in `docs/API.md`; status row in `docs/idea.md`.
