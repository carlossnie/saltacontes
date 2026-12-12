# Identity sheets — what each subject must be (style-independent)

The style may change line, colour shading, light and texture. It may **not** remove a must-have trait, change the
body plan, or recolour the canonical colour. Order of work: identity → silhouette test → vector rendering → detail.

**Silhouette test:** fill the drawing black at 25 % size; a 4-year-old names it in one second. **Profile test:** the
must-have traits are visible facing right (the engine's default). **Swap test:** cover the caption; an adult who
only sees the scene writes the same subject and place as the sentence.

## Characters (`personatges`)

| Id | Archetype | Must-have traits (never drop) | Canonical colour | Detail layer (vector) |
| --- | --- | --- | --- | --- |
| `drac` | Winged (4 legs) | Long snout with nostrils, 2 horns, row of back spines, bat-like membrane wings with finger ribs, long tail with a spade/arrow tip, 4 clawed legs, plated belly | Green (or red if the tale says) with a sun-yellow belly | Belly plate bands, scale patches as rounded rhombs, wing membrane panels in 2 values, nostril puff, little fang-free smile |
| `princesa` | Biped | Crown or tiara, long dress (trapezoid), long hair | Dress pink or as the tale says | Crown gems, dress folds and hem band, hair locks, sleeves |
| `cavaller` | Biped | Helmet with visor, armour, shield or sword (rounded, no blood), plume | Silver-grey armour, coloured plume and shield | Rivets, plate segments, shield emblem (simple shape), cape |
| `bruixa` | Biped | Pointy hat with brim, robe/cape, broom (if the tale has one) | Violet/black robe, never scary | Hat band and buckle, robe stars, patched cape, friendly round nose |
| `nena` | Biped | Child proportions, girl clothes or hair as the tale says | Inclusive skin tones, varied hair | Hair locks/bows, shirt pattern, shoes, cheeks |
| `nen` | Biped | Child proportions, distinct from `nena` (hair shape, clothes) | Inclusive skin tones | Hair tufts, t-shirt stripe, sneakers |
| `gat` | Quadruped | Pointed ears, whiskers, long tail, cat nose/mouth | Orange, grey or black | Stripes, paw toes, inner ear pink, whisker dots |
| `gos` | Quadruped | Floppy or upright ears, snout with dark nose, wagging tail | Brown/beige | Collar with tag, spots, tongue (when happy) |
| `ocell` | Winged (2 legs) | Beak, feathered wings, 2 thin legs, tail feathers | Bright (yellow, blue, red) | Feather rows, wing tips, crest. **Our own design**, never a look-alike of the channel's birds |
| `peix` | Swimmer | Fish body, tail fin, dorsal + side fins, gills, round eye | Orange (or as the tale says) | Scale arcs, fin stripes, gill line, bubbles |
| `llop` | Quadruped | Long snout, upright pointy ears, bushy tail, grey fur | Grey with lighter belly | Fur tufts on cheeks and chest, soft smile, no teeth |
| `conill` | Quadruped (hops) | Very long upright ears, round fluffy tail, buck-tooth-free face, twitchy nose | White, grey or brown | Inner ear pink, whisker dots, paw pads |

Every character: big head (⅓–½ height), big eyes with glints, friendly expression, all six emotion faces.

## Places (`llocs`)

| Id | Must-have identity elements | Hero object (`objecte`) | Detail layer |
| --- | --- | --- | --- |
| `castell` | Towers, battlements, gate, flags, walls | Castle with 2–3 towers and a gate | Stone rows, arrow-slit windows, cone roofs with tiles, flags waving, moat or path, hills behind |
| `bosc` | Many trees, forest floor | A big tree in the mid layer | 3 greens of foliage clusters, trunks with bark lines, mushrooms, ferns, flowers, leaves falling |
| `mar` | Open water to the horizon, waves | Waves band (+ a far boat or island only if the tale has it) | Foam caps, wave layers, sparkles, distant gulls (allowed ambient), horizon haze |
| `platja` | Sand, sea edge, sun | Shoreline | Shells, pebbles, sand ripples, foam line, palm or umbrella only if the tale says |
| `muntanya` | Big peaks, snow tops | The main peak | Rock strata, snow caps, pines, a path, clouds at the peak |
| `casa` | A house (outside) or a room (inside) | House with door, windows, roof, chimney | Window frames, roof tiles, chimney smoke, fence, flowers; inside: bed, table, lamp |
| `escola` | A school building or a classroom | School with clock and door | Clock face, windows, flag; inside: blackboard, desks, books |
| `ciutat` | Many buildings, street | A row of buildings | Windows grid, rooftops, street lamps, cars as distant rounded blocks, trees in pots |
| `riu` | Flowing river between banks | River band | Flow capsules, stones, reeds, a small bridge only if the tale has it |
| `cova` | Rocky cave mouth/interior, dim | The cave mouth (in `davant`) | Rock layers, stalactites as rounded drips, glowing crystals as light source, dust motes |
| `cel` | Sky, clouds, no ground | A big cloud bank | Clouds in 3 depths, sun or moon per situation, birds far away |

## A subject not in the catalogue (new tales)

1. Write its identity sheet here first (archetype, must-have traits, canonical colour, detail layer).
2. Pick the nearest rig archetype; never force it onto a wrong body plan (a snake is not a quadruped: add an
   archetype in `animacio-escenes` instead, in its own task).
3. Until it is drawn, the engine's fallback (`dibuixat` rig or the emoji in `sprites.json`) is better than a
   wrong drawing.
