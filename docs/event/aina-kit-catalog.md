# AINA Kit catalog (compact)

Source: `sources/aina-kit-full.md` (https://langtech-bsc.gitbook.io/aina-kit, retrieved 2026-12-08). Hugging Face orgs: `BSC-LT`, `projecte-aina`.
Licences: models are Apache 2.0 unless stated otherwise; datasets are mostly CC. Grep the source for a model id to read its card text.

## Text (LLMs)
| Id | Use |
| --- | --- |
| **Event API (2026):** `BSC-LT/ALIA-40b-fc-2607` (`alia-40b`), `langtech-innovation/Prelude-9B-fc-evo-2611` (`prelude-9b`), `fabriciocarraro/CatDecide-1` (`catdecide-1`) | The LLM and decision models available at the hackathon, see `aina-endpoints.md` |
| `BSC-LT/salamandra-7b-instruct-2606` | Latest 7B instruct (ca/es/en): better at following instructions and the system prompt, multi-turn, long context |
| `BSC-LT/salamandra-7b-instruct-aina-hack`, `-2b-instruct-aina-hack` | Hackathon variants tuned to follow the system prompt (have endpoints, see `aina-endpoints.md`) |
| `BSC-LT/salamandra-2b-instruct` | Small instruct model |
| `BSC-LT/ALIA-40b-instruct-2606` (+ `-GGUF`) | 40B multilingual instruct |
| `BSC-LT/ALIA-40b-fc-2606` (+ `-GGUF`) | 40B **function calling** |
| `BSC-LT/salamandra-7b-instruct-guard` | Content moderation (safety classifier) |
| `projecte-aina/salamandra-7b-aligned-EADOP` | Proof of concept: **RAG question answering fine-tuned with EADOP data** (Generalitat legal/administrative language). Relevant for plain administrative Catalan |
| Base models | `ALIA-40b`, `salamandra-7b`, `salamandra-2b` (35 European languages) |
| Encoders | `MrBERT-ca`, `RoBERTa-ca`, `roberta-base/large-ca-v2`, `distilroberta-base-ca-v2`, `longformer-base-4096-ca-v2`, `ST-NLI-ca` (sentence embeddings, **no licence**) |
| Task models (`projecte-aina/…`) | NER: `DEBERTA_CIEL`, `multiner_ceil`, `roberta-base-ca-v2-cased-ner`; classification: `-cawikitc` (zero-shot), `-cased-tc`, `-wikicat-ca`; **intents**: `roberta-base/large-ca-v2-massive`; STS: `-cased-sts`; QA: `-cased-qa`; entailment: `-cased-te`; paraphrase: `roberta-large-ca-paraphrase`; POS: `-cased-pos` |
| Word embeddings | Catalan CBOW floret (Zenodo 7330331), CC-BY |

## Speech
| Id | Use / licence |
| --- | --- |
| `projecte-aina/whisper-large-v3-ca-3catparla`, `faster-…` | ASR ("Whisper-3cat"), has endpoints |
| `BSC-LT/whisper-bsc-large-v3-cat`, `faster-whisper-bsc-large-v3-cat` | ASR (runs locally with faster-whisper if ever needed) |
| `BSC-LT/whisper-large-v3-ca-punctuated-3370h`, `faster-…` | ASR with punctuation |
| `BSC-LT/whisper-timestamped-cs` | ASR with code-switching, timestamps |
| `projecte-aina/stt-ca-citrinet-512` | Light ASR, has an endpoint |
| `projecte-aina/stt_ca-es_conformer_transducer_large` | Bilingual ca/es ASR, CC-BY |
| `BSC-LT/ConMamba-small-ca`, `projecte-aina/whisper-large-v3-tiny-caesar`, `BSC-LT/hubert-base-ca-2k` | Other ASR / speech encoders |
| `BSC-LT/catalan-verification-model-pkt-a/b` | Catalan speech verification |
| `projecte-aina/matxa-tts-cat-multiaccent` | TTS in 4 dialects, 8 voices, **CC BY-NC** |
| `projecte-aina/matxa-tts-cat-multispeaker` (Apache 2.0 per the licence table), `BSC-LT/matxa-tts-v2-ca-central-graphemes` (**GPL-3.0**, the event TTS) | Central TTS, many speakers. The AINA FAQ: Matxa voices are non-commercial only |
| `projecte-aina/alvocat-vocos-22khz` | Vocoder, CC BY-NC |

## Machine translation
- `BSC-LT/salamandraTA-7b-instruct`, `salamandraTA-2b-instruct` (+ GGUF), plus `-academic` variants: multilingual MT, has an endpoint (2B).
- `projecte-aina/aina-translator-{ca-es, es-ca, ca-en, en-ca, ca-pt, pt-ca, ca-it, it-ca, ca-fr, fr-ca, ca-de, de-ca, ca-zh, zh-ca, gl-ca, eu-ca}` (fairseq; Docker `projecteaina/mt-api`).
- Parallel corpora include **GEnCaTa (gencat.cat)** and Generalitat CA-EN/CA-ES public administration collections, which are useful for administrative vocabulary.

## Datasets (categories)
- Text: a massive corpus; annotated sets for function calling, NER, sentiment, text classification, conversational/multilingual QA, intents, paraphrase, STS, summarisation, abusive language, causal reasoning, **RAG**; instruction and evaluation sets.
- Speech: Common Voice ca (with age, gender, dialect metadata), transcribed speech corpora.
- Evaluation / bias: CaBBQ, EsBBQ, VeritasQA, GenEval Catalan, MuST-SHE. Benchmarks: CLUB (club.aina.bsc.es), ASR Arena (HF space `BSC-LT/CATALAN-ASR-ARENA`).

## Resources relevant to the current idea
_Fill in once the idea is settled (`docs/idea.md`): which datasets or benchmarks of the catalogue above help us build, evaluate or pitch it._

## Running models
- Hackathon HF endpoints (`aina-endpoints.md`), or deploy on your own HF Inference Endpoints, SageMaker, Vertex AI or Azure AI Studio.
- Docker REST APIs: `projecteaina/tts-api`, `projecteaina/mt-api`.
- Integrations: spaCy, Spark NLP, RASA, coqui TTS, NVIDIA NeMo, eSpeak, OpenNMT, MTUOC.
- Hardware rule of thumb: about 2 bytes/parameter in FP16 and about 0.5 in 4-bit (7B ≈ 15 GB FP16, ≈ 4–5 GB Q4). TTS and phonetic models run on CPU with 8–12 GB of RAM.
- Demos (HF Spaces): `BSC-LT/ChatUI`, `BSC-LT/SalamandraTA-7B-Demo`, `projecte-aina/catalan_tts_arena`, `projecte-aina/matxa-alvocat-tts-ca`, `projecte-aina/transcripcio-fonetica-catala`.
