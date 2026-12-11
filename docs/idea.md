# The idea: Saltacontes

Digest of the team's pitch (`docs/idea-original.pdf`, Spanish: do not read it, everything useful is here).

## In one sentence
*«Contes que es mouen amb la teva veu»*: a Catalan storybook platform where what a child **reads aloud** and
**writes** visibly moves the tale. For learning to read and write in Catalan, first in *aules d'acollida*.

## Problem and users
- Many pupils in Catalonia finish compulsory school with poor reading comprehension; newcomer children must learn
  Catalan fast to follow lessons. Teachers have no time to hear each child read regularly, which is what best shows
  where each one gets stuck.
- Users: children **3–12** (P3 to 6è; first: *aules d'acollida*, newcomer classes; then all of infantil and primary),
  including children with reading difficulties or disabilities; their teachers, speech therapists and families.
- Why AINA: Catalan speech recognition tolerant of child voices and foreign accents, Catalan voices, Catalan LLM,
  translation from Catalan into the children's languages.

## Challenge
- AinaHack **Repte 1: AI tools to create content in Catalan** (children create and dub Catalan stories; tales read
  in dialect voices; translation). See `docs/event/challenges.md`.

## The three pieces (same mechanic: your Catalan has visible consequences)
1. **Llegir** — the child reads a sentence aloud; when the system recognises it, the scene animates. The animation is
   the reward for reading, never a substitute. Misreadings get a gentle amber underline, never a red ✗.
2. **Escriure** — the child writes a story and sees it animated *exactly* as written: «el drac vola» → it flies;
   «per sobre del castell» → over the castle. Precision, vocabulary and connectors have a direct effect.
3. **Jocs** — comprehension questions (literal and inference) per tale; review of words looked up or missed.

Plus: **hints** for newcomers (below), **speaking** (retell the tale to a character who asks questions, dub your own
characters), and the **teacher** view.

## Home-language help (decided by the team, 11 Dec)
- No permanent translation on screen, but the child can **tap any word or phrase at any time** and get it in their
  home language: **no limit per tale and no attempt needed first** (this replaces the earlier `PISTES_PER_CONTE`
  limit and the try-first rule).
- «Escolta» stays next to it, so the child also hears the Catalan word.
- Help is withdrawn as the child levels up (parked). Looked-up words come back in the games.
- The home-language version also lets families follow the tales (parked).

## Teachers
- Weekly report per child: words correct per minute, comprehension, words looked up, where they get stuck.
- Assign tales and writing tasks; whiteboard mode (whole class reads, the scene moves for all); class code login
  without e-mail; Google Classroom link (all parked except the report and class codes).

## Flow (what the demo shows)
1. Home: nickname + class code + home language. **Llegir** «El drac petit»: the child reads, the dragon moves.
2. A word is missed → amber underline → «Escolta» (Matxa) → tries again → tap «trist» → hint in Ukrainian.
3. **Escriure**: «El drac vola per sobre del castell» → it flies over the castle; change the sentence, the scene
   changes. An unknown word («unicorn») is reported kindly: «Encara no sé dibuixar: unicorn».
4. **Jocs**: questions on the tale; review the looked-up words. **Mestres**: the class report fills in live.

## AINA models per step
| Step | Model (gateway id) | Fallback without model |
| --- | --- | --- |
| Hear the child read | `whisper-large-v3-ca` + tolerant alignment with the expected sentence (`domain/alineacio.py`) | type what was read (no-mic mode) |
| Text → scene script | `alia-40b` (or `prelude-9b`) over our catalogue (`escriure_escenes` prompt) | rule parser over the catalogue (`domain/escena.py`) |
| Hints in the home language | `salamandra-ta-7b` | pinned glossary of the tale |
| Read tales and words aloud | `matxa-tts-ca` | text only |
| Retell / speak to a character (planned) | Whisper + ALIA (+ `catdecide-1` to judge answers) | multiple-choice questions |
| Level tales, generate questions (planned, offline with human review) | ALIA | pinned tales and questions |

The event Whisper returns text only, so "forced alignment" is word alignment of the ASR text against the expected
sentence, tolerant (accents, near words). Say so honestly if asked.

## Product rules specific to this idea (bind like `AGENTS.md`)
1. **The scene shows exactly what the text says**: never add characters, actions, places or emotions the sentence
   does not state; ids outside the catalogue are dropped; an unknown subject is never replaced by another character.
2. **Kind to the child**: no red ✗, buzzers or scores shown to the child; misread words are amber and modelled by
   the voice; tolerance set so as not to frustrate.
3. **Home-language help is free and always available** (tap any word); looked-up words are counted for the report
   and come back in the games, never as a penalty.
4. **Privacy (minors)**: children are a nickname + class code, no e-mail; progress lives in memory only; audio is
   processed and dropped, never stored or logged; no third-party analytics or CDNs.
5. **Safe writing**: children's text passes a filter before it is animated; tales and questions are pinned and
   reviewed by people.
6. **The animation engine is 2D over our own library** (no generative video): fast, cheap, consistent, safe.

## Data (pinned in the repo)
- `backend/app/data/cataleg.json`: scene library, language side (ids + Catalan word forms).
- `frontend/comu/motor/estils/*.js`: how each id looks in each style; `frontend/comu/sprites.json` (emoji) is the
  fallback for ids not drawn yet.
- `backend/app/data/contes/*.json`: tales (invented by the team): sentences, optional pinned scenes, questions,
  glossary. Format: `contracts/escena.md`.

## Features and front ends
| Feature (`backend/app/features/`) | Page (`frontend/`) | Status |
| --- | --- | --- |
| `llegir` | `llegir/` | Works on mock: read (voice or typed), align, scene, limited hints |
| `escriure` | `escriure/` | Works on mock (rules) and with ALIA (validated); filter |
| `jocs` | `jocs/` | Pinned questions + review of words |
| `mestre` | `mestre/` | Class report from in-memory progress |
| `familia` | `familia/` | Read-only report of one child for the family (nickname + class code) |
| `parlar` | `parlar/` | Retell a tale by voice to its protagonist; 2-3 pinned questions; ALIA reacts (validated), rules otherwise |

## Team brief of 11 Dec (Ilyas): what it adds
The first goal (`GOAL.md`, milestones M1–M3) folds in this brief. Changes against the sections above:
- **Ages:** 3 to 12 (P3 to 6è); plus children with reading difficulties or disabilities and children with another
  home language. Level 0 (P3–P5) needs picture-and-word pages.
- **Library:** each child has a library of tales (assigned + free choice). Tales are collected from the web, only
  from **public-domain or CC-licensed** Catalan sources (URL and licence stored with the tale), converted by a script
  and pinned in the repo; never live scraping in the demo.
- **Word-by-word follow:** the reader highlights the current word and moves on as it is recognised (chunked Whisper).
- **Pages:** short pages (1–3 sentences); the scene animates beside the text when the page is read.
- **Free mode:** reading without checks or metrics.
- **Translation:** tap any word for the home language, any time, no limit (both modes).
- **Listen mode:** the tale is read aloud with word highlighting; in the child's accent where a local multi-accent
  Matxa runs (the event TTS is central only).
- **Reports** for teachers and speech therapists (export), and a read-only family view (stretch).
- Later: Google Classroom and other connectors, evaluation flows.

## Out of scope / parked
Accounts, persistence, Google Classroom, assignments, whiteboard mode, levels that withdraw help, family view,
multi-accent voices (need a local Matxa), generated tales. Pitch only: EU servers, DPA with each school, parental
consent under 14, 6–8 week pilot measuring fluency and comprehension, free for teachers at first.
