# Contract: scene scripts, catalogue and tales

Shared by `backend/app/domain/` (produces and validates), `features/llegir` and `features/escriure` (serve), and
`frontend/comu/escena.js` (plays). Change it only together with all of them and their tests.

## Scene (`escena`)
```jsonc
{
  "text": "El drac vola per sobre del castell.",     // the sentence it comes from
  "lloc": "castell",                                  // llocs id, or null (keep the previous place)
  "personatges": [{ "id": "drac", "emocio": null }],  // personatges ids, ≤ 4, unique; emocio: emocions id or null
  "accions": [                                        // ≤ 4, played in order
    { "qui": "drac", "fa": "volar", "relacio": "sobre", "desti": "castell" }
  ]                                                   // qui: a character on stage; fa: accions id;
  ,"extres": [                                        // optional, ≤ 4: things beyond the catalogue (Escriure)
    { "paraula": "barret", "emoji": "👒", "qui": "nena", "on": "cap" }
  ]                                                   // emoji: a sticker, or null (a sign with the word);
}                                                     // qui: who wears/holds it, or null; on: cap|cos|ma|terra
```
- `extres` (#90): what the sentence names that the catalogue does not, so Escriure can draw anything. Produced by
  code only (`domain.dibuixos.extres`, never by the model): a word that reads as a noun (after a determiner or a
  wearing verb) and is not a catalogue form. `emoji` comes from Unicode CLDR's Catalan names
  (`backend/app/data/emoji_ca.json`, built by `scripts/emoji_ca.py`, with a blocklist of emoji a child never sees).
  `qui` is set when the sentence says it is worn or held («portava», «duia», «tenia», «amb»…), from the character
  named before it or the previous scene's; that character is then on stage. `on`: `cap` (hats, crowns, glasses),
  `cos` (clothes, bags), `ma` (anything held), `terra` (a thing or creature on its own, which enters and hops).
  A sentence with only extres still gets a scene. Extres never add actions.
- Every id is in `backend/app/data/cataleg.json`; `domain.escena.valida` drops anything else (and returns `None` when
  no character and no place is left).
- The scene shows **only** what the sentence says (product rule). Producers: `domain.escena.regles` (rules) and the
  `escriure_escenes` prompt (ALIA). A model scene goes through `valida` (ids) and then `ancora` (grounding): every
  character, emotion, action, relation and target must be named in the sentence by a catalogue word form. An implicit
  subject may come from the previous scene. If the sentence has unknown words, the model can carry characters forward
  only when the rules identify an implicit subject. The place is the model's if named, else the
  rules'. If the grounded scene misses anything the rules found, the rules' scene is used. ALIA decides structure
  (who does what to whom), never content. Synonyms the model knows only count once added to the catalogue forms.

## Catalogue
- `backend/app/data/cataleg.json`: `{tipus: {id: [Catalan word forms]}}` for `personatges`, `llocs`, `accions`,
  `emocions`, `relacions`. Forms are matched normalised (lower case, no accents; multi-word allowed: "per sobre").
- `frontend/comu/sprites.json`: `{personatges|llocs|emocions: {id: emoji}}`, the last-resort look (the
  `dibuixat` style draws every id and other styles borrow its drawings). A test fails if a
  drawable id has none.
- Adding an id: add it to both files (+ a method in `comu/motor/motor.js` and a case in `comu/escena.js` for a new
  action; a drawing in `comu/motor/estils/dibuixat.js`, tested; other styles borrow it until they draw their own).

## Engine (frontend)
`import { pinta } from "/static/comu/escena.js"` → `await pinta(stageElement, escena, { text: true })` draws the
scene, plays its actions and resolves when done (~2–4 s). Calls on the same element continue one stage: the place
stays when `lloc` is null or unchanged, characters already there stay; a new place starts with only the named
characters. Emptying the element starts a new stage. Consecutive actions with the same verb and no target play
together. `pinta(el, escena, {dibuixa})`: `dibuixa(paraula)` → Promise of an SVG fragment or null, asked for an extra with no emoji
(the sign is swapped for it, rebuilt from shapes only). Engine: `frontend/comu/motor/`; styles: `frontend/comu/motor/estils/` (`?estil=<id>` on the page).
A camera frames each beat (establishing shot of everyone named, closer on the actor of an in-place action, wider
for travel, a small shake on landings) and the light and sky follow the sentence's strongest emotion (`trist` → grey
cloud over the sun and drizzle, `content` → warm light and birds, …). Both are mood only: nothing the text did not
say is added. Reduced motion keeps a fixed wide shot. A style pack may set `llum` (0–1, how strong the mood tint is; default 1) and `ambient: false` (no sky life or mood
light; `ombres` uses its own light) and `nuvol(scale)` (its drawing of a drifting cloud).

## Tale (`backend/app/data/contes/<id>.json`)
```jsonc
{ "id": "drac-petit", "titol": "El drac petit", "nivell": 1,
  "frases": [{ "text": "...", "escena": { /* optional; missing = rule parser, carrying place and protagonist */ } }],
  "pagines": [{ "frases": [0, 1], "escena": { /* optional, only for 2-3 sentence pages; missing = rule parser on the page text */ } }],
  "preguntes": [{ "tipus": "literal|inferencia", "pregunta": "...", "opcions": ["...", "..."], "correcta": 0 }],
  "glossari": { "drac": { "es": "dragón", "uk": "дракон" } } }   // hint fallback when SalamandraTA is down
```
`pagines` is optional (backward compatible): consecutive groups of 1-3 sentence indices covering all sentences in order;
absent = one page per sentence. The API returns each page as `{text, frases, escena}`; a one-sentence page reuses that
sentence's scene.

Tales are invented by the team (or public domain), short sentences, Catalan reviewed by a person. A test checks every
sentence gets a scene and every question is valid.
