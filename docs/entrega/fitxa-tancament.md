# Fitxa de tancament de la presentació

Pujar a Discord i enviar per correu a `events@eurecat.org` el **dissabte 12 de desembre, de 12:00 a 14:00**
(`docs/event/rules.md`; plantilla del correu: `email-organitzacio.md`). Diapositiva oficial a omplir:
`plantilles/Fitxa_tancament_EquipXX.pptx` (una diapositiva: número i nom d'equip, resum de ≤ 200 paraules, selfie,
enllaços a presentació, codi, vídeo de demo i models).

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

> **Saltacontes · Contes que es mouen amb la teva veu.** Molts infants —especialment a les aules d'acollida— tenen dificultats de comprensió lectora en català, i el professorat no té temps d'escoltar llegir cada alumne sovint.
>
> **Què fa.** A *Llegir*, l'infant llegeix en veu alta un conte en pàgines curtes (com «El drac petit»); quan es reconeix la frase, l'escena 2D s'anima com a recompensa, sense creus vermelles, amb àudio en català i pistes en la seva llengua materna. A *Escriure*, inventa una història —«El drac vola per sobre del castell»— i veu animat exactament el que ha escrit; si una paraula no és al catàleg, l'aplicació l'avisa amablement. *Jocs* repassa comprensió i vocabulari, i *Mestres* mostra l'informe de classe en directe (precisió, paraules/min, pistes i encallaments).
>
> **Per a qui.** Infants de 3 a 12 anys (aules d'acollida i primària) i mestres, amb privacitat per a menors (sobrenom i codi de classe, sense desar àudio).
>
> **Models d'Aina.** Whisper, ALIA, SalamandraTA i Matxa escolten, interpreten, tradueixen i parlen en català. El codi valida i ancora cada escena al text amb alternativa per regles si falla l'API.

Abans d'enviar (`TODO-humà`):
- Verificar que els 4 models d'Aina continuen responent a la passarel·la (`python scripts/aina_check.py --live`).
- Comprovar el recompte de paraules: `sed -n '/^> /p' docs/entrega/fitxa-tancament.md | sed 's/^> //; s/\*\*//g' | wc -w`.
- Traslladar els camps i la selfie a `plantilles/Fitxa_tancament_EquipXX.pptx` i reanomenar-lo a `Fitxa_tancament_Equip15.pptx`.

## Eines d’IA utilitzades en el vídeo de reserva

- Codex va ajudar a preparar el guió de captura, el muntatge amb Remotion i els subtítols.
- Matxa va generar la veu que es fa servir per provar la lectura al prototip.
