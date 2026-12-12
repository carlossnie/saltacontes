# Inclusive pronunciation practice: capabilities, limitations & validation

## 1. Verified AINA gateway capabilities (Phase 1)
Verified against `docs/aina-models.md`, `docs/event/aina-endpoints.md`, and `backend/app/core/models/http_models.py`:

| Capability | Event gateway (`whisper-large-v3-ca`) | Notes |
| --- | --- | --- |
| Text transcription (`{"text": ...}`) | **Supported** | Catalan ASR with punctuation/capitals, ≤ 10 min/file. |
| Word-level timestamps | **Unavailable** | `response_format=verbose_json` returns empty text on the gateway. |
| Token confidence / log probabilities | **Unavailable** | Not returned by `/audio/transcriptions`. |
| Phoneme recognition | **Unavailable** | No phoneme endpoint on the AINA gateway. |
| Acoustic forced alignment | **Unavailable** | Word alignment is text-based over ASR output (`domain/alineacio.py`). |
| Pronunciation assessment | **Unavailable** | No clinical or acoustic pronunciation scoring model on the gateway. |
| Alternative transcription candidates (n-best) | **Unavailable** | Single best transcript only. |
| Reference Catalan speech (`matxa-tts-ca`) | **Supported** | Central accent on gateway; 4 accents with optional `TTS_PROVIDER=local`. |

## 2. What Saltacontes implements instead (honest scope)
Because acoustic evidence is unavailable on the event gateway, Saltacontes implements **conservative transcript-based reading discrepancy detection** in `backend/app/domain/alineacio.py`:
- **Never fabricates acoustic confidence** or presents text similarity as a clinical pronunciation score or speech-disorder diagnosis.
- **Conservative Catalan linguistic rules** avoid penalizing legitimate dialectal variation or orthographic ASR artifacts:
  - `b`/`v` betacism (`viu` ~ `biu`)
  - `ll`/`y` ieisme (`lluna` ~ `yuna`)
  - `ny` ~ `n`/`ni` (NFD strips tilde on `ñ`)
  - `tx`/`ig`/`ch` palatal affricate (`cotxe` ~ `coche`, `passeig` ~ `passetx`)
  - `r`/`rr` and silent word-final `-r` in polysyllables (`cantar` ~ `canta`, `dormir` ~ `dormi`)
  - Silent `h` (`havia` ~ `avia`) and silent final consonants (`molt` ~ `mol`, `pont` ~ `pon`, `camp` ~ `cam`, `blanc` ~ `blan`)
  - Word-final obstruent devoicing (`drac` ~ `drag`, `fred` ~ `fret`, `verd` ~ `vert`)
  - Eastern/Western Catalan unstressed vowel neutralization (`a`↔`e`, `o`↔`u`)
  - Apostrophes, contractions, and split/joined tokens (`l'escola` ~ `l escola`, `el gat` ~ `elgat`)
- **Contextual evidence required for negative feedback:** words are only marked `incorrecta` (substituted, omitted, or incomplete) when surrounded by confirmed context (or a clear single-word final mismatch after ≥ 2 confirmed words). Silent recordings, pauses, hallucinations, and large unaligned gaps are classified internally as `incerta` or `pendent` and rendered identically to pending words.

## 3. Five-state visual system (optional «Pràctica de pronunciació» mode)
Default Llegir behaviour remains unchanged (gentle amber underline, no red). When «Pràctica de pronunciació» is enabled, the reading surface has **exactly five distinct visual states**:
1. **PENDING** (also used for `incerta`): neutral dark text (`#231F1E`), no background, no underline.
2. **CURRENT TARGET** (`.actual`): blue text (`#1D4ED8`), light-blue rounded background (`#DBEAFE`), solid blue underline. At most one at a time.
3. **CORRECT** (`.ok`): green text (`#15803D`), no background, no underline.
4. **APPROXIMATE** (`.aprox`): orange text (`#B45309`), dotted orange underline.
5. **INCORRECT** (`.incorrecta`): gentle red text (`#C24141`), wavy red underline, no red background or error icon.

## 4. Limitations and remaining human validation
- **Whisper normalization bias:** `whisper-large-v3-ca` may auto-correct subtle child mispronunciations into canonical Catalan spelling (false negatives) or mis-transcribe quiet/young/accented voices (false positives).
- **Synthetic tests vs. real speech:** automated tests in `tests/test_pronunciacio.py` and `tests/seguiment.test.mjs` verify transcript-level classification and UI stability deterministically; they do not substitute for live trials with real children, newcomers, dialect speakers, and speech therapists.
- **Human validation needed:** test «Pràctica de pronunciació» live against the AINA gateway with diverse Catalan accents, young readers, and real microphones (375 px mobile and desktop) to validate comfort, latency, and Matxa reference playback.
