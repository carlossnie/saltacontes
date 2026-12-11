# Arrancar tus agentes (guía paso a paso)

Para cada persona del equipo que pone sus suscripciones de IA a trabajar en la cola de tareas (GitHub Issues).
Cómo funciona por dentro: [`agents.md`](agents.md). Esto se hace **una vez por ordenador** (unos 15 minutos).

## Quién corre qué
Cada agente tiene un ID único en todo el equipo. No uses el de otra persona.

| Persona | Agentes | CLI |
| --- | --- | --- |
| Ilyas | `M` (maestro + despachador, solo uno en todo el equipo), `C1` | claude |
| Oscar | `X1`, `G1` | codex, agy |
| Carlos | `C2`, `G2` | claude, agy |
| Aya | `C3`, `G3` | claude, agy |

Un agente Claude solo coge tareas `tipo:claude` y `tipo:cualquiera`; uno Gemini, `tipo:gemini` y `tipo:cualquiera`.
Además, cada agente revisa los PRs de otra herramienta (o de la misma herramienta de otra persona), y esa revisión es
la que deja fusionar en `dev`. Cuantos más agentes conectados, antes se revisa todo.

## 1. Programas
Necesitas Git, Python 3.9+ y GitHub CLI (`gh`).

**Windows (PowerShell):**
```powershell
winget install Git.Git Python.Python.3.12 GitHub.cli
```
Cierra y abre PowerShell después de instalar.

**Mac:** `brew install git python gh`

Luego, en los dos:
```bash
gh auth login          # GitHub.com → HTTPS → login con el navegador
gh auth setup-git
```
Tu cuenta de GitHub tiene que ser colaboradora de `carlossnie/saltacontes` con permiso de escritura.

## 2. CLI de Claude
**Windows:** `irm https://claude.ai/install.ps1 | iex`
**Mac/Linux:** `curl -fsSL https://claude.ai/install.sh | bash`

Inicia sesión con tu cuenta de Claude (Pro/Max) y crea un token que no caduque mientras el agente trabaja solo:
```bash
claude setup-token     # abre el navegador; copia el token que imprime
```
- **Windows:** `setx CLAUDE_CODE_OAUTH_TOKEN "<token>"`, y después abre una terminal nueva.
- **Mac:** añade `export CLAUDE_CODE_OAUTH_TOKEN="<token>"` a `~/.zshrc` y abre una terminal nueva.

El token es personal: no lo pegues en el chat, en issues ni en el repo.

## 3. CLI de Antigravity (Gemini)
**Windows:** `irm https://antigravity.google/cli/install.ps1 | iex`
**Mac/Linux:** `curl -fsSL https://antigravity.google/cli/install.sh | bash`

Ejecuta `agy` una vez, entra con tu cuenta de Google (la que tiene Gemini) y sal con `/quit` (o Ctrl+C).

## 4. Repo y configuración
```bash
git clone https://github.com/carlossnie/saltacontes.git
cd saltacontes
pip install -r requirements.txt
```
Crea `.agents/local.json`. Este archivo no se sube al repo. Deja solo **tus** agentes.

Carlos:
```json
{
  "agentes": {
    "C2": { "cli": "claude", "modelo": "sonnet" },
    "G2": { "cli": "agy", "modelo": "" }
  },
  "intervalo_s": 60,
  "timeout_min": 60
}
```
Aya: lo mismo con `C3` y `G3`. Con el plan Max puede poner `"modelo": "opus"` en `C3` si queremos más calidad en
las tareas difíciles. Si se le acaba el uso, el vigilante lo detecta y devuelve la tarea a la cola.

`modelo` vacío = el modelo por defecto del CLI.

## 5. Probar (un ciclo y sale)
**Windows:**
```powershell
python scripts\agentes\vigilante.py --agente C2 --una-vez
```
**Mac:** `./vigilante --agente C2 --una-vez`

Está bien si sale sin errores y aparece una issue «🤖 Agente C2» en GitHub (la issue de latido). El panel
«📊 Estado» (issue #1) te muestra conectado en su siguiente minuto, si el maestro de Ilyas está en marcha.

## 6. Arrancar de verdad
Abre **una terminal por agente** dentro de la carpeta `saltacontes` y déjala abierta:
```powershell
.\vigilante.ps1 --agente C2      # terminal 1 (Windows)
.\vigilante.ps1 --agente G2      # terminal 2
```
En Mac/Linux: `./vigilante --agente C2` y `./vigilante --agente G2`.

Si Windows bloquea el `.ps1` («running scripts is disabled»), ejecuta una vez
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, o usa `python scripts\agentes\vigilante.py --agente C2`.

Mientras espera, el vigilante no gasta uso de IA. Cuando le toca algo, trabaja en su propia carpeta
(`../saltacontes-C2`), así que puedes seguir usando la tuya. Para pararlo, pulsa Ctrl+C. Si un agente deja de dar
señal 10 minutos, su tarea vuelve a la cola sola.

## Problemas típicos
| Síntoma | Solución |
| --- | --- |
| `Falta .agents/local.json` / `El agente X no está…` | Paso 4: el ID que pasas debe estar en tu `local.json`. |
| `Falta \`claude\` en el PATH` (o `agy`, `gh`) | Instala el CLI y abre una terminal nueva. |
| El vigilante para y dice que no hay sesión | Claude: repite `claude setup-token` y `setx`; agy: ejecuta `agy` y entra otra vez. |
| `gh` da 403 / 404 en el repo | Pide a Carlos que te añada como colaborador; luego `gh auth login` otra vez. |
| Tu agente no coge nada | Mira el panel #1: puede que no haya tareas de su tipo o que el maestro (`M`) esté apagado. |

## Lo que haces tú a mano
- Ideas para el objetivo: `python scripts/agentes/cola.py idea "texto"`.
- Una tarea que debe hacer una persona: `python scripts/agentes/cola.py humano <n> --motivo "…"`.
- Nunca hagas push a `dev` ni a `main`; los humanos revisan y fusionan `dev → main`.
