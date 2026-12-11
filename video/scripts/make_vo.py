"""Narration for the map video: synthesise each line with Matxa, then retime the video to the voice.

Lines and voices: src/mapa/narracio.json. Figures in a line come from src/mapa/dades.json and are written in
words here (product rule 1: code writes figures, never a person or a model).
The TTS is the backend's own /api/tts, so the AINA key stays in the backend's environment, never in video/.

    python scripts/serve.py                  # from the repo root, with TTS_PROVIDER=aina or local
    python3 scripts/make_vo.py               # → public/audio/vo/*.wav, src/mapa/vo.json, src/mapa/timeline.json
    python3 scripts/make_vo.py --dry         # no audio: estimated durations, to preview pacing and captions
    python3 scripts/make_vo.py --reset       # timeline without narration, no clips
Env: VO_API (default http://localhost:8000).
"""
import argparse
import copy
import json
import math
import os
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src/mapa'
OUT = ROOT / 'public/audio/vo'
API = os.environ.get('VO_API', 'http://localhost:8000')
WORDS_PER_S = 2.6   # Matxa at speed 1, measured on the event's samples; only used by --dry
PAD = 8             # frames of air after each line
BEAT = 18           # time is inserted in whole beats (100 BPM at 30 fps)

UNITS = ['zero', 'un', 'dos', 'tres', 'quatre', 'cinc', 'sis', 'set', 'vuit', 'nou', 'deu', 'onze', 'dotze', 'tretze',
         'catorze', 'quinze', 'setze', 'disset', 'divuit', 'dinou']
TENS = {20: 'vint', 30: 'trenta', 40: 'quaranta', 50: 'cinquanta', 60: 'seixanta', 70: 'setanta', 80: 'vuitanta', 90: 'noranta'}


def numero_en_lletres(n: int) -> str:
    """Catalan cardinal for 0 ≤ n < 1 000 000 (masculine): 412 → «quatre-cents dotze»."""
    if n < 20:
        return UNITS[n]
    if n < 100:
        t, u = divmod(n, 10)
        return TENS[t * 10] + ('' if u == 0 else ('-i-' if t == 2 else '-') + UNITS[u])
    if n < 1000:
        c, r = divmod(n, 100)
        head = 'cent' if c == 1 else UNITS[c] + '-cents'
        return head + ('' if r == 0 else ' ' + numero_en_lletres(r))
    m, r = divmod(n, 1000)
    head = 'mil' if m == 1 else numero_en_lletres(m) + ' mil'
    return head + ('' if r == 0 else ' ' + numero_en_lletres(r))


def placeholders():
    """Values for {placeholders}: spoken (in words) and written (digits) forms, from the pinned data."""
    dades = json.loads((SRC / 'dades.json').read_text())
    geo = json.loads((SRC / 'geo.json').read_text())
    ll = dades['252347']['indicadors']['lloguer']
    ratio = ll['catalunya'] / ll['valor']
    comp = 'A Catalunya, més del doble.' if ratio > 2 else f"A Catalunya, {round(ratio, 1)} vegades més."
    n = len(geo['municipis'])
    fmt = lambda v: f'{v:,}'.replace(',', '.')
    return ({'municipis': numero_en_lletres(n).capitalize(), 'lloguer': numero_en_lletres(round(ll['valor'])), 'comparacio': comp},
            {'municipis': fmt(n), 'lloguer': fmt(round(ll['valor'])), 'comparacio': comp})


def mark(tl, ref):
    scene, name, *idx = ref.split('.')
    v = tl['scenes'][scene]['marks'][name]
    return v[int(idx[0])] if idx else (v[0] if isinstance(v, list) else v)


