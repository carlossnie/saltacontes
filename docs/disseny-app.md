# App redesign after login: the paper pages

Plan and record of the redesign of everything a child sees after `entrar/`: the home with two doors, the library,
the reader, the writer, settings, dark mode and accessibility. The landing (`benvinguda/`) and the login (`entrar/`)
are the night; everything after them is a sheet of paper lying in that night.

Built in small PRs to `dev`, each usable alone:

1. **Base**: `comu/paper.css` (tokens light/dark, paper texture, shared pieces), `comu/ajustos.js` (settings store),
   `comu/tema.js` (applies settings before first paint), `comu/personatge.js` (the character), `comu/transicio.js`
   (iris between pages).
2. **Home** `inici/`: the two doors.
3. **Library** `llegir/biblioteca.*`: teacher carousel + grid; contract change for the teacher's mode per tale.
4. **Reader** `llegir/index.html`: the open book.
5. **Writer** `escriure/`: the same book, the right page is a ruled sheet.
6. **Settings** `configuracio/` + profile menu + accessibility settings wired everywhere.

## 1. Tokens

All tokens live in `comu/paper.css` on top of `comu/marca.css` (fonts, golden-angle hues, φ type scale). Area rule
kept: 61.8 % paper (or night in dark mode), 23.6 % covers and pastels, 14.6 % accents.

### Colour (light / dark)

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--fons` | `--paper` `#FCF6E8` | `--nit` `#151933` | the sheet / the night |
| `--full` | `#FFFBF1` | `#D9CFBA` (dimmed cream) | raised paper: doors, book pages, dialogs |
| `--full-2` | `#F4EAD3` | `#C4B89F` | paper behind paper: door frames, page edges |
| `--plec` | `#E6D7B8` | `#8F8470` | folds, the spine, page thickness |
| `--text` | `--tinta` `#2B2118` | `--paper` on the night, `--tinta` on `--full` | |
| `--text-suau` | `hsl(28 14% 36.6%)` | `hsl(42 30% 80%)` | secondary text (AA on its surface) |
| `--llum` | `--girasol` | `--girasol` stronger glow | door light, hover halo, focus ring |
| `--ok` | `--fulla` `#4F7A35` + underline + check | same | words read |
| `--repassa` | `#B7791F` amber + wavy underline | `#E3A33B` | words to practise (never red) |
| `--accio` | `--tomaquet` | `--tomaquet` | mic button, «Fes-ho moure» |

Never pure white and never `#000`: the darkest ink is `--tinta`, the darkest dark is `--nit` (also the iris).

### Paper texture

One SVG `feTurbulence` (fractal noise, base frequency .9, 2 octaves, alpha .05) as a data-URI `background-image`
on `body`, generated once in CSS (no PNG, ~600 bytes). A second, coarser fibre layer (`baseFrequency .02 .4`) at
.035 gives the long paper fibres. «Redueix textures» removes both.

### Type

- **Bagel Fat One**: the logotype, the greeting, the screen title and the tale title on a cover. Nothing else.
- **Andika** everything else; OpenDyslexic (OFL) as an alternative reading font (deferred: not vendored yet, the
  setting falls back to Andika with wider spacing).
- Scale from `marca.css` (`--t0`…`--t6`, ×√φ). Reading text `--t2` on a laptop, `--t1` on a phone, line height 1.7,
  ≤ 45 characters per line. UI text `--t0`.
- Sentence case everywhere; no uppercase labels, no eyebrows, no `→` in buttons, no `·` separators.

### Space, radii, shadows

- Space on φ: `--e1 .382rem`, `--e2 .618rem`, `--e3 1rem`, `--e4 1.618rem`, `--e5 2.618rem`, `--e6 4.236rem`.
- Radii by hierarchy (never one radius everywhere): big cut pieces (book, doors, dialogs) get irregular hand-cut
  corners `1.6rem 2.1rem 1.3rem 1.9rem`; covers `.7rem`; chips `.9rem .7rem 1rem .8rem`; round controls (mic,
  toggle thumb) `50%`.
