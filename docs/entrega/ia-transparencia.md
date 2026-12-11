# Transparència sobre l'ús d'IA

Secció «Ús d'IA (transparència)» per incloure al `README.md` i a la presentació, tal com exigeixen les bases:
separant les eines d'ajuda al desenvolupament dels components de la solució (i recursos d'avaluació, si n'hi ha).
El text en català sota la línia es pot copiar directament al `README.md` un cop confirmats els `TODO-humà`.

---

## Ús d'IA (transparència)

**a) Eines d'ajuda al desenvolupament (no formen part del producte).** L'equip revisa, entén i pot explicar tot el
codi i contingut que aquestes eines han ajudat a generar.

| Eina | Per a què | Revisió humana |
| --- | --- | --- |
| Claude Code (Anthropic), assistent de codi | Arquitectura inicial, desenvolupament de backend i frontend, proves unitàries i documentació | Revisió manual de cada *pull request*, execució de `pytest` i comprovació al navegador |
| Codex (OpenAI), assistent de codi | Implementació de funcionalitats, motor 2D i bateria de proves en branques aïllades | Revisió de codi en *pull requests*, proves automàtiques i validació funcional |
| Gemini / Antigravity (Google), assistent de codi | Redacció de documentació d'entrega, revisió i suport al desenvolupament | Revisió humana en *pull requests* i contrast amb l'estat real del projecte (`docs/estat.md`) |
| TODO-humà (altres eines, si n'hi ha) | Confirmar dissabte abans de les 12:00 si algun membre ha usat Copilot, ChatGPT o models de programació de HelmCode, i eliminar les files que no apliquin | Revisió per part de l'equip |

**b) Components de la solució.** Tots els models d'Aina s'invoquen exclusivament des del backend mitjançant la
passarel·la API de l'esdeveniment (sense distribuir pesos ni exposar la clau al navegador). El codi controla tot el
flux: decideix les transicions, valida i ancora les sortides dels models contra el catàleg i les regles del domini,
i ofereix camins alternatius basats en regles (i glossari propi) perquè cap fallada de xarxa o del model deixi
l'infant sense resposta.

| Model (id a l'API) | Origen | Funció | Llicència |
| --- | --- | --- | --- |
| `whisper-large-v3-ca` (`BSC-LT/whisper-large-v3-ca-punctuated-3370h`) | Projecte Aina (BSC) | Transcripció de la lectura en veu alta de l'infant en català (`Llegir`), seguida d'alineació tolerant amb la frase esperada al backend | Apache 2.0 |
| `alia-40b` (`BSC-LT/ALIA-40b-fc-2607`, configurable a `prelude-9b` via `GATEWAY_LLM_MODEL`) | Projecte Aina (BSC) | Interpretació d'històries escrites per l'infant en un guió d'escenes JSON estructurat (`Escriure`), validat i ancorat al text contra el catàleg (amb alternativa per regles) | Per confirmar (fitxa no pública) |
| `salamandra-ta-7b` (`BSC-LT/salamandraTA-7b-instruct`) | Projecte Aina (BSC) | Traducció sota demanda de paraules o frases del conte del català a la llengua materna de l'infant (`Llegir`, amb glossari integrat com a alternativa) | GPL-3.0 |
| `matxa-tts-ca` (`BSC-LT/matxa-tts-v2-ca-central-graphemes`) | Projecte Aina (BSC) | Lectura en veu alta de paraules i frases en català central (`Llegir` i `Jocs`) | GPL-3.0; segons les FAQ d'Aina, només ús no comercial |

> **Nota sobre altres models del repositori:** el codi conté un client preparat per a `catdecide-1`
> (`fabriciocarraro/CatDecide-1`), però **no s'utilitza en cap flux actiu** de la versió entregada (previst com a
> evolució futura per avaluar respostes orals).

**c) Avaluació (no forma part de la solució).**

| Recurs | Per a què | Llicència |
| --- | --- | --- |
| Cap conjunt de dades extern | Les proves automàtiques (`tests/`) funcionen amb dobles deterministes (*mocks*) i les comprovacions en viu (`scripts/aina_check.py --live`) utilitzen el conte propi «El drac petit». *(TODO-humà: actualitzar si es fa alguna avaluació amb dades externes dissabte al matí.)* | Codi i contes propis de l'equip |
