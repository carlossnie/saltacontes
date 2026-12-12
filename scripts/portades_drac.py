"""Restyle the tale covers as «Drac pintat» picture-book spot illustrations (and make them lighter).

Each cover in `frontend/comu/portades/<id>.webp` (scraped illustration or generated painting, often with the old
cream frame and warm vignette baked in by `scripts/genera_portades.py`) becomes:

- crisp white paper,
- ONE big organic watercolour splash behind the picture (pistachio by default; pale aqua, warm sand or soft lavender
  when the tale's title/genre/keywords point to sea, castle or night; seeded pick when nothing matches),
- the original picture, with the old frame cropped away, lifted, slightly desaturated, pencil-hatched and flecked
  with paper specks, clipped into an irregular blob a bit smaller than the canvas and slightly off the splash,
- a wobbly double-sketched dip-pen ink outline (#231F1E) that overshoots where the strokes start and end.

Everything is seeded by the tale id, so re-runs give identical bytes. The script never re-processes its own output:
`frontend/comu/portades/drac.json` maps id -> {"sha1": sha1 of the output bytes, "src": git blob id of the source}.
A cover whose bytes match its manifest sha1 is skipped; with --force it is rebuilt from its original source, read
back from git (`git cat-file blob <src>`). A cover that is not in the manifest (or was replaced) is the source.

Usage:
  python scripts/portades_drac.py                       # restyle every cover not yet restyled
  python scripts/portades_drac.py --force               # rebuild all from their originals
  python scripts/portades_drac.py --only el-cigronet,drac-petit --sheet /tmp/sheet.png
  python scripts/portades_drac.py --only a,b --pairs /tmp/pairs.png   # original vs new, side by side
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import subprocess
import sys
import unicodedata
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / "backend" / "app" / "data" / "corpus_contes.json"
CURATED_DIR = ROOT / "backend" / "app" / "data" / "contes"
OUT_DIR = ROOT / "frontend" / "comu" / "portades"
MANIFEST = OUT_DIR / "drac.json"

OUT = 400  # output size (px)
SS = 2  # supersampling factor for the organic shapes and the ink line
W = OUT * SS
INSET = 0.06  # crop this share off each side of the source (old frame + vignette)

INK = (35, 31, 30)  # #231F1E
WHITE = (255, 255, 255)

# Splash hues from the style pack: bosc pistachio, mar pale aqua, castell warm sand, nit soft lavender.
HUES = {
    "bosc": [(228, 239, 214), (221, 236, 200)],
    "mar": [(211, 238, 245)],
    "castell": [(244, 231, 206)],
    "nit": [(224, 218, 242)],
}

# Keyword stems (accent-free, lower case) that pick a splash hue.
KEYWORDS = {
    "mar": ["mar", "mars", "platja", "peix", "riu", "aigua", "pluja", "llac", "ona", "onades", "vaixell", "barca",
            "balena", "sirena", "pirata", "pirates", "illa", "far", "pescador", "dofi", "gota", "neu", "oceà", "ocea",
            "submari", "port", "mariner", "estany", "font", "nuvol", "nuvols", "cel"],
    "castell": ["castell", "castells", "princesa", "princeses", "princep", "princeps", "rei", "reis", "reina", "reines", "cavaller", "cavallers", "gegant", "gegants", "desert",
                "palau", "corona", "moli", "poble", "mercat", "tardor", "blat", "pa", "sant", "jordi", "rosa",
                "camell", "sol", "castanyera", "castanyes", "pastor", "pages", "ciutat"],
    "nit": ["nit", "lluna", "estrella", "estrelles", "somni", "somnis", "dormir", "son", "fosc", "fosca", "foscor",
            "bruixa", "bruixes", "fantasma", "fantasmes", "por", "mag", "magia", "fada", "fades", "nadal", "tio",
            "monstre", "monstres", "follet", "follets", "encantat", "encanteri"],
    "bosc": ["bosc", "arbre", "arbres", "fulla", "fulles", "flor", "flors", "prat", "jardi", "hort", "muntanya",
             "herba", "primavera", "granota", "conill", "llop", "ocell", "ocells", "cargol", "formiga", "eriço",
             "erico", "guineu", "esquirol", "cigronet", "llavor", "pi", "bolet", "bolets", "natura"],
}
GENRE_HINT = {"natura": "bosc", "animals": "bosc", "fantasia": "nit", "festes": "castell"}


# ---------------------------------------------------------------------------------------------------------------
# Tale lookup and seeding


def _norm(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    out, cur = [], []
    for ch in text:
        if ch.isalnum():
            cur.append(ch)
        elif cur:
            out.append("".join(cur))
            cur = []
    if cur:
        out.append("".join(cur))
    return out


def load_tales() -> dict[str, dict[str, Any]]:
    """id -> {"title": str, "text": str, "genres": [..]} for corpus and curated tales."""
    tales: dict[str, dict[str, Any]] = {}
    if CORPUS_PATH.is_file():
        for c in json.loads(CORPUS_PATH.read_text(encoding="utf-8")).get("contes", []):
            extra = " ".join(str(c.get(k) or "") for k in ("resum", "lloc_principal"))
            extra += " " + " ".join(map(str, c.get("etiquetes") or [])) + " " + " ".join(map(str, c.get("personatges_detectats") or []))
            tales[c["id"]] = {"title": c.get("titol", ""), "text": extra,
                              "genres": [c.get("genere")] + list(c.get("generes") or [])}
    if CURATED_DIR.is_dir():
        for p in sorted(CURATED_DIR.glob("*.json")):
            cur = json.loads(p.read_text(encoding="utf-8"))
            text = " ".join(str(f.get("text", "")) for f in (cur.get("frases") or [])[:8] if isinstance(f, dict))
            tales.setdefault(cur["id"], {"title": cur.get("titol", ""), "text": text, "genres": []})
    return tales


def pick_hue(tid: str, tale: dict[str, Any] | None, rng: random.Random) -> tuple[int, int, int]:
    """Deterministic splash hue: keyword score (title words weigh 3) + genre hint, else a seeded pick."""
    score = {k: 0.0 for k in HUES}
    if tale:
        title = set(_norm(tale["title"]) + _norm(tid.replace("-", " ")))
        body = _norm(tale["text"])
        for place, words in KEYWORDS.items():
            ws = set(words)
            score[place] += 3 * len(title & ws) + 0.5 * sum(1 for w in body if w in ws)
        for g in tale["genres"]:
            if g in GENRE_HINT:
                score[GENRE_HINT[g]] += 0.75
    best = max(score.values())
    if best <= 0:
        place = rng.choices(["bosc", "mar", "castell", "nit"], weights=[4, 2, 2, 2])[0]
    else:
        place = next(k for k in ("nit", "mar", "castell", "bosc") if score[k] == best)
    return rng.choice(HUES[place])


# ---------------------------------------------------------------------------------------------------------------
# Shapes and textures


def smooth_noise(rng: random.Random, cells: int, size: int, lo: int = 0, hi: int = 255) -> Image.Image:
    """Seeded low-frequency noise (L), upscaled bicubically from a tiny random grid."""
    small = Image.frombytes("L", (cells, cells), bytes(rng.randint(lo, hi) for _ in range(cells * cells)))
    return small.resize((size, size), Image.Resampling.BICUBIC)


def blob_points(cx: float, cy: float, rx: float, ry: float, rng: random.Random, *, n: float, amp: float,
                fine: float, rot: float = 0.0, pts: int = 480) -> list[tuple[float, float]]:
    """An organic closed contour: a superellipse (exponent n) with seeded low and high harmonic wobble."""
    low = [(k, rng.uniform(0.4, 1.0) * amp / (1 + 0.35 * (k - 2)), rng.uniform(0, math.tau)) for k in range(2, 7)]
    high = [(k, rng.uniform(0.3, 1.0) * fine, rng.uniform(0, math.tau)) for k in range(9, 23, 3)]
    out = []
    for i in range(pts):
        t = math.tau * i / pts
        c, s = math.cos(t), math.sin(t)
        r = 1.0 / ((abs(c) ** n + abs(s) ** n) ** (1.0 / n))
        r *= 1.0 + sum(a * math.sin(k * t + p) for k, a, p in low) + sum(a * math.sin(k * t + p) for k, a, p in high)
        x, y = rx * r * c, ry * r * s
        xr = x * math.cos(rot) - y * math.sin(rot)
        yr = x * math.sin(rot) + y * math.cos(rot)
        out.append((cx + xr, cy + yr))
    return out


def poly_mask(points: list[tuple[float, float]], size: int = W) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    return m


def watercolour_splash(hue: tuple[int, int, int], rng: random.Random) -> Image.Image:
    """One organic pale wash on white paper, with darker pigment pooling at its uneven edge and a few droplets."""
    ox, oy = rng.choice([-1, 1]) * rng.uniform(0.022, 0.04) * W, rng.choice([-1, 1]) * rng.uniform(0.018, 0.035) * W
    pts = blob_points(W / 2 + ox, W / 2 + oy, 0.462 * W, 0.452 * W, rng, n=2.6, amp=0.075, fine=0.012,
                      rot=rng.uniform(-0.4, 0.4))
    mask = poly_mask(pts)
    # Droplets near the splash rim.
    d = ImageDraw.Draw(mask)
    for _ in range(rng.randint(2, 4)):
        t = rng.uniform(0, math.tau)
        rr = rng.uniform(0.47, 0.49) * W
        x, y = W / 2 + ox + rr * math.cos(t), W / 2 + oy + rr * math.sin(t)
        r = rng.uniform(0.006, 0.014) * W
        x, y = min(max(x, r + 4), W - r - 4), min(max(y, r + 4), W - r - 4)
        d.ellipse([x - r, y - r * 0.85, x + r, y + r * 0.85], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.6 * SS))
    # Uneven pigment inside (0.72..1) and a darker pooled edge.
    body = ImageChops.multiply(mask, smooth_noise(rng, 7, W, 185, 255))
    edge = ImageChops.subtract(mask, mask.filter(ImageFilter.GaussianBlur(9 * SS)))
    edge = edge.point(lambda v: min(255, int(v * 2.0)))
    deep = tuple(max(0, int(255 - (255 - c) * 1.75)) for c in hue)
    paper = Image.new("RGB", (W, W), WHITE)
    paper = Image.composite(Image.new("RGB", (W, W), hue), paper, body)
    paper = Image.composite(Image.new("RGB", (W, W), deep), paper, edge.point(lambda v: v * 75 // 100))
    return paper


def pencil_hatch(rng: random.Random, size: int) -> Image.Image:
    """Thin broken diagonal pencil strokes (L, white = no effect) to multiply over the picture."""
    h = Image.new("L", (size, size), 255)
    d = ImageDraw.Draw(h)
    step = 7 * SS
    for off in range(-size, size, step):
        x0 = off + rng.uniform(-2, 2) * SS
        y = 0.0
        while y < size:
            seg = rng.uniform(30, 120) * SS
            if rng.random() < 0.72:
                tone = 255 - rng.randint(12, 26)
                slant = 1.0 + rng.uniform(-0.05, 0.05)
                d.line([(x0 + y * slant, size - y), (x0 + (y + seg) * slant, size - y - seg)], fill=tone,
                       width=max(1, SS))
            y += seg + rng.uniform(4, 22) * SS
    return h


def grade(src: Image.Image, side: int, rng: random.Random) -> Image.Image:
    """Crop the old frame, then lift, soften and slightly desaturate the picture toward the pale pencil look."""
    src = src.convert("RGB")
    w, h = src.size
    cut = int(round(min(w, h) * INSET))
    pic = src.crop((cut, cut, w - cut, h - cut))
    pic = pic.filter(ImageFilter.MedianFilter(5))  # loosen fine detail into soft washes (also smaller files)
    pic = ImageEnhance.Color(pic).enhance(0.84)
    pic = ImageEnhance.Contrast(pic).enhance(0.94)
    pic = pic.point(lambda v: int(255 * (v / 255) ** 0.86))  # gentle lift
    pic = Image.blend(pic, Image.new("RGB", pic.size, WHITE), 0.07)
    pic = pic.resize((side, side), Image.Resampling.LANCZOS)
    hatch = pencil_hatch(rng, side)
    return ImageChops.multiply(pic, Image.merge("RGB", (hatch, hatch, hatch)))


def paper_specks(mask: Image.Image, rng: random.Random) -> Image.Image:
    """Tiny white flecks (L alpha) inside the picture, denser near its rim, like paper showing through."""
    specks = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(specks)
    for _ in range(70):
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        r = rng.uniform(0.4, 1.1) * SS
        d.ellipse([x - r, y - r * rng.uniform(0.5, 1.0), x + r, y + r], fill=rng.randint(150, 235))
    # Dry-brush rim: the colour stops shy of the line in ragged spots.
    rim = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(2 * (3 * SS) + 1)))
    ragged = smooth_noise(rng, 40, W).point(lambda v: 255 if v > 168 else 0)
    specks = ImageChops.lighter(specks, ImageChops.multiply(rim, ragged))
    return ImageChops.multiply(specks, mask)


def ink_pass(layer: Image.Image, base: list[tuple[float, float]], rng: random.Random, *, start: float,
             sweep: float, jitter: float, width: tuple[float, float], alpha: int) -> None:
    """One wobbly dip-pen stroke along the contour, from `start` for `sweep` turns, with tangent flicks at both ends."""
    n = len(base)
    cx = sum(p[0] for p in base) / n
    cy = sum(p[1] for p in base) / n
    harm = [(k, rng.uniform(0.3, 1.0) * jitter, rng.uniform(0, math.tau)) for k in (3, 5, 8, 13)]
    i0 = int(start * n) % n
    count = int(sweep * n)
    pts = []
    for j in range(count + 1):
        px, py = base[(i0 + j) % n]
        t = math.tau * j / n
        dx, dy = px - cx, py - cy
        dl = math.hypot(dx, dy) or 1.0
        off = sum(a * math.sin(k * t + p) for k, a, p in harm)
        pts.append((px + dx / dl * off, py + dy / dl * off))
    # Overshoot: extend both ends a little along their tangents, slightly outward.
    for end in (0, -1):
        a, b = (pts[1], pts[0]) if end == 0 else (pts[-2], pts[-1])
        tx, ty = b[0] - a[0], b[1] - a[1]
        tl = math.hypot(tx, ty) or 1.0
        ext = rng.uniform(5, 11) * SS
        ox, oy = b[0] - cx, b[1] - cy
        ol = math.hypot(ox, oy) or 1.0
        tip = (b[0] + tx / tl * ext + ox / ol * ext * 0.35, b[1] + ty / tl * ext + oy / ol * ext * 0.35)
        if end == 0:
            pts.insert(0, tip)
        else:
            pts.append(tip)
    d = ImageDraw.Draw(layer)
    colour = INK + (alpha,)
    chunk = 18
    for s in range(0, len(pts) - 1, chunk):
        seg = pts[s:s + chunk + 1]
        frac = s / max(1, len(pts) - 1)
        taper = min(1.0, 0.45 + 3.0 * min(frac, 1 - frac))  # thinner at the flicks
        wv = rng.uniform(*width) * taper
        wi = max(1, int(round(wv)))
        d.line(seg, fill=colour, width=wi, joint="curve")
        x, y = seg[-1]
        r = wi / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=colour)


# ---------------------------------------------------------------------------------------------------------------
# One cover


def restyle(src: Image.Image, tid: str, tale: dict[str, Any] | None) -> Image.Image:
    seed = int(hashlib.sha256(f"drac-pintat:{tid}".encode("utf-8")).hexdigest()[:12], 16)
    rng = random.Random(seed)
    hue = pick_hue(tid, tale, rng)

    canvas = watercolour_splash(hue, rng)

    # The picture blob: a bit smaller than the canvas, nudged off the splash centre.
    pcx = W / 2 + rng.uniform(-0.012, 0.012) * W
    pcy = W / 2 + rng.uniform(-0.012, 0.012) * W
    rx, ry = 0.415 * W, 0.415 * W
    contour = blob_points(pcx, pcy, rx, ry, rng, n=2.9, amp=0.06, fine=0.006, rot=rng.uniform(-0.25, 0.25))
    # Imperfect registration: the colour fill is its own slightly shifted, slightly smaller blob.
    fx, fy = rng.uniform(1.2, 2.2) * SS * rng.choice([-1, 1]), rng.uniform(0.8, 1.8) * SS
    fill_pts = [(pcx + (x - pcx) * 0.992 + fx, pcy + (y - pcy) * 0.992 + fy) for x, y in contour]
    mask = poly_mask(fill_pts).filter(ImageFilter.GaussianBlur(0.8 * SS))

    xs = [p[0] for p in contour]
    ys = [p[1] for p in contour]
    side = int(max(max(xs) - min(xs), max(ys) - min(ys))) + 8 * SS
    pic = grade(src, side, rng)
    left = int((min(xs) + max(xs)) / 2 - side / 2)
    top = int((min(ys) + max(ys)) / 2 - side / 2)
    placed = Image.new("RGB", (W, W), WHITE)
    placed.paste(pic, (left, top))
    canvas = Image.composite(placed, canvas, mask)
    canvas = Image.composite(Image.new("RGB", (W, W), WHITE), canvas, paper_specks(mask, rng))

    # Double-sketched dip-pen outline.
    ink = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ink_pass(ink, contour, rng, start=rng.random(), sweep=1.035, jitter=0.9 * SS, width=(2.0 * SS, 2.8 * SS), alpha=255)
    ink_pass(ink, contour, rng, start=rng.random(), sweep=rng.uniform(0.55, 0.8), jitter=2.4 * SS,
             width=(1.0 * SS, 1.5 * SS), alpha=230)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), ink).convert("RGB")
    return canvas.resize((OUT, OUT), Image.Resampling.LANCZOS)


def encode(img: Image.Image, max_bytes: int = 12_000) -> bytes:
    """WebP, method 6; step the quality down until the file fits."""
    for q in (56, 48, 40, 34):
        buf = BytesIO()
        img.save(buf, format="WEBP", quality=q, method=6)
        data = buf.getvalue()
        if len(data) <= max_bytes:
            break
    return data


# ---------------------------------------------------------------------------------------------------------------
# Manifest and git helpers


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def git_blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def git_blob(blob_id: str) -> bytes | None:
    try:
        return subprocess.run(["git", "cat-file", "blob", blob_id], cwd=ROOT, capture_output=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def load_manifest() -> dict[str, dict[str, str]]:
    if MANIFEST.is_file():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {}


def save_manifest(man: dict[str, dict[str, str]]) -> None:
    MANIFEST.write_text(json.dumps(dict(sorted(man.items())), indent=1) + "\n", encoding="utf-8")


def original_bytes(tid: str, man: dict[str, dict[str, str]]) -> bytes | None:
    """The source cover: the current file if it is not our output, else the original read back from git."""
    path = OUT_DIR / f"{tid}.webp"
    data = path.read_bytes()
    entry = man.get(tid)
    if entry and entry.get("sha1") == sha1(data):
        return git_blob(entry.get("src", ""))
    return data


# ---------------------------------------------------------------------------------------------------------------
# Review sheets


def _label(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str) -> None:
    draw.text(xy, text[:44], fill=(90, 90, 90))


def contact_sheet(ids: list[str], out: Path, cols: int = 6, cell: int = 200) -> None:
    rows = math.ceil(len(ids) / cols)
    pad, lab = 10, 14
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + pad + lab) + pad), (236, 236, 236))
    d = ImageDraw.Draw(sheet)
    for i, tid in enumerate(ids):
        im = Image.open(OUT_DIR / f"{tid}.webp").convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
        x = pad + (i % cols) * (cell + pad)
        y = pad + (i // cols) * (cell + pad + lab)
        sheet.paste(im, (x, y))
        _label(d, (x + 2, y + cell + 1), tid)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)


def pairs_sheet(ids: list[str], man: dict[str, dict[str, str]], out: Path, cell: int = 200) -> None:
    """Original (left) vs restyled (right), two pairs per row."""
    per_row = 2
    rows = math.ceil(len(ids) / per_row)
    pad, gap, lab = 10, 4, 14
    pw = 2 * cell + gap
    sheet = Image.new("RGB", (per_row * (pw + 3 * pad) + pad, rows * (cell + pad + lab) + pad), (236, 236, 236))
    d = ImageDraw.Draw(sheet)
    for i, tid in enumerate(ids):
        src = original_bytes(tid, man)
        new = Image.open(OUT_DIR / f"{tid}.webp").convert("RGB")
        old = Image.open(BytesIO(src)).convert("RGB") if src else Image.new("RGB", (cell, cell), (200, 200, 200))
        x = pad + (i % per_row) * (pw + 3 * pad)
        y = pad + (i // per_row) * (cell + pad + lab)
        sheet.paste(old.resize((cell, cell), Image.Resampling.LANCZOS), (x, y))
        sheet.paste(new.resize((cell, cell), Image.Resampling.LANCZOS), (x + cell + gap, y))
        _label(d, (x + 2, y + cell + 1), f"{tid}: abans | despres")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)


def sample_ids(all_ids: list[str], k: int = 24) -> list[str]:
    """An evenly spread, deterministic sample of ids for review."""
    if len(all_ids) <= k:
        return all_ids
    step = len(all_ids) / k
    return [all_ids[int(i * step)] for i in range(k)]


# ---------------------------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Restyle tale covers as «Drac pintat» spot illustrations.")
    ap.add_argument("--force", action="store_true", help="rebuild covers already restyled, from their originals")
    ap.add_argument("--only", default="", help="comma-separated tale ids")
    ap.add_argument("--sheet", type=Path, help="write a contact sheet PNG of the processed (or sampled) covers")
    ap.add_argument("--pairs", type=Path, help="write an original-vs-new PNG of the --only covers (or 8 sampled)")
    args = ap.parse_args(argv)

    all_ids = sorted(p.stem for p in OUT_DIR.glob("*.webp"))
    ids = [s.strip() for s in args.only.split(",") if s.strip()] if args.only else all_ids
    missing = [i for i in ids if i not in all_ids]
    if missing:
        print(f"unknown ids: {', '.join(missing)}", file=sys.stderr)
        return 2

    tales = load_tales()
    man = load_manifest()
    before = after = 0
    done = skipped = 0
    for tid in ids:
        path = OUT_DIR / f"{tid}.webp"
        cur = path.read_bytes()
        entry = man.get(tid)
        ours = bool(entry and entry.get("sha1") == sha1(cur))
        if ours and not args.force:
            skipped += 1
            continue
        src = git_blob(entry["src"]) if ours else cur
        if src is None:
            print(f"  {tid}: original not found in git, skipped", file=sys.stderr)
            skipped += 1
            continue
        img = restyle(Image.open(BytesIO(src)), tid, tales.get(tid))
        data = encode(img)
        path.write_bytes(data)
        man[tid] = {"sha1": sha1(data), "src": git_blob_id(src)}
        before += len(src)
        after += len(data)
        done += 1
    save_manifest(man)

    sizes = [(OUT_DIR / f"{i}.webp").stat().st_size for i in all_ids]
    print(f"processed {done}, skipped {skipped}")
    if done:
        print(f"processed bytes: {before} -> {after}")
    print(f"folder: {len(sizes)} covers, total {sum(sizes)} B, median {statistics.median(sizes):.0f} B, "
          f"max {max(sizes)} B")
    if args.sheet:
        contact_sheet(ids[:24] if args.only else sample_ids(all_ids), args.sheet)
        print(f"sheet: {args.sheet}")
    if args.pairs:
        contact_ids = ids[:8] if args.only else sample_ids(all_ids, 8)
        pairs_sheet(contact_ids, man, args.pairs)
        print(f"pairs: {args.pairs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
