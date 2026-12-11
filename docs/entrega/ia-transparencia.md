# AI transparency table — template

The README section «Ús d'IA (transparència)», required by the rules: development aids vs. solution components (and
evaluation resources if any). Keep only rows that are true on Saturday. Catalan below the line.

---

## Ús d'IA (transparència)

**a) Eines d'ajuda al desenvolupament (no formen part del producte).** L'equip revisa, entén i ha de poder explicar
tot el que han ajudat a fer.

<!-- Team: add a row for every assistant you actually used (Claude Code, Codex, Gemini/Antigravity, Copilot, ChatGPT…); remove none that was used. -->

| Eina | Per a què | Revisió humana |
| --- | --- | --- |
| Claude Code (Anthropic), assistent de codi | [esquelet del projecte, proves, documentació…] | [com ho hem revisat] |

**b) Components de la solució.** Tots els models d'Aina es criden per l'API de l'esdeveniment. [Una frase sobre què
decideix el codi i què fa el model.]

| Model (id a l'API) | Origen | Funció | Llicència |
| --- | --- | --- | --- |
| `whisper-large-v3-ca` (`BSC-LT/whisper-large-v3-ca-punctuated-3370h`) | Projecte Aina (BSC) | [Reconeixement de veu en català] | Apache 2.0 |
| `alia-40b` (`BSC-LT/ALIA-40b-fc-2607`) o `prelude-9b` (`langtech-innovation/Prelude-9B-fc-evo-2611`) | Projecte Aina | [funció] | Per confirmar (fitxa no pública) |
| `catdecide-1` (`fabriciocarraro/CatDecide-1`) | Ecosistema Aina | [funció] | Per confirmar (fitxa no pública) |
| `salamandra-ta-7b` (`BSC-LT/salamandraTA-7b-instruct`) | Projecte Aina (BSC) | [funció] | GPL-3.0 |
| `matxa-tts-ca` (`BSC-LT/matxa-tts-v2-ca-central-graphemes`) | Projecte Aina (BSC) | Llegir les respostes en veu alta (català central) | GPL-3.0; segons les FAQ d'Aina, només ús no comercial |

**c) Avaluació (no forma part de la solució)** — només si n'hi ha.

| Recurs | Per a què | Llicència |
| --- | --- | --- |
