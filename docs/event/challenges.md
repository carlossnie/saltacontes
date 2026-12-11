# AinaHack 2026 challenges

Sources: `sources/reptes-ainahack-2026-ca.txt` (PDF "Reptes i recomanacions"), confirmed by the 3 Dec workshop slides (`sources/workshop-participants-2026-12-03-ca.txt`), which present exactly these 4 challenges.
Every proposal must address one or more challenges (Rules 3.1 / 9).

| # | Challenge | Example projects | Recommended AINA resources |
| --- | --- | --- | --- |
| 1 | **AI tools to create content in Catalan** (local media, creators, organisations) | auto-subtitling of video/podcasts; dubbing/translation into Catalan; article → audio in several dialect voices | SalamandraTA, Whisper-3cat, Catalan voices (central, nord-occidental, valencià, balear) |
| 2 | **Verifying Catalan content online** (journalists, fact-checkers), especially audio/video | transcribe viral videos and flag checkable claims against reliable sources; find earlier fact-checks; detect synthetic Catalan voices | Whisper-3cat, Salamandra and ALIA, AINA voices (to generate synthetic samples) |
| 3 | **Responsible AI adoption in companies**: assess reliability, quality and fairness of Catalan models | automatic bias/truthfulness tests shown to non-experts; check ASR fairness across dialects, ages, genders; gender bias in MT | CaBBQ, EsBBQ, VeritasQA, GenEval Catalan, MuST-SHE, Common Voice (age/gender/dialect), Salamandra, ALIA, SalamandraTA, Whisper-3cat |
| 4 | **Natural-language data analysis in Catalan**: ask questions about databases, get answers, tables and charts | Q&A over open data with tables/charts and their sources; voice queries with spoken answers; auto-summaries from data such as municipal indicators | Salamandra 7B Instruct (tool calling), ALIA-40B; for voice, Whisper-3cat and AINA voices |

Models the **workshop** recommends per challenge (newer than the PDF column above, and matching the event API, see `aina-endpoints.md`):
1. Whisper Large v3 ca, Matxa TTS v2, SalamandraTA-7b-instruct
2. Whisper Large v3 ca, ALIA-40b-fc-2607 or Prelude-9B-fc-evo-2611
3. Whisper Large v3 ca, ALIA-40b-fc-2607 or Prelude-9B-fc-evo-2611, SalamandraTA-7b-instruct
4. ALIA-40b-fc-2607 or Prelude-9B-fc-evo-2611, SalamandraTA-7b-instruct

## Common conditions (all challenges)
- 24 h of development, with access to the AINA model inference services.
- **Deliverables:** a working prototype, source code in a **Git repository accessible to the jury and the organisers**, under a licence compatible with the resources used, and a short demo.
- **At the final presentation the team must:**
  1. Fully understand the project: architecture, main components and technical decisions.
  2. Be transparent about AI use: AI coding assistants are allowed, but the team must list the tools, models and resources used and their purpose, **separating development aids from components of the solution**.
  3. Integrate AINA: at least one AINA resource, and explain how it is integrated and what value it adds.
  4. Use AI responsibly: acknowledge the tools' limits, the context of use and possible impacts.

## Inconsistency to be aware of
The event web pages (`sources/eurecat-ainahack-2026-ca.txt`) still show an older list:
1. Private sector: AI agents specialised in Catalan regulations and territory (law, urban planning, **grants/subsidies**, tax, education), with references to official sources.
2. Private sector: visibility of Catalan content in AI assistants (GEO).
3. and 4. Public-sector challenges, "to be announced".

The 3 Dec workshop slides show only the 4 challenges above, so the web list is outdated and **there is no public-sector challenge this year** (unless announced on site). Still worth asking at Inception.

## Fit with our project (Saltacontes, `docs/idea.md`)
- Challenge: **1, AI tools to create content in Catalan**: children create Catalan stories that come alive, dub
  their characters, hear tales in Catalan voices; translation supports newcomers without replacing Catalan.
- Why it fits: it produces and spreads Catalan content (stories read and written by children) and uses exactly the
  models the challenge recommends (Whisper, SalamandraTA, Catalan voices), plus ALIA for text → scene.
- AINA models per step: Whisper (hear the reading), ALIA/Prelude (story → scene script), SalamandraTA (hints),
  Matxa (read aloud, character voices), CatDecide (planned: judge retelling answers).
- Open: it is also an education tool, not a listed example: say early in the pitch why it is "content creation"
  (children are the creators). Ask the mentors at the Inception if it may also count for another challenge.
