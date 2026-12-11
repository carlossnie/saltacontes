# AinaHack 2026: event knowledge base

Read the digest you need, not the sources. Digests are in English; `sources/` holds the original text (Catalan/Spanish) for grepping exact wording.

| Need | Read |
| --- | --- |
| Schedule, closing deliverables, rules, scoring, prizes, what can disqualify us | `rules.md` (~6 KB) |
| The 4 official challenges, recommended models, presentation requirements, fit with the current idea | `challenges.md` (~5 KB) |
| **How to call the AINA models** (single HelmCode gateway + API key), with gotchas | `aina-endpoints.md` (~6 KB) |
| Which AINA models and datasets exist, with licences | `aina-kit-catalog.md` (~5 KB) |
| What the workshop video added (AINA-model rule, no token limit, VLM not served, fine-tuning, Discord) | `workshop-video.md` (~4 KB) |

## Key facts
- **2nd edition**, Fri 11 Dec 2026 15:00 → Sat 12 Dec 2026, COAC Barcelona, in person, 24 h. Competition language: Catalan.
- **Our team:** "MondongoTV", **Equip 15** (confirmed by the team; the info pack PDF prints "EQUIP 14" by mistake). Discord name: `Name – Equip 15`. Choose a Team Leader (they present).
- **Models:** one OpenAI-compatible API (`https://hackathon-api.applied-intelligence.bsc.es/v1`) and one key handed out at the start. Ids: `alia-40b`, `prelude-9b`, `salamandra-ta-7b`, `whisper-large-v3-ca`, `matxa-tts-ca`, `catdecide-1`.
- **Mandatory:** at least one AINA component; a working prototype; a Git repo accessible to the jury; a short demo; a list of AI tools used (development vs solution); the **closing project sheet on Discord + by email to events@eurecat.org by Sat ~14:00**.
- **Closing sheet (mandatory):** 200-word briefing, team selfie, demo video URL, presentation link (code and models links optional), on Discord + by email on Sat 12:00–14:00 (`rules.md`).
- **Two presentation rounds:** mentors at 14:00 (5 min + 2 min Q&A, weighted scoring sheet, most likely what produces the top 5); the top 5 present to the jury at 16:35 (5 + 2 min).
- **Prizes:** €4,000 and €2,000.
- **Do not:** present the project publicly before the event (Rules 5.9), leave before Sat 16:00, use third-party logos, put the API key in git or in browser code.

## Open questions for the Inception (Fri 16:30)
1. May one project answer two challenges? (`challenges.md`)
2. Which extra coding models does the key cover (`GET /models`)?
3. Does Whisper accept `audio/webm` directly, or do we remux to OGG?

## Sources (`sources/`; refresh with `python scripts/fetch_event_docs.py`, and `--local` for the PDFs in `COSAS-DE-AINA/`)
| File | Original | Notes |
| --- | --- | --- |
| `guia-models-ainahack-2026-ca.txt` | https://storage.cdn.eurecat.org/PDF/AinaHack/aina-hack-2026-guia-models.html | **Official models guide** (API usage, examples). The original page is `guia-models-ainahack-2026-ca.html` (694 KB with images): never read it, grep the `.txt` |
| `workshop-participants-2026-12-03-ca.txt` | `COSAS-DE-AINA/PPT_AinaHack_Workshop_Participants.pdf` | Workshop slides: agenda, mentoring, challenges, model table |
| `workshop-participants-2026-12-03-video-ca.txt` | `COSAS-DE-AINA/Aina Hack 2026 - Workshop per participants.mp4` | Softcatalà transcript of the workshop video (46 min); errors likely; digest in `workshop-video.md` |
| `team-info-ca.txt` | `COSAS-DE-AINA/AinaHack-Info-Equips-Equip15.pdf` | Team info pack: team number, schedule, meals, Discord |
| `bases-ainahack-2026-ca.txt` | https://storage.cdn.eurecat.org/PDF/AinaHack/Bases_AinaHack_2026.pdf | Official rules (same text as the uploaded copy) |
| `reptes-ainahack-2026-ca.txt` | https://storage.cdn.eurecat.org/PDF/AinaHack/Reptes-i-recomanacions-AinaHack2026.pdf | Official challenges (same text as the uploaded copy) |
| `model-card-*.md` | Hugging Face model cards (SalamandraTA-7b, Whisper, Matxa v2) | Licences, languages, prompt templates. ALIA-fc, Prelude and CatDecide cards are gated (401) |
| `helmcode-models-es.txt` | https://helmcode.com/es/docs/models | Gateway provider's full catalog (beyond the AINA models) |
| `eurecat-ainahack-2026-ca.txt` | https://eurecat.org/calendari/aina-hack-2026/ | Event page; its challenge list is **outdated** |
| `cidai-ainahack-ca.txt` | https://cidai.eu/ecosistemes/hackatons/ainahack/ | Mostly the **1st edition (Nov 2024)** |
| `aina-kit-full.md` | https://langtech-bsc.gitbook.io/aina-kit (llms-full.txt) | Full AINA Kit docs, 143 KB: **grep, do not read whole**. Its HF endpoints are probably 2024's |

Not stored as text: the agenda PDF and workshop slides 6–9, 12–13 and 19 (images: venue floors, mentors, the closing-sheet template; their content is in `rules.md`), and https://projecteaina.cat/ainahack/ (its TLS chain fails verification).
