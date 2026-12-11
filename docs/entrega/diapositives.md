# Guió de diapositives — 5 min + 2 min de preguntes

Muntar la presentació sobre la **plantilla oficial** `plantilles/Presentacio_Equip_XX.pptx` (8 diapositives, ordre
fixat per l'organització; reanomenar a `Presentacio_Equip_15.pptx`). Text breu a pantalla en català: el pes el porta
la demo. Entre claudàtors s'indica el criteri d'avaluació (`docs/event/rules.md`, criteris 1–10). Dues rondes:
mentors a les 14:00 i, si som al top 5, jurat a les 16:35 (mateixos 5 + 2 min).

| # | Diapositiva oficial | Temps | Text a pantalla (català) | Notes per a qui presenta |
| --- | --- | --- | --- | --- |
| 1 | Títol | 0:00–0:10 | **Saltacontes** · *Contes que es mouen amb la teva veu* · Equip 15 (MondongoTV) · TODO-humà: noms de l'equip | Presentar tots els membres de l'equip i indicar qui és el/la Team Leader. [9] |
| 2 | Descripció del projecte | 0:10–0:40 | **El repte a l'aula:** dificultats de comprensió lectora en català, alumnat nouvingut a les aules d'acollida i poc temps del professorat per escoltar llegir cada infant.<br>**La solució:** una plataforma de contes on el que l'infant **llegeix en veu alta** i **escriu** mou l'escena en directe. | Explicar la idea en una frase clara. No citar estadístiques sense font verificada (afegir una xifra oficial només si es valida abans: TODO-humà). [10] |
| 3 | Repte o reptes | 0:40–1:00 | **Repte 1: Eines d'IA per a la creació de continguts en català**<br>• **Fet avui:** lectura guiada amb veu, escriptura animada validada, jocs de comprensió i informe per a mestres, tot provat en viu amb Aina.<br>• **Fortaleses:** motor 2D propi (ràpid i segur), control pel codi i privacitat de menors.<br>• **Límits actuals:** veu central única, memòria en RAM, vocabulari acotat al catàleg. | Deixar clar de seguida per què encaixa al Repte 1: els infants **creen i donen vida** a contingut en català. Ser transparents amb què està fet i què és futur. [1, 2] |
| 4 | Models Aina o altres | 1:00–1:30 | **Components de la solució (API Aina):**<br>• **Whisper** (`whisper-large-v3-ca`): escolta la lectura en català<br>• **ALIA** (`alia-40b`): transforma la història escrita en guió d'escenes<br>• **SalamandraTA** (`salamandra-ta-7b`): pistes en la llengua materna<br>• **Matxa** (`matxa-tts-ca`): llegeix paraules i frases en català<br>*Eines de desenvolupament (fora del producte): Claude Code, Codex, Gemini.* | Mateixa llista exacta que `ia-transparencia.md`. Destacar que els 4 models tenen un rol funcional imprescindible (no decoratiu) i separar clarament les eines d'ajuda al desenvolupament. [3] |
| 5 | Disseny funcional | 1:30–2:00 | **Una mecànica única: el teu català té conseqüències visibles**<br>• **Llegir:** llegeixes la frase → l'escena es mou (recompensa, mai substitut). Errors en ambre suau, mai ✗ vermella.<br>• **Escriure:** «el drac vola per sobre del castell» → es mou exactament així.<br>• **Jocs:** preguntes de comprensió i repàs de paraules consultades.<br>• **Mestres:** precisió, paraules/min, pistes i on s'encalla cada alumne. | Remarcar la pedagogia inclusiva: l'ajuda en llengua materna acompanya sense substituir el català; «Escolta» modela sempre la pronunciació en català. [6, 7] |
| 6 | Disseny tècnic | 2:00–2:30 | **El codi mana; el model omple un buit validat**<br>• Veu → Whisper → alineació tolerant → escena 2D<br>• Text → ALIA → validació i ancoratge al catàleg → motor 2D (4 estils)<br>• **Alternativa per regles** a cada pas: mai no deixa l'infant penjat<br>• **Privacitat de menors:** sobrenom + codi de classe, sense comptes ni àudio desat | Explicar que l'ancoratge (`domain.escena.ancora`) elimina qualsevol element que ALIA inventi fora del text de l'infant. Motor 2D propi = zero vídeo generatiu, cost baix i seguretat total. [7, 8] |
| 7 | Demo en viu | 2:30–4:40 | **Demo en viu** · *«El drac petit» i escriptura lliure* | 1. Inici: sobrenom + codi de classe + llengua materna (ucraïnès).<br>2. **Llegir** «El drac petit»: llegir una frase i veure moure el drac; fallar una paraula → ambre → «Escolta» (Matxa) → pista en ucraïnès (SalamandraTA).<br>3. **Escriure**: «El drac vola per sobre del castell» → s'anima tal qual; canviar la frase o provar «unicorn» → «Encara no sé dibuixar: unicorn».<br>4. **Jocs** i **Mestres**: veure l'informe de la classe actualitzat en directe. [1, 6] |
| 8 | Moltes gràcies | 4:40–5:00 | **Proper pas:** pilot de 6–8 setmanes a una aula d'acollida · gratuït per a mestres<br>**Futur (no implementat encara):** veus multiaccent locals, reexplicar el conte i conversar amb personatges (`CatDecide`), exportació d'informes i persistència en servidors UE.<br>**Moltes gràcies! Preguntes?** | Marcar clarament què és futur. Destacar l'impacte social, el baix cost per escola i la replicabilitat en català. [4, 5, 10] |

## Suport per a preguntes del jurat (només si pregunten)

- **Latències mesurades en viu (11 de desembre, passarel·la Aina):** Matxa + Whisper ~0,9 s (reconeixement 11/11 i 9/9 paraules a «El drac petit» amb veu Matxa), SalamandraTA ~0,4 s, ALIA història → escenes 3–5 s.
- **Límits coneguts (`docs/estat.md`):** Whisper de l'esdeveniment no retorna marques de temps (l'alineació compara text esperat i reconegut; les paraules/min usen la durada de l'enregistrament); lectura provada en viu amb veu Matxa, pendent de provar amb veus infantils reals; Matxa de la passarel·la només ofereix català central; el progrés viu en memòria RAM durant el prototip.
- **Privacitat i seguretat:** sense correus ni comptes d'infants, àudio descartat immediatament després de transcriure'l, filtre de llenguatge inapropiat a *Escriure*, contes i preguntes revisats i fixats al repositori.
- **Escalabilitat i cost:** animació 2D al navegador (cost zero de GPU en generació de vídeo); només crides curtes d'àudio i text a models Aina.

## Pla B

Si falla la xarxa o la passarel·la durant la diapositiva 7, reproduir el vídeo gravat (`video/`) i narrar-lo en directe. Si cal demostrar l'aplicació sense internet, arrencar en mode `mock` (`python scripts/serve.py`) i indicar-ho transparentment.

## Tasques pendents abans de dissabte 12:00 (`TODO-humà`)

- Inserir els noms de l'equip a la diapositiva 1 i traslladar el guió a `plantilles/Presentacio_Equip_XX.pptx` (`Presentacio_Equip_15.pptx`).
- Pujar la presentació a Drive/Dropbox amb accés públic d'enllaç i comprovar-la en finestra privada.
- Assajar la demo amb cronòmetre (màxim 5 minuts) i preparar el vídeo Pla B.