- Paper shadows are warm and stacked, never a uniform grey: `--ombra-1` (a short contact shadow + a soft spread,
  brown `hsl(28 45% 30%)`), `--ombra-2` (two offset sheets + a long blur) for doors and the book, `--ombra-terra`
  (elliptic contact shadow on the floor). In dark mode the shadows turn `hsl(232 60% 5%)` and the paper gets a warm
  rim light instead.
- No separator lines: headers sit on the same sheet; structure comes from space and layers.

### Design review against the generic tells

- Cream background + serif + terracotta: the cream is the brief's own paper and the type is Andika/Bagel (no serif);
  the accent is tomàquet only on the two actions that matter (mic, «Fes-ho moure»), so it never reads as the
  template accent.
- Identical rounded cards with one grey shadow: replaced by three paper weights with different radii and warm
  stacked shadows; the library grid shows bare covers (no card box) standing on the paper.
- Eyebrows, uppercase, `→`, `·`, numbered markers: none. The page number of the book is a ribbon, not «1 / 8».
- Fade-in on every section: none. The only unasked motion is the character's idle life and the light of the open
  door.

## 2. The character (`comu/personatge.js`)

One module, one SVG rig, the same boy on every page: spiky black hair, freckles, warm yellow skin, orange T-shirt,
dark shorts, tomàquet shoes (after the reference cover of «El Saltacontes»; the raster is not used). Parts: hair
tufts (spring), head (pivot at the neck, spring), eyes (blink, gaze, happy arcs), torso (squash at the hips),
two-segment arms with a mitten hand, two-segment legs with a shoe. Limbs are drawn as thick round strokes with an
ink outline, so the rig scales cleanly from 320 px to 4K. Colours are CSS variables: dark mode gives him a warm rim
light.

Motion follows `animacio-principis-disney`: a fixed-step spring solver (240 Hz) for squash, head lag, hair and arm
follow-through; phase-blocked actions (setup, anticipation, launch, passing, contact, overshoot, settle); one
`requestAnimationFrame` loop for every character on the page, paused when the tab is hidden.

```js
import { crearPersonatge } from "/static/comu/personatge.js";
const p = crearPersonatge(contenidor, { mida: 140, mirant: "front", x: 0 }); // x in px inside contenidor
await p.camina(x);              // walk, steps driven by distance; turns only towards where it goes
await p.corre(x);               // crouch, 3-4 strides, skid stop with dust (≤ 700 ms); walks if the distance is short
await p.gira("front" | "dreta" | "esquerra");
await p.empeny("ma-dreta" | "ma-esquerra", { onContacte }); // push a cover / a page
await p.celebra(tipus?);        // "puny" | "salt-obert" | "voltereta" | "ballet"; random when omitted
await p.reacciona("content" | "sorpres" | "anima");
p.parla(text, { durada });      // paper speech bubble, also announced through an aria-live region
await p.salta(x, y);            // arc jump with anticipation (to a cover in the library)
await p.entra({ x, y });        // into a door / a cover: shrinks with perspective towards the point
p.sosté(null | "micro" | "llibre" | "llapis"); // holds the icon of the reading mode
p.mira(x, y) / p.miraEndavant(); // eyes and head towards a point (page coordinates)
p.repos();                      // idle: breathing, blinks, an occasional look around
p.estat() → { x, mirant, mida } // for the transition to the next page
p.destrueix();
```

Every action resolves when the pose has settled. With reduced motion (system or setting) the travel is a 200 ms
cross-fade to the final pose and celebrations become a short nod. «Amaga el personatge» makes `crearPersonatge`
return a silent stub with the same API (promises resolve at once, `parla` still announces), so no flow breaks.

Continuity: the transition stores `{ x, y, mirant }` (fraction of the viewport) when leaving; the next page starts
the character in the matching pose (home door → library shelf corner; library cover → reader beside the closed book).

## 3. Transitions (`comu/transicio.js`)

