# Craft: techniques that make a video look good and explain well

Research notes (December 2026) turned into rules. Examples marked "teaser" come from the first, parked Radar de drets teaser; the visual rules below are the current ones.

## 1. What software videos look like now

From an analysis of 100 software UI videos from 92 companies, January–August 2026 ([advids](https://advids.co/blog/ui-animation-motion-design-trends)):

| Measure | Early 2026 | Mid 2026 |
| --- | --- | --- |
| Built around the product's own screens | 37 % | 63 % |
| Led by drawn graphics | 68 % | 48 % |
| Carried by moving text | 47 % | 35 % |
| A few lines of moving text only | 53 % | 63 % |
| Light-themed videos | 35 % | 55 % |
| Typical runtime | 1:14 | 1:18 |
| Words spoken (typical) | 65 | 101 |
| Scene changes per minute | 8.6 | 8.4 |

What to take from it: show the real product when there is one (plan-B demo video), keep text to one line between screens, one colour look, about 8–9 scene changes per minute. The teaser has 9 scenes in 60 s, which matches. The report has no viewer data, so these are norms, not proof of what works.

Trend round-ups agree on kinetic typography for muted viewing, UI zooms, gradient backgrounds and short clips; treat them as taste, not evidence ([autoae](https://autoae.online/blog/motion-graphics-trends-2026), [mean.ceo](https://blog.mean.ceo/motion-design-trends-december-2026/)).

## 2. Story

- **Hook in 3–5 seconds**: a visual, a line of text and (if there is narration) a spoken line together in the first frame work better than one alone ([yansmedia](https://www.yansmedia.com/blog/explainer-video-hook-techniques), [superside](https://www.superside.com/blog/best-video-hooks)). Teaser: "64 %" counting up beside 100 dots.
- **One core message.** The most common explainer failure is saying too much ([pexo](https://pexo.ai/blog/explainer-video-best-practices-9457)). Teaser message: *rights exist, they do not arrive; we find where and walk each person to them.*
- **Length**: 60–90 s for an explainer ([Wyzowl](https://wyzowl.com/explainer-video-length/)). The plan-B demo video follows the 5-minute pitch instead.
- **Arc for a teaser**: problem (real number) → gap → name and promise → how it works, one scene per step → why trust it → callback to the opening → name, motto, who we are.
- **Bookend**: return to the opening image changed (the teaser's dots go from amber rings to mint). Closure is felt even if nobody notices it.

## 3. Explaining (multimedia learning, applied)

These come from Mayer's multimedia-learning principles and from how 3Blue1Brown-style explainers keep viewers oriented.

| Principle | Rule | In the teaser |
| --- | --- | --- |
| Coherence | Remove everything that does not serve the one idea | No logos, no decoration that moves without meaning |
| Signalling | Highlight the thing being talked about at the moment it matters | A data cell lights up as its value drops into the sentence |
| Spatial contiguity | Labels next to what they name, not in a legend far away | Letters A/B/C on the map and the same letters on the ranked list |
| Temporal contiguity | Picture and words at the same time | Each slot fills on the same frame its source cell glows |
| Segmenting | One step per scene, with a visible marker of the step | The red section header and the numbered grey panel (`TeaserAina`) |
| Pre-training | Name the parts before using them | The legend under the dot grid before the dots are reused |
| Redundancy | Do not put the full narration on screen as text | With voice-over, keep on-screen text to keywords |
| Continuity | Transform the same object instead of cutting to a new one | Dot grid in the hook comes back in the close |
| Unit visualisation | Make quantities countable | 10 × 10 households instead of a pie chart |
| Honesty | Real figures sourced, invented ones labelled | Source line under 64 %; "Dades il·lustratives" tags |

## 4. Visual craft

**Layout.** 1920 × 1080, 120 px margins (title-safe), 12-column grid. The map or the product fills the frame; cards dock on the right in the same place every scene. Details in [mapa.md](mapa.md) ("Visual system").

**Type.** One family, Roboto, as in the AinaHack material: 900 for statements and big figures, 500 for titles and labels, 400 for body, 300 for a light second line. Sizes at 1080p: statement 120, figure 140, headline 64, body 32, labels ≥ 24, source 18. `textWrap: 'balance'` on headlines avoids orphan words; `tabular-nums` on counters. Catalan typography: a space before % ("64 %"), `l·l` with the middle dot, thousands with a dot and decimals with a comma.

**Colour.** White page, black text, one red for the thing to remember, pink for its context (the comarca around the town), grey for everything else. State colours (green, red, amber) only where the product itself uses them, always with an icon. A choropleth uses one sequential ramp and shows its legend.

**Motion.**

| Use | Curve / setting |
| --- | --- |
| Enter (fade + rise 20–36 px + de-blur) | ease-out `bezier(0.16, 1, 0.3, 1)`, 12–18 frames |
| Exit | ease-in, 6–10 frames, shorter than the entrance |
| UI elements, cards, chips | spring, damping 12–15, stiffness 150–220 (slight overshoot) |
| Lists, grids | stagger 3–6 frames per item, or by distance from a centre |
| Still scene | slow push-in, scale 1 → 1.03 over the scene |
| Moving between two states | ease-in-out `bezier(0.65, 0, 0.35, 1)` |

Never linear, except for things that really are constant (a radar beam). Never CSS transitions or animations: everything derives from the frame number.

**Finish.** Restraint reads as professional: thin `#E5E5E5` hairlines, 12 px corners, one soft shadow for cards over the map. The earlier dark teaser used film grain, a vignette and a coloured glow; the team found that "generic AI", so do not use them.

**Camera.** For a map, the camera is the main motion: one ease-in-out curve for every flight, zoom interpolated in log space, a hold of one beat after landing before anything new appears.

**Readability.** Hold any text for (words ÷ 3) + 1 seconds. Check every scene at half size (the contact sheet): if it is not readable there, it will not be on a projector.

## 5. Sound

- **Beat grid first**, scenes in whole bars, cuts on downbeats.
- **Keynote, not cartoon** (team feedback on the first versions): the music leads, and effects are rare, quiet and dark (air, a sub drop, a soft sine). Ticks, pings, bells, plucked arpeggios and drum grooves sounded childish in a hackathon presentation. The full rules are in [sound.md](sound.md).
- **Music follows the story**: an open minor colour under the problem, a suspended chord under the question, a slow major cycle under the product, a resolved major 9th under the name.
- **Silence before the reveal** (0.3–0.5 s) makes the title land.
- **Loudness**: −16 LUFS integrated, true peak ≤ −1.5 dBTP for a projector or the web (YouTube normalises to about −14).
- With voice-over: duck the music about 10 dB under the voice; no effect on top of a stressed syllable.

## 6. Tools landscape (December 2026)

- **Remotion**: React, the most common default; official agent skills (`npx remotion skills add`, or `npx skills add remotion-dev/skills`) with sub-skills such as `/remotion-best-practices`, `/remotion-captions`, `/remotion-render` ([docs](https://www.remotion.dev/docs/ai/skills)). Free for individuals and small companies, company licence above that.
- **HyperFrames** (HeyGen, Apache-2.0, launched April 2026): HTML + CSS + GSAP compositions rendered deterministically by seeking a paused timeline in headless Chrome; `npx hyperframes init|preview|render|add`; agent skills via `npx skills add heygen-com/hyperframes`; Node ≥ 22.19 and FFmpeg ([GitHub](https://github.com/heygen-com/hyperframes)).
- **Motion Canvas / Revideo**: TypeScript generators with a live editor; Revideo adds headless rendering for pipelines.
- **Manim**: the standard for mathematical explainers; fights you as a general editor.
- **Deterministic vs generative**: code-as-composition gives exact text and numbers, brand parity, per-locale renders and patchability; generative video is for b-roll, curated by a person before it enters the pipeline ([Arikan](https://bil.arikan.ca/posts/code-as-video-landscape-for-learning-content/)).
- Comparisons: [rendercomp](https://rendercomp.com/blog/best-programmatic-video-tools-2026/), [remocn](https://remocn.dev/docs/guides/after-effects-alternatives-for-developers).
