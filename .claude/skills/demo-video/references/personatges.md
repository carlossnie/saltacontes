# Characters, sets and the scene script

The product turns text into a structured script over its own library of characters and sets, and a 2D engine plays
it. The video uses the **same idea**: puppets with known poses and actions, places as layered sets, and a small JSON
script per beat. When the product's library exists (`frontend/` or `backend/app/features/<name>/`), import its
names and drawings so the video and the product show the same dragon.

## The scene script (mirror of the product)

```jsonc
// src/conte/<video>/escenes.json
{
  "drac-desperta": {
    "frase": "El drac obre els ulls i fa un gran badall.",   // the sentence read or written, in copy.ts too
    "lloc": "cova",
    "personatges": [{"id": "drac", "x": 1100, "y": 760, "emocio": "adormit"}],
    "accions": [
      {"qui": "drac", "accio": "despertar", "paraula": "obre", "emocio": "sorpres"},
      {"qui": "drac", "accio": "badallar",  "paraula": "badall"}
    ]
  }
}
```

- `paraula` ties each action to the word that triggers it: when the karaoke recognises that word (reading), or when
  the phrase is typed (writing), the action starts. This is how "the text drives the picture" is enforced in code.
- Action and emotion names are a closed list (below). An action not in the list is a bug in the script, not a reason
  to improvise motion: same rule as the product ("code drives the flow, the model fills a slot").
- If the product's LLM step works, generate these scripts with it from the sentences and pin the output; otherwise
  write them by hand and label the scene `Simulació` where the video claims the AI did it.

## Puppets (cut-out animation)

A character is an SVG made of parts, each with a pivot, layered like paper cut-outs:

```
drac
├─ cua (tail)        pivot at the base, follow-through
├─ ala-darrera       pivot at the shoulder
├─ cos (body)        root: position, squash/stretch, breath
│  ├─ cap (head)     pivot at the neck; tilts with emotion
│  │  ├─ ulls        blink, look-at (pupils offset towards a target)
│  │  ├─ celles      emotion
│  │  └─ boca        mouth shapes: closed · open small · open big · smile · O
│  └─ potes          pivot at the hips; walk cycle
└─ ala-davant
```

```tsx
type Pose = Partial<Record<'cos' | 'cap' | 'cua' | 'ala' | 'potes', {rot?: number; dx?: number; dy?: number; sx?: number; sy?: number}>>;
// Puppet.tsx: <Puppet who="drac" x y t={onTwos(f)} pose={mix(poses.idle, actionPose(t), w)} emocio="content" mouth={m} lookAt={[x, y]} />
```

- **Poses per emotion** (`emocio`): `content`, `trist`, `sorpres`, `espantat`, `enfadat`, `adormit`, `pensatiu`.
  Each is a set of part offsets (brows, mouth, head tilt, body lean) plus an optional emotion mark (heart, `!`, `?`,
  `z`). Switch emotions with a short anticipation and a spring, never a cut.
- **Actions** (`accio`): `aparèixer`, `caminar`, `córrer`, `saltar`, `volar`, `nedar`, `seure`, `despertar`,
  `badallar`, `riure`, `plorar`, `saludar`, `menjar`, `amagar-se`, `buscar`, `donar`, `abraçar`, `cridar`, `dormir`.
  Each is a function `(t, from, to) → {x, y, pose}` with anticipation and follow-through built in. Prepositions in
  the text become path modifiers: `per sobre de X` (arc above X's top), `per sota de`, `darrere de` (behind in z,
  partly hidden), `cap a` (towards), `al voltant de` (circle).
- **Lip flap**: the mouth follows the voice's loudness. `useAudioData` + `visualizeAudio` from
  `@remotion/media-utils` on that character's clip; map volume to the 3 open shapes, on twos. Close the mouth on
  silences longer than 3 frames.
- **Blink and breathe always**, seeded per character so two characters never blink together.
- One `<Boil>` around the whole puppet; colour fills under the ink, the ink on top.

### Starter cast (all ours, invented)

| Id | Who | Look | Voice |
| --- | --- | --- | --- |
| `nur` | The reader: 8, newcomer, curious | Big eyes, yellow raincoat, a backpack; drawn simply and warmly | A light Matxa voice (or consenting adult) |
| `drac` | The tale's dragon: friendly, clumsy, sleepy | `tomaquet` body, round belly, tiny wings, big nose | Matxa voice, deeper, played a bit slower |
| `mussol` | The owl who asks questions (retelling game) | `pruna`, round, big glasses | Matxa, calm |
| `mestra` | The teacher | Simple shapes, cardigan, a mug | Matxa, central |
| `companys` | Classmates watching on the board | 3–4 small varied silhouettes, from behind | none |

Design them simple enough to draw consistently in every pose: round shapes, a clear silhouette, at most 3 colours
plus skin. Keep each character's SVG in `kit/personatges/<id>.tsx` with its parts exported separately.

## Sets (`lloc`)

Each place is 3–4 parallax layers drawn with rough shapes and wash fills: sky, far (hills, the castle), middle
(trees, the cave mouth), ground. Camera pans move far layers at ×0.3, middle ×0.6, ground ×1.

Starter places: `cova` (cave), `castell` (castle on a hill), `bosc` (forest), `mar` (sea and a boat), `poble` (village
square), `aula` (classroom with the digital board), `casa` (kitchen table at home, family reading together).

Set dressing that idles: clouds drifting (linear is fine, they are constant), grass and flags wiggling with noise,
smoke curling, water lines boiling.

## The real product inside the story

When a scene shows the product's screen (a captured `frontend/` video), put it inside a drawn tablet held by Nur, or
on the classroom board in `aula`. The puppets live outside the device; the capture stays crisp and unboiled. A drawn
hand can tap a word on the screen in sync with the capture.
