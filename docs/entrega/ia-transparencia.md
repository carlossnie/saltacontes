# Transparència sobre l'ús d'IA

Secció «Ús d'IA (transparència)» per incloure al `README.md` i a la presentació, tal com exigeixen les bases:
separant les eines d'ajuda al desenvolupament dels components i dades de la solució i dels recursos d'avaluació.
El text en català sota la línia es pot copiar directament al `README.md` un cop confirmats els `TODO-humà`.

## Pendents abans de l'entrega (`TODO-humà`)

- Confirmar dissabte abans de les 12:00 si algun membre ha usat altres eines d'IA de desenvolupament (Copilot, ChatGPT o models de programació de HelmCode) i ajustar la taula `a)`.
- Verificar els drets de reutilització i atribució dels 206 contes actius i 144 portades web recopilats dels quatre portals externs sense llicència explícita al repositori (`Racó de Contes`, `Contes en Català`, `Contes.cat`, `Cultura Pagesa`), i decidir amb els mentors si es mantenen a la demo, si les portades web se substitueixen per portades procedurals (`scripts/genera_portades.py --only-generated`) o si es limita la biblioteca publicada als contes propis i de domini públic (`Viquitexts`).
- Confirmar la llicència pròpia de «El drac petit» (`backend/app/data/contes/drac-petit.json`, actualment sense camp `llicencia`) i validar la procedència històrica exacta de `backend/app/data/emoji_ca.json` (reproduït byte a byte amb `cldr-annotations-full@49.0.0` sota Python 3.12, pendent de confirmació històrica i vistiplau final de l'atribució Unicode License v3).
- Actualitzar la secció `c)` si es fan proves d'avaluació amb veus reals de l'equip (`scripts/reading_trials.py`) o amb dades externes dissabte al matí.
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

**b) Components de la solució (models d'IA i dades del producte).** Tots els models d'Aina s'invoquen exclusivament
des del backend mitjançant la passarel·la API de l'esdeveniment (sense distribuir pesos ni exposar la clau al
navegador). El codi controla tot el flux: decideix les transicions, valida i ancora les sortides dels models contra
el catàleg i les regles del domini, saneja qualsevol SVG generat i ofereix camins alternatius basats en regles (i
glossari o cartells propis) perquè cap fallada de xarxa o del model deixi l'infant sense resposta.

