"""Fetch and convert a public-domain / CC Catalan tale from Viquitexts (ca.wikisource.org)
into a pinned Saltacontes tale JSON in backend/app/data/contes/.

  python scripts/fetch_conte.py                              # fetch default source (la-princesa-i-el-pesol)
  python scripts/fetch_conte.py --list                       # list configured sources
  python scripts/fetch_conte.py --id la-princesa-i-el-pesol  # fetch a specific configured source
  python scripts/fetch_conte.py --dry-run                    # print JSON to stdout without writing

Repeatable offline/build-time tool only: the app never scrapes live in the demo.
Standard library + backend/app/domain (for sentence splitting and scene validation).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "backend" / "app" / "data" / "contes"
sys.path.insert(0, str(ROOT / "backend"))

from app.domain.escena import continua, escena_de  # noqa: E402
from app.domain.text import frases  # noqa: E402

WIKISOURCE_API = "https://ca.wikisource.org/w/api.php"
WIKISOURCE_BASE = "https://ca.wikisource.org/wiki/"
UA = "SaltacontesBot/1.0 (https://github.com/carlossnie/saltacontes; AinaHack 2026)"

# Pre-Fabra / early-1900s Catalan orthography -> modern standard Catalan (whole-word/phrase rules).
ORTHO_FIXES: list[tuple[str, str]] = [
    (r"\bprincep\b", "príncep"),
    (r"\bpesol\b", "pèsol"),
    (r"\bmatelaços\b", "matalassos"),
    (r"\bdesseguida\b", "de seguida"),
    (r"\ba travers\b", "a través"),
    (r"\bA travers\b", "A través"),
    (r"\bpera\b", "per a"),
    (r"\bfòra\b", "fora"),
    (r"\bno n faltaven\b", "no en faltaven"),
    (r"\bposada l mal\b", "posada el mal"),
    (r"\besperava l príncep\b", "esperava el príncep"),
    (r"\bsobre l primer\b", "sobre el primer"),
    (r"\bencara s pot\b", "encara es pot"),
    (r"\bont\b", "on"),
    (r"\bhistoria\b", "història"),
    (r"\bgarantiso\b", "garanteixo"),
    (r"\bperfeta\b", "perfecta"),
    (r"\bcolocar\b", "col·locar"),
    (r"\bEs lo que\b", "És el que"),
    (r"\bd'esser\b", "de ser"),
    (r"\bVet-aquí\b", "Vet aquí"),
]

SOURCES: dict[str, dict] = {
    "la-princesa-i-el-pesol": {
        "page": "Contes (Andersen) - La princesa i el pesol",
        "titol": "La princesa i el pèsol",
        "nivell": 1,
        "llicencia": "Domini públic (Hans Christian Andersen); edició Viquitexts CC BY-SA 4.0",
        "frases_per_pagina": 2,
        "preguntes": [
            {
                "tipus": "literal",
                "pregunta": "Què va posar la reina mare sota els matalassos?",
                "opcions": ["Un pèsol", "Una pedra", "Una moneda"],
                "correcta": 0,
            },
            {
                "tipus": "literal",
                "pregunta": "Quants matalassos va posar la reina sobre el primer?",
                "opcions": ["Cinc", "Deu", "Vint"],
                "correcta": 2,
            },
            {
                "tipus": "inferencia",
                "pregunta": "Per què la reina va saber que era una princesa veritable?",
                "opcions": [
                    "Perquè tenia la corona",
                    "Perquè va notar el pèsol a través de vint matalassos",
                    "Perquè va dormir molt bé tota la nit",
                ],
                "correcta": 1,
            },
        ],
        "glossari": {
            "princesa": {
                "es": "princesa", "en": "princess", "fr": "princesse", "ar": "أميرة",
                "uk": "принцеса", "ro": "prințesă", "ru": "принцесса", "zh": "公主", "pt": "princesa",
            },
            "castell": {
                "es": "castillo", "en": "castle", "fr": "château", "ar": "قلعة",
                "uk": "замок", "ro": "castel", "ru": "замок", "zh": "城堡", "pt": "castelo",
            },
            "pèsol": {
                "es": "guisante", "en": "pea", "fr": "petit pois", "ar": "بازلاء",
                "uk": "горошина", "ro": "bob de mazăre", "ru": "горошина", "zh": "豌豆", "pt": "ervilha",
            },
            "tempesta": {
                "es": "tormenta", "en": "storm", "fr": "tempête", "ar": "عاصفة",
                "uk": "буря", "ro": "furtună", "ru": "буря", "zh": "暴风雨", "pt": "tempestade",
            },
            "llit": {
                "es": "cama", "en": "bed", "fr": "lit", "ar": "سرير",
                "uk": "ліжко", "ro": "pat", "ru": "кровать", "zh": "床", "pt": "cama",
            },
            "dormir": {
                "es": "dormir", "en": "to sleep", "fr": "dormir", "ar": "ينام",
                "uk": "спати", "ro": "a dormi", "ru": "спать", "zh": "睡觉", "pt": "dormir",
            },
        },
    },
}


def fetch_wikisource_text(page: str) -> str:
    """Download rendered HTML of a Catalan Wikisource page via MediaWiki API and extract paragraphs."""
    params = urllib.parse.urlencode({"action": "parse", "prop": "text", "page": page, "format": "json"})
    req = urllib.request.Request(f"{WIKISOURCE_API}?{params}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "error" in data:
        raise RuntimeError(f"Wikisource API error for {page!r}: {data['error'].get('info', data['error'])}")
    raw_html = data["parse"]["text"]["*"]
    cleaned = re.sub(r"<style[^>]*>.*?</style>", "", raw_html, flags=re.S | re.I)
    cleaned = re.sub(r"<script[^>]*>.*?</script>", "", cleaned, flags=re.S | re.I)
    paras = [
        re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip()
        for p in re.findall(r"<p[^>]*>(.*?)</p>", cleaned, flags=re.S | re.I)
    ]
    return "\n\n".join(p for p in paras if p)


def modernitza(text: str) -> str:
    """Normalize pre-Fabra orthography to modern standard Catalan."""
    for pat, rep in ORTHO_FIXES:
        text = re.sub(pat, rep, text)
    return re.sub(r"\s+", " ", text).strip()


def agrupar_frases_amb_escena(raw_frases: list[str]) -> list[str]:
    """Ensure every sentence produces a valid scene by merging any scene-less sentence with its neighbor."""
    out: list[str] = []
    anterior = None
    i = 0
    while i < len(raw_frases):
        cur = raw_frases[i]
        escena, _ = escena_de(cur, anterior)
        while escena is None and i + 1 < len(raw_frases):
            i += 1
            cur = f"{cur} {raw_frases[i]}"
            escena, _ = escena_de(cur, anterior)
        if escena is None and out:
            out[-1] = f"{out[-1]} {cur}"
        elif escena is not None:
            out.append(cur)
            anterior = continua(anterior, escena)
        i += 1
    return out


def construeix_pagines(n_frases: int, per_pagina: int = 2) -> list[dict]:
    """Group sentence indices 0..n_frases-1 into pages of 1-3 sentences."""
    per_pagina = max(1, min(3, per_pagina))
    return [{"frases": list(range(i, min(i + per_pagina, n_frases)))} for i in range(0, n_frases, per_pagina)]


def converteix(source_id: str, cfg: dict) -> dict:
    """Fetch a configured Wikisource tale and convert it to the Saltacontes tale JSON format."""
    raw_text = fetch_wikisource_text(cfg["page"])
    text = modernitza(raw_text)
    llista_frases = agrupar_frases_amb_escena(frases(text))
    if not llista_frases:
        raise ValueError(f"{source_id}: no drawable sentences extracted")
    pagines = construeix_pagines(len(llista_frases), cfg.get("frases_per_pagina", 2))
    url = WIKISOURCE_BASE + urllib.parse.quote(cfg["page"].replace(" ", "_"), safe="()_-:/")
    return {
        "id": source_id,
        "titol": cfg["titol"],
        "nivell": cfg["nivell"],
        "font": url,
        "llicencia": cfg["llicencia"],
        "frases": [{"text": f} for f in llista_frases],
        "pagines": pagines,
        "preguntes": cfg.get("preguntes", []),
        "glossari": cfg.get("glossari", {}),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch and convert a public-domain Catalan tale from Wikisource.")
    parser.add_argument("--list", action="store_true", help="List configured sources and exit.")
    parser.add_argument("--id", default="la-princesa-i-el-pesol", help="Configured source id to fetch.")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path (defaults to backend/app/data/contes/<id>.json).")
    parser.add_argument("--dry-run", action="store_true", help="Print the generated JSON instead of writing.")
    args = parser.parse_args(argv)

    if args.list:
        for sid, cfg in SOURCES.items():
            print(f"{sid}\t(nivell {cfg['nivell']})\t{cfg['titol']}\t-> {cfg['page']}")
        return 0

    if args.id not in SOURCES:
        print(f"Unknown source id {args.id!r}. Available: {', '.join(SOURCES)}", file=sys.stderr)
        return 2

    tale = converteix(args.id, SOURCES[args.id])
    payload = json.dumps(tale, indent=2, ensure_ascii=False) + "\n"

    if args.dry_run:
        sys.stdout.write(payload)
        return 0

    out_path = args.out or (OUT_DIR / f"{args.id}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(payload)
    print(f"Wrote {out_path} ({len(tale['frases'])} frases, {len(tale['pagines'])} pagines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
