# Docs index

Start here. One line per document; read only what the job needs.

| I want to… | Read |
| --- | --- |
| Know what we are building, the demo flow and the idea's product rules | `idea.md` |
| Know what works, demo it, see the limits | `estat.md` |
| Present the Saturday live demo on stage (checklist, script, Plan B) | `guio-demo.md` |
| Know the scene script, catalogue, engine and tale formats | `../contracts/escena.md` |
| Call the backend | `API.md` |
| Switch to the real AINA models, check them, gateway quirks | `aina-models.md` |
| Check the Paper UI visual and interaction spec | `disseny-app.md` |
| Set up Google Classroom integration (share links + optional OAuth) | `classroom.md` |
| Understand the optional pronunciation practice mode | `pronunciacio.md` |
| Check hackathon rules, challenges, endpoints, model catalog | `event/README.md` |
| Pick a task, run agents, the multi-agent queue | `agents.md` (`python scripts/agentes/cola.py lista`) |
| Set up your own agents on your computer (step by step, Spanish) | `agentes-arranque.md` |
| Add or use project skills | `skills.md` |
| Check past technical and product decisions | `decisiones.md` |
| Write inclusive Catalan for stories, activities and the app | [Guia de vocabulari inclusiu en català](guia-vocabulari-inclusiu-catala.pdf) |
| Deploy it publicly (Docker + Caddy, tunnel, access code, limits) | `desplegament.md` |
| Prepare the delivery (closing sheet, AI-use list, email, slides) | `entrega/` |

`idea-original.pdf` is the team's pitch in Spanish; `idea.md` digests it (don't read the PDF).

Quick start: `pip install -r requirements.txt && python -m pytest -q tests && python scripts/serve.py` →
http://127.0.0.1:8000/ (everything on `mock`, no network; fast smoke check: `python scripts/check_demo_smoke.py --http-only`).