```js
import { surt, arriba } from "/static/comu/transicio.js";
surt(url, { x, y, personatge: p.estat() }); // iris closes on (x, y), then navigates
const punt = arriba(elementOrPoint);         // on load: iris opens from that point; focus goes to <h1>
```

- Iris: a fixed overlay in `--nit` with a circular hole (`clip-path: circle()` via a mask on a full-screen element).
  Closing: the hole grows ~6 % first (anticipation), then shrinks to the entry point in 420 ms (`cubic-bezier(.6,0,.8,.2)`).
  Opening on the next page: from 0 to cover the screen in 520 ms with a slight overshoot.
- The departure point and the character's pose go to `sessionStorage["saltacontes.transicio"]` (valid 6 s).
  `comu/tema.js` (a classic script in `<head>`) paints the page in `--nit` before the first frame when that record
  exists, so there is never a flash of the new page.
- Cross-document View Transitions (`@view-transition { navigation: auto; }`) are on where supported only to keep the
  night continuous between documents (a 0 ms root cross-fade); the iris itself is the same overlay in every browser
  (Safari and Firefox included).
- After opening: focus moves to the page's `<h1>` (`tabindex="-1"`) and a polite live region says where the child is.
- Reduced motion: a 180 ms fade through `--nit`, no circle.

## 4. Screens

### Home (`inici/`, served at `/`)

```
laptop 1440×900                                              phone 390×844
 Saltacontes                              (🌐 ca ▾) (◉)        Saltacontes        (🌐) (◉)
                                                              
         Bon dia, Aya! Quin conte despertem avui?               Bon dia, Aya!
                                                                Quin conte despertem avui?
       ┌─────────┐                ┌─────────┐               
       │░░░░░░░░░│ light          │  closed │                 ┌──────┐  ┌──────┐
       │░(boy)░░░│ beam           │  door   │                 │░(◕)░░│  │closed│
       │░░░░░░░░░│                │         │                 └──────┘  └──────┘
       └─────────┘                └─────────┘                   Llegir   Escriure
         📖 Llegir                  ✏️ Escriure                
  ~ ~ ~ paper floor with contact shadows ~ ~ ~                (no key hints on touch)
             [←][→] canvia  [↑] entra   (key hint, first visit only, no touch)
```

- Doors ≈ 38 % of the usable height on a laptop, gap ≈ one door width, centred as a pair.
- The open door: the leaf turns in perspective on a visible hinge, warm radial light inside, a trapezoid beam on the
  floor, three dust motes, a glow on the frame edge. Inside the doors: shelves with spines (Llegir), a pencil and
  moving scribbles (Escriure).
- ← → / A D: run to the other door; ↑ Enter Space: enter. Click/tap a door: run there if needed, then enter.
  Horizontal swipe changes door. Doors are real links with `aria-label`; Tab order works without arrows.
- Greeting (Bagel, `text-wrap: balance`): chosen by date, hour and visit history (§7), never the same twice in a row.

### Library (`llegir/biblioteca.html`)

```
laptop                                                            phone
 ←  Saltacontes       ( 🎤 En veu alta | 📖 Al meu aire )   (◉)     ←  Saltacontes            (◉)
    De la mestra                                                     De la mestra
 ◀  ░▒[cover][cover][cover][cover]▒░  ▶                              [cover][cov…   (drag)
     title    title   title   title                                  Contes  ⏷ 🔍
    Contes  ⏷  🔍                                                    [c] [c]
    [c] [c] [c] [c]                                                  [c] [c]
    [c] [c] [c] [c]                                                  …
    [c] [c] [c] [c]                                                  ‹ 1 2 … 19 ›
              ‹ 1 2 3 … 19 ›                     (boy on shelf)     ┌──────────────────────────┐
                                                                    │ 🎤 En veu alta │📖 Al meu aire│  fixed, safe area
                                                                    └──────────────────────────┘
```

- Mode switch: one big two-position toggle (`role="radiogroup"`), icon + text, saved in `ajustos.mode`; the boy holds
  the mic or the book of the chosen mode. Assigned covers wear a small stamp with the teacher's mode and ignore the switch.