def tts(text, accent, veu):
    body = json.dumps({'text': text, 'accent': accent, 'veu': veu}).encode()
    req = urllib.request.Request(f'{API}/api/tts', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def check_backend():
    with urllib.request.urlopen(f'{API}/api/estat', timeout=10) as r:
        estat = json.loads(r.read())
    if 'mock' in json.dumps(estat.get('models', {})).lower().split('tts')[-1][:40]:
        raise SystemExit('The backend TTS is mock: start it with TTS_PROVIDER=aina (or local) first.')


def shift_all(tl, at, n):
    """Insert n frames at base frame `at`: every frame ≥ at moves by n."""
    def mv(v):
        return [mv(x) for x in v] if isinstance(v, list) else (v + n if v >= at else v)
    for s in tl['scenes'].values():
        end = s['from'] + s['dur']  # exclusive: an insert at the next scene's start lengthens this one (a hold)
        s['marks'] = {k: mv(v) for k, v in s['marks'].items()}
        s['from'] = mv(s['from'])
        s['dur'] = mv(end) - s['from']
    tl['durationInFrames'] += n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--reset', action='store_true')
    a = ap.parse_args()
    base = json.loads((SRC / 'timeline.base.json').read_text())
    tl = copy.deepcopy(base)
    if a.reset:
        (SRC / 'timeline.json').write_text(json.dumps(tl, indent=1, ensure_ascii=False))
        (SRC / 'vo.json').write_text(json.dumps({'audio': False, 'clips': []}, indent=1))
        print('reset: no narration')
        return
    nar = json.loads((SRC / 'narracio.json').read_text())
    spoken, written = placeholders()
    fps = tl['fps']
    if not a.dry:
        check_backend()
        OUT.mkdir(parents=True, exist_ok=True)
    clips = []
    for c in nar['clips']:
        v = nar['veus'][c['qui']]
        text, caption = c['text'].format(**spoken), c['text'].format(**written)
        if a.dry:
            frames = math.ceil((len(text.split()) / WORDS_PER_S + 0.3) * fps)
        else:
            wav = OUT / f"{c['id']}.wav"
            wav.write_bytes(tts(text, v['accent'], v['veu']))
            with wave.open(str(wav)) as w:
                frames = math.ceil(w.getnframes() / w.getframerate() * fps)
        clips.append({'id': c['id'], 'base': mark(base, c['at']) + c.get('offset', 0), 'frames': frames,
                      'text': text, 'caption': caption if c.get('caption') else None, 'qui': c['qui'], 'accent': v['accent']})
    # Audio first: when a line would run into the next one, insert whole beats just before the next one.
    # Inserts are found in base frames, then applied latest first so earlier ones do not move their anchors.
    clips.sort(key=lambda c: c['base'])
    inserts, shift, prev_end = [], 0, -1
    for c in clips:
        start = c['base'] + shift
        if start < prev_end:
            n = math.ceil((prev_end - start) / BEAT) * BEAT
            inserts.append((c['base'], n))
            shift += n
            start += n
        c['from'] = start
        prev_end = start + c['frames'] + PAD
    for at, n in sorted(inserts, reverse=True):
        shift_all(tl, at, n)
    inserted = sum(n for _, n in inserts)
    last = max(c['from'] + c['frames'] for c in clips) + 30
    if last > tl['durationInFrames']:
        extra = math.ceil((last - tl['durationInFrames']) / BEAT) * BEAT
        tl['scenes']['final']['dur'] += extra
        tl['durationInFrames'] += extra
    (SRC / 'timeline.json').write_text(json.dumps(tl, indent=1, ensure_ascii=False))
    (SRC / 'vo.json').write_text(json.dumps({'audio': not a.dry, 'clips': [
        {k: c[k] for k in ('id', 'from', 'frames', 'text', 'caption', 'qui', 'accent')} for c in clips]}, indent=1, ensure_ascii=False))
    for c in clips:
        print(f"{c['id']:9} {c['from'] / fps:5.1f}s +{c['frames'] / fps:4.1f}s  {c['text']}")
    print(f"inserted {inserted} frames; video is now {tl['durationInFrames'] / fps:.1f} s{' (dry run: no audio)' if a.dry else ''}")



if __name__ == '__main__':
    main()
