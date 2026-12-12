# Design tokens — «Món vectorial»

One object, shared by the in-app pack (`frontend/comu/motor/estils/vectorial.js`) and Remotion (`video/src/…`). Copy
it into each runtime (the frontend has no build and cannot import from `video/`); keep both copies identical.

```js
export const VEC = {
  // Stages (vertical gradients, top → bottom)
  nit:   ["#0E1438", "#241A4F", "#3A1F5C"],
  dia:   ["#3B7DD8", "#7FC4F0", "#CDEBF7"],
  posta: ["#2B2A6B", "#C2477A", "#FF9F43"],   // sunset: platja, mar at the end of a tale
  cova:  ["#120E2B", "#1E1640", "#2B1C52"],
  aigua: ["#0B4F8A", "#1676B8", "#36B9F2"],   // underwater (mar, riu with nedar)
  interior: ["#F3E3C3", "#E8C99A", "#B9825A"], // wall top, wall bottom, floor (casa, escola inside)

  // Accents: max 3 per scene. [base, shadow (-18% L), highlight (+14% L)]
  coral:     ["#FF5E6C", "#D63A4E", "#FF8D97"],
  mandarina: ["#FF9F43", "#D9771C", "#FFBF7D"],
  sol:       ["#FFD166", "#E0A93A", "#FFE3A0"],
  menta:     ["#3DD6B0", "#1EA886", "#7DE8CD"],
  cian:      ["#36B9F2", "#1A8CC7", "#7AD3F8"],
  violeta:   ["#9B6BFF", "#7445D9", "#BFA0FF"],
  rosa:      ["#FF7EB6", "#D9558F", "#FFAED2"],

  // Neutrals
  blanc: "#FFFFFF", boira: "#C9D3F2", pedra: "#5B5F8C", nitFosc: "#141A3A",  // nitFosc = face ink
  verds: ["#2FAE7A", "#1F8A5F", "#5CCB96"], sorra: ["#F5C97A", "#D9A552", "#FBE0AA"],

  // Glow (radial gradient stops) and stars
  halo: { opacitat: [0.55, 0.18, 0], radi: 1.8 },  // radius × the lit object's radius
  estels: { n: [40, 70], mides: [1, 1.6, 2.4], parpelleig: 0.2, periode: [0.6, 2.0] },

  // Type and shape
  font: "Poppins, system-ui, sans-serif", pes: 600,
  radi: { min: 0.06, max: 0.14 },  // × short side of a rect
  pastilla: { padY: "0.35em", padX: "0.9em", ombra: "0 2px 0 rgba(0,0,0,.25)" },

  // Motion
  esglao: [0.08, 0.12],            // s between staggered entrances
  backOvershoot: [1.3, 1.6],       // easeOutBack s
  pols: { escala: 1.06, ms: 350 }, // payoff pulse
  molles: { cos: { f: 2.8, z: 0.45 }, cap: { f: 2.6, z: 0.5 }, cua: { f: 2.2, z: 0.32 }, ala: { f: 2.2, z: 0.32 }, orella: { f: 2.4, z: 0.3 } },
  camera: { segueix: { f: 0.8, z: 0.9 }, apropa: [1.03, 1.05] },
  particules: { max: 120, ambient: 40 },
  parallax: { cel: 0.1, lluny: 0.25, migLluny: 0.4, mig: 0.7, actors: 1, davant: 1.3 },
};

export const easeOutBack = (t, s = 1.5) => 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2;
```

## Character colour casting (canonical colours first; see subjectes.md for traits)

| Id | Main / accent | Notes |
| --- | --- | --- |
| `drac` | verds (green body) / sol (belly plates) | All must-have traits of subjectes.md: snout, horns, spines, bat wings, spade tail, 4 clawed legs |
| `princesa` | rosa / sol (crown) | Inclusive skin tones; dress as a rounded trapezoid |
| `cavaller` | boira (armour) / coral (plume) | Helmet as a dome with a pill visor |
| `bruixa` | violeta / sol (stars on the hat) | Friendly, round nose, no warts |
| `nena`, `nen` | cian / mandarina, coral / menta | Different hair shapes; inclusive skin tones |
| `gat`, `gos`, `conill` | mandarina, sorra, boira | Ears as rounded triangles / capsules |
| `ocell` | sol / coral | Our own round bird: **never** a look-alike of the channel's mascot birds |
| `peix` | mandarina / sol | Fish body (lemon shape), tail fin, dorsal + side fins, gills |
| `llop` | pedra / boira | Round, soft, smiling picture-book wolf |

Skin tones (no accent tint): `#F6D2B8`, `#E3A982`, `#B97A56`, `#7A4A30`, `#4B2E20`.
