# Closing sheet ("Fitxa de tancament de la presentació") — template

Upload to Discord and email to events@eurecat.org on **Sat 12 Dec, 12:00–14:00** (`docs/event/rules.md`; email
template: `email-organitzacio.md`). Official slide to fill: `plantilles/Fitxa_tancament_EquipXX.pptx` (one slide: team
number and name, 200-word briefing, selfie, presentation/code/demo-video/models URLs). Never claim a result we did not measure: re-read the briefing against
`docs/estat.md` and cut whatever does not work with the real models.

## Fields

| Field | Value | Status |
| --- | --- | --- |
| Team number and name | Equip 15 · MondongoTV | done |
| Project name | Saltacontes | done |
| Challenge | Repte 1 (Eines d'IA per a la creació de continguts en català) | done |
| Project briefing (≤ 200 words, Catalan) | below | to write |
| Team selfie | — | take it Saturday morning (everyone, readable faces) |
| Enllaç al vídeo de la demo | — | YouTube o Vimeo, **no llistat**. [Instruccions per generar l’MP4](../../video/pla-b.md) |
| Presentation link | — | Google Drive or Dropbox, "anyone with the link can view"; check it opens in a private window |
| Code URL | — | private repo shared with the jury accounts the organisers give us |
| Models URL (optional) | — | leave empty unless we fine-tune a model |

## Briefing (Catalan; limit 200 words: count before sending)

> **Saltacontes · [frase d'una línia].** [El problema, amb una xifra amb font si en tenim.]
>
> **Què fa.** [El flux de la demo en dues o tres frases, amb un exemple concret entre cometes.]
>
> **Per a qui.** [Usuaris i impacte.]
>
> [Models d'Aina] escolten, entenen i parlen en català. [Una frase sobre com el codi controla el model.]

Before sending:
- Name only the AINA models that really answered through the gateway (`python scripts/aina_check.py --live`).
- Count the words: `sed -n '/^> /p' docs/entrega/fitxa-tancament.md | sed 's/^> //; s/\*\*//g' | wc -w`.
- Vídeo de reserva. Eines d’IA utilitzades en la preparació: Codex (guió de captura, muntatge amb Remotion i subtítols). Matxa genera la veu que es fa servir per provar la lectura al prototip.
