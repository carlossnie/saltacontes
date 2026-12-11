"""Download, harmonize and generate uniform 400x400 WebP storybook covers for the corpus.

Every tale in `backend/app/data/corpus_contes.json` receives a matching 400x400 WebP cover in
`frontend/playground/portades/<id>.webp`:
- Scraped web covers (`portada_font_url`) are upper-center square-cropped, exposure-normalized
  (lifting dark images to picture-book brightness), softly warm-graded and framed with a subtle
  Saltacontes paper border + warm vignette so covers from different portals sit harmoniously
  side by side in a grid.
- Text-only tales without a unique source cover (e.g. Contes.cat, Viquitexts) receive a
  matching 2x-supersampled painterly children's book illustration with varied storybook
  palettes, layered scenery and an expressive foreground character or motif tailored to the
  tale's protagonist, genre and era, finished with the exact same vignette and storybook frame.

Usage:
  /usr/bin/python3 scripts/genera_portades.py
  /usr/bin/python3 scripts/genera_portades.py --force
  /usr/bin/python3 scripts/genera_portades.py --only-generated
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / "backend" / "app" / "data" / "corpus_contes.json"
CURATED_DIR = ROOT / "backend" / "app" / "data" / "contes"
OUT_DIR = ROOT / "frontend" / "comu" / "portades"

SIZE = 400
WEB_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

PAPER_RGB = (251, 244, 228)
FRAME_LINE_RGB = (224, 206, 174)
INK_RGB = (43, 33, 24)


def _vignette_mask(size: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    cx = cy = size / 2.0
    max_d = math.hypot(cx, cy)
    pix = mask.load()
    for y in range(size):
        dy = y - cy
        for x in range(size):
            d = math.hypot(x - cx, dy) / max_d
            t = max(0.0, (d - 0.52) / 0.48)
            pix[x, y] = int(min(255, (t * t) * 48))
    return mask


_VIGNETTE = _vignette_mask(SIZE)


def _apply_storybook_finish(im: Image.Image, *, lift_dark: bool = True) -> Image.Image:
    """Apply uniform warm picture-book toning, vignette and cream frame to any 400x400 RGB cover."""
    im = im.convert("RGB")
    if im.size != (SIZE, SIZE):
        im = ImageOps.fit(im, (SIZE, SIZE), method=Image.Resampling.LANCZOS, centering=(0.5, 0.36))

    if lift_dark:
        mean_lum = ImageStat.Stat(im.convert("L")).mean[0]
        if mean_lum < 122:
            boost = min(1.42, 130.0 / max(55.0, mean_lum))
            im = ImageEnhance.Brightness(im).enhance(boost)
            im = ImageEnhance.Color(im).enhance(1.12)
        elif mean_lum > 218:
            im = ImageEnhance.Brightness(im).enhance(0.95)
        im = ImageEnhance.Contrast(im).enhance(1.03)
        im = ImageEnhance.Color(im).enhance(0.97)
        warm = Image.new("RGB", (SIZE, SIZE), PAPER_RGB)
        im = Image.blend(im, warm, 0.06)

    dark = Image.new("RGB", (SIZE, SIZE), INK_RGB)
    im = Image.composite(dark, im, _VIGNETTE)

    draw = ImageDraw.Draw(im)
    border = 6
    draw.rectangle([0, 0, SIZE - 1, border - 1], fill=PAPER_RGB)
    draw.rectangle([0, SIZE - border, SIZE - 1, SIZE - 1], fill=PAPER_RGB)
    draw.rectangle([0, 0, border - 1, SIZE - 1], fill=PAPER_RGB)
    draw.rectangle([SIZE - border, 0, SIZE - 1, SIZE - 1], fill=PAPER_RGB)
    draw.rectangle([border, border, SIZE - 1 - border, SIZE - 1 - border], outline=FRAME_LINE_RGB, width=1)
    return im


def _lerp(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


PALETTES: list[dict[str, Any]] = [
    {"sky": [(126, 198, 236), (252, 236, 196)], "sun": (250, 200, 74), "hills": [(146, 194, 108), (102, 160, 80), (72, 126, 62)], "accent": (228, 87, 46), "night": False},
    {"sky": [(244, 162, 134), (253, 224, 172)], "sun": (255, 226, 128), "hills": [(178, 138, 146), (132, 108, 128), (94, 86, 108)], "accent": (236, 104, 64), "night": False},
    {"sky": [(148, 212, 206), (249, 238, 204)], "sun": (248, 192, 68), "hills": [(124, 184, 146), (86, 150, 114), (62, 116, 92)], "accent": (234, 96, 72), "night": False},
    {"sky": [(168, 146, 214), (250, 204, 174)], "sun": (254, 220, 126), "hills": [(138, 156, 136), (102, 128, 108), (74, 102, 86)], "accent": (224, 88, 72), "night": False},
    {"sky": [(178, 206, 228), (249, 210, 162)], "sun": (244, 162, 66), "hills": [(214, 142, 80), (180, 104, 58), (134, 78, 52)], "accent": (224, 82, 48), "night": False},
    {"sky": [(122, 192, 234), (246, 234, 204)], "sun": (250, 204, 82), "hills": [(86, 170, 206), (56, 138, 180), (40, 108, 152)], "accent": (238, 102, 64), "night": False},
    {"sky": [(44, 54, 106), (102, 88, 154)], "sun": (254, 230, 142), "hills": [(76, 86, 132), (56, 66, 108), (40, 48, 84)], "accent": (246, 194, 82), "night": True},
    {"sky": [(36, 66, 108), (88, 124, 168)], "sun": (254, 228, 128), "hills": [(228, 238, 246), (198, 218, 234), (168, 194, 216)], "accent": (226, 72, 54), "night": True},
]


def _pick_subject(tale: dict[str, Any], rng: random.Random) -> tuple[str, int]:
    """Return (foreground_subject, palette_index) matched to the tale's content."""
    titol = (tale.get("titol") or "").lower()
    pers = tale.get("personatges_detectats") or []
    lloc = tale.get("lloc_principal")
    generes = set(tale.get("generes") or [])
    tipus = tale.get("tipus", "")

    if "festes" in generes or any(k in titol for k in ("nadal", "reis", "pessebre", "desembre")):
        return rng.choice(["estrella_nadal", "ninot_neu", "caseta_hivern"]), 7
    if any(k in titol for k in ("peix", "mariner", "pescador", "cranc", "mar")) or lloc in ("mar", "platja"):
        return rng.choice(["peix", "vaixell"]), 5
    if any(k in titol for k in ("drac", "monstre", "serp")):
        return "drac", rng.choice([1, 3])
    if any(k in titol for k in ("princesa", "príncep", "rei", "emperador", "castell", "fada")) or lloc == "castell":
        return rng.choice(["castell", "corona"]), rng.choice([1, 3])
    if any(k in titol for k in ("gat", "moix", "lleó")) or "gat" in pers:
        return "gat", rng.choice([0, 1, 2])
    if any(k in titol for k in ("guineu", "llop", "gos", "ca", "xacal", "ós", "ossos")) or "llop" in pers or "gos" in pers:
        return "guineu", rng.choice([0, 2, 4])
    if any(k in titol for k in ("orenet", "corb", "ocell", "cigonya", "àliga", "agró", "mussol")) or "ocell" in pers:
        return "ocell", rng.choice([0, 1, 2])
    if any(k in titol for k in ("granota", "tortuga")):
        return "granota", rng.choice([0, 2])
    if any(k in titol for k in ("papallona", "marieta", "primavera", "flor", "formiga", "cigala")):
        return "papallona", rng.choice([0, 2])
    if any(k in titol for k in ("estels", "lluna", "nit", "dormir")) or tipus == "conte_dormir":
        return rng.choice(["mussol", "lluna_llibre"]), 6
    if any(k in titol for k in ("tardor", "castanyera", "girona", "muntanya")) or lloc == "muntanya":
        return rng.choice(["mussol", "caseta_tardor"]), 4
    if tipus == "rondalla":
        return rng.choice(["caseta_tardor", "llibre_magic", "castell"]), rng.choice([1, 3, 4])
    return rng.choice(["llibre_magic", "ocell", "papallona", "gat"]), rng.choice([0, 1, 2, 3])


