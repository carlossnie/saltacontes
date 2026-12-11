# Skills: cómo añadir una (guía para personas)

Una *skill* es un manual corto para que los agentes hagan bien un tipo de trabajo (diseño web, animaciones, un estilo
visual, vídeo…). Viven en **un único sitio**: `.claude/skills/<nombre>/SKILL.md`.

- **Claude** las carga solo cuando la tarea encaja con su `description`.
- **Codex y Antigravity** las leen porque la tarea lo dice («Skill: lee `.claude/skills/x/SKILL.md` primero») y porque
  `AGENTS.md` les manda listarlas con `python scripts/skills.py`.
- El **maestro** nombra la skill en cada tarea de diseño, web o animación que crea.

## Añadir una (5 minutos)
1. Crea la carpeta `.claude/skills/<nombre-en-minusculas-con-guiones>/` y dentro `SKILL.md` con esta plantilla:
   ```markdown
   ---
   name: nombre-en-minusculas-con-guiones
   description: Qué hace y CUÁNDO usarla, en una o dos frases en inglés con las palabras que diría quien la necesita (p. ej. "Use when building or restyling any page of the web app: layout, colours, typography, mobile").
   ---
   # Título

   ## Reglas
   - Lo que siempre hay que hacer / nunca hacer en este proyecto (concreto: archivos, componentes, colores).

   ## Cómo
   Pasos o patrones con ejemplos cortos. Si es largo, ponlo en `references/<tema>.md` y enlázalo desde aquí.

   ## Comprobar
   Cómo sabe el agente que lo hizo bien (un test, una captura, un comando).
   ```
2. Compruébala: `python scripts/skills.py --check` (debe decir `OK`). Los tests del CI hacen lo mismo.
3. Súbela **en su propio PR a `dev`** (rama `skill/<nombre>`), solo con esa carpeta. Al no tocar nada más, no choca
   con el trabajo de los agentes. Como es solo documentación, el PR lo puedes fusionar tú cuando el CI esté verde.
4. Si quieres que se use ya en tareas abiertas, comenta en ellas «Skill: `.claude/skills/<nombre>/SKILL.md`», o crea
   una idea (`cola.py idea "…"`) para que el maestro cree las tareas que la aplican.

## Reglas para no chocar
- Una skill = una carpeta = un PR. No edites la skill de otra persona en el mismo PR que la tuya.
- Los agentes **no** editan skills dentro de sus tareas; si una skill está mal, que abran una tarea para arreglarla.
- Escríbelas nosotros, adaptadas a Saltacontes: no copies skills de terceros (licencias).
- En inglés, como el resto de docs para agentes; los textos que verán los niños, en catalán.