- Carousel: scroll-snap, arrows, drag, keyboard; `mask-image` fade on both ends; covers entering/leaving the
  visible strip scale like a drop (IntersectionObserver → class, CSS transition with overshoot).
- Grid: 12 per page (4/3/2 columns), pagination re-renders only the grid (`?pagina=`, `history.pushState`), filter
  dialog (`<dialog>`, chips with icons), search unfolding from the magnifier (accent-insensitive, debounced).
- Hover/focus: warm halo around the cover + bounce 1 → 1.06 with overshoot.
- Choosing: the boy jumps to the cover, the cover ripples (`feTurbulence` + `feDisplacementMap`), he dives in, the
  cover grows to fill the screen and becomes the closed book of the reader (stored rect → the reader starts the
  closed book from the same place). Reduced motion: a fade.

### Reader (`llegir/index.html`)

```
laptop                                                             phone (portrait: one page at a time)
 ←                                                         (◉)       ←                         (◉)
   ╭───────────────────────────┬───────────────────────────╮         ╭──────────────────────────╮
   │                           │  El drac petit volia      │         │  scene (multiply on      │
   │  scene painted on the     │  volar però tenia por     │  (boy)  │  the paper)              │
   │  paper (multiply, no box) │  de l'altura. 🔊          │         ├──────────────────────────┤
   │                           │                           │         │  El drac petit volia     │
   │                           │          ( 🎤 )           │         │  volar… 🔊        ( 🎤 ) │
   ╰───────────────────────────┴───────────────────────────╯         ╰──────────────────────────╯
     ⌐ (previous)                                   (next) ¬            ⌐                  ¬   (boy in a corner)
```

- The book is the biggest thing (≈ 82 % of the usable width, never touching the edges): spine shadow, page
  thickness on the bottom edge, ribbon bookmark on the top edge showing progress.
- Left page: the engine's stage with `mix-blend-mode: multiply` so the style's white paper becomes our paper, plus
  the spine shading over it. No scene: the cover with the same treatment.
- Right page: the text (Andika `--t2`, line height 1.7, ≤ 45 ch), the «escolta» speaker right after the last word,
  the round tomàquet mic with four states (ready, listening with a ring that breathes with the volume, thinking,
  done). Space or tap.