def _eyes(d: ImageDraw.ImageDraw, lx: int, rx: int, y: int, r: int = 10, cheek: tuple[int, int, int] = (244, 152, 138)) -> None:
    for ex in (lx, rx):
        d.ellipse([ex - r, y - r, ex + r, y + r], fill=INK_RGB)
        d.ellipse([ex - r // 2, y - r // 2, ex, y], fill=(255, 255, 255))
    # Rosy cheeks
    cr = int(r * 1.15)
    d.ellipse([lx - r * 2.5, y + r * 0.6, lx - r * 0.4, y + r * 0.6 + cr], fill=cheek)
    d.ellipse([rx + r * 0.4, y + r * 0.6, rx + r * 2.5, y + r * 0.6 + cr], fill=cheek)


def _draw_star(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple[int, int, int]) -> None:
    pts = []
    for i in range(10):
        ang = math.radians(i * 36 - 90)
        rad = r if i % 2 == 0 else r * 0.44
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    d.polygon(pts, fill=color)


def _draw_cloud(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple[int, int, int]) -> None:
    d.ellipse([cx - r * 1.4, cy - r * 0.55, cx + r * 0.2, cy + r * 0.65], fill=color)
    d.ellipse([cx - r * 0.6, cy - r, cx + r * 0.8, cy + r * 0.6], fill=color)
    d.ellipse([cx + r * 0.1, cy - r * 0.5, cx + r * 1.45, cy + r * 0.65], fill=color)


def _draw_tree(d: ImageDraw.ImageDraw, x: int, base_y: int, h: int, color: tuple[int, int, int], pine: bool = False) -> None:
    trunk = max(8, h // 10)
    d.rectangle([x - trunk // 2, base_y - int(h * 0.52), x + trunk // 2, base_y + 12], fill=(116, 78, 48))
    if pine:
        w = int(h * 0.42)
        for lvl in range(3):
            top = base_y - h + int(lvl * h * 0.24)
            bot = base_y - int((2 - lvl) * h * 0.20) - h // 8
            half = int(w * (0.56 + lvl * 0.22))
            d.polygon([(x, top), (x - half, bot), (x + half, bot)], fill=color)
    else:
        r = int(h * 0.36)
        cy = base_y - int(h * 0.64)
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=color)
        d.ellipse([x - int(r * 1.05), cy - int(r * 0.45), x - int(r * 0.1), cy + int(r * 0.48)], fill=color)
        d.ellipse([x + int(r * 0.1), cy - int(r * 0.5), x + int(r * 1.0), cy + int(r * 0.42)], fill=color)


def _draw_character(d: ImageDraw.ImageDraw, subject: str, accent: tuple[int, int, int], rng: random.Random) -> None:
    cx, cy = 400, 505

    if subject == "gat":
        fur = rng.choice([(242, 166, 76), (232, 134, 72), (168, 146, 134), (245, 224, 184)])
        belly = _lerp(fur, (255, 250, 240), 0.55)
        # Tail
        d.arc([cx + 75, cy + 10, cx + 220, cy + 180], 210, 40, fill=fur, width=26)
        # Body
        d.ellipse([cx - 108, cy - 25, cx + 108, cy + 205], fill=fur)
        d.ellipse([cx - 64, cy + 25, cx + 64, cy + 175], fill=belly)
        # Ears
        d.polygon([(cx - 95, cy - 115), (cx - 105, cy - 225), (cx - 20, cy - 165)], fill=fur)
        d.polygon([(cx + 95, cy - 115), (cx + 105, cy - 225), (cx + 20, cy - 165)], fill=fur)
        d.polygon([(cx - 82, cy - 132), (cx - 88, cy - 196), (cx - 38, cy - 160)], fill=(244, 174, 164))
        d.polygon([(cx + 82, cy - 132), (cx + 88, cy - 196), (cx + 38, cy - 160)], fill=(244, 174, 164))
        # Head
        d.ellipse([cx - 118, cy - 185, cx + 118, cy + 20], fill=fur)
        _eyes(d, cx - 44, cx + 44, cy - 88, 12)
        d.polygon([(cx - 14, cy - 58), (cx + 14, cy - 58), (cx, cy - 42)], fill=(224, 112, 108))
        d.arc([cx - 24, cy - 50, cx, cy - 24], 0, 170, fill=INK_RGB, width=5)
        d.arc([cx, cy - 50, cx + 24, cy - 24], 10, 180, fill=INK_RGB, width=5)
        # Whiskers
        for dy in (-52, -38):
            d.line([(cx - 145, cy + dy), (cx - 72, cy + dy + 4)], fill=INK_RGB, width=4)
            d.line([(cx + 72, cy + dy + 4), (cx + 145, cy + dy)], fill=INK_RGB, width=4)

    elif subject == "guineu":
        fur = rng.choice([(230, 112, 54), (176, 114, 72), (144, 134, 128)])
        cream = (254, 246, 232)
        # Fluffy tail
        d.ellipse([cx + 40, cy + 45, cx + 225, cy + 175], fill=fur)
        d.ellipse([cx + 150, cy + 68, cx + 225, cy + 155], fill=cream)
        # Body
        d.ellipse([cx - 102, cy - 15, cx + 102, cy + 200], fill=fur)
        d.ellipse([cx - 58, cy + 15, cx + 58, cy + 168], fill=cream)
        # Big ears
        d.polygon([(cx - 98, cy - 110), (cx - 112, cy - 240), (cx - 18, cy - 172)], fill=fur)
        d.polygon([(cx + 98, cy - 110), (cx + 112, cy - 240), (cx + 18, cy - 172)], fill=fur)
        d.polygon([(cx - 84, cy - 135), (cx - 94, cy - 208), (cx - 38, cy - 168)], fill=cream)
        d.polygon([(cx + 84, cy - 135), (cx + 94, cy - 208), (cx + 38, cy - 168)], fill=cream)
        # Head + cheek mask
        d.ellipse([cx - 122, cy - 182, cx + 122, cy + 18], fill=fur)
        d.pieslice([cx - 122, cy - 110, cx + 122, cy + 22], 0, 180, fill=cream)
        _eyes(d, cx - 44, cx + 44, cy - 92, 12)
        d.ellipse([cx - 18, cy - 58, cx + 18, cy - 32], fill=INK_RGB)
        d.arc([cx - 26, cy - 38, cx + 26, cy - 8], 15, 165, fill=INK_RGB, width=5)

    elif subject == "ocell":
        body_col = rng.choice([(76, 166, 214), (234, 102, 74), (242, 186, 68), (112, 178, 102)])
        wing_col = _lerp(body_col, INK_RGB, 0.22)
        belly = _lerp(body_col, (255, 250, 240), 0.62)
        # Branch
        d.line([(100, cy + 115), (700, cy + 145)], fill=(122, 82, 48), width=22)
        # Tail
        d.polygon([(cx + 90, cy + 45), (cx + 215, cy - 5), (cx + 205, cy + 75)], fill=wing_col)
        # Round bird body
        d.ellipse([cx - 125, cy - 115, cx + 125, cy + 125], fill=body_col)
        d.ellipse([cx - 88, cy - 35, cx + 68, cy + 112], fill=belly)
        # Wing
        d.ellipse([cx - 10, cy - 25, cx + 118, cy + 88], fill=wing_col)
        # Crest
        d.ellipse([cx - 48, cy - 150, cx - 8, cy - 95], fill=body_col)
        d.ellipse([cx - 18, cy - 165, cx + 24, cy - 105], fill=accent)
        # Beak & eye
        d.polygon([(cx - 118, cy - 45), (cx - 180, cy - 24), (cx - 114, cy - 4)], fill=(246, 184, 52))
        d.ellipse([cx - 72, cy - 68, cx - 44, cy - 40], fill=INK_RGB)
        d.ellipse([cx - 65, cy - 62, cx - 55, cy - 52], fill=(255, 255, 255))
        d.ellipse([cx - 95, cy - 32, cx - 64, cy - 12], fill=(244, 148, 138))

    elif subject == "granota":
        green = (118, 192, 82)
        light = (212, 238, 168)
        # Lilypad
        d.pieslice([cx - 210, cy + 55, cx + 210, cy + 205], 20, 345, fill=(72, 152, 74))
        # Legs & body
        d.ellipse([cx - 135, cy + 20, cx - 45, cy + 135], fill=(96, 168, 66))
        d.ellipse([cx + 45, cy + 20, cx + 135, cy + 135], fill=(96, 168, 66))
        d.ellipse([cx - 105, cy - 55, cx + 105, cy + 135], fill=green)
        d.ellipse([cx - 68, cy + 5, cx + 68, cy + 118], fill=light)
        # Big frog eyes on top
        for ex in (cx - 56, cx + 56):
            d.ellipse([ex - 42, cy - 135, ex + 42, cy - 50], fill=green)
            d.ellipse([ex - 28, cy - 122, ex + 28, cy - 66], fill=(255, 255, 255))
            d.ellipse([ex - 14, cy - 108, ex + 14, cy - 80], fill=INK_RGB)
            d.ellipse([ex - 8, cy - 102, ex, cy - 94], fill=(255, 255, 255))
        # Big smile
        d.arc([cx - 66, cy - 55, cx + 66, cy + 15], 15, 165, fill=INK_RGB, width=7)
        d.ellipse([cx - 88, cy - 38, cx - 56, cy - 18], fill=(244, 152, 142))
        d.ellipse([cx + 56, cy - 38, cx + 88, cy - 18], fill=(244, 152, 142))

    elif subject == "peix":
        fish = rng.choice([(242, 122, 62), (246, 186, 62), (228, 88, 96)])
        fin = _lerp(fish, (254, 224, 124), 0.45)
        cy = 445
        # Bubbles
        for bx, by, br in [(190, 315, 18), (225, 265, 12), (205, 215, 9)]:
            d.ellipse([bx - br, by - br, bx + br, by + br], outline=(255, 255, 255), width=4)
        # Tail & fins
        d.polygon([(cx + 110, cy), (cx + 225, cy - 95), (cx + 205, cy), (cx + 225, cy + 95)], fill=fin)
        d.ellipse([cx - 35, cy - 148, cx + 75, cy - 55], fill=fin)
        # Body
        d.ellipse([cx - 155, cy - 105, cx + 135, cy + 105], fill=fish)
        # Stripes
        d.arc([cx - 45, cy - 95, cx + 35, cy + 95], 250, 110, fill=(255, 248, 232), width=20)
        d.arc([cx + 15, cy - 88, cx + 85, cy + 88], 250, 110, fill=(255, 248, 232), width=16)
        # Eye & smile
        d.ellipse([cx - 102, cy - 42, cx - 64, cy - 4], fill=(255, 255, 255))
        d.ellipse([cx - 94, cy - 34, cx - 74, cy - 14], fill=INK_RGB)
        d.arc([cx - 140, cy - 5, cx - 82, cy + 45], 20, 155, fill=INK_RGB, width=6)

    elif subject == "vaixell":
        y = 515
        d.polygon([(cx - 135, y), (cx + 135, y), (cx + 95, y + 66), (cx - 95, y + 66)], fill=(154, 88, 52))
        d.line([(cx - 100, y + 24), (cx + 100, y + 24)], fill=(246, 202, 92), width=8)
        d.line([(cx, y), (cx, y - 245)], fill=(96, 62, 40), width=10)
        d.polygon([(cx + 8, y - 236), (cx + 148, y - 26), (cx + 8, y - 26)], fill=(254, 248, 236))
        d.polygon([(cx - 8, y - 196), (cx - 112, y - 26), (cx - 8, y - 26)], fill=accent)
        d.polygon([(cx, y - 245), (cx + 58, y - 228), (cx, y - 210)], fill=(246, 194, 72))

    elif subject == "drac":
        green = rng.choice([(102, 178, 92), (82, 164, 146), (138, 122, 188)])
        belly = (248, 214, 120)
        # Wings
        d.polygon([(cx - 40, cy - 20), (cx - 215, cy - 145), (cx - 165, cy + 35)], fill=accent)
        d.polygon([(cx + 40, cy - 20), (cx + 215, cy - 145), (cx + 165, cy + 35)], fill=accent)
        # Body & belly
        d.ellipse([cx - 108, cy - 30, cx + 108, cy + 195], fill=green)
        d.ellipse([cx - 62, cy + 15, cx + 62, cy + 168], fill=belly)
        # Head & horns
        d.polygon([(cx - 68, cy - 155), (cx - 92, cy - 230), (cx - 28, cy - 178)], fill=belly)
        d.polygon([(cx + 68, cy - 155), (cx + 92, cy - 230), (cx + 28, cy - 178)], fill=belly)
        d.ellipse([cx - 110, cy - 190, cx + 110, cy + 15], fill=green)
        d.ellipse([cx - 75, cy - 88, cx + 75, cy + 12], fill=_lerp(green, (255, 255, 255), 0.16))
        _eyes(d, cx - 44, cx + 44, cy - 115, 13)
        d.arc([cx - 42, cy - 52, cx + 42, cy - 4], 15, 165, fill=INK_RGB, width=6)

    elif subject == "mussol":
        col = rng.choice([(148, 112, 86), (124, 108, 152), (176, 126, 78)])
        belly = (246, 232, 206)
        d.line([(90, cy + 175), (710, cy + 155)], fill=(104, 72, 46), width=22)
        d.ellipse([cx - 122, cy - 145, cx + 122, cy + 165], fill=col)
        d.polygon([(cx - 108, cy - 108), (cx - 125, cy - 205), (cx - 38, cy - 140)], fill=col)
        d.polygon([(cx + 108, cy - 108), (cx + 125, cy - 205), (cx + 38, cy - 140)], fill=col)
        d.ellipse([cx - 78, cy - 10, cx + 78, cy + 145], fill=belly)
        # Big owl eyes
        for ex in (cx - 48, cx + 48):
            d.ellipse([ex - 44, cy - 105, ex + 44, cy - 18], fill=(254, 246, 224))
            d.ellipse([ex - 20, cy - 80, ex + 20, cy - 40], fill=INK_RGB)
            d.ellipse([ex - 12, cy - 74, ex - 2, cy - 64], fill=(255, 255, 255))
        d.polygon([(cx - 18, cy - 42), (cx + 18, cy - 42), (cx, cy - 6)], fill=(246, 178, 52))

    elif subject == "papallona":
        w1 = rng.choice([(242, 118, 78), (156, 112, 206), (246, 184, 66), (86, 178, 214)])
        w2 = _lerp(w1, (254, 236, 148), 0.55)
        cy = 420
        # Upper wings
        d.ellipse([cx - 230, cy - 155, cx - 10, cy + 25], fill=w1)
        d.ellipse([cx + 10, cy - 155, cx + 230, cy + 25], fill=w1)
        # Lower wings
        d.ellipse([cx - 185, cy - 5, cx - 10, cy + 145], fill=w2)
        d.ellipse([cx + 10, cy - 5, cx + 185, cy + 145], fill=w2)
        # Wing spots
        for sx, sy, sr in [(cx - 125, cy - 72, 34), (cx + 125, cy - 72, 34), (cx - 95, cy + 72, 22), (cx + 95, cy + 72, 22)]:
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 248, 232))
        # Body & antennae
        d.rounded_rectangle([cx - 22, cy - 110, cx + 22, cy + 125], radius=22, fill=(76, 56, 44))
        d.line([(cx - 8, cy - 105), (cx - 48, cy - 175)], fill=(76, 56, 44), width=6)
        d.line([(cx + 8, cy - 105), (cx + 48, cy - 175)], fill=(76, 56, 44), width=6)
        d.ellipse([cx - 58, cy - 188, cx - 38, cy - 168], fill=accent)
        d.ellipse([cx + 38, cy - 188, cx + 58, cy - 168], fill=accent)

    elif subject == "castell":
        base_y = 605
        wall, shade = (246, 238, 220), (212, 196, 170)
        d.rectangle([cx - 125, base_y - 190, cx + 125, base_y], fill=wall, outline=shade, width=4)
        for tx in (cx - 155, cx + 100):
            d.rectangle([tx, base_y - 255, tx + 55, base_y], fill=wall, outline=shade, width=4)
            d.polygon([(tx - 8, base_y - 255), (tx + 28, base_y - 332), (tx + 64, base_y - 255)], fill=accent)
        d.rectangle([cx - 42, base_y - 305, cx + 42, base_y - 185], fill=wall, outline=shade, width=4)
        d.polygon([(cx - 52, base_y - 305), (cx, base_y - 405), (cx + 52, base_y - 305)], fill=accent)
        d.line([(cx, base_y - 405), (cx, base_y - 455)], fill=INK_RGB, width=5)
        d.polygon([(cx, base_y - 455), (cx + 58, base_y - 435), (cx, base_y - 415)], fill=(248, 198, 72))
        d.pieslice([cx - 44, base_y - 115, cx + 44, base_y - 25], 180, 360, fill=(108, 72, 46))
        d.rectangle([cx - 44, base_y - 70, cx + 44, base_y], fill=(108, 72, 46))
        for wx, wy in [(cx - 127, base_y - 205), (cx + 127, base_y - 205), (cx, base_y - 245)]:
            d.ellipse([wx - 13, wy - 18, wx + 13, wy + 18], fill=(254, 224, 126))

    elif subject == "corona":
        gold = (248, 194, 62)
        shade = (218, 152, 34)
        cy = 465
        # Velvet pillow
        d.rounded_rectangle([cx - 210, cy + 45, cx + 210, cy + 165], radius=55, fill=(158, 76, 114))
        # Crown
        d.polygon([
            (cx - 145, cy + 70), (cx - 165, cy - 85), (cx - 72, cy - 12),
            (cx, cy - 135), (cx + 72, cy - 12), (cx + 165, cy - 85), (cx + 145, cy + 70)
        ], fill=gold, outline=shade, width=5)
        for gx, gy in [(cx - 165, cy - 92), (cx, cy - 144), (cx + 165, cy - 92)]:
            d.ellipse([gx - 18, gy - 18, gx + 18, gy + 18], fill=(255, 240, 172))
        for jx, col in [(cx - 78, (228, 78, 66)), (cx, (76, 168, 214)), (cx + 78, (104, 184, 96))]:
            d.ellipse([jx - 18, cy + 12, jx + 18, cy + 48], fill=col)

    elif subject == "ninot_neu":
        d.ellipse([cx - 115, cy - 10, cx + 115, cy + 200], fill=(252, 254, 255), outline=(210, 226, 238), width=4)
        d.ellipse([cx - 78, cy - 145, cx + 78, cy + 12], fill=(252, 254, 255), outline=(210, 226, 238), width=4)
        # Scarf
        d.rounded_rectangle([cx - 76, cy - 12, cx + 76, cy + 24], radius=14, fill=accent)
        d.rounded_rectangle([cx + 25, cy + 12, cx + 62, cy + 102], radius=12, fill=accent)
        # Hat
        d.rectangle([cx - 86, cy - 152, cx + 86, cy - 128], fill=(56, 62, 86))
        d.rectangle([cx - 56, cy - 235, cx + 56, cy - 145], fill=(56, 62, 86))
        d.rectangle([cx - 56, cy - 168, cx + 56, cy - 148], fill=accent)
        # Face & carrot nose
        _eyes(d, cx - 28, cx + 28, cy - 84, 9)
        d.polygon([(cx, cy - 68), (cx + 68, cy - 52), (cx, cy - 42)], fill=(242, 134, 48))

    elif subject == "estrella_nadal":
        _draw_star(d, cx, 360, 145, (254, 226, 118))
        _draw_star(d, cx, 360, 88, (255, 244, 186))
        # Cozy village roofs below
        for hx, hw, hh, rc in [(210, 120, 125, (218, 82, 62)), (400, 155, 160, (198, 72, 54)), (595, 120, 130, (226, 118, 62))]:
            d.rectangle([hx - hw // 2, 700 - hh, hx + hw // 2, 740], fill=(248, 238, 214))
            d.polygon([(hx - hw // 2 - 16, 700 - hh), (hx, 700 - hh - 78), (hx + hw // 2 + 16, 700 - hh)], fill=rc)
            d.rectangle([hx - 18, 700 - hh + 30, hx + 18, 700 - hh + 68], fill=(254, 224, 118))

    elif subject in ("caseta_hivern", "caseta_tardor"):
        base_y = 655
        d.rectangle([cx - 118, base_y - 165, cx + 118, base_y], fill=(248, 236, 210), outline=(212, 192, 160), width=4)
        d.polygon([(cx - 145, base_y - 158), (cx, base_y - 295), (cx + 145, base_y - 158)], fill=accent)
        d.rectangle([cx + 52, base_y - 280, cx + 86, base_y - 210], fill=(176, 94, 64))
        d.rectangle([cx - 32, base_y - 96, cx + 32, base_y], fill=(128, 82, 48))
        for wx in (cx - 75, cx + 75):
            d.rectangle([wx - 22, base_y - 122, wx + 22, base_y - 78], fill=(254, 224, 120), outline=(128, 82, 48), width=4)

    else:
        # Open magical storybook with floating sparkles (`llibre_magic` / `lluna_llibre`)
        by = 575
        d.rounded_rectangle([cx - 225, by - 25, cx + 225, by + 115], radius=24, fill=accent)
        # Left & right curved pages
        d.polygon([(cx - 200, by - 55), (cx - 8, by - 18), (cx - 8, by + 95), (cx - 200, by + 68)], fill=(255, 250, 238))
        d.polygon([(cx + 200, by - 55), (cx + 8, by - 18), (cx + 8, by + 95), (cx + 200, by + 68)], fill=(252, 245, 228))
        d.line([(cx, by - 18), (cx, by + 98)], fill=(214, 196, 168), width=6)
        # Sparkles rising from the book
        for sx, sy, sr, col in [
            (cx, by - 175, 42, (250, 206, 82)),
            (cx - 108, by - 125, 26, (255, 244, 178)),
            (cx + 115, by - 135, 28, (255, 244, 178)),
            (cx - 48, by - 245, 20, (255, 246, 200)),
            (cx + 58, by - 230, 18, (255, 246, 200)),
        ]:
            _draw_star(d, sx, sy, sr, col)


def generate_storybook_cover(tale: dict[str, Any]) -> Image.Image:
    """Render a painterly 400x400 storybook illustration tailored to the tale."""
    W = SIZE * 2
    seed = int(hashlib.sha256(tale["id"].encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)
    subject, pal_idx = _pick_subject(tale, rng)
    th = PALETTES[pal_idx]

    im = Image.new("RGB", (W, W), PAPER_RGB)
    d = ImageDraw.Draw(im)

    # 1. Sky gradient
    sky_top, sky_bot = th["sky"]
    for y in range(W):
        t = (y / W) ** 0.85
        d.line([(0, y), (W, y)], fill=_lerp(sky_top, sky_bot, t))

    # 2. Sun/moon + stars or clouds
    sun_x = rng.choice([rng.randint(135, 240), rng.randint(560, 665)])
    sun_y = rng.randint(120, 210)
    if th["night"]:
        d.ellipse([sun_x - 86, sun_y - 86, sun_x + 86, sun_y + 86], fill=_lerp(sky_top, th["sun"], 0.25))
        d.ellipse([sun_x - 52, sun_y - 52, sun_x + 52, sun_y + 52], fill=th["sun"])
        d.ellipse([sun_x - 28, sun_y - 60, sun_x + 68, sun_y + 38], fill=_lerp(sky_top, sky_bot, sun_y / W))
        for _ in range(16):
            sx, sy = rng.randint(55, W - 55), rng.randint(50, 390)
            if math.hypot(sx - sun_x, sy - sun_y) > 95:
                _draw_star(d, sx, sy, rng.randint(7, 15), (254, 236, 158))
    else:
        d.ellipse([sun_x - 90, sun_y - 90, sun_x + 90, sun_y + 90], fill=_lerp(sky_bot, th["sun"], 0.35))
        d.ellipse([sun_x - 52, sun_y - 52, sun_x + 52, sun_y + 52], fill=th["sun"])
        for _ in range(2):
            cx = rng.randint(120, W - 120)
            cy = rng.randint(110, 260)
            if math.hypot(cx - sun_x, cy - sun_y) > 130:
                _draw_cloud(d, cx, cy, rng.randint(34, 48), (255, 250, 242))

    # 3. Layered background hills or sea
    h1, h2, h3 = th["hills"]
    if pal_idx == 5:
        for idx, (wy, col) in enumerate([(490, h1), (585, h2), (675, h3)]):
            d.rectangle([0, wy, W, W], fill=col)
            for wx in range(-40, W + 80, 95):
                off = (idx * 35) % 95
                d.ellipse([wx + off - 55, wy - 24, wx + off + 55, wy + 30], fill=col)
    else:
        d.ellipse([-140, 475, 580, 900], fill=h1)
        d.ellipse([230, 500, 960, 920], fill=h2)
        d.ellipse([-100, 625, 920, 980], fill=h3)
        # Subtle side framing trees
        tree_col = _lerp(h2, (46, 98, 56), 0.35) if not th["night"] else _lerp(h2, (36, 62, 86), 0.45)
        if subject not in ("castell", "estrella_nadal"):
            _draw_tree(d, rng.randint(90, 145), rng.randint(580, 635), rng.randint(135, 175), tree_col, pine=rng.random() < 0.5)
            _draw_tree(d, rng.randint(655, 715), rng.randint(580, 635), rng.randint(135, 175), tree_col, pine=rng.random() < 0.5)

    # 4. Expressive foreground character / storybook focal illustration
    _draw_character(d, subject, th["accent"], rng)

    im = im.filter(ImageFilter.SMOOTH)
    im = im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    return _apply_storybook_finish(im, lift_dark=False)


def download_and_normalize(url: str) -> Image.Image:
    req = urllib.request.Request(url, headers={"User-Agent": WEB_UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    im = Image.open(BytesIO(data))
    return _apply_storybook_finish(im, lift_dark=True)


def process_one(tale: dict[str, Any], out_dir: Path, force: bool, only_generated: bool) -> tuple[str, str, str | None]:
    out_path = out_dir / f"{tale['id']}.webp"
    url = tale.get("portada_font_url")
    if only_generated and url and out_path.is_file():
        return tale["id"], tale.get("portada_origen", "web"), None
    if out_path.is_file() and not force and not only_generated:
        return tale["id"], tale.get("portada_origen", "web" if url else "generada"), None

    if url:
        try:
            im = download_and_normalize(url)
            im.save(out_path, format="WEBP", quality=78, method=4)
            return tale["id"], "web", None
        except Exception as err:
            im = generate_storybook_cover(tale)
            im.save(out_path, format="WEBP", quality=80, method=4)
            return tale["id"], "generada", f"fallback ({err})"

    im = generate_storybook_cover(tale)
    im.save(out_path, format="WEBP", quality=80, method=4)
    return tale["id"], "generada", None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download, harmonize and generate uniform 400x400 WebP covers for the corpus.")
    parser.add_argument("--corpus", type=Path, default=CORPUS_PATH)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--force", action="store_true", help="Regenerate all cover files.")
    parser.add_argument("--only-generated", action="store_true", help="Regenerate only text-only generated covers.")
    parser.add_argument("--workers", type=int, default=10, help="Parallel download workers.")
    args = parser.parse_args(argv)

    data = json.loads(args.corpus.read_text(encoding="utf-8"))
    contes = data["contes"]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    valid_names = {f"{c['id']}.webp" for c in contes}
    curated_tales: list[dict[str, Any]] = []
    if CURATED_DIR.is_dir():
        for p in sorted(CURATED_DIR.glob("*.json")):
            cur = json.loads(p.read_text(encoding="utf-8"))
            valid_names.add(f"{cur['id']}.webp")
            curated_tales.append(cur)

    for old in args.out_dir.glob("*.webp"):
        if old.name not in valid_names:
            old.unlink()

    origins: dict[str, str] = {}
    fallbacks = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(process_one, c, args.out_dir, args.force, args.only_generated): c["id"] for c in contes}
        for i, fut in enumerate(as_completed(futs), 1):
            tid, origen, err = fut.result()
            origins[tid] = origen
            if err:
                fallbacks += 1
                print(f"  [{i}/{len(contes)}] {tid}: {err}", file=sys.stderr)

    # Also ensure every curated tale in backend/app/data/contes/ has a matching 400x400 WebP cover.
    curated_gen = 0
    for cur in curated_tales:
        out_path = args.out_dir / f"{cur['id']}.webp"
        if not out_path.is_file() or args.force:
            im = generate_storybook_cover(cur)
            im.save(out_path, format="WEBP", quality=80, method=4)
            curated_gen += 1

    for c in contes:
        c["portada"] = f"/static/comu/portades/{c['id']}.webp"
        c["portada_origen"] = origins[c["id"]]
    args.corpus.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    web_n = sum(1 for v in origins.values() if v == "web")
    gen_n = sum(1 for v in origins.values() if v == "generada")
    total_kb = sum(p.stat().st_size for p in args.out_dir.glob("*.webp")) / 1024.0
    print(f"Done: {len(contes)} corpus + {curated_gen} curated covers in {args.out_dir} ({web_n} web, {gen_n} generades, {fallbacks} fallbacks, {total_kb:.1f} KB total)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
