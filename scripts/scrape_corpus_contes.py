"""Online scraper for Catalan children's tales (ages 3-8) across types, genres and eras.

Harvests real stories from five openly accessible Catalan portals and pins them into
`backend/app/data/corpus_contes.json` so the playground works offline during the demo:

  1. Racó de Contes (racodecontes.cat) — WP REST API, age-tagged (2-3, 4-5, 6-7, 8-9),
     classics, Catalan traditions, legends, animals, magic, bedtime, emotions, inclusive.
  2. Contes en Català (contesencatala.com) — WP REST API, contemporary, bedtime,
     educational, self-esteem, early reading, seasonal.
  3. Contes.cat (contes.cat/escrits-contes/) — HTML pages, 20th-century Catalan poets &
     authors, Aesop fables, myths, Catalan folk tales, seasonal stories.
  4. Cultura Pagesa (culturapagesa.cat) — WP REST API, Mallorcan rondalles & poetry.
  5. Viquitexts (ca.wikisource.org) — MediaWiki API, public-domain Andersen tales,
     classic animal fables and legends.

Usage:
  python scripts/scrape_corpus_contes.py                    # scrape all sources and write corpus
  python scripts/scrape_corpus_contes.py --max-per-source 40 --out /tmp/corpus.json
  python scripts/scrape_corpus_contes.py --sources contescat,viquitexts

Standard library only (no extra dependencies).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "backend" / "app" / "data" / "corpus_contes.json"

WIKI_UA = "SaltacontesBot/1.0 (https://github.com/carlossnie/saltacontes; AinaHack 2026)"
WEB_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

CATALEGS: dict[str, dict[str, str]] = {
    "tipus": {
        "conte_classic": "Conte clàssic",
        "rondalla": "Rondalla tradicional",
        "faula": "Faula",
        "llegenda": "Llegenda i mite",
        "conte_modern": "Conte contemporani",
        "conte_dormir": "Conte per anar a dormir",
        "conte_educatiu": "Conte educatiu i d'emocions",
        "poema_conte": "Poema i relat rimat",
    },
    "generes": {
        "animals": "Animals",
        "fantasia": "Fantasia i màgia",
        "aventura": "Aventura i viatges",
        "emocions_valors": "Emocions i valors",
        "humor": "Humor i enginy",
        "natura": "Natura i estacions",
        "quotidia": "Vida quotidiana",
        "festes": "Festes i Nadal",
    },
    "epoques": {
        "antiguitat": "Antiguitat clàssica",
        "tradicio_oral": "Tradició oral i Edat Mitjana",
        "segle_xvii_xviii": "Segles XVII–XVIII",
        "segle_xix": "Segle XIX",
        "segle_xx": "Segle XX",
        "contemporani": "Segle XXI (Contemporani)",
    },
}

FONTS_META: list[dict[str, str]] = [
    {"id": "racodecontes", "nom": "Racó de Contes", "url": "https://racodecontes.cat"},
    {"id": "contesencatala", "nom": "Contes en Català", "url": "https://www.contesencatala.com"},
    {"id": "contescat", "nom": "Contes.cat", "url": "https://www.contes.cat"},
    {"id": "culturapagesa", "nom": "Cultura Pagesa", "url": "https://culturapagesa.cat"},
    {"id": "viquitexts", "nom": "Viquitexts", "url": "https://ca.wikisource.org"},
]

# Pre-Fabra -> modern Catalan tweaks for Wikisource texts.
ORTHO_FIXES: list[tuple[str, str]] = [
    (r"\bprincep\b", "príncep"),
    (r"\bpesol\b", "pèsol"),
    (r"\bmatelaços\b", "matalassos"),
    (r"\bdesseguida\b", "de seguida"),
    (r"\ba travers\b", "a través"),
    (r"\bA travers\b", "A través"),
    (r"\bpera\b", "per a"),
    (r"\bfòra\b", "fora"),
    (r"\bont\b", "on"),
    (r"\bhistoria\b", "història"),
    (r"\bperfeta\b", "perfecta"),
    (r"\bcolocar\b", "col·locar"),
    (r"\bd'esser\b", "de ser"),
    (r"\bVet-aquí\b", "Vet aquí"),
    (r"\bgoç\b", "gos"),
    (r"\báliga\b", "àliga"),
    (r"\bòs\b", "ós"),
    (r" y ", " i "),
]

# Heuristic Catalan vs Spanish/English/Basque markers.
CA_STOPWORDS = {
    "amb", "els", "les", "dels", "per", "perque", "va", "van", "molt", "mes", "aquest",
    "aquesta", "tots", "totes", "com", "quan", "havia", "vegada", "petit", "petita",
    "seva", "seu", "fins", "doncs", "pero", "tambe", "sobre", "entre", "despres", "sempre",
}
NON_CA_STOPWORDS = {
    "the", "and", "with", "once", "upon", "they", "was", "were", "little", "that",
    "habia", "vez", "pero", "muy", "para", "como", "cuando", "todos", "porque", "estaba",
    "bazen", "behin", "eta", "bere", "ziren", "zuen", "asko", "dira", "bat",
}

ANIMAL_WORDS = {
    "gat", "gos", "llop", "conill", "os", "ossa", "guineu", "rabosa", "ocell", "peix",
    "tortuga", "llebre", "lleo", "elefant", "ratoli", "granota", "formiga", "cigala",
    "abella", "papallona", "porquet", "porquets", "cabra", "ovella", "cavall", "ase",
    "corb", "aliga", "serp", "cigonya", "mussol", "esquirol", "eriço", "cargol", "marieta",
    "aranya", "gall", "gallina", "pollastre", "anec", "aneguet", "balena", "dofi", "pingui",
    "girafa", "mico", "tigre", "cocodril", "cranc", "xacal", "bosc",
}
FANTASY_WORDS = {
    "drac", "fada", "fades", "bruixa", "mag", "magia", "magic", "magica", "princesa",
    "princep", "rei", "reina", "castell", "gegant", "follet", "elf", "encanteri", "vareta",
    "unicorn", "sirena", "monstre", "fantasma", "ogre", "tresor", "corona", "volar",
}
ADVENTURE_WORDS = {
    "viatge", "aventura", "vaixell", "illa", "mapa", "pirata", "muntanya", "mar", "bosc",
    "cami", "descobrir", "explorar", "cova", "pont", "aventura", "expedicio", "estel", "coet",
}
EMOTION_WORDS = {
    "por", "trist", "tristesa", "alegria", "enfadat", "rabia", "amistat", "amics", "amic",
    "estimar", "amor", "compartir", "ajudar", "paciencia", "valentia", "respecte", "silenci",
    "autoestima", "confiança", "perdo", "gelosia", "diferent", "equip", "abraçada", "sentiments",
}
NATURE_WORDS = {
    "primavera", "tardor", "hivern", "estiu", "pluja", "neu", "vent", "sol", "lluna",
    "estrella", "estrelles", "arbre", "flor", "flors", "riu", "platja", "cel", "nuvol",
    "hort", "prat", "jardí", "jardi", "castanyera", "oreneta", "orenetes", "llavor",
}
HUMOR_WORDS = {
    "riure", "broma", "burletes", "enginy", "trampa", "trapella", "divertit", "gracios",
    "puca", "poll", "cigró", "cigronet", "patufet", "xerraire", "disbarat",
}
FESTES_WORDS = {
    "nadal", "reis", "pessebre", "tió", "tio", "cagatio", "sant jordi", "castanyada",
    "carnaval", "pasqua", "nadala", "pare noel", "estel de nadal", "cavalcada",
}
SLEEP_WORDS = {
    "dormir", "son", "somni", "somnis", "nit", "lluna", "coixi", "llit", "bressol",
    "bona nit", "estrelles", "descansar", "acluca",
}


def norm(text: str) -> str:
    """Lowercase ASCII-folded text for matching and deduplication."""
    s = unicodedata.normalize("NFD", text.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def slugify(text: str, max_len: int = 64) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", norm(text)).strip("-")
    return (s[:max_len].strip("-")) or "conte"


def clean_html_paragraphs(raw_html: str) -> list[str]:
    """Extract clean text paragraphs from an HTML fragment."""
    cleaned = re.sub(r"<(script|style|noscript|iframe|svg|audio|video)[^>]*>.*?</\1>", "", raw_html, flags=re.S | re.I)
    cleaned = re.sub(r"<br\s*/?>", "\n", cleaned, flags=re.I)

    # Prefer explicit <p> blocks when present.
    blocks = re.findall(r"<p[^>]*>(.*?)</p>", cleaned, flags=re.S | re.I)
    if not blocks:
        blocks = re.split(r"\n{2,}", re.sub(r"</(?:div|li|h\d|blockquote)>", "\n\n", cleaned, flags=re.I))

    paras: list[str] = []
    for blk in blocks:
        # Preserve verse line breaks only as clean spaces/semicolons or lines.
        lines = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", ln))).strip() for ln in blk.splitlines()]
        text = "\n".join(ln for ln in lines if ln)
        text = text.replace("\xa0", " ").strip()
        if not text:
            continue
        # Drop common boilerplate lines.
        low = norm(text)
        if any(
            bad in low
            for bad in (
                "publicitat",
                "subscriu-te",
                "comparteix aquest conte",
                "cookie",
                "politica de privacitat",
                "també et pot agradar",
                "tambe et pot agradar",
                "i conte contat, aquest conte s'ha acabat! un altre conte",
                "descarrega el pdf",
                "escolta l'audioconte",
                "audioconte",
                "llegeix tambe",
            )
        ):
            continue
        if len(text) < 4:
            continue
        paras.append(text)
    return paras


def is_catalan(title: str, paragraphs: list[str]) -> bool:
    """Reject non-Catalan posts (Spanish, English, Basque) from multilingual portals."""
    sample = f"{title} " + " ".join(paragraphs[:8])
    words = re.findall(r"[a-z]+", norm(sample))
    if len(words) < 12:
        return False
    ca_hits = sum(1 for w in words if w in CA_STOPWORDS)
    non_ca_hits = sum(1 for w in words if w in NON_CA_STOPWORDS)
    # Strong Catalan character signals: ç, l·l, ny, ix, 'l, l', d', s'
    raw_low = sample.lower()
    ca_chars = sum(raw_low.count(tok) for tok in ("l'", "d'", "s'", "n'", "ç", "l·l", "què", "això", "però", "també"))
    return (ca_hits + ca_chars >= 4) and (ca_hits + ca_chars > non_ca_hits * 1.4)


def word_count(paragraphs: list[str]) -> int:
    return len(re.findall(r"\b\w+\b", " ".join(paragraphs), flags=re.UNICODE))


def reading_minutes(words: int) -> int:
    return max(1, round(words / 110))


def build_summary(paragraphs: list[str], intro: str | None = None, max_chars: int = 190) -> str:
    src = (intro or "").strip()
    if len(src) < 25:
        src = " ".join(paragraphs[:3]).replace("\n", " ").strip()
    src = re.sub(r"\s+", " ", src)
    if len(src) <= max_chars:
        return src
    cut = src[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "…"


def infer_genres(title: str, paragraphs: list[str], hints: set[str]) -> list[str]:
    """Return 1-3 ordered genres from CATALEGS['generes']."""
    tokens = set(re.findall(r"[a-z]+", norm(title + " " + " ".join(paragraphs))))
    full_norm = norm(title + " " + " ".join(paragraphs[:6]))
    scores: dict[str, int] = {g: 0 for g in CATALEGS["generes"]}

    for h in hints:
        if h in scores:
            scores[h] += 5

    scores["animals"] += min(6, len(tokens & ANIMAL_WORDS) * 2)
    scores["fantasia"] += min(6, len(tokens & FANTASY_WORDS) * 2)
    scores["aventura"] += min(5, len(tokens & ADVENTURE_WORDS))
    scores["emocions_valors"] += min(6, len(tokens & EMOTION_WORDS) * 2)
    scores["natura"] += min(5, len(tokens & NATURE_WORDS))
    scores["humor"] += min(5, len(tokens & HUMOR_WORDS) * 2)
    if any(k in full_norm for k in FESTES_WORDS):
        scores["festes"] += 6

    ranked = [g for g, sc in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0])) if sc >= 2]
    if not ranked:
        ranked = ["quotidia"]
    return ranked[:3]


def infer_age_range(words: int, paragraphs: list[str], explicit: tuple[int, int] | None = None, tipus: str = "") -> tuple[int, int]:
    """Return an inclusive age range strictly within [3, 8]."""
    if explicit:
        lo, hi = max(3, min(8, explicit[0])), max(3, min(8, explicit[1]))
        if lo > hi:
            lo, hi = hi, lo
        return lo, hi

    # Estimate from length and average sentence length.
    text = " ".join(paragraphs)
    sents = [s for s in re.split(r"[.!?…]+", text) if s.strip()]
    avg_sent = words / max(1, len(sents))

    if tipus == "poema_conte":
        if words <= 90:
            return 3, 6
        return 5, 8
    if words <= 180 and avg_sent <= 11:
        return 3, 5
    if words <= 350 and avg_sent <= 14:
        return 4, 6
    if words <= 650:
        return 5, 7
    if words <= 1050:
        return 6, 8
    return 7, 8


def infer_classic_era_and_author(title: str, default_era: str, default_author: str) -> tuple[str, str]:
    """Refine era and author for well-known classic tales, fables and Catalan authors."""
    t = norm(title)
    checks: list[tuple[tuple[str, ...], str, str]] = [
        (("isop", "esop", "llebre i la tortuga", "formiga i la cigala", "cigala i la formiga",
          "corb i la guineu", "lleo i el ratoli", "granota i el bou", "lletera", "pastor mentider",
          "pere i el llop", "guineu i el raim", "narcis", "mite d", "lenyataire honrat",
          "gos i el cocodril", "cavall, el cervol", "llaurador i els seus fills"), "antiguitat", "Isop / Antiguitat clàssica"),
        (("caputxeta", "ventafocs", "gat amb botes", "bella dorment", "polzet", "les fades",
          "barba blava", "pell d'ase", "riquet el del plomall"), "segle_xvii_xviii", "Charles Perrault (adaptació)"),
        (("andersen", "aneguet lleig", "sireneta", "princesa i el pesol", "soldadet de plom",
          "vestit nou de l'emperador", "venedoreta de mistos", "cigonyes", "acluca-ulls",
          "polzeta", "reina de les neus", "rossinyol", "cinc pesols d'una tavella"), "segle_xix", "Hans Christian Andersen"),
        (("hansel", "gretel", "blancaneu", "rapunzel", "flautista d'hamelin", "musics de bremen",
          "set cabretes", "tres porquets", "tres ossos", "rinxols d'or", "el llop i els set",
          "serp blanca", "pescador i el peixet", "sabater i els follets", "el rei granota",
          "princep granota", "camperol i el diable"), "segle_xix", "Germans Grimm / Tradició europea"),
        (("sant jordi", "patufet", "cigronet", "pere xic", "tabalet", "monstre de banyoles",
          "timbaler", "mont-negre", "rondalla", "rei-moro", "drac de", "llegenda"), "tradicio_oral", "Tradició popular catalana"),
        (("joana raspall",), "segle_xx", "Joana Raspall"),
        (("miquel marti i pol",), "segle_xx", "Miquel Martí i Pol"),
        (("tomas garces",), "segle_xx", "Tomàs Garcés"),
        (("joan maragall",), "segle_xix", "Joan Maragall"),
        (("joan amades",), "segle_xx", "Joan Amades"),
        (("josep maria de sagarra",), "segle_xx", "Josep Maria de Sagarra"),
        (("ramon folch i camarasa",), "segle_xx", "Ramon Folch i Camarasa"),
    ]
    for keys, era, author in checks:
        if any(k in t for k in keys):
            return era, author
    return default_era, default_author


def fetch_text(url: str, ua: str = WEB_UA, timeout: int = 20, retries: int = 2) -> str:
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Language": "ca,es;q=0.5"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception as err:
            last_err = err
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed fetching {url}: {last_err}")


def fetch_json(url: str, ua: str = WEB_UA, timeout: int = 20) -> Any:
    return json.loads(fetch_text(url, ua=ua, timeout=timeout))


def make_tale(
    *,
    titol: str,
    autor: str,
    edat_min: int,
    edat_max: int,
    tipus: str,
    generes: list[str],
    epoca: str,
    font_id: str,
    font_nom: str,
    font_url: str,
    paragrafs: list[str],
    resum: str | None = None,
    etiquetes: list[str] | None = None,
) -> dict[str, Any]:
    clean_title = re.sub(r"\s+", " ", html.unescape(titol)).strip()
    words = word_count(paragrafs)
    clean_generes = [g for g in generes if g in CATALEGS["generes"]] or ["quotidia"]
    tags = sorted({t.strip().lower() for t in (etiquetes or []) if t.strip()})[:8]
    return {
        "id": slugify(clean_title),
        "titol": clean_title,
        "autor": autor.strip() or "Anònim",
        "edat_min": max(3, min(8, int(edat_min))),
        "edat_max": max(3, min(8, int(edat_max))),
        "tipus": tipus if tipus in CATALEGS["tipus"] else "conte_modern",
        "genere": clean_generes[0],
        "generes": clean_generes,
        "epoca": epoca if epoca in CATALEGS["epoques"] else "contemporani",
        "font_id": font_id,
        "font_nom": font_nom,
        "font_url": font_url,
        "resum": build_summary(paragrafs, intro=resum),
        "paraules": words,
        "temps_lectura_min": reading_minutes(words),
        "etiquetes": tags,
        "paragrafs": paragrafs,
    }


# ---------------------------------------------------------------------------
# Source 1: Racó de Contes (racodecontes.cat) — WP REST API
# ---------------------------------------------------------------------------

RACO_AGE_CATS = {
    195: (3, 4),  # Contes per 2 - 3 anys
    196: (4, 5),  # Contes per 4 - 5 anys
    197: (6, 7),  # Contes per 6 - 7 anys
    198: (7, 8),  # Contes per 8 - 9 anys
}
RACO_TARGET_CATS = [
    195,  # 2-3 anys
    196,  # 4-5 anys
    197,  # 6-7 anys
    198,  # 8-9 anys
    30,   # Contes clàssics
    37,   # Contes tradicionals catalans
    133,  # Llegendes catalanes
    13,   # Contes d'animals
    20,   # Contes màgics
    46,   # Contes per anar a dormir
    130,  # Contes educatius
    131,  # Contes per treballar les emocions
    60,   # Contes inclusius
    12,   # Contes de nadal
]
RACO_NON_CA_SLUGS = ("/es/", "/en/", "/eu/")


def scrape_racodecontes(limit: int = 90) -> list[dict[str, Any]]:
    seen_ids: set[int] = set()
    posts: list[dict[str, Any]] = []

    # Pull balanced batches across key Catalan categories.
    cat_batches = [
        (37, 20),   # Contes tradicionals catalans
        (133, 15),  # Llegendes catalanes
        (30, 30),   # Contes clàssics
        (195, 30),  # 2-3 anys
        (196, 30),  # 4-5 anys
        (197, 30),  # 6-7 anys
        (198, 20),  # 8-9 anys
        (12, 15),   # Nadal
        (60, 20),   # Inclusius
        (46, 25),   # Dormir
        (13, 25),   # Animals
        (131, 25),  # Emocions
    ]
    for cat_id, per_page in cat_batches:
        url = (
            f"https://racodecontes.cat/wp-json/wp/v2/posts?"
            f"categories={cat_id}&per_page={per_page}&_fields=id,link,title,content,categories"
        )
        try:
            chunk = fetch_json(url)
        except Exception as err:
            print(f"[racodecontes] cat {cat_id} failed: {err}", file=sys.stderr)
            continue
        for p in chunk:
            if p["id"] in seen_ids:
                continue
            link = p.get("link", "")
            if any(seg in link for seg in RACO_NON_CA_SLUGS):
                continue
            seen_ids.add(p["id"])
            posts.append(p)

    tales: list[dict[str, Any]] = []
    for p in posts:
        if len(tales) >= limit:
            break
        cats = set(p.get("categories") or [])
        # Skip 10+ only posts.
        if 199 in cats and not (cats & set(RACO_AGE_CATS)):
            continue
        raw_html = p.get("content", {}).get("rendered", "")
        m = re.search(r'<div[^>]*class=["\'][^"\']*fsc_text[^"\']*["\'][^>]*>(.*?)</div>', raw_html, flags=re.S | re.I)
        body_html = m.group(1) if m else raw_html
        paras = clean_html_paragraphs(body_html)
        title = html.unescape(re.sub(r"<[^>]+>", "", p.get("title", {}).get("rendered", ""))).strip()
        words = word_count(paras)
        if words < 40 or words > 1500:
            continue
        if not is_catalan(title, paras):
            continue

        # Age from explicit WP age categories.
        age_ranges = [RACO_AGE_CATS[c] for c in cats if c in RACO_AGE_CATS]
        if age_ranges:
            explicit_age = (min(r[0] for r in age_ranges), max(r[1] for r in age_ranges))
        else:
            explicit_age = None

        # Determine type, era, genre hints, tags.
        hints: set[str] = set()
        tags: list[str] = []
        if 13 in cats:
            hints.add("animals")
            tags.append("animals")
        if 20 in cats:
            hints.add("fantasia")
            tags.append("màgia")
        if 131 in cats or 60 in cats or 130 in cats:
            hints.add("emocions_valors")
        if 12 in cats:
            hints.add("festes")
            tags.append("nadal")
        if 60 in cats:
            tags.append("inclusiu")
        if 46 in cats:
            tags.append("bona nit")

        if 133 in cats:
            tipus, era, autor = "llegenda", "tradicio_oral", "Tradició popular catalana"
            tags.append("llegenda catalana")
        elif 37 in cats:
            tipus, era, autor = "rondalla", "tradicio_oral", "Tradició popular catalana"
            tags.append("tradició catalana")
        elif 30 in cats:
            tipus, era, autor = "conte_classic", "segle_xix", "Tradició clàssica"
            tags.append("clàssic")
        elif 46 in cats and not (130 in cats or 131 in cats):
            tipus, era, autor = "conte_dormir", "contemporani", "Racó de Contes"
        elif 131 in cats or 130 in cats or 60 in cats:
            tipus, era, autor = "conte_educatiu", "contemporani", "Racó de Contes"
            tags.append("emocions")
        else:
            tipus, era, autor = "conte_modern", "contemporani", "Racó de Contes"

        era, autor = infer_classic_era_and_author(title, era, autor)
        if era == "antiguitat" and any(k in norm(title) for k in ("llebre", "formiga", "corb", "lleo", "granota", "guineu", "lletera", "pastor")):
            tipus = "faula"
        edat_min, edat_max = infer_age_range(words, paras, explicit=explicit_age, tipus=tipus)
        generes = infer_genres(title, paras, hints)
        tales.append(
            make_tale(
                titol=title,
                autor=autor,
                edat_min=edat_min,
                edat_max=edat_max,
                tipus=tipus,
                generes=generes,
                epoca=era,
                font_id="racodecontes",
                font_nom="Racó de Contes",
                font_url=p["link"],
                paragrafs=paras,
                etiquetes=tags,
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Source 2: Contes en Català (contesencatala.com) — WP REST API
# ---------------------------------------------------------------------------

def scrape_contesencatala(limit: int = 60) -> list[dict[str, Any]]:
    posts: list[dict[str, Any]] = []
    for page in (1, 2):
        url = (
            f"https://www.contesencatala.com/wp-json/wp/v2/posts?"
            f"per_page=50&page={page}&_fields=id,link,title,content,categories"
        )
        try:
            chunk = fetch_json(url)
            posts.extend(chunk)
            if len(chunk) < 50:
                break
        except Exception as err:
            if page == 1:
                print(f"[contesencatala] failed: {err}", file=sys.stderr)
            break

    tales: list[dict[str, Any]] = []
    for p in posts:
        if len(tales) >= limit:
            break
        raw_html = p.get("content", {}).get("rendered", "")
        title = html.unescape(re.sub(r"<[^>]+>", "", p.get("title", {}).get("rendered", ""))).strip()
        cats = set(p.get("categories") or [])

        # Extract intro (before story container) as summary, and story container as body.
        m = re.search(
            r'<div[^>]*class=["\'][^"\']*dahlia-blocks-story-container[^"\']*["\'][^>]*>(.*?)</div>',
            raw_html,
            flags=re.S | re.I,
        )
        intro_text = ""
        if m:
            before_html = raw_html[: m.start()]
            # Drop headings from intro.
            before_html = re.sub(r"<h\d[^>]*>.*?</h\d>", "", before_html, flags=re.S | re.I)
            intro_paras = clean_html_paragraphs(before_html)
            intro_text = " ".join(intro_paras[:2])
            paras = clean_html_paragraphs(m.group(1))
        else:
            # Cut off post-story teaching sections like "Preguntes per reflexionar" / "Què podem treballar".
            trimmed = re.split(
                r"<h[23][^>]*>[^<]*(?:pregunt|reflexion|treballar|activitat|valors|moral|per què|fitxa)",
                raw_html,
                maxsplit=1,
                flags=re.I,
            )[0]
            paras = clean_html_paragraphs(trimmed)

        words = word_count(paras)
        if words < 50 or words > 1600:
            continue
        if not is_catalan(title, paras):
            continue

        hints: set[str] = set()
        tags: list[str] = []
        explicit_age: tuple[int, int] | None = None

        if 48 in cats:  # 0-3 anys
            explicit_age = (3, 4)
        elif 45 in cats:  # aprendre a llegir
            explicit_age = (5, 7)
            tags.append("primers lectors")
        elif 51 in cats:  # nens de 6 anys
            explicit_age = (5, 7)

        if 25 in cats:
            hints.add("festes")
            tags.append("nadal")
        if 28 in cats:
            hints.add("natura")
            tags.append("tardor")
        if 47 in cats:
            hints.add("animals")
            tags.append("llops")
        if cats & {12, 49, 41, 52, 39, 157, 53}:
            hints.add("emocions_valors")
        if 49 in cats:
            tags.append("autoestima")
        if 39 in cats or 157 in cats:
            tags.append("igualtat")

        if 13 in cats:
            tipus, era, autor = "conte_classic", "segle_xix", "Tradició clàssica"
            tags.append("clàssic")
        elif 46 in cats or 2 in cats:
            tipus, era, autor = "conte_dormir", "contemporani", "Contes en Català"
            tags.append("bona nit")
        elif cats & {12, 49, 41, 52, 53}:
            tipus, era, autor = "conte_educatiu", "contemporani", "Contes en Català"
        else:
            tipus, era, autor = "conte_modern", "contemporani", "Contes en Català"

        era, autor = infer_classic_era_and_author(title, era, autor)
        edat_min, edat_max = infer_age_range(words, paras, explicit=explicit_age, tipus=tipus)
        generes = infer_genres(title, paras, hints)
        tales.append(
            make_tale(
                titol=title,
                autor=autor,
                edat_min=edat_min,
                edat_max=edat_max,
                tipus=tipus,
                generes=generes,
                epoca=era,
                font_id="contesencatala",
                font_nom="Contes en Català",
                font_url=p["link"],
                paragrafs=paras,
                resum=intro_text,
                etiquetes=tags,
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Source 3: Contes.cat (/escrits-contes/) — HTML crawl
# ---------------------------------------------------------------------------

def scrape_contescat(limit: int = 55) -> list[dict[str, Any]]:
    story_paths: list[str] = []
    seen_paths: set[str] = set()
    index_urls = [
        "https://www.contes.cat/escrits-contes/",
        "https://www.contes.cat/escrits-contes/index-2.html",
        "https://www.contes.cat/escrits-contes/index-3.html",
        "https://www.contes.cat/escrits-contes/index-4.html",
    ]
    for idx_url in index_urls:
        try:
            page_html = fetch_text(idx_url)
        except Exception:
            continue
        for rel in re.findall(r'href="(/escrits-contes/[^"]+\.html)"', page_html):
            if rel.startswith("/escrits-contes/index-"):
                continue
            if rel not in seen_paths:
                seen_paths.add(rel)
                story_paths.append(rel)

    tales: list[dict[str, Any]] = []
    for rel in story_paths:
        if len(tales) >= limit:
            break
        url = "https://www.contes.cat" + rel
        try:
            sh = fetch_text(url)
        except Exception as err:
            print(f"[contescat] {rel} failed: {err}", file=sys.stderr)
            continue

        title_m = re.search(r"<h1[^>]*>(.*?)</h1>", sh, flags=re.S | re.I)
        if not title_m:
            continue
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", title_m.group(1)))).strip()

        author_m = re.search(r'class=["\'][^"\']*author[^"\']*["\'][^>]*>(.*?)</', sh, flags=re.S | re.I)
        if not author_m:
            author_m = re.search(r"<p[^>]*>\s*De\s+([^<]+)</p>", sh, flags=re.I)
        raw_author = html.unescape(re.sub(r"<[^>]+>", "", author_m.group(1))).strip() if author_m else ""
        raw_author = re.sub(r"^De\s+", "", raw_author, flags=re.I).strip()

        body_m = re.search(r'<div[^>]*class=["\'][^"\']*story-text[^"\']*["\'][^>]*>(.*?)</div>', sh, flags=re.S | re.I)
        if not body_m:
            continue
        paras = clean_html_paragraphs(body_m.group(1))
        # Remove trailing "I conte contat..." if it's alone in the last paragraph? Actually keeping it is nice folklore!
        words = word_count(paras)
        if words < 20 or words > 1600:
            continue
        if not is_catalan(title, paras) and words >= 45:
            continue

        low_title = norm(title)
        hints: set[str] = set()
        tags: list[str] = []

        # Classify type & era from title/author/structure.
        is_poem = (
            any(k in low_title for k in ("poema", "canco", "auca", "nadala", "orenetes", "si el mon fos", "mare, si fos"))
            or (words < 95 and any("\n" in p for p in paras))
        )
        if is_poem:
            tipus = "poema_conte"
            era = "segle_xx"
            tags.append("poesia")
        elif "faula" in low_title or any(
            k in low_title
            for k in ("isop", "esop", "lletera", "formiga i la cigala", "granota i el bou",
                      "lenyataire honrat", "gos i el cocodril", "cavall, el cervol", "llaurador i els seus fills")
        ):
            tipus = "faula"
            era = "antiguitat"
            hints.add("animals")
            tags.append("faula")
        elif "mite" in low_title or "llegenda" in low_title or "monstre de banyoles" in low_title:
            tipus = "llegenda"
            era = "antiguitat" if "mite" in low_title else "tradicio_oral"
            tags.append("llegenda")
        elif "rondalla" in low_title or any(k in low_title for k in ("pere xic", "cigronet", "patufet", "tabalet")):
            tipus = "rondalla"
            era = "tradicio_oral"
            tags.append("rondalla")
        elif any(
            k in low_title
            for k in ("tres ossos", "polzet", "pescador i el peixet", "serp blanca", "caputxeta", "ventafocs",
                      "vestit nou de l'emperador", "cinc pesols", "princep granota", "riquet", "camperol i el diable")
        ):
            tipus = "conte_classic"
            era = "segle_xix"
            tags.append("clàssic")
        else:
            tipus = "conte_modern"
            era = "contemporani"

        autor = raw_author or "Tradició popular"
        era, autor_refined = infer_classic_era_and_author(f"{title} {autor}", era, autor)
        if raw_author and autor_refined.startswith("Tradició"):
            autor_refined = raw_author

        if any(k in low_title for k in ("nadal", "reis", "pessebre")):
            hints.add("festes")
            tags.append("nadal")
        if any(k in low_title for k in ("tardor", "primavera", "castanyera", "estiu", "hivern", "orenetes")):
            hints.add("natura")

        edat_min, edat_max = infer_age_range(words, paras, tipus=tipus)
        generes = infer_genres(title, paras, hints)
        tales.append(
            make_tale(
                titol=title,
                autor=autor_refined,
                edat_min=edat_min,
                edat_max=edat_max,
                tipus=tipus,
                generes=generes,
                epoca=era,
                font_id="contescat",
                font_nom="Contes.cat",
                font_url=url,
                paragrafs=paras,
                etiquetes=tags,
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Source 4: Cultura Pagesa (culturapagesa.cat) — Mallorcan rondalles & poetry
# ---------------------------------------------------------------------------

def scrape_culturapagesa(limit: int = 20) -> list[dict[str, Any]]:
    tales: list[dict[str, Any]] = []
    # Only Rondalles (category 20): category 7 contains adult literary commentary/poems.
    url = (
        "https://culturapagesa.cat/wp-json/wp/v2/posts?"
        "categories=20&per_page=50&_fields=id,link,title,content,categories"
    )
    try:
        posts = fetch_json(url)
    except Exception as err:
        print(f"[culturapagesa] cat 20 failed: {err}", file=sys.stderr)
        return tales
    candidates: list[tuple[int, dict[str, Any], list[str], str]] = []
    for p in posts:
        title = html.unescape(re.sub(r"<[^>]+>", "", p.get("title", {}).get("rendered", ""))).strip()
        paras = clean_html_paragraphs(p.get("content", {}).get("rendered", ""))
        words = word_count(paras)
        if words < 60 or words > 2100:
            continue
        low = norm(" ".join(paras))
        if any(w in low for w in ("degollar", "suicidi", "fornicar", "penjar a la forca")):
            continue
        if not is_catalan(title, paras):
            continue
        candidates.append((words, p, paras, title))
    candidates.sort(key=lambda item: item[0])
    for words, p, paras, title in candidates:
        if len(tales) >= limit:
            break
        edat_min, edat_max = infer_age_range(words, paras, tipus="rondalla")
        if words > 300:
            edat_min = max(edat_min, 6)
            edat_max = 8
        hints = {"fantasia"} if any(k in norm(title) for k in ("rei", "princesa", "dimoni", "gegant", "fada", "bruixa")) else set()
        generes = infer_genres(title, paras, hints)
        tales.append(
            make_tale(
                titol=title,
                autor="Antoni M. Alcover / Tradició mallorquina",
                edat_min=edat_min,
                edat_max=edat_max,
                tipus="rondalla",
                generes=generes,
                epoca="segle_xix",
                font_id="culturapagesa",
                font_nom="Cultura Pagesa",
                font_url=p["link"],
                paragrafs=paras,
                etiquetes=["rondalla mallorquina", "mallorquí", "folklore"],
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Source 5: Viquitexts (ca.wikisource.org) — Public-domain classics & fables
# ---------------------------------------------------------------------------

WIKISOURCE_PAGES: list[dict[str, Any]] = [
    # Hans Christian Andersen (19th c.)
    {"page": "Contes (Andersen) - La princesa i el pesol", "titol": "La princesa i el pèsol", "autor": "Hans Christian Andersen", "tipus": "conte_classic", "epoca": "segle_xix", "hints": ["fantasia"], "edat": (4, 7)},
    {"page": "Contes (Andersen) - La venedoreta de mistos", "titol": "La venedoreta de mistos", "autor": "Hans Christian Andersen", "tipus": "conte_classic", "epoca": "segle_xix", "hints": ["emocions_valors", "festes"], "edat": (6, 8)},
    {"page": "Contes (Andersen) - Les Cigonyes", "titol": "Les cigonyes", "autor": "Hans Christian Andersen", "tipus": "conte_classic", "epoca": "segle_xix", "hints": ["animals", "emocions_valors"], "edat": (6, 8)},
    # Classic fables (Antiquity / 19th c.)
    {"page": "Contes. Segona serie/El corb i la guineu", "titol": "El corb i la guineu", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (4, 7)},
    {"page": "Contes. Segona serie/El lleó i el goç", "titol": "El lleó i el gos", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "emocions_valors"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/El llop i l'esquirol", "titol": "El llop i l'esquirol", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (4, 7)},
    {"page": "Contes. Segona serie/El ratolí dins la masia", "titol": "El ratolí dins la masia", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "aventura"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/Els xacals i l'elefant", "titol": "Els xacals i l'elefant", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/L'agró, els peixos i el cranc", "titol": "L'agró, els peixos i el cranc", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/La serp", "titol": "La serp", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals"], "edat": (5, 8)},
    {"page": "Un tros de paper - Los dos gats", "titol": "Els dos gats", "autor": "Faula popular catalana", "tipus": "faula", "epoca": "segle_xix", "hints": ["animals", "humor"], "edat": (4, 7)},
    {"page": "L'áliga, l'òs y la formiga", "titol": "L'àliga, l'ós i la formiga", "autor": "Faula tradicional", "tipus": "faula", "epoca": "segle_xix", "hints": ["animals", "emocions_valors"], "edat": (5, 8)},
    # Legends & folk tales from the world
    {"page": "Urashima el pescadoret", "titol": "Urashima el pescadoret", "autor": "Tradició popular japonesa", "tipus": "llegenda", "epoca": "tradicio_oral", "hints": ["aventura", "fantasia", "animals"], "edat": (6, 8)},
    {"page": "Llegendas catalanas/Los quatre dons", "titol": "Els quatre dons", "autor": "Llegendes catalanes (s. XIX)", "tipus": "llegenda", "epoca": "tradicio_oral", "hints": ["fantasia"], "edat": (6, 8)},
]


def modernitza_text(text: str) -> str:
    for pat, rep in ORTHO_FIXES:
        text = re.sub(pat, rep, text)
    return re.sub(r"\s+", " ", text).strip()


def scrape_viquitexts(limit: int = 20) -> list[dict[str, Any]]:
    tales: list[dict[str, Any]] = []
    for cfg in WIKISOURCE_PAGES:
        if len(tales) >= limit:
            break
        q = urllib.parse.urlencode({"action": "parse", "prop": "text", "page": cfg["page"], "format": "json"})
        url_api = f"https://ca.wikisource.org/w/api.php?{q}"
        try:
            data = fetch_json(url_api, ua=WIKI_UA)
            if "error" in data:
                continue
            raw_html = data["parse"]["text"]["*"]
        except Exception as err:
            print(f"[viquitexts] {cfg['page']} failed: {err}", file=sys.stderr)
            continue

        # Drop Wikisource header/nav boxes and tables.
        cleaned = re.sub(r"<table[^>]*>.*?</table>", "", raw_html, flags=re.S | re.I)
        cleaned = re.sub(r'<div[^>]*class=["\'][^"\']*(?:ws-noexport|headertemplate|navbox)[^"\']*["\'][^>]*>.*?</div>', "", cleaned, flags=re.S | re.I)
        paras = [modernitza_text(p) for p in clean_html_paragraphs(cleaned)]
        paras = [p for p in paras if len(p) >= 8]
        words = word_count(paras)
        if words < 30 or words > 2200:
            continue

        page_url = "https://ca.wikisource.org/wiki/" + urllib.parse.quote(cfg["page"].replace(" ", "_"), safe="()_-:/'")
        edat_min, edat_max = cfg["edat"]
        generes = infer_genres(cfg["titol"], paras, set(cfg["hints"]))
        tales.append(
            make_tale(
                titol=cfg["titol"],
                autor=cfg["autor"],
                edat_min=edat_min,
                edat_max=edat_max,
                tipus=cfg["tipus"],
                generes=generes,
                epoca=cfg["epoca"],
                font_id="viquitexts",
                font_nom="Viquitexts",
                font_url=page_url,
                paragrafs=paras,
                etiquetes=["domini públic", "viquitexts"],
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Assembly, deduplication & CLI
# ---------------------------------------------------------------------------

SCRAPERS = {
    "racodecontes": scrape_racodecontes,
    "contesencatala": scrape_contesencatala,
    "contescat": scrape_contescat,
    "culturapagesa": scrape_culturapagesa,
    "viquitexts": scrape_viquitexts,
}


def deduplicate_tales(tales: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate by normalized title and ensure unique IDs."""
    seen_titles: set[str] = set()
    used_ids: set[str] = set()
    out: list[dict[str, Any]] = []
    for t in tales:
        key = re.sub(r"[^a-z0-9]+", "", norm(t["titol"]))
        if not key or key in seen_titles:
            continue
        seen_titles.add(key)
        base_id = t["id"]
        uid = base_id
        n = 2
        while uid in used_ids:
            uid = f"{base_id}-{n}"
            n += 1
        t["id"] = uid
        used_ids.add(uid)
        out.append(t)
    return out


