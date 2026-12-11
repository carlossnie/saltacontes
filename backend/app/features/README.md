# Features: one folder per product idea

The idea may change; `core/` does not. Each folder here is one idea, mounted by `main.py` when its name is in
`FEATURES` (`.env`, default `exemple`). The first mounted feature that defines `PAGE` (a path inside `frontend/`) is
served at `/` unless `HOME_PAGE` says otherwise. `GET /api/estat` lists what is mounted.

| Feature | Endpoints | Front end | Tests |
| --- | --- | --- | --- |
| `exemple` | `/api/exemple/pregunta` | `frontend/index.html` + `app.js` | `test_exemple.py` |

## Contract
```python
# backend/app/features/<name>/__init__.py
from fastapi import APIRouter
from ...core.context import Context
from ...core.llm import ask, ask_json
from ...core.security import heavy

PAGE = "<name>/index.html"  # optional: page under frontend/ served at /


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/<name>/")  # endpoints that call a model get the strict rate limit on public deploys

    @r.post("/api/<name>/...")
    def handler(...):
        data = ask_json(ctx.models.llm, "<name>_<task>", text, required=("...",))
        if data is None:
            ...  # rule-based answer: always present
        ...

    return r
```
- Import from `...core`, never from another feature. Need something another feature has? Move it to `core/` first
  (its own small commit).
- Prefix endpoints and prompts with the feature name (`/api/<name>/...`, `prompts/<name>_*.txt`), so two ideas can be
  mounted side by side and dropping one shows what goes with it.
- Feature-only data goes in `features/<name>/data/`; data several features share goes in `app/data/`.

## Add an idea
1. `features/<name>/__init__.py` with `router(ctx)` (copy `exemple/`) and the logic in sibling modules.
2. Add `<name>` to `FEATURES` in `.env.example`, and a row to the table above.
3. Tests in `tests/test_<name>*.py` using `mock_models` / `ScriptedLLM`.
4. Endpoints in `docs/API.md`; what it is for in `docs/idea.md`.

## Drop an idea
1. Remove it from `FEATURES` (the code stays and can come back).
2. Only when the team agrees: delete the folder, its tests, its front end, its `<name>_*` prompts, and close its tasks.
