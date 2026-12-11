# Effects library

The reusable effects are in `video/src/fx/` (`camera.ts`, `effects.tsx`) and the map is in `video/src/mapa/Mapa.tsx`. Composition `Efectes` (`video/src/mapa/Efectes.tsx`, 35 s) shows all of them, in order, on the real map. It also tells the map video's story in short, so it is the starting point for the teaser.

```bash
cd video && python3 scripts/geo.py      # map paths + EMEX figures → src/mapa/geo.json, dades.json
COMP=Efectes npm run stills             # review stills
npm run render:efectes                 # soundtrack (references/sound.md) + MP4
```

## What makes an effect professional here

An effect earns its place when it **says something**: where (pulse), counted (odometer), compared (bars), linked (arc), the part that matters (highlight), someone is speaking (waveform). If you cannot say what it means, cut it.
- **Timing:**
  - Enter with ease-out in 10–16 frames. Exit with ease-in, faster than the entrance.
  - Move the camera and change states with ease-in-out over 36–54 frames.
  - Use springs (damping 14–18) only for things that land: cards, bars, dots.
- **One focus at a time:** at most two things move at once. The next effect starts when the previous one has settled, about half a beat later.
- **Same effect, same meaning,** all the way through. Pulse always means "here", red always means the subject, and an arc always means "this is about that place".
- **Style:**
  - Only the palette: red, pink, greys, black, and the product's own state colours.
  - No glow, bloom, lens flare, particles, glitch, 3D spin or text that bounces letter by letter.
  - Depth comes only from the card's soft shadow and a small tilt as it lands.

## Catalogue

| Effect | Where | Means | Default timing |
| --- | --- | --- | --- |
| **Map draw-on** (`<Mapa drawAt>`) | Hook | "All of Catalonia, town by town": the 947 shapes fade and grow in, outward from the centre, with seeded jitter; comarca borders follow | ≈ 2 s |
| **Camera flight** (`cameraAt`, `toScreen`) | Between scenes | Continuity instead of cuts: zoom in log space, a slight pull-back in the middle of long moves, and the focus point can shift sideways to make room for a card | 54 frames, then hold one beat |
| **Spotlight** (`muniStyle` dimming) | Answer | Everything else steps back | 16 frames |
| **Ripple fill** (`ripple(f, at, dist, speed)`) | Comarca, voice zones | Colour spreads outward from the place asked about, so the map shows cause and place | 9 world units per frame |
| **Pulse** | Landing on a town | "Here": three rings expand and fade | rings 12 frames apart |
| **Leader label** | Town name | The line draws itself from the shape, then the name slides out of a mask, never covering the shape | 12 + 14 frames |
| **Lift card** | Every card | The card rises, un-tilts (rotateX 14° → 0) and its shadow grows as it lands; it leaves downward | spring, damping 18 |
| **Odometer** | Big figures | "Counted": each digit rolls into place, the right-hand ones spin more, staggered by 3 frames | 34 frames |
| **Bars** | Comparison | One scale for all bars; the subject is red and the context grey. Each bar springs out and its value counts with it | 5-frame stagger |
| **Waveform** | Voice | Someone is speaking: bars move only between `from` and `to`, with a soft attack and release | the length of the line |
| **Words** | Statements, the question | Each word rises out of its own mask, 3–6 frames apart. `tight` for a word glued to the next (e.g. a name + its apostrophe suffix) | 14 frames per word |
| **Highlight** | Claims in a text | A highlighter pen sweeps behind the phrase being checked: pink for figures, pale amber for a promise | 12 frames |
| **Arc flight** | Claim → town | A dot travels along an arc from the sentence to its municipality, leaving a dotted trail that fades | 24 frames |
| **Dot drop** | Verdict on the map | The dot falls with its shadow, bounces once and sends one ring; its colour and icon (✓ ✗ ?) give the verdict | 10 + spring |
| **Wipe**, **PinkBars** (`aina/ui.tsx`) | Act changes, decoration | The event's bar motif | 30 frames |

## Gotchas already hit

- The odometer has to be hidden before its start, or it shows "000".
- A chip placed beside a dot can land on top of a card. Check every chip in the stills at the final camera position, not only at the moment it appears.
- An absolute count (`atur`) compared with Catalunya's makes a meaningless bar. Use averages, rates or per-capita values (`lloguer`, `renda`).
- `geo.json` is about 870 kB, and 947 paths per frame render fine. Change only `fill` and `opacity` per frame, and keep the strokes as `vector-effect: non-scaling-stroke`.
