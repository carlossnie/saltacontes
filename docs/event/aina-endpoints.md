# AINA models at AinaHack 2026: how to call them

Sources: `sources/guia-models-ainahack-2026-ca.txt` (official models guide), `sources/workshop-participants-2026-12-03-ca.txt` (slides 19–21), `sources/helmcode-models-es.txt`.
**One OpenAI-compatible gateway (HelmCode), one API key** handed out at the start of the hackathon (Fri 11 Dec).

```bash
export HELMCODE_API_KEY="..."            # only in .env / shell, NEVER in git or in browser/extension code
BASE=https://hackathon-api.applied-intelligence.bsc.es/v1         # GET $BASE/models lists what the key can use
```
Errors: 401 bad key · 404 `model_not_found` (wrong id) · 400 prompt + max_tokens over the context · **524 if a non-streamed request runs more than ~2 min** (stream or lower max_tokens) · occasional dropped connection (set a timeout and retry once).

## The six AINA models
| Model id | Path | What | Card |
| --- | --- | --- | --- |
| `alia-40b` | `/chat/completions` | BSC LLM; fast mode for direct answers, choices, JSON | `BSC-LT/ALIA-40b-fc-2607` |
| `prelude-9b` | `/chat/completions` | Compact LLM with reasoning and **tool calling** (agents, multi-step) | `langtech-innovation/Prelude-9B-fc-evo-2611` |
| `salamandra-ta-7b` | `/chat/completions` | Translation, **40 languages** incl. Arabic, Romanian, Ukrainian, English, French; GPL-3.0 | `BSC-LT/salamandraTA-7b-instruct` |
| `whisper-large-v3-ca` | `/audio/transcriptions` | Catalan ASR with punctuation and capitals; Apache 2.0, benchmarked per accent and gender | `BSC-LT/whisper-large-v3-ca-punctuated-3370h` |
| `matxa-tts-ca` | `/audio/speech` | Catalan TTS, 8 voices `"0"`–`"7"` (**central only**); GPL-3.0, non-commercial per the AINA FAQ | `BSC-LT/matxa-tts-v2-ca-central-graphemes` |
| `catdecide-1` | `/systemone` | Does not write text: picks an option, answers yes/no, scores, with **calibrated probabilities** | `fabriciocarraro/CatDecide-1` |

### ALIA / Prelude (chat)
- Both **reason by default**. Disable reasoning with `"chat_template_kwargs": {"enable_thinking": false}` (in the Python SDK, put it in `extra_body`). The answer is in `message.content`; the reasoning comes separately in `message.reasoning_content`.
- Context 32,768 tokens, shared between the prompt and `max_tokens`.

| Profile | temperature | top_p | freq. penalty | max_tokens | reasoning | Use |
| --- | --- | --- | --- | --- | --- | --- |
| alia-40b fast | 0.1 | — | — | 8192 | off | direct answers, choices, classification |
| alia-40b reasoning | 0.1 | — | 0.2 | 16384 | on | tools, logical inference |
| prelude-9b standard | 0.6 | 0.95 | — | 16384 | on | **tool calls**, hard questions |
| prelude-9b fast | 0.6 | 0.95 | — | 8192 | off | short answers only |

- Empty `content` with `finish_reason: length` means reasoning used up the tokens: raise `max_tokens` or switch reasoning off.
- Tool calls use the standard OpenAI `tools` / `tool_calls` loop. With reasoning off, Prelude often asks for confirmation instead of calling the tool.
- Never use `frequency_penalty` for translation. ALIA in fast mode is unreliable at entailment ("does X follow from Y").

Model cards for `ALIA-40b-fc-2607`, `Prelude-9B-fc-evo-2611` and `CatDecide-1` return 401 (gated or not public yet), so everything about them here comes from the official guide.

### SalamandraTA (chat with a fixed prompt)
Empty system message, `temperature: 0`, `max_tokens ≤ 4096` (context 8192, so split long texts). The user message must follow this format exactly, including spaces:
`"Translate the following text from {Src} into {Tgt}.\n{Src}: {text} \n{Tgt}: "`, using English language names (`Catalan`, `Spanish`, `English`...).
The model card also has templates for **glossary-aware translation** (`Please translate the following {Src} text to {Tgt} while respecting the glossary entries...`), post-editing and structured (HTML/XML) text: grep `sources/model-card-salamandraTA-7b-instruct.md`. It is translation-only (no chat).

