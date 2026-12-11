# Workshop video (3 Dec 2026): what it adds

Source: `sources/workshop-participants-2026-12-03-video-ca.txt` (Softcatalà transcript of `COSAS-DE-AINA/*.mp4`, 46 min; recognition errors likely, e.g. "Matja" = Matxa, "BLM" = VLM, "Latch UB3" = whisper-large-v3-ca). Speakers: Noemí Ruiz (logistics, Eurecat), David García (mentoring, Eurecat), Fabrizio (infrastructure, BSC). Schedule, rules and endpoints are already in `rules.md` and `aina-endpoints.md`; only what is **new or clarified** is here. Timestamps are `mm:ss` in the transcript.

## Rules clarified
- **The intelligence of the delivered solution must come from AINA models** (28:29–28:49). Any AI tool (ChatGPT, Codex, Claude Code, Gemini) is fine to write code; the Chinese open coding models on the gateway (GLM, DeepSeek, Qwen) too, but they must not be what the product itself runs on. A `mock`/rules fallback is fine; the shipped path must call an AINA model.
- **Start from zero** (38:17): the app must be built 100% inside the 24 h. Thinking about the idea and the challenge beforehand is allowed; working with the models is not (they are not available before anyway).
- API key arrives when the hackathon starts, Fri ~16:00 (29:20).
- Mentors do not code or design for the team; they help land the idea, give guidance and prepare the presentation (20:25–21:15). Physically on site Fri 16:30–19:00 (some stay longer) and Sat from 11:00. Outside those hours: Discord.

## Models: details not in the guide
- **No token limit**: the GPUs are rented for the 24 h (42:18).
- Only the 6 listed models are served; no other AINA model is available in the cloud, and they say the 6 are the best ones (40:47–41:32). The **Salamandra VLM exists but is not deployed** and its quality is weak (36:25–37:29); only usable locally.
- ALIA 40B and Prelude 9B both support normal and reasoning modes. They are not frontier-level: design the project for small models. Prelude 9B runs on a laptop (22:10–23:52).
- Whisper-ca: adapted from Whisper, ~3,300 h of Catalan, Catalan only (other languages degrade) (24:00–24:34).
- Matxa TTS: central Catalan, 7 voices (24:36–24:56).
- SalamandraTA: small translation model, 35 languages (Iberian languages, English, Portuguese, Italian), not a Q&A model (25:00–25:46).
- CatDecide: released ~1.5–2 months ago; modes `choice` (pick among N options with a score), `bool` (yes/no), `score` (rating on a scale). Faster and better calibrated than asking an LLM (25:50–26:44, 32:50–33:40).
- Fine-tuning: only the 2B is realistic in 24 h and its published version is old; a new one is due in 1–2 months. No GPU provided for it (Colab or rented GPUs are fine) (43:00–44:05).
- Coding models on the key (GLM, DeepSeek, Qwen) can be plugged into VSCode or open-code harnesses (27:35–28:21); confirm the list with `GET /models`.

## Discord
BSC public server. Per hackathon: announcements channel (organisers only write), a public discussion channel, a **private channel per team**. The invite link grants all three; if not, email Fabrizio (35:18–35:39). Links and the slides were to be sent by Cora Plaza the day after the workshop.

## Delivery on Saturday
Closing sheet with team, project, demo video, documentation, repository and the Hugging Face URL of each model used (19:00–19:59); details in `rules.md`. Ranking of the top 5 is published after 16:00, then the jury round (06:21–07:00).