| Model (id a l'API) | Origen | Funció i fluxos | Llicència |
| --- | --- | --- | --- |
| `whisper-large-v3-ca` (`BSC-LT/whisper-large-v3-ca-punctuated-3370h`) | Projecte Aina (BSC) | Transcripció de la lectura en veu alta en català a **Llegir** (per frase i seguiment en directe `segueix`, amb alineació tolerant al backend) i de la reexplicació i respostes orals a **Parlar** | Apache 2.0 |
| `alia-40b` (`BSC-LT/ALIA-40b-fc-2607`, configurable a `prelude-9b` via `GATEWAY_LLM_MODEL`) | Projecte Aina (BSC) | A **Escriure**: interpretació d'històries en un guió d'escenes JSON estructurat (`/api/escriure/escenes`, validat i ancorat al text contra el catàleg, inclòs el mapatge de verbs desconeguts a l'acció del catàleg més propera només si el model cita la paraula present a la frase i l'ús d'adhesius `extra:<paraula>` com a subjecte o destí; alternativa per regles si falla o cobreix menys que les regles) i dibuix d'adhesius SVG senzills per a paraules sense emoji (`/api/escriure/dibuix`, sanejat a formes vectorials bàsiques i desat a la memòria cau de sessió; si falla o és en mode `mock`, es manté un cartell amb la paraula). A **Parlar**: generació de respostes amables i avaluació oral (amb alternativa per regles) | Per confirmar (fitxa no pública) |
| `salamandra-ta-7b` (`BSC-LT/salamandraTA-7b-instruct`) | Projecte Aina (BSC) | Traducció sota demanda de paraules o frases del conte del català a la llengua materna de l'infant a **Llegir** (mode guiat i «Lectura lliure», amb glossari integrat com a alternativa) | GPL-3.0 |
| `matxa-tts-ca` (`BSC-LT/matxa-tts-v2-ca-central-graphemes`) | Projecte Aina (BSC) | Lectura en veu alta de paraules, pàgines i respostes en català central a **Llegir** («Escolta el conte» i paraules tocades), **Escriure** (narració de cada frase mentre s'anima i durant l'exportació a vídeo via `/api/tts`, desactivable amb «Veu i sons»; si la veu falla, l'escena continua en silenci amb el text visible), **Jocs** (repàs de vocabulari) i **Parlar** (veu del personatge). El backend també admet `projecte-aina/matxa-tts-cat-multiaccent` (CC BY-NC) en local (`TTS_PROVIDER=local`) per als 4 accents del perfil | GPL-3.0; segons les FAQ d'Aina, només ús no comercial |

**Resum de models per flux:**
- **Llegir** (biblioteca unificada de 226 contes, lectura guiada amb seguiment en directe, «Escolta el conte» i «Lectura lliure»): `whisper-large-v3-ca`, `salamandra-ta-7b`, `matxa-tts-ca`.
- **Escriure** (escenes del catàleg, narració, adhesius emoji fora de línia, dibuix SVG sota demanda, sons i exportació a vídeo): `alia-40b` per a escenes JSON (`/api/escriure/escenes`, amb mapatge de verbs fora del catàleg a l'acció més propera ancorat a la paraula de la frase i accions sobre adhesius `extra:<paraula>`, tot validat per codi; alternativa per regles si falla o cobreix menys que les regles) i per a adhesius SVG de paraules sense emoji (`/api/escriure/dibuix`, sanejat per codi i en memòria cau; alternativa: cartell amb la paraula); `matxa-tts-ca` per narrar cada frase en veu alta mentre s'anima i a la gravació del vídeo (`/api/tts`, desactivable; si no respon, continua en silenci amb el text). Sense cap crida a models d'IA: adhesius emoji instantanis fora de línia (`emoji_ca.json`, amb llista de bloqueig infantil), anàlisi determinista d'adjectius (mida i color), nombres, negació i ambient/clima (`domain/atributs.py`), efectes sonors sintetitzats localment al navegador amb WebAudio (`frontend/comu/so.js`) i exportació local a vídeo MP4/WebM amb *canvas* i `MediaRecorder` (`frontend/comu/gravacio.js`, sense pujar res al servidor).
- **Parlar** (reexplicar el conte al protagonista i respondre preguntes per veu): `whisper-large-v3-ca`, `alia-40b`, `matxa-tts-ca` (alternativa per regles).
- **Jocs** (comprensió i repàs de vocabulari): `matxa-tts-ca` (preguntes fixades als contes curats i generades determinísticament per codi per als contes del corpus).
- **Mestres** (informe de classe i assignació de contes) i **Famílies** (informe només lectura d'un infant): sense models d'IA (agregació al backend en memòria).

> **Nota sobre altres models del repositori:** el codi conté un client preparat per a `catdecide-1`
> (`fabriciocarraro/CatDecide-1`), però **no s'utilitza en cap flux actiu** de la versió entregada (previst com a
> evolució futura).

**Dades i recursos integrats a la solució (fixats al repositori; cap dependència externa en directe a la demo):**

| Recurs | Origen | Funció al producte | Llicència / estat de drets |
| --- | --- | --- | --- |
| Contes curats propis (8 contes a `backend/app/data/contes/`) | Equip MondongoTV (Saltacontes) | Contes destacats a **Llegir**, **Jocs**, **Parlar**, **Mestres** i **Famílies**, amb escenes 2D, preguntes i glossari propis | `CC BY 4.0` (3 contes) i `CC BY-SA 4.0` (4 contes) documentades als JSON; `drac-petit.json` sense camp `llicencia` *(TODO-humà: confirmar llicència pròpia)* |
| Contes de domini públic de Viquitexts (1 curat + 11 actius del corpus; 12 al JSON del corpus) | Viquitexts (`https://ca.wikisource.org`), recopilats fora de línia amb `scripts/scrape_corpus_contes.py` | Biblioteca unificada (clàssics, faules i llegendes en català) | Domini públic (obres originals); edició Viquitexts `CC BY-SA 4.0` (documentada a `la-princesa-i-el-pesol.json`) |
| Corpus de contes de 4 portals catalans (206 contes actius a `backend/app/data/corpus_contes.json`) | Recopilats fora de línia amb `scripts/scrape_corpus_contes.py` de `Racó de Contes` (`racodecontes.cat`, 88), `Contes en Català` (`contesencatala.com`, 54), `Contes.cat` (`contes.cat`, 52) i `Cultura Pagesa` (`culturapagesa.cat`, 12) | Biblioteca ampliada (226 contes totals amb els 9 curats) integrada a **Llegir**, **Jocs**, **Parlar**, **Mestres** i **Famílies** | **No verificada al repositori** (només consten `font_nom` i `font_url`). *(TODO-humà: verificar drets de reutilització i atribució amb l'equip/mentors abans de publicar)* |
| Portades de la biblioteca (226 imatges 400×400 WebP a `frontend/comu/portades/`) | Generades fora de línia amb `scripts/genera_portades.py` (Pillow, sense IA generativa): 82 il·lustracions procedurals pròpies (9 curats + 73 del corpus) i 144 harmonitzades de portades web dels portals (`portada_origen: "web"`) | Targetes de biblioteca, selectors de contes i fons de suport a **Llegir** quan una pàgina del corpus no té escena 2D | Les 82 procedurals són pròpies de l'equip; per a les 144 d'origen web, **drets no verificats** *(TODO-humà: validar permisos o regenerar-les procedurals amb `--only-generated`)* |
| Diccionari català d'adhesius emoji (`backend/app/data/emoji_ca.json`, 4.986 entrades) | Generat fora de línia amb `scripts/emoji_ca.py` a partir d'Unicode CLDR en català (`cldr-annotations-full`, `annotations/ca/annotations.json`), amb filtre infantil (`BLOC`) i preferències pròpies (`PREFERIT`) | Adhesius emoji instantanis i fora de línia per a paraules fora del catàleg a **Escriure** (`domain/dibuixos.py`) | Unicode License v3 (`SPDX: Unicode-3.0`, *Copyright © 1991-2026 Unicode, Inc.*); reproduït byte a byte amb `cldr-annotations-full@49.0.0` sota Python 3.12 (vegeu nota d'atribució i comprovació a sota) *(TODO-humà: confirmar la procedència històrica exacta i el vistiplau de l'equip sobre l'atribució)* |
| Catàleg visual 2D i glossari de suport (`backend/app/data/cataleg.json`, `domain/corpus.py`) | Equip MondongoTV (Saltacontes) | Personatges, llocs, accions, emocions, estils vectorials propis i traduccions bàsiques de suport fora de línia | Codi i recursos propis de l'equip |

> **Atribució i comprovació reproduïble de CLDR (`backend/app/data/emoji_ca.json`):**
> - **Llicència i text d'atribució (fonts oficials):** el paquet `cldr-annotations-full` (The Unicode Consortium) es publica sota **Unicode License v3** (`SPDX-License-Identifier: Unicode-3.0`, *Copyright © 1991-2026 Unicode, Inc.*; el fitxer `LICENSE` del paquet conté *Copyright © 2001–2026 Unicode, Inc.*). La llicència autoritza copiar, modificar i distribuir les dades sempre que l'avís de drets d'autor i permisos acompanyi les còpies o figuri a la documentació associada, i prohibeix utilitzar el nom d'Unicode per promocionar el producte sense autorització prèvia per escrit. Fonts: [Unicode CLDR](https://cldr.unicode.org/), [unicode-org/cldr-json](https://github.com/unicode-org/cldr-json), [cldr-annotations-full (npm)](https://www.npmjs.com/package/cldr-annotations-full), [Unicode License v3](https://www.unicode.org/license.txt) i [Unicode Terms of Use](https://www.unicode.org/copyright.html).
> - **Versió provada i resultat:** s'ha contrastat `backend/app/data/emoji_ca.json` (`4.986` entrades, `107.621` bytes, SHA-256 `318a9b94a6e009a1cb1d8d19bb9dc465ca08d9f0bb2146a7826eeceab9be9179`) amb `cldr-annotations-full@49.0.0` (`cldrVersion: 49`, `unicodeVersion: 16.0.0`, publicat `2026-10-22`, integritat npm `sha512-AYFll+64o58nWlCq+EEmQE1G+zyw6avVdYlsr4edLEQ3tTb7tVldu2ICD4bbCyx62cchP4j5lUtXLbFqajqgbg==`) executant el generador existent (`scripts/emoji_ca.py`) en un directori temporal fora del repositori:
>   - Amb **Python 3.12.3** (`unicodedata.unidata_version == 15.0.0`): sortida **idèntica byte a byte** (`4.986` entrades, `107.621` bytes, mateix SHA-256).
>   - Amb **Python 3.14.4** (`unicodedata.unidata_version == 16.0.0`): `5.005` entrades (`107.992` bytes, SHA-256 `0d11020e1e247b27fcc38ec73af6794e484f6f9af8690280f19ad7bff06331b0`; +19 entrades i 9 valors diferents), perquè `bloquejat()` comprova `unicodedata.category(e[0]) != "So"` i descarta 7 pictogrames introduïts a Unicode 16.0 quan s'executa amb taules Unicode 15.x.
>   - Com a control negatiu, la versió estable anterior `cldr-annotations-full@48.2.0` (`cldrVersion: 48`) no coincideix tampoc amb Python 3.12.3 (`4.991` entrades, `107.707` bytes, SHA-256 `8112d35495649e0a8e4b507afcf3694b3496ca951cbe97c9639b196076a4ae09`).
> - **Comprovació reproduïble (sense modificar el repositori):**
>   ```bash
>   TMP=$(mktemp -d)
>   (cd "$TMP" && npm pack cldr-annotations-full@49.0.0 && tar -xzf cldr-annotations-full-49.0.0.tgz)
>   python3.12 -c "import importlib.util; from pathlib import Path; spec=importlib.util.spec_from_file_location('emoji_ca','scripts/emoji_ca.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.OUT=Path('$TMP/emoji_ca.json'); m.ROOT=Path('$TMP'); m.main(Path('$TMP/package'))"
>   cmp -s backend/app/data/emoji_ca.json "$TMP/emoji_ca.json" && sha256sum backend/app/data/emoji_ca.json "$TMP/emoji_ca.json"
>   rm -rf "$TMP"
>   ```
> - **Coincidència reproduïble vs. procedència històrica:** la coincidència byte a byte confirma que el fitxer fixat és **tècnicament reproduïble** a partir de `cldr-annotations-full@49.0.0` amb Python 3.12 (`unidata 15.0.0`), però **no demostra la procedència històrica** (el repositori no desa cap *lockfile*, *hash* de paquet ni registre d'execució de la generació original al *commit* `f1319eb` / PR `#94`, i una versió preliminar amb el mateix `annotations/ca/annotations.json` podria donar un resultat idèntic). *(TODO-humà: confirmar amb l'equip la procedència històrica del fitxer generat i aprovar l'avís d'atribució abans de l'entrega.)*

**c) Avaluació (no forma part de la solució).** Aquests recursos s'usen només per provar i verificar l'aplicació, no
es distribueixen com a dades del producte final ni s'envien a tercers.

| Recurs | Per a què | Llicència |
| --- | --- | --- |
| Dobles deterministes (*mocks*) i contes curats del repositori (`tests/`, `scripts/mobil.py`) | Proves automàtiques (`pytest`, sense xarxa) i comprovacions visuals mòbils sobre la biblioteca fixada | Codi i contes propis de l'equip (i Viquitexts CC BY-SA 4.0 per a «La princesa i el pèsol») |
| Sondes sintètiques de connectivitat (`scripts/aina_check.py --live`) | Comprovació en viu dels 4 components Aina a la passarel·la amb frases mínimes («Respon només: ok», «Bon dia») i 1 s d'àudio de silenci sintètic | Codi propi de l'equip |
| Plantilla de proves de lectura de l'equip (`scripts/reading_trials.py`) | Genera un qüestionari fora de línia a partir dels 9 contes curats per registrar proves manuals de veu; no emmagatzema àudio al repositori. *(TODO-humà: actualitzar aquesta taula si s'afegeix algun conjunt de dades extern o registre de proves dissabte al matí.)* | Codi propi de l'equip |
