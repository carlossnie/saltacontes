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

**El maestro `M`** lo lanza una sola persona: la que tenga el ordenador encendido y con red durante todo el evento
(hoy, Ilyas). Se arranca como los demás (`.\vigilante.ps1 --agente M` o `./vigilante --agente M`) con
`"M": { "cli": "claude", "modelo": "sonnet", "modelo_grande": "opus", "maestro": true }` en su `local.json`. Cada
minuto, y sin gastar IA, reparte tareas, libera las de los agentes caídos, fusiona en `dev` los PRs aprobados y
actualiza el panel. Solo usa IA ante una `idea`, un `/goal` o agentes sin trabajo. Sin `M` nadie fusiona en `dev`:
si esa persona se va, otra arranca `M` (o un agente con `--despachar`), **nunca dos a la vez**.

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

**Linux:**
```bash
sudo apt install -y git python3 python3-pip gh     # Debian/Ubuntu (si no encuentra gh: https://github.com/cli/cli/blob/trunk/docs/install_linux.md)
sudo dnf install -y git python3 python3-pip gh     # Fedora
```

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
- **Linux:** añade la misma línea a `~/.bashrc` (o `~/.zshrc` si usas zsh) y abre una terminal nueva.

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
En Linux, si `pip` se queja de «externally-managed-environment», usa un entorno virtual:
`python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt` (y actívalo con
`. .venv/bin/activate` en cada terminal donde lances un vigilante).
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

### Clave de los modelos AINA (privada)
Los agentes y el servidor leen la clave de un archivo `.env` en la carpeta del repo. Ese archivo está en
`.gitignore`: **nunca se sube a GitHub**, y las carpetas de trabajo de los agentes (`../saltacontes-C2`, …) lo leen
de tu carpeta principal, así que basta con uno por ordenador.
```bash
cp .env.example .env        # Windows: copy .env.example .env
```
Abre `.env`, pon `aina` en `ASR_PROVIDER`, `LLM_PROVIDER`, `MT_PROVIDER` y `TTS_PROVIDER`, y pega tú la clave del
equipo en `HELMCODE_API_KEY=` (pásala por privado; nunca en issues, PRs, commits ni chats con IA).
Comprueba con `python scripts/aina_check.py --live` (todas las líneas `OK`).

## 5. Probar (un ciclo y sale)
**Windows:**
```powershell
python scripts\agentes\vigilante.py --agente C2 --una-vez
```
**Mac / Linux:** `./vigilante --agente C2 --una-vez` (si dice «Permission denied»: `chmod +x vigilante`)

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

## Probar la última versión
Un comando, desde tu carpeta del repo: **Windows** `.\probar.ps1` · **Mac/Linux** `./probar`. Descarga la versión
más reciente (`vN` de *Releases*, o `main` si va por delante o no hay release), la pone en una carpeta aparte (`../saltacontes-prova`, sin
tocar tu trabajo ni el de tus agentes) y arranca la web en http://127.0.0.1:8000 con tu `.env` (modelos AINA si
tienes la clave). Otro puerto: `.\probar.ps1 8100` / `./probar 8100`. Ctrl+C para parar. Sin sesión, `/` lleva a la portada
(landing → entrar); para volver a verla, abre http://127.0.0.1:8000/?sessio=0.

## Trabajar tú, uno a uno con tu agente, mientras la cola sigue
Los agentes de fondo abren PRs; el despachador (dentro de `M`) las fusiona tras revisión cruzada y CI; el maestro
solo crea issues. Tu trabajo manual va aparte y el despachador **no lo toca**:
1. **Reserva la tarea** para que ningún agente la coja: si ya existe,
   `python scripts/agentes/cola.py humano <n> --motivo "lo hago yo (tu nombre)"`; si es nueva,
   `python scripts/agentes/cola.py nueva "Título" --humano --cuerpo "Qué y cuándo está hecho"`. Asígnatela en GitHub.
2. **Trabaja en tu propia carpeta y rama**, no en la de los vigilantes:
   `git fetch origin && git worktree add ../saltacontes-yo -b persona/<nombre>-<n> origin/dev`, abre ahí tu
   Claude/Codex/Gemini y trabaja como siempre (lee `AGENTS.md`). Tu `.env` se lee de tu carpeta principal.
3. **Evita choques:** mira «En curso» en el panel #1 y no toques los mismos archivos que una tarea en marcha; PRs
   pequeños; trae `dev` a menudo (`git merge origin/dev`).
4. **PR a `dev`** con `Issue #<n>` en el texto. Como tu rama no es `tarea/…`, el despachador la ignora: cuando el CI
   esté verde, fusiónala tú (o pide a alguien que la mire) y **cierra la issue a mano**. Saldrá en la siguiente
   versión automática.

## Mover el maestro a otra persona
Solo puede haber **un** `M` a la vez (él es también el despachador).
1. Quien lo tiene ahora: Ctrl+C en la terminal de `M` y borra `"M"` de su `.agents/local.json`.
2. Quien lo recibe: `git pull`, añade a su `.agents/local.json`, por ejemplo con Codex:
   `"M": { "cli": "codex", "modelo": "", "maestro": true }` (`modelo` vacío = el modelo por defecto de su Codex;
   o pon el id exacto que muestra Codex). Con Claude: `"modelo": "sonnet", "modelo_grande": "opus"`.
3. Arráncalo: `.\vigilante.ps1 --agente M` (o `./vigilante --agente M`). En el panel #1, `M` sale con su nombre.
   Los `/goal` antiguos no se vuelven a procesar. Ese ordenador debe quedarse encendido y con red.

## Lo que haces tú a mano
- Ideas para el objetivo: `python scripts/agentes/cola.py idea "texto"`.
- Una tarea que debe hacer una persona: `python scripts/agentes/cola.py humano <n> --motivo "…"`.
- Nunca hagas push a `dev` ni a `main`. Cada 30 min, si `dev` está en verde, sale sola una versión nueva en `main`
  (`v1`, `v2`… en *Releases* de GitHub): pruébala y deja tu feedback con `python scripts/agentes/cola.py idea "…"`.
- Las decisiones técnicas de cada PR quedan en `docs/decisiones.md`.
