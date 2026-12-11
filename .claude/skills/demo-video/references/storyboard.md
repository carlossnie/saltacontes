# Storyboard: the Saltacontes teaser

The default story for the teaser and the pitch intro. Change the tale, keep the method: one invented child, one
tale, each feature a step of her journey, and in every step **the words first, then the picture reacts**.

All names are invented. Every on-screen word is Catalan and lives in `copy.ts`; the hint word comes from SalamandraTA,
pinned in the repo. Teacher figures are invented and labelled.

## The tale inside the video

A short public-domain-style tale of our own: **«El drac que no volia volar»**. Four sentences, levelled for a
beginning reader (short, concrete verbs, one connector each):

1. «Al cim del turó hi ha un castell.»
2. «A la cova dorm un drac vermell.»
3. «El drac obre els ulls i fa un gran badall.»
4. «Llavors vola per sobre del castell.»

Nur's own written story (the writing scene) reuses the cast: «El drac vola per sobre del castell i saluda la Nur.»

## Teaser (≈ 70 s, 120 BPM, 30 fps: 1 beat = 15 frames, 1 bar = 60 frames)

| Bars | Scene | Picture | Words on screen | Sound |
| --- | --- | --- | --- | --- |
| 0–2 | **Hook** | A picture-book page, grey pencil only, completely still (no boil, the only frozen frame of the video). A drawn finger enters and points at sentence 2 | «Aquest conte no es mou…» then «…fins que algú el llegeix.» | Silence, page rustle, one glockenspiel note |
| 3–4 | **Nur** | Nur in the aula with a tablet, classmates' chatter as scribbles of Catalan around her head that she can't read (wavy lines, not words). She shrinks a little | «La Nur fa tres mesos que és aquí.» | Soft, slightly lost melody |
| 5–9 | **Llegir → es mou** | Reading band shows sentence 2. Karaoke: each word lights as Nur's voice reads. On «dorm» the cave draws on; on «drac» the dragon pops up, asleep, snoring `z`s; on «vermell» the colour washes in. Each recognised word turns green with a star | The sentence only (karaoke) | Nur's voice reading; a sparkle per word; dragon snore |
| 10–14 | **Encallada → pista** | Sentence 3. Nur stumbles on «badall»: amber wavy underline, nothing moves. She taps the word: the speaker icon; Matxa says it; she tries again → recognised → the dragon opens its eyes and gives a huge yawn (anticipation, stretch, squash). Only *after* the try, the hint bubble shows the Arabic word (from SalamandraTA) and one lantern of three goes out | «Primer ho intenta. Després, la pista.» | Gentle "hmm" tone on the stumble (never a buzzer); a big cartoon yawn |
| 15–19 | **Escriure → es mou exactament així** | Nur types on the tablet: «El drac vola». The dragon lifts off and flaps on the spot, unsure. She adds «per sobre del castell»: each phrase gets its coloured underline, the flight path draws on as an arc over the castle and the dragon follows it, with speed lines and a swirl | «Si ho escrius, passa.» then «Si ho escrius bé, passa exactament així.» | Pencil scratch per word, a whoosh along the arc, a timpani "boing" on landing |
| 20–21 | **El guió** (how) | Quick cut-away: the sentence slides into a paper card that fills `personatges: drac · acció: volar · lloc: castell · emoció: content`, then flips into the scene | «La IA entén la frase. El codi la dibuixa.» | Card flip |
| 22–24 | **Parlar** | The owl asks «Què ha fet el drac?» Nur answers aloud (waveform as a little drawn ribbon from her mouth); the owl nods, a heart pops. Then the classroom board: Nur's story plays big for the class, classmates seen from behind cheering | «Llegir, escriure… i parlar en català.» | Owl voice, classroom "ooh", short marimba run |
| 25–28 | **La mestra** | The teacher at her desk with a mug, a drawn notebook page: a hand-drawn line chart of Nur's words-per-minute climbing week by week (dots hopping up), three words she looked up, the sentence where she stuck circled | «Sense escoltar-los un per un, sap on s'encalla cadascú.» · `Dades inventades per a la demo` | Calm music, pencil ticks on each dot |
| 29–31 | **Fet amb Aina** | A drawn flow along a winding path: veu → **Whisper** (escolta i compara) → **ALIA / Salamandra** (entén i fa el guió) → motor 2D (dibuixa) → **Matxa** (llegeix i dona veu), + **SalamandraTA** (pistes) branching off. Each station a little drawn building, the dragon flying along | Model names as plain text | One soft note per station |
| 32–34 | **Tancament** | Page turn back to the opening page, now full colour and alive: the dragon waves from above the castle, Nur on the hill. Title letter-by-letter, the motto, then the team block | **Saltacontes** · «Contes que es mouen amb la teva veu.» · «EQUIP 15 · AinaHack 2026» | Half a second of air, then the theme resolves |

Text-only screens: none. Every scene has a drawing in it; the hook's text sits on the grey page.

## Plan-B demo video (follows the 5-minute pitch)

Same cast and tale, but the middle is the **real product**, captured from `frontend/` with Playwright and framed in
the drawn tablet or board:
1. Hook (10 s, as above).
2. Real reading session: a team member (adult, consenting) reads sentence 2 into the real app; the real animation
   plays. Show the karaoke and the recognised words as the product draws them.
3. Real stumble + hint after the try, real SalamandraTA output.
4. Real writing: type the sentence; the real engine animates it; change one phrase («per sota del pont») and show the
   animation change.
5. Real teacher view (with seeded, labelled demo data).
6. Fet amb Aina + close.

Between real captures, 2–4 s storybook bridges with the puppets keep the tone. If a piece of the product is not ready,
the storybook version stands in, labelled `Simulació`.

## Pacing checks

- About 8 scene changes per minute; never two text lines changing at once.
- The reading sentence is on screen at least (words ÷ 2) + 1 s: a reading sentence is read, not glanced at.
- The voice (Matxa) reads at ~2.3 words/s for the tale: slower than an adult narrator, as for children.
