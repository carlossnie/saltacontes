# Fitxa de tancament de la presentació

Pujar a Discord i enviar per correu a `events@eurecat.org` el **dissabte 12 de desembre, de 12:00 a 14:00**
(`docs/event/rules.md`; plantilla del correu: `email-organitzacio.md`). Diapositiva oficial a omplir:
`plantilles/Fitxa_tancament_EquipXX.pptx` (una diapositiva: número i nom d'equip, resum de ≤ 200 paraules, selfie,
enllaços a presentació, codi, vídeo de demo i models).

## Pendents abans d'enviar (`TODO-humà`)

- Fer la selfie de l'equip dissabte al matí (tothom amb cares llegibles) i inserir-la al `.pptx`.
- Omplir les URL de vídeo de la demo (YouTube/Vimeo no llistat, renderitzat des de `video/`), presentació (Drive/Dropbox amb accés públic d'enllaç) i codi (GitHub privat compartit amb el jurat).
- Verificar que els 4 models d'Aina continuen responent a la passarel·la (`python scripts/aina_check.py --live`).
- Completar els enllaços i la selfie pendents a `Fitxa_tancament_Equip15.pptx` (ja preparada a partir de `plantilles/Fitxa_tancament_EquipXX.pptx`) i revisar-ne la visualització abans d'enviar.

## Camps

| Camp | Valor | Estat |
| --- | --- | --- |
| Número i nom de l'equip | Equip 15 · MondongoTV | fet |
| Nom del projecte | Saltacontes | fet |
| Repte | Repte 1 (Eines d'IA per a la creació de continguts en català) | fet |
| Resum del projecte (≤ 200 paraules, català) | a sota | fet |
| Selfie de l'equip | TODO-humà | fer-la dissabte al matí (tothom amb cares llegibles) i inserir-la al `.pptx` |
| URL del vídeo de la demo | TODO-humà | YouTube o Vimeo, **no llistat**. [Instruccions per generar l’MP4](../../video/pla-b.md) |
| Enllaç a la presentació | TODO-humà | Google Drive o Dropbox, «tothom amb l'enllaç pot veure»; comprovar en finestra privada |
| URL del codi | TODO-humà | repositori GitHub privat compartit amb els comptes del jurat que indiqui l'organització |
| URL dels models (opcional) | Cap (fem servir els models d'Aina via API, sense reentrenament) | fet |

## Resum del projecte (català; límit 200 paraules)

> **Saltacontes · Contes que es mouen amb la teva veu.** Molts infants —sobretot a les aules d'acollida— tenen dificultats lectores en català i el professorat té poc temps per escoltar-los.
>
> **Què fa.** Des de dues portes (*Llegir* i *Escriure*), tema clar/fosc i *Configuració* (perfil, *Armari* giratori, llengua, accent, 3 estils natius i accessibilitat), la biblioteca (226 contes actius) ofereix lectura guiada per veu amb aturada automàtica i repàs dirigit (halo immediat, guia dins la paraula i paraules confirmades): l'escena 2D s'anima sense creus vermelles, amb «Escolta el conte», «Al meu aire», «Pràctica de pronunciació» opcional i pistes en llengua materna. A *Escriure*, l'infant crea històries animades amb continuïtat entre pàgines, revisió amable d'escriptura, adhesius emoji, dibuixos SVG, narració i vídeo. *Parlar* reexplica per veu, *Jocs* té 4 jocs de vocabulari (40 paraules), i *Mestres* (tasques, grups, Classroom, CSV/PDF) i *Famílies* mostren informes en directe sense IA.
>
> **Per a qui i privacitat.** Infants de 3 a 12 anys, mestres i famílies; sobrenom i codi de classe en memòria, ajustos locals, sense comptes ni àudio desat.
>
> **Models d'Aina.** Whisper, ALIA, SalamandraTA i Matxa (API d'Aina) escolten, interpreten, tradueixen i parlen en català; el codi valida cada sortida amb alternativa per regles.

## Eines d’IA utilitzades en el vídeo de reserva

Alineat amb [`ia-transparencia.md`](ia-transparencia.md):

- **Ajuda al desenvolupament (fora del producte, amb revisió humana):** Codex (OpenAI) va ajudar a preparar el guió de captura, el muntatge amb Remotion i els subtítols, i Claude Code (Anthropic) va ajudar a refrescar la captura de l'app i la composició `Demo` (≈ 106 s, flux de dissabte: perfil, biblioteca, lectura, escena, pista, escolta, escriptura i informe de mestres; `#199`) (la llista completa d'eines de desenvolupament —Claude Code, Codex i Gemini / Antigravity— figura a `ia-transparencia.md`).
- **Models d'Aina a la captura (via passarel·la API d'Aina):** `matxa-tts-ca` (català central) genera la veu sintètica de lectura usada a la captura de reserva (sense veus humanes), i el prototip gravat fa servir els mateixos 4 models del producte (`whisper-large-v3-ca`, `alia-40b`, `salamandra-ta-7b` i `matxa-tts-ca`). No s'ha utilitzat cap IA generativa de vídeo.
