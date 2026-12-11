# AinaHack 2026 rules (bases), digest

Source: `sources/bases-ainahack-2026-ca.txt` (Bases, 2nd edition, PDF dated 2026-12-03). Section numbers match the original; check it for exact wording.

## Event
- **Dates:** Fri 11 Dec 2026 from 15:00 to Sat 12 Dec 2026, about 24 h, in person only (5.6).
- **Venue:** COAC (Col·legi d'Arquitectes de Catalunya), Plaça Nova 5, Barcelona.
- **Organisers:** organised by Eurecat; promoted by the Generalitat (Secretaria de Polítiques Digitals); support from Aina/BSC; collaboration from Accent Obert, BSC AI Factory and CIDAI. Contact: events@eurecat.org.
- **Language of the competition: Catalan** (3.2).
- Teams of 2–4 people, aged 18+ with ID (4.1, 5.1). Eurecat and BSC staff cannot take part (4.2).
- Teams bring their own hardware (5.4). The organisation provides Wi-Fi, 3 power sockets per person, food and drinks, a rest area and mentoring.
- Arrival: the event page says at least 1 member at 15:00; the team info pack says at least 1 by 16:00 and to announce the others' arrival time. Plan for 15:00. At least 1 member must be on site at all times.

## Schedule and process (team info pack + workshop slides, `sources/team-info-ca.txt`, `sources/workshop-participants-2026-12-03-ca.txt`)
| When | What |
| --- | --- |
| Thu 3 Dec 18:00 | Online info workshop (done; slides in sources, video only in `COSAS-DE-AINA/`) |
| Fri 15:00–15:15 | Accreditation. At least 1 member by 16:00; tell the organisers when the others will arrive |
| Fri 15:59 | 24 h countdown starts. 16:00 welcome · 16:10 instructions (logistics, challenge, mentoring) |
| Fri 16:30–19:00 | **Inception**: register the project with the mentors, get initial guidance |
| Fri 20:30 · Sat 7:30 · Sat 12:00 | Dinner · breakfast · lunch (snacks all along) |
| Sat 12:00–14:00 | **Closing phase**: mentors visit each table. Upload the **project sheet ("fitxa de tancament") to Discord and email it to events@eurecat.org**; mentors fill in the closing form |
| Sat 14:00–15:45 | **Mentor evaluation**: each team presents **5 min + 2 min of questions**; mentors fill in a **weighted scoring sheet** (very likely what produces the top-5 ranking; Rules 9.2 says the jury decides on the proposals plus the mentors' final assessment) |
| Sat 15:45 / 15:59 | Everyone to the stage; final countdown and group photo |
| Sat 16:35 | **Top-5 ranking** published; finalists present from 5th to 1st, **5 min + 2 min jury Q&A** |
| Sat 18:00 / 18:15 / 18:30 | Jury deliberation · 2 winners announced · closing |

- Each team names a **Team Leader**, who gives the final presentation.
- **Mandatory closing sheet ("Fitxa de tancament de la presentació")**, workshop slide 19. Upload it to Discord and email it to events@eurecat.org during the closing phase (Sat 12:00–14:00):
  - team number and team name
  - **project briefing, max 200 words**
  - **team selfie**
  - **demo video URL** (YouTube, Vimeo...)
  - **presentation link** (Dropbox, Drive...)
  - code URL (GitHub...), marked *optional* on the sheet, although the challenges PDF requires a Git repo accessible to the jury
  - models URL (Hugging Face), optional

  Templates: `docs/entrega/`.
- **Discord** is the channel outside mentoring hours: each team gets a private channel; questions to mentors go in the public channel. Set your Discord name to `Name – Equip NN`.
- The venue has a rest area (floor 8) with few seats: bring a sleeping mat if you plan to sleep. Work area on floor 1, meals on floor 2.
- **Mentoring is** orientation, technical or business feedback, unblocking and pitch preparation. **It is not** doing the work, coding, approving ideas or guaranteeing results.

## Rules that affect us directly
| Rule | What it says | Consequence |
| --- | --- | --- |
| 5.9 | A proposal already **presented publicly** (any medium or event) is disqualified | Keep the repo **private** until the jury needs access; no public posts or demos before the event |
| 5.10, 12.2 | Leaving before **16:00 on Sat 12 Dec** means no evaluation | Stay until the end |
| 8.4 | Two mentoring sessions: **Inception** at the start (validates the proposal) and one at the end | Prepare a 2-minute pitch of the idea and challenge fit for day 1 |
| 8.5 | Documentation and the **API key** are handed out at the start | See `aina-endpoints.md`; the key goes in `.env`, never in git |
| 8.7 | Any language or platform is allowed; optional compute may be offered | — |
| 8.8 | **At least 1 AINA component is mandatory** | Event API: ALIA/Prelude, SalamandraTA, Whisper, Matxa TTS v2, CatDecide-1 (`aina-endpoints.md`) |
| 8.9 | The organisation may review the quality of the proposal and code, manually or automatically | Keep the repo clean; tests green |
| 7.2 | Presentations: 5 min + 2 min Q&A, twice (mentors at 14:00, then the jury if top 5) | Rehearse a 5-minute demo; have a video as plan B |
| 13.3 | The team keeps 100% ownership but grants BSC and the organisation a free, **exclusive**, worldwide, transferable usage licence over the results | Be aware before reusing the work elsewhere |
| 13.4 | Commercialising the proposal: it must be **offered to BSC first** | — |
| 13.6–13.7 | AINA models are Apache 2.0 and data CC; respect other resources' licences | Model cards: **Matxa TTS v2 and SalamandraTA-7b-instruct are GPL-3.0**; the multiaccent Matxa is CC BY-NC; the AINA Kit FAQ says the Matxa voices are **non-commercial only**; Whisper is Apache 2.0. Calling them through the API does not redistribute the weights. Pick a licence for our code (Apache 2.0 is the natural fit), list each model's licence in the README, and ask the mentors if in doubt |
| 15.5–15.6 | No third-party brands or logos; no names or images of identifiable people without consent | No real logos in the UI, slides or video; anonymise any sample document; consent for any recorded voice or face |
| 15.3 | No political messages | — |

## Scoring criteria (10.1, no weights given)
1. **Design of the solution for the challenge**: how well it fits the chosen challenge.
2. **Originality and innovation**, versus existing solutions in that challenge.
3. **Role of AINA components**: should be relevant, not decorative.
4. **Replicability**: cost of the resources needed.
5. **Scalability** with users and complexity.
6. **Usability**: learnability, efficiency, memorability, errors (and recovering from them), satisfaction.
7. **Functional design of the idea**: a clear vision, components and resources, independent of the implementation.
8. **Implementation quality**: performance, maintainability, functional requirements, stability, build process, source code, visual design.
9. **Female participation**: gender parity, with at least one woman in the team.
10. **Social impact**: tangible benefit, inclusion, equity and well-being, number and diversity of beneficiaries.

The jury picks 2 winners from the proposals plus the mentors' final assessment (9.2). Decisions are final.

## Prizes (11)
1st prize **€4,000**, 2nd prize **€2,000** (personal income tax, IRPF, is withheld). Winners are announced on Sat 12 Dec after deliberation.