### Whisper (multipart/form-data)
Fields: `model=whisper-large-v3-ca`, `language=ca`, `file=@audio`. WAV, MP3 and **OGG/Opus** are known to work. Up to 10 min per file (longer → 400, so cut it with ffmpeg). Response `{"text": ...}`. **Do not** use `response_format=verbose_json` (it currently returns empty text).
Our browsers record `audio/webm;codecs=opus`. Remuxing to OGG is cheap (`ffmpeg -i in.webm -c:a copy out.ogg`) if webm is rejected; `core/audio_conv.py` already retries as OGG.

### Matxa TTS v2 (returns audio bytes, not JSON)
Fields: `model=matxa-tts-ca`, `input` (Catalan text), `voice` `"0"`–`"7"`, `response_format` `wav` (22,050 Hz, default) or `mp3`, `speed` (1 = normal, 1.5 = faster).
- Catalan only: other languages come out unintelligible, so for translated replies use the browser voice.
- Write dates in words: "12/12" is read as «dotze dotze»; write «12 de desembre».
- For long texts, send one sentence at a time and start playing early.
- **No accent parameter:** the event's TTS is central Catalan. The 4-dialect `matxa-tts-cat-multiaccent` (CC BY-NC) is not on the gateway; it only runs locally.

### CatDecide-1 (`POST /systemone`, not in the OpenAI SDK; no temperature or max_tokens)
**On the 2026 event gateway `/systemone` is 404**: send one chat message `Text: <state>\nPregunta: <q>\nOpcions: a; b` (no `Opcions` = yes/no; `Nivells: low; …; high` = score; up to 10 questions) to `/chat/completions`; it answers a markdown table per question (`→ **option** (89.9 %)`), with no `decided`. Our client handles both.
Body: `{"model": "catdecide-1", "state": "<text or JSON>", "questions": {<name>: {...}}}`. Ask every question about one state in a single call.
| type | criteria | answer `choice` |
| --- | --- | --- |
| `choice` | object `{id: description}`, 2+ options | most likely id |
| `noul` | none (yes/no) | `"true"` / `"false"` |
| `score` | list of levels, lowest first | index of the level (`"0"` = first) |
Each answer comes back under `answers.<name>` with `choice`, `confidence` and **`decided`**. `decided: true` means it is safe to act automatically; `false` means ask for more data or hand over to a person.
- Describe each option in words, and offer a «El text no ho diu» option when the text may not say.
- The state is untrusted input, so sensitive decisions need human review.

**Fit with our code:** any yes/no or pick-one decision in the flow maps to `noul` / `choice` (`core/models/catdecide.py`: `si_no`, `tria`), and `decided: false` falls back to rules or asks again. That is a strong "role of AINA" story.

## Other models on the same key (development aids)
The workshop says the key also unlocks larger open-weight models "especially suited to programming". HelmCode's catalog includes `glm5.3-flash`, `deepseek-v4-flash`, `qwen3.6`, `qwen4-35b-a3b`, `gemma4`, `qwen3-embedding`, `rerank`, `kokoro`, `whisper`. Check which ones the event key covers with `GET /models`. Frontier models (Claude/GPT/Gemini) on HelmCode are prepaid credit only and run in the US, so do not assume they are included.
These can drive the team's coding agents through any OpenAI-compatible client. List them as **development tools** in the AI transparency section.

## Legacy: GitBook Hugging Face endpoints
`sources/aina-kit-full.md` ("Aina Hack" section) documents per-model HF Inference Endpoints (Salamandra 2B/7B `-aina-hack`, SalamandraTA-2B, Matxa multispeaker/multiaccent `/api/tts`, Whisper 3catparla raw-body). These are most likely from the **2024 edition**; the 2026 slides and guide only mention the HelmCode gateway. Use them only if the organisers confirm they are live (they would need an HF token).
