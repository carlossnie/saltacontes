# Sound effects, music and narration

The map video's audio is built from three layers. Each layer has one job.

| Layer | Job | Made by |
| --- | --- | --- |
| **Narration** | Says what the picture cannot: the problem, the product's own answer, what the verdicts mean | `scripts/make_vo.py` → Matxa through the backend's `/api/tts` |
| **Effects** | Mark the few moments that matter: the camera moves and lands, a verdict, the name | `scripts/make_audio_<video>.py`, synthesised in `scripts/synth.py` |
| **Music** | Leads, and carries the arc: an open minor colour under the problem, a calm cycle under the product, a resolved chord under the name | the same script, on the `music` bus |

## Narration

**Who speaks.** Use three voices and do not mix up their roles:
- **Narrador**: central, calm. It speaks at most one short sentence per scene. It never reads out what is already written on screen.
- **Periodista**: the person who asks. Use a different Matxa speaker, so the audience hears two people.
- **Resposta**: the product itself, answering in the accent of the place asked about (nord-occidental for Tremp). This is the wow, so the line is the product's real answer, built by a template from the data.

**Writing for the voice:**
- Short sentences. One idea per line, and a pause between lines rather than commas.
- About 2.6 words per second: a 5-second scene holds 10–12 words.
- Write numbers in words, because Matxa reads digits badly (`docs/event/aina-endpoints.md`). Generate those words from the data with `numero_en_lletres` in `make_vo.py`, never by hand (product rule 1). Round for the ear: «uns quatre-cents dotze euros» is clearer than «quatre-cents onze amb set».
- Name the verdicts exactly as the product does («Coincideix», «Difereix»), and say a promise «no es pot verificar».

**Where it lives.** `src/<video>/narracio.json` holds the voices and the lines. Each line has:
- `id`;
- `at`, a timeline mark such as `"resposta.figure"`, plus an optional `offset` in frames;
- `qui`, which of the three voices speaks it;
- `text`, which may contain placeholders the script fills from `dades.json`;
- `caption`: `false` when the words are already on screen.

A native speaker reviews this file and `copy.ts`.

**Generating it.**
```bash
python scripts/serve.py                 # backend with TTS_PROVIDER=aina (gateway key, Fri 11) or local (multi-accent Matxa, T022)
cd video && python3 scripts/make_vo.py  # synthesises every line, retimes the video, writes src/mapa/vo.json
python3 scripts/make_vo.py --dry        # no audio: estimates durations to preview the pacing and captions
python3 scripts/make_vo.py --reset      # back to the timeline without narration
```

**Rules for generating it:**
- The script speaks to the backend, so the AINA key stays in the backend's environment and never enters `video/`.
- It refuses to run if the backend's TTS is `mock`.
- The event's Matxa is central only. Without the local multi-accent server, the «resposta» line comes out central: say so, or wait for T022.

**Audio first.** The voice sets the timing, not the other way round.
- `make_vo.py` measures each clip and inserts time just before any line that would run into the next one, in whole beats (18 frames). Everything after it, picture and sound, shifts together.
- You edit `timeline.base.json`. The script writes `timeline.json` from it.

**Captions.** Burn in the lines marked `caption: true`: a black rounded box with white Roboto, bottom centre. Most people watch muted.

## Style: a keynote, not a cartoon

The jury watches this in a hackathon presentation. The sound must feel like a product keynote: calm, warm, confident. The first version used ticks on every counter, pings, bells, plucked arpeggios, snaps and hats, and the team found it childish and informal. Do not do that again.

- **Music leads; effects are rare.** Most of what the audience hears is the music. An effect is used only where something important happens: the camera moves, it lands, a verdict appears, the name arrives. About one effect every 3–5 seconds at most.
- **Felt more than heard.** Effects sit 10–15 dB under the music. Low and dark sounds (air swells, a sub drop, a soft sine tone); nothing bright, nothing percussive above 2 kHz.
- **No sound for small UI motion.** Counters, bars, labels, highlights, chips and words appearing are silent. The picture carries them.
- **Banned:** ticks, clicks, pops, pings, bells, plucked arpeggios, risers with a whistle, snaps, hats, drum grooves, cartoon whooshes, "success" jingles, anything that sounds like a phone or a game.

## Effects

Instruments are in `scripts/synth.py`, under "keynote palette".

| Moment | Sound | Level |
| --- | --- | --- |
| The map appears | `air`: a dark swell of air, about 2 s | low |
| Camera flight | `air`, the length of the move, peaking just before landing | medium |
| Landing | `sub`: a low sine that drops and fades | felt, not heard |
| A card arrives or leaves | a short `air` | very low |
| A claim flies to its town | a short `air`, panned towards the town | very low |
| ✓ Coincideix | `glass`: two quiet sine tones a fifth apart (D6 + A6) | low |
| ✗ Difereix | `glass`: two tones falling by a semitone (F♯5 → F5): a little tension, never an alarm | low |
| ? No verificable | one neutral `glass` tone (B4) | very low |
| The name | an `air` swell into it, then a `sub` | medium |

## Music and mix

- **Instruments:** `warm` (a pad with two overtones only), `felt` (a felt piano: soft hammer, long decay) and a very quiet low pulse on each downbeat. No drums.
- **Harmony follows the story:**
  - B minor, open and slow, under the problem;
  - a suspended chord under the question (it waits for the answer);
  - a slow four-bar cycle in D major once the product answers (D, Bm, G, A);
  - a resolution on D major 9 for the name, held to the end, with half a second of air before it.
- **Tempo** comes from the timeline (100 BPM), but the music moves in bars, not beats: chords change once per bar, and the piano plays 2–3 notes per bar.
- **Low end:** keep the sub pulse very quiet. A projector has no subwoofer, and too much low end only makes the mix muddy. `Mixer.render` high-passes at 32 Hz.
- **Ducking:** the music sits on its own bus and drops about 10 dB under every narration clip, with a 0.15 s fade down and a 0.4 s fade back.
- **Loudness:** −16 LUFS integrated, true peak −1.5 dBTP (`Mixer.render`). Check it with `ffmpeg -i out.mp4 -af ebur128 -f null -`.
- **Checking without ears:** draw a spectrogram (`ffmpeg -i x.wav -lavfi showspectrumpic=s=1400x360:scale=log:fscale=log x.png`). Bright vertical lines are clicks, and dense energy above 3 kHz means it sounds harsh. A person still has to listen before it is shown.

## Checklist before rendering

1. Run `make_vo.py` (or `--reset`), and then `make_audio_<video>.py`: the effects read the retimed timeline.
2. Watch once with sound, listening for:
   - lines that overlap;
   - a hit under a word;
   - music too loud under the voice.
3. Watch once muted, and check that the captions carry the story.
