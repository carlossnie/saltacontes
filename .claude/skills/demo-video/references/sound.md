# Sound: a picture book you can hear

Three layers, one job each. The old map video used a restrained "keynote" sound and banned pings and bells; for
Saltacontes that rule is reversed: playful, bright, acoustic-sounding, like a children's animation, but **tidy**
(the jury still has to hear the voice and follow the story).

| Layer | Job | Made by |
| --- | --- | --- |
| **Voice** | The tale read aloud, the characters, the child reading, a short narrator line where the picture can't say it | `scripts/make_vo.py` → Matxa through the backend's `/api/tts` |
| **Foley / effects** | Follow the drawing: a boing on a squash, a sparkle on a recognised word, a page rustle on a turn | `scripts/make_audio_<video>.py`, synthesised in `scripts/synth.py` |
| **Music** | Carries the mood of each part of Nur's journey | the same script, on the `music` bus |

## Voice

**Who speaks** (one Matxa voice `"0"`–`"7"` each, fixed for the whole video; list them in `narracio.json`):
- **Conte** (the storyteller): warm and slow, reads the tale sentences. The gateway's Matxa has a `speed` field but `/api/tts` does not expose
  it yet (`docs/API.md`): add it in core with a docs/API.md update, or slow the reading with gaps between phrases.
- **Nur** (the child reading): a lighter voice; reads word by word with small natural hesitations — build them by
  synthesising the sentence in chunks and leaving gaps, never by speeding up. The stumble on «badall» is a chunk that
  stops («ba…») then the full word after the hint.
- **Drac**, **mussol**, **mestra**: one voice each, with very short lines.
- **Narrador**: at most one short sentence per scene, and only if the words on screen don't already say it.

No recorded real children, ever. An adult team member may voice Nur only with written consent.

**Word timing for the karaoke.** The karaoke highlights each word as it is spoken, so the video needs word times:
- Split the sentence into one TTS call per word or short phrase and concatenate them with short gaps: the clip
  lengths give the times exactly, and the gaps make it sound like a child reading.
- `/api/transcriu` returns only `{text, temps_asr_ms}` (no word timestamps, `docs/API.md`), so Whisper cannot time
  the words for the video today. If the product's reading feature adds word-level alignment, use that instead: it is
  also an honest demo of the product.
- Store the times in `vo.json` (`{"id": …, "words": [{"w": "drac", "from": 412, "to": 428}]}`) and read them in the
  Karaoke effect. Never estimate word times by hand.

**Writing for the voice:** short sentences, numbers in words, the tale at ~2.3 words/s, the narrator at ~2.6.

**Where it lives.** `src/conte/<video>/narracio.json`: each line has `id`, `at` (a timeline mark) + optional `offset`,
`qui`, `text`, `caption` (false when the words are already on screen, which is always for tale sentences).
`make_vo.py` currently reads `src/mapa/`: make its folder an argument (`--video conte/teaser`) before using it.

```bash
python scripts/serve.py                         # backend with TTS_PROVIDER=aina
cd video && python3 scripts/make_vo.py           # synthesise, retime timeline.base.json → timeline.json + vo.json
python3 scripts/make_vo.py --dry                 # estimate durations, no audio
python3 scripts/make_vo.py --reset               # timeline without narration
```

It refuses to run if the backend's TTS is `mock`, and the key never enters `video/`. The voice sets the timing:
the script inserts whole beats (15 frames at 120 BPM) where a line would overrun, and picture and sound shift together.

## Foley: follow the drawing

Add a "storybook palette" to `scripts/synth.py` (the keynote palette stays for the old videos). All synthesised:
- `marimba(f)`: sine + 4th-partial sine, fast decay (wooden).
- `glock(f)`: FM bell, bright, short (sparkles, stars).
- `pizz(f)`: Karplus–Strong pluck (tiptoes, sneaking, the typewriter of a child).
- `boing(f0, f1)`: sine with a fast pitch bend down then a wobble (squash and stretch).
- `slide_whistle(f0, f1)`: sine glide (jumps up, falls down).
- `pop()`: a short filtered noise burst + sine blip at 600–900 Hz (things popping up).
- `swish(d)`: band-passed noise sweep (flights, page turns).
- `rustle(d)`: crackly paper noise (page turns, pages appearing).
- `pencil(d)`: grainy high-passed noise in short strokes (writing, drawing-on).
- `snore()`, `yawn()`: shaped noise + low formant glides for the dragon.

| Moment | Sound | Level |
| --- | --- | --- |
| A recognised word | `glock`, rising notes along the sentence's scale (C, D, E, G, A…) | low, light |
| A stumbled word | a soft two-note `marimba` "hmm" (down a minor third) — never a buzzer | very low |
| A thing pops up | `pop` + a `glock` | low |
| Jump / landing | `slide_whistle` up, `boing` on the squash, a soft thud for the dust | medium |
| Flight along an arc | `swish` the length of the move, panned with the dragon | medium |
| Typing / writing | `pencil` per word, `pizz` for each phrase underline | low |
| Page turn | `rustle` + `swish` | medium |
| Hint lantern goes out | one low `glock` | low |
| Title | a run up on marimba + glock, then the resolving chord | medium |

Rules that keep it from turning into noise:
- **Sync to the frame of the action** (the squash frame, the pop frame), read from `timeline.json` or computed by the
  same formula as the picture (comment "Mirrored in make_audio_<video>.py").
- **Nothing under a spoken word's stress**; if a sparkle would land on a stressed syllable, move it to the gap.
- At most one foley sound every ~0.5 s; group rapid events (five sparkles = one glock arpeggio).
- Foley sits 6–10 dB under the voice; bright sounds (glock) a bit lower than wooden ones.

## Music

- **Instruments:** marimba or kalimba (melody), pizzicato strings (bass and rhythm), a light hand-percussion loop
  (shaker, woodblock) from the second act on, glockenspiel doubling the melody on the happy moments, a soft pad for
  the hook. No drum kit, no synth leads.
- **Harmony follows Nur's journey:**
  - the hook and «tres mesos»: A minor, sparse, a little lost;
  - reading and the dragon waking: C major, bouncy, 120 BPM, pizzicato on the beat;
  - the stumble: hold on a suspended chord (it waits for her);
  - writing and the flight: the full band, a rising sequence (C, F, G, Am → F, G, C);
  - the teacher: calmer, the same theme on marimba alone;
  - the close: the theme with everything, resolving on C major with half a second of air before the title.
- **One theme**, a 4-bar hummable melody, reused in every part (variation, not new tunes): that is what makes it feel
  like a story.
- **Ducking:** the music drops ~10 dB under every voice clip (0.15 s down, 0.4 s back); under the karaoke reading it
  drops further (~14 dB): the child's voice is the point.
- **Loudness:** −16 LUFS integrated, true peak −1.5 dBTP (`Mixer.render`); check with
  `ffmpeg -i out.mp4 -af ebur128 -f null -`. Spectrogram for clicks:
  `ffmpeg -i x.wav -lavfi showspectrumpic=s=1400x360:scale=log:fscale=log x.png` (bright vertical lines are clicks).

## Checklist before rendering

1. `make_vo.py` (or `--reset`), then `make_audio_<video>.py`: effects read the retimed timeline.
2. Listen once for: overlapping lines, a sparkle under a word, music too loud under Nur's reading, a sound with no
   picture or a big action with no sound.
3. Watch once muted: the karaoke and the captions carry the story.
