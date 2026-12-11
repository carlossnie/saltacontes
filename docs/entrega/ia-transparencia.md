# Transparència sobre l'ús d'IA

Secció «Ús d'IA (transparència)» per incloure al `README.md` i a la presentació, tal com exigeixen les bases:
separant les eines d'ajuda al desenvolupament dels components de la solució (i recursos d'avaluació, si n'hi ha).
El text en català sota la línia es pot copiar directament al `README.md` un cop confirmats els `TODO-humà`.

## Pendents abans de l'entrega (`TODO-humà`)

- Confirmar dissabte abans de les 12:00 si algun membre ha usat altres eines d'IA de desenvolupament (Copilot, ChatGPT o models de programació de HelmCode) i ajustar la taula `a)`.
- Actualitzar la secció `c)` només si es fa alguna avaluació amb dades externes dissabte al matí.
- Copiar el bloc sota la línia al `README.md` un cop revisats els punts anteriors.

---

## Ús d'IA (transparència)

**a) Eines d'ajuda al desenvolupament (no formen part del producte).** L'equip revisa, entén i pot explicar tot el
codi i contingut que aquestes eines han ajudat a generar.

| Eina | Per a què | Revisió humana |
| --- | --- | --- |
| Claude Code (Anthropic), assistent de codi | Arquitectura inicial, desenvolupament de backend i frontend, proves unitàries i documentació | Revisió manual de cada *pull request*, execució de `pytest` i comprovació al navegador |
| Codex (OpenAI), assistent de codi | Implementació de funcionalitats, motor 2D i bateria de proves en branques aïllades | Revisió de codi en *pull requests*, proves automàtiques i validació funcional |
| Gemini / Antigravity (Google), assistent de codi | Implementació de funcionalitats, estils visuals del catàleg, documentació d'entrega i revisió | Revisió humana en *pull requests*, proves automàtiques i contrast amb l'estat real del projecte (`docs/estat.md`) |
| TODO-humà (altres eines, si n'hi ha) | Confirmar dissabte abans de les 12:00 si algun membre ha usat Copilot, ChatGPT o models de programació de HelmCode, i eliminar aquesta fila si no aplica | Revisió per part de l'equip |

**b) Components de la solució.** Tots els models d'Aina s'invoquen exclusivament des del backend mitjançant la
passarel·la API de l'esdeveniment (sense distribuir pesos ni exposar la clau al navegador). El codi controla tot el
flux: decideix les transicions, valida i ancora les sortides dels models contra el catàleg i les regles del domini,
i ofereix camins alternatius basats en regles (i glossari propi) perquè cap fallada de xarxa o del model deixi
l'infant sense resposta.

| Model (id a l'API) | Origen | Funció i fluxos | Llicència |
| --- | --- | --- | --- |
| `whisper-large-v3-ca` (`BSC-LT/whisper-large-v3-ca-punctuated-3370h`) | Projecte Aina (BSC) | Transcripció de la lectura en veu alta en català a **Llegir** (per frase i seguiment en directe `segueix`, amb alineació tolerant al backend) i de la reexplicació i respostes orals a **Parlar** | Apache 2.0 |
| `alia-40b` (`BSC-LT/ALIA-40b-fc-2607`, configurable a `prelude-9b` via `GATEWAY_LLM_MODEL`) | Projecte Aina (BSC) | Interpretació d'històries escrites en un guió d'escenes JSON estructurat a **Escriure** (validat i ancorat al text contra el catàleg) i generació de respostes amables i avaluació oral a **Parlar** (amb alternativa per regles a tots dos fluxos) | Per confirmar (fitxa no pública) |
| `salamandra-ta-7b` (`BSC-LT/salamandraTA-7b-instruct`) | Projecte Aina (BSC) | Traducció sota demanda de paraules o frases del conte del català a la llengua materna de l'infant a **Llegir** (mode guiat i «Lectura lliure», amb glossari integrat com a alternativa) | GPL-3.0 |
| `matxa-tts-ca` (`BSC-LT/matxa-tts-v2-ca-central-graphemes`) | Projecte Aina (BSC) | Lectura en veu alta de paraules, pàgines i respostes en català central a **Llegir** («Escolta el conte» i paraules tocades), **Jocs** (repàs de vocabulari) i **Parlar** (veu del personatge). El backend també admet `projecte-aina/matxa-tts-cat-multiaccent` (CC BY-NC) en local (`TTS_PROVIDER=local`) per als 4 accents del perfil | GPL-3.0; segons les FAQ d'Aina, només ús no comercial |

**Resum de models per flux:**
- **Llegir** (biblioteca, lectura guiada amb seguiment en directe, «Escolta el conte» i «Lectura lliure»): `whisper-large-v3-ca`, `salamandra-ta-7b`, `matxa-tts-ca`.
- **Escriure**: `alia-40b` (validat i ancorat al catàleg; alternativa per regles).
- **Parlar** (reexplicar el conte al protagonista i respondre preguntes per veu): `whisper-large-v3-ca`, `alia-40b`, `matxa-tts-ca` (alternativa per regles).
- **Jocs** (comprensió i repàs de vocabulari): `matxa-tts-ca` (preguntes fixades al repositori).
- **Mestres** (informe de classe i assignació de contes) i **Famílies** (informe només lectura d'un infant): sense models d'IA (agregació al backend en memòria).

> **Nota sobre altres models del repositori:** el codi conté un client preparat per a `catdecide-1`
> (`fabriciocarraro/CatDecide-1`), però **no s'utilitza en cap flux actiu** de la versió entregada (previst com a
> evolució futura).

**c) Avaluació (no forma part de la solució).**

| Recurs | Per a què | Llicència |
| --- | --- | --- |
| Cap conjunt de dades extern | Les proves automàtiques (`tests/`) funcionen amb dobles deterministes (*mocks*) i les comprovacions en viu (`scripts/aina_check.py --live`) utilitzen el conte propi «El drac petit». *(TODO-humà: actualitzar si es fa alguna avaluació amb dades externes dissabte al matí.)* | Codi i contes propis de l'equip |