- Words: live tracking from `seguiment.js` unchanged (latency work #126/#135 kept); read words green + underline +
  small check; missed words amber with a wavy underline, never red; a cascade paints them all if the live preview
  was late. Tap a word: bubble with the home-language hint (`/api/llegir/pista`, `lang`/`dir`) and its voice.
- Entry: after the iris the book is closed; the boy stands right of it and pushes the cover open with his right hand
  (3D turn, the cover bends). Page turns: he pushes with his left hand, the leaf curls as it turns.
- Rewards (En veu alta): a page all green makes the words hop in a wave and the boy nods/claps; a perfect fluent page
  makes him celebrate (random of four) with a short sound. Never a punishment: «Tornem-hi amb les paraules
  ambre?» retries only the amber words.
- Al meu aire: no mic, no marks; the boy turns pages and sometimes (not every page) says one of the 15 lines of §7.
- End: back cover with the boy and «Un altre conte» / «Juguem amb aquest».

### Writer (`escriure/`)

Same book, same boy, same arrows. Right page: a ruled notebook sheet (`textarea` with lines drawn by a repeating
gradient that follows the line height) and the round «Fes-ho moure» button (wand). Left page: the scenes of what was
written. `no_entes`: a gentle dotted underline on those words in a mirror layer with a suggestion bubble, never red.
The boy reacts when the scene comes alive and turns the page for the next part. Video and Classroom stay as today.

### Settings (`configuracio/`)

```
laptop                                                         phone
 ←  Saltacontes                               (🌐 ES) (◉)       ←  Saltacontes      (🌐) (◉)
                 Configuració           [🔍 Busca: lletra…]     Configuració
 ┌──────────────┐╭──────────────────────────────────────╮      [🔍 Busca: lletra, so…]
 │ ☺ Perfil     ═╡ ☺ Perfil                   Restableix│      (☺ Perfil)(📖 Lectura)(🔊 Veu…  sticky, scrolls
 ├──────────────┤│  ╭────╮  El meu sobrenom  [Aya    ]  │      ╭──────────────────────────╮
 │ 📖 Lectura   ││  │boy │  El color  (🟠✓)(🔵)(🟢)(🟣) │      │ ☺ Perfil        Restableix│
 │ 🔊 Veu i so  ││  ╰────╯  Codi de la classe   DEMO   │      │   ╭────╮ (mirror)        │
 │ 🌐 Idioma    ││                                      │      │ El meu sobrenom          │
 │ 🎨 Aparença  ││ 📖 Lectura                Restableix│      │ …                        │
 │ ♿ Accessib… ││  ╭ El drac petit volia volar… 🔊 ╮   │      ╰──────────────────────────╯
 │ 🔒 Privacitat││  Com llegeixo (🎤 En veu alta ✓)(📖) │
 │ ? Ajuda      ││  Velocitat ───●─── Normal  [Escolta] │
 │ ☆ Sobre      │╰──────────────────────────────────────╯
```

Built. A folder of paper: on a laptop the sections are divider tabs on the left edge of one big sheet (each tab a
pastel slip; the current one is the sheet's colour and joins it), on a phone and up to 960 px they become a sticky strip
of chips (not sticky on short landscape phones). One page, all sections stacked; the tab follows the scroll
(IntersectionObserver), a tab click scrolls and focuses the section's `h2`, `#perfil` / `#ajuda` (profile menu) jump
there on load and on `hashchange`.

- Controls are real form elements built from one table in `configuracio.js` (`AJUSTOS`): radio groups in a
  `fieldset`/`legend` drawn as paper chips (the chosen one lifts with a tick), `role="switch"` checkboxes (the whole row
  toggles), sliders with `aria-valuetext` in words («Lenta», «100 %»), the nickname field; every hint is
  `aria-describedby`. Each change goes through `ajustos.desa` (live: `tema.js` re-applies `<html data-*>` at once),
  is announced (`anuncia`: «Contrast alt: activat») and stamps a small «Desat» over the section title.
- Search (`/` focuses it): accent-insensitive, whole words first then word starts («so» finds Veu i so, not
  «sobrenom»), hides rows, groups, sections and tabs that do not match, says the count in a `role="status"`; Enter
  jumps to the first match and focuses its control; Escape clears; no match shows words to try.
- «Restableix» per section: `ajustos.restableix(seccio)` plus the loose keys of that section (`accent`, `so`,
  `estil`); the home language is never reset (it is who the child is, not a preference).
- Previews: the boy in a mirror wears the chosen colour and hops when it changes (the head alone when the character is
  hidden); a page of a tale in Lectura and Accessibilitat shows the marks, the book size, the spacing, the font and the
  home-language hint over «drac» with its direction; the drawing style plays the little dragon (engine loaded only when
  Aparença comes near); «Prova la veu», «Prova els efectes» and «Escolta-la» play through `so.js` with the chosen
  accent, volume and speed.
- Privacitat: a text for the child and one for families; «Esborra les dades» opens a `<dialog>` (focus on «No»),
  then `ajustos.esborraTot()` and the iris to the landing.
- Ajuda: the doors, reading, writing and the keyboard shortcuts. Sobre: team, the AINA models in plain words, font
  licences (the OFL files are linked).

Everything in `localStorage` (`saltacontes.ajustos` + the older loose keys), nothing new sent to the server (the voice
test asks `/api/tts` for a sample, as the reader does). Profile menu on the avatar: «El meu perfil», «Configuració»,
«Mode fosc» switch, «Ajuda», «Canvia d'usuari», «Surt»; checked with the keyboard (arrows, Home/End, type-ahead, Escape
returns focus, Tab closes). The header now follows a nickname or avatar change live.

## 5. Settings store (`comu/ajustos.js`)

`llegeix()`, `ajust(clau)`, `desa(clau, valor)`, `restableix(seccio)`, `escolta(fn)`, `aplica()`; one JSON object in
`localStorage["saltacontes.ajustos"]`, the old keys (`alumne`, `classe`, `llengua`, `accent`, `estil`,
`saltacontes.so`) kept as they are so every existing page keeps working. `aplica()` writes `data-*` attributes and CSS
variables on `<html>` (`data-tema`, `data-moviment`, `data-personatge`, `data-contrast`, `data-textures`,
`--escala-text`, `--interlineat`…), so a page only needs `comu/tema.js` in `<head>` and `paper.css`.

Values the settings page writes (pages read them with `ajust(k)` or the `<html>` attribute):

| Key | Values | On `<html>` / used by |
| --- | --- | --- |
| `mode` | `veu` \| `lliure` | library toggle default |
| `midaLlibre` | `petit` \| `normal` \| `gran` | `data-llibre` (reader) |
| `velocitatEscolta` | 0.6–1.4 | `audio.playbackRate` of «Escolta» (reader) |
| `marques` | `tot` (colour + underline + tick) \| `ratlla` (underline only) \| `cap` | `data-marques` (reader) |
| `traduccio` | `toc` \| `mante` (long press) | reader word hint |
| `tolerancia` | `estandard` \| `flexible` \| `acompanyat` | reader `suport` |
| `micro` | `toca` (toggle) \| `mante` (hold to talk) | reader mic |
| `volumVeu`, `volumEfectes` | 0–1 | `so.js` (two gains under the master one) |
| `so` | boolean (`saltacontes.so`) | `so.js` mute |
| `direccio` | `auto` \| `ltr` \| `rtl` | `data-direccio` (hint bubbles) |
| `tema` | `auto` \| `clar` \| `fosc` | `data-tema` (manual wins over the system) |
| `midaInterficie` | `petita` \| `normal` \| `gran` | `--escala-ui` (root font size) |
| `midaText` | 1–5 | `--escala-text` (`--cos`, `--lectura`) |
| `interlineat`, `espaiLletres`, `espaiParaules` | 1.4–2.2, 0–0.12 em, 0–0.4 em | `--interlineat`, `--espai-*` (body) |
| `lletra` | `andika` \| `dislexia` | `data-lletra` |
| `contrast`, `regla`, `cursorGran`, `textures`, `celebracions`, `personatge`, `modeSimple` | boolean | `data-contrast`, `data-regla` (ruler made by `tema.js`), `data-cursor`, `data-textures`, `data-celebracions`, `data-personatge`, `data-simple` |
| `moviment` | `auto` \| `redueix` \| `ple` | `data-moviment` |
| `velocitat` | 0.5–1.5 | `--velocitat` (the character's clock) |

## 6. Accessibility inventory

✔ = in the hackathon build, ◐ = partial, ○ = deferred (with reason).

| Area | Item | State |
| --- | --- | --- |
| Vision | Text size, 5 steps; reflow to 200 % zoom without horizontal scroll | ✔ (all settings live in `configuracio/`, previewed on a page of a tale) |
| Vision | Line height, letter and word spacing | ✔ |
| Vision | Dyslexia font | ◐ setting exists, falls back to Andika + wider spacing (OpenDyslexic not vendored yet) |
| Vision | High contrast mode | ✔ |
| Vision | Colour-blind safe: never colour alone (check + underline on read words) | ✔ |
| Vision | Colour-blind palettes / filters | ○ the check + underline already make the states shape-coded |
| Vision | Reading ruler / mask over other lines; current line highlight | ✔ ruler on every paper page (`tema.js` makes it; follows the pointer or the focused control), ◐ line highlight = current word |
| Vision | Big cursor; thick focus ring always visible | ✔ |
| Vision | Reduce transparency and textures | ✔ |
| Motion | Reduce motion (system + setting), animation speed | ✔ |
| Motion | Turn off celebrations; hide the character | ✔ |
| Motion | No flashing over 3 per second | ✔ (nothing blinks faster than the 2-5 s eye blink) |
| Hearing | Everything said is shown as text (bubbles); visual feedback for every sound | ✔ |
| Hearing | Separate voice and effects volume; mute all | ✔ `so.js`: a voice gain and an effects gain under the master (mute) gain, live from the settings |
| Motor | Targets ≥ 48 px; keyboard only; mic as a toggle; no time limits; every swipe has a button | ✔ |
| Motor | Configurable shortcuts; single-switch scanning | ○ beyond the hackathon |
| Cognition | Simple mode; instructions with icon + text; read-aloud of instructions | ◐ simple mode hides secondary controls |
| Cognition | Syllable split for the youngest | ○ needs a Catalan syllabifier; deferred |
| Cognition | Same navigation on every screen; confirm before leaving a half-read tale; no time pressure | ✔ |
| Screen readers | Landmarks, one h1, skip link, live regions for words and page turns, scene alt text from the script, lang/dir on translations, ARIA dialog and menu patterns, focus after transitions | ✔ |
| Speech | Typed alternative to the mic; adjustable tolerance (maps to `suport`); never penalise accents | ✔ |
| Checks | axe-core in tests/dev only, keyboard and screen reader pass | ◐ axe-core is not vendored (no CDN): manual pass on `configuracio/` (labels, fieldset/legend, describedby, focus order, Escape, live announcements) and a scripted keyboard pass of the profile and language menus |

## 7. Words

Greetings (`inici/salutacions.js`), `{nom}` = nickname; picked by date > visit history > hour, never the same as the
last visit when there is an alternative:

- 6–12 h: «Bon dia, {nom}! Quin conte despertem avui?», «Bon dia, {nom}! Les portes ja són obertes.»
- 12–15 h: «Bon migdia, {nom}! Un conte per fer la digestió?»
- 15–20 h: «Bona tarda, {nom}! Quina porta triem?», «Bona tarda, {nom}! Les portes t'esperen.»
- 20–23 h: «Bona nit, {nom}! Un conte abans de dormir?»
- 23–6 h: «Encara despert, {nom}? Un de curtet.»
- Back the same day: «Ja tornes, {nom}! On ens havíem quedat?»
- Back after days: «Quant de temps, {nom}! Et trobàvem a faltar.»
- First visit: «Hola, {nom}! Tria una porta per començar.»
- Weekend: «Dissabte de contes, {nom}!», «Diumenge de contes, {nom}!»
- Dates: Sant Jordi (23/4) «Feliç Sant Jordi, {nom}! Avui els contes fan olor de rosa.», Nadal (24–26/12)
  «Bon Nadal, {nom}! Un conte vora el foc?», Castanyada (31/10–1/11) «Castanyes i contes, {nom}!»

«Al meu aire» lines (the boy says one every 2–4 pages, never twice in a row): «Quina pàgina més bonica!»,
«Ja portes la meitat!», «Què creus que passarà ara?», «Llegeixes com un drac volador!», «Fem-ne una més?»,
«M'encanta aquesta part.», «Mira el dibuix: hi veus alguna cosa nova?», «Ui, això s'embolica!», «Quina sort que llegim
junts.», «Ets un saltacontes de veritat!», «Ara ve una pàgina molt xula.», «Com ho farà per sortir-se'n?», «Tu també
ho hauries fet així?», «Uf, quina aventura!», «Ja gairebé som al final!».

## 8. Deferred and why

Kept here and updated as each PR lands.

- Screenshots: `scripts/captures.py` (Playwright) shoots every size in light and dark; pass `--chromium PATH` where the
  Playwright browser download is blocked. Character poses are reviewed frame by frame with `rellotgeDeProves`
  (`galeria/personatge.html`).
- OpenDyslexic font files, colour-blind filters, syllable split, single-switch scanning, configurable shortcuts: see §6.
- Settings that only the reader/library can honour (`midaLlibre`, `velocitatEscolta`, `marques`, `traduccio`,
  `tolerancia`, `micro`, `mode`) are stored and previewed in `configuracio/`; each page reads them (table in §5).
