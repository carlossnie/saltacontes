"""Storybook textures, generated once and committed (never per frame: SVG noise at 1080p is slow).

    python3 scripts/textures.py   # → public/textures/paper.jpg (1920×1080), grain.jpg (multiply overlay), wash.png (1024², mask)

paper.jpg  the cream page: soft blotches, paper fibres and a faint vignette.
grain.jpg  the same fibres on white, to lay over colour with mix-blend-mode: multiply (colour soaks into paper).
wash.png   a watercolour blot (alpha = pigment), used as a mask so big fills are not flat.
Deterministic (fixed seeds), so re-running gives the same files.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parent.parent / 'public/textures'
PAPER = np.array([0xFB, 0xF4, 0xE4], dtype=np.float32)


def smooth_noise(rng, h, w, scale):
    """Value noise: a small random grid upscaled with bicubic filtering."""
    small = rng.random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0 - 0.5


def fibres(rng, h, w):
    """Fine grain plus short horizontal-ish fibres."""
    g = rng.normal(0, 1, (h, w)).astype(np.float32)
    img = Image.fromarray(np.clip(g * 40 + 128, 0, 255).astype(np.uint8))
    streak = np.asarray(img.filter(ImageFilter.BoxBlur(1)).resize((w // 3, h)).resize((w, h), Image.BILINEAR), dtype=np.float32) / 255 - 0.5
    return 0.6 * (g / 4) + 0.8 * streak


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(11)
    h, w = 1080, 1920
    blot = 0.6 * smooth_noise(rng, h, w, 160) + 0.4 * smooth_noise(rng, h, w, 40)
    fib = fibres(rng, h, w)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 1.6
    light = 1 + 0.05 * blot + 0.035 * fib - 0.07 * vig
    paper = np.clip(PAPER[None, None, :] * light[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(paper).save(OUT / 'paper.jpg', quality=90)

    grain = np.clip(255 * (1 + 0.06 * fib + 0.04 * blot - 0.03), 0, 255).astype(np.uint8)
    Image.fromarray(grain).convert('RGB').save(OUT / 'grain.jpg', quality=90)

    n = 1024
    rng = np.random.default_rng(23)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n - 0.5
    r = np.sqrt(xx ** 2 + yy ** 2)
    edge = 0.42 + 0.07 * smooth_noise(rng, n, n, 90) + 0.03 * smooth_noise(rng, n, n, 20)
    body = np.clip((edge - r) / 0.05, 0, 1)                   # soft but irregular border
    pigment = 0.82 + 0.12 * smooth_noise(rng, n, n, 70) + 0.06 * smooth_noise(rng, n, n, 12)
    rim = np.exp(-((r - edge + 0.012) / 0.012) ** 2) * 0.25   # pigment pools at the edge
    alpha = np.clip(body * (pigment + rim), 0, 1)
    a8 = (alpha * 255).astype(np.uint8)                       # CSS masks read alpha: black ink, alpha = pigment
    Image.merge('LA', (Image.new('L', (n, n), 0), Image.fromarray(a8, 'L'))).save(OUT / 'wash.png', optimize=True)
    for p in sorted(OUT.iterdir()):
        print(p.relative_to(OUT.parent.parent), f'{p.stat().st_size // 1024} kB')


if __name__ == '__main__':
    main()