def build_corpus(selected_sources: list[str], limits: dict[str, int]) -> dict[str, Any]:
    all_tales: list[dict[str, Any]] = []
    for src in selected_sources:
        fn = SCRAPERS[src]
        lim = limits.get(src, 50)
        print(f"Scraping {src} (limit={lim})...", file=sys.stderr)
        got = fn(limit=lim)
        print(f"  -> {len(got)} contes obtinguts de {src}", file=sys.stderr)
        all_tales.extend(got)

    deduped = deduplicate_tales(all_tales)
    deduped.sort(key=lambda t: (t["edat_min"], norm(t["titol"])))
    used_fonts = {t["font_id"] for t in deduped}
    return {
        "generat_a": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "edats": [3, 4, 5, 6, 7, 8],
        "catalegs": CATALEGS,
        "fonts": [f for f in FONTS_META if f["id"] in used_fonts],
        "contes": deduped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scrape Catalan children's stories (ages 3-8) into a pinned JSON corpus.")
    parser.add_argument(
        "--sources",
        default="viquitexts,contescat,racodecontes,contesencatala,culturapagesa",
        help="Comma-separated sources to scrape.",
    )
    parser.add_argument("--max-per-source", type=int, default=0, help="Override per-source limit (0 = balanced defaults).")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output JSON path.")
    args = parser.parse_args(argv)

    selected = [s.strip() for s in args.sources.split(",") if s.strip()]
    unknown = [s for s in selected if s not in SCRAPERS]
    if unknown:
        print(f"Unknown sources: {', '.join(unknown)}. Valid: {', '.join(SCRAPERS)}", file=sys.stderr)
        return 2

    defaults = {
        "viquitexts": 20,
        "contescat": 55,
        "racodecontes": 90,
        "contesencatala": 60,
        "culturapagesa": 25,
    }
    limits = {k: (args.max_per_source or v) for k, v in defaults.items()}

    corpus = build_corpus(selected, limits)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(corpus, indent=2, ensure_ascii=False) + "\n"
    args.out.write_text(payload, encoding="utf-8")

    contes = corpus["contes"]
    print(f"\nWrote {args.out} ({len(contes)} contes, {len(payload) / 1024:.1f} KB)")
    for dim in ("tipus", "genere", "epoca", "font_id"):
        counts: dict[str, int] = {}
        for c in contes:
            counts[c[dim]] = counts.get(c[dim], 0) + 1
        print(f"  {dim}: {dict(sorted(counts.items(), key=lambda kv: -kv[1]))}")
    age_counts = {a: sum(1 for c in contes if c["edat_min"] <= a <= c["edat_max"]) for a in range(3, 9)}
    print(f"  edats (3..8): {age_counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
