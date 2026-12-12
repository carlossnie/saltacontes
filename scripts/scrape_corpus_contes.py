"""Online scraper for Catalan children's tales (ages 3-8) across types, genres and eras.

Harvests real stories and cover URLs from five openly accessible Catalan portals,
structures every tale into Saltacontes-ready sentences, pages (1-3 sentences each),
reading levels and 2D scene metadata (`contracts/escena.md`), and pins the result
into `backend/app/data/corpus_contes.json`.

Usage:
  python scripts/scrape_corpus_contes.py                    # scrape all sources and write corpus
  python scripts/scrape_corpus_contes.py --max-per-source 40 --out /tmp/corpus.json
  python scripts/scrape_corpus_contes.py --sources contescat,viquitexts

After scraping, run `scripts/genera_portades.py` (with system Pillow) to download,
harmonize and pin uniform 400x400 WebP storybook covers in `frontend/playground/portades/`.

Standard library + backend/app/domain (for sentence splitting and 2D scene detection).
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
sys.path.insert(0, str(ROOT / "backend"))

from app.domain.escena import continua, escena_de  # noqa: E402
from app.domain.text import frases as domain_frases, tokens as domain_tokens  # noqa: E402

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
    "nivells": {
        "0": "Nivell 0 · Infantil (3–5 anys)",
        "1": "Nivell 1 · Primers lectors (5–7 anys)",
        "3": "Nivell 3 · Lectors autònoms (7–8 anys)",
    },
}

FONTS_META: list[dict[str, str]] = [
    {"id": "racodecontes", "nom": "Racó de Contes", "url": "https://racodecontes.cat"},
    {"id": "contesencatala", "nom": "Contes en Català", "url": "https://www.contesencatala.com"},
    {"id": "contescat", "nom": "Contes.cat", "url": "https://www.contes.cat"},
    {"id": "culturapagesa", "nom": "Cultura Pagesa", "url": "https://culturapagesa.cat"},
    {"id": "viquitexts", "nom": "Viquitexts", "url": "https://ca.wikisource.org"},
]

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
    "cami", "descobrir", "explorar", "cova", "pont", "expedicio", "estel", "coet",
}
EMOTION_WORDS = {
    "por", "trist", "tristesa", "alegria", "enfadat", "rabia", "amistat", "amics", "amic",
    "estimar", "amor", "compartir", "ajudar", "paciencia", "valentia", "respecte", "silenci",
    "autoestima", "confiança", "perdo", "gelosia", "diferent", "equip", "abraçada", "sentiments",
}
NATURE_WORDS = {
    "primavera", "tardor", "hivern", "estiu", "pluja", "neu", "vent", "sol", "lluna",
    "estrella", "estrelles", "arbre", "flor", "flors", "riu", "platja", "cel", "nuvol",
    "hort", "prat", "jardi", "castanyera", "oreneta", "orenetes", "llavor",
}
HUMOR_WORDS = {
    "riure", "broma", "burletes", "enginy", "trampa", "trapella", "divertit", "gracios",
    "puca", "poll", "cigro", "cigronet", "patufet", "xerraire", "disbarat",
}
FESTES_WORDS = {
    "nadal", "reis", "pessebre", "tio", "cagatio", "sant jordi", "castanyada",
    "carnaval", "pasqua", "nadala", "pare noel", "estel de nadal", "cavalcada",
}

GENERIC_COVER_PATTERNS = ("/assets/img/og.png", "/assets/img/owl.svg", "breezeicons", "document-pdf")


def norm(text: str) -> str:
    s = unicodedata.normalize("NFD", text.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def slugify(text: str, max_len: int = 64) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", norm(text)).strip("-")
    return (s[:max_len].strip("-")) or "conte"


def clean_typography(text: str) -> str:
    """Normalize Catalan punctuation and spacing so sentences read cleanly aloud."""
    s = text.replace("\xa0", " ").replace("\u200b", "")
    # Ellipsis as single character so `domain.text.frases` does not split on `...`.
    s = re.sub(r"\.{3,}", "…", s)
    # Normalize dialogue dash at start of lines: `-Hola` or `– Hola` -> `—Hola`
    s = re.sub(r"(^|\n)\s*[-–—]\s*", r"\1—", s)
    # Normalize inline dialogue attribution: ` —va dir` / ` - va dir`
    s = re.sub(r"\s+[–—]\s*", " —", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def clean_html_paragraphs(raw_html: str) -> list[str]:
    """Extract clean text paragraphs from an HTML fragment."""
    cleaned = re.sub(r"<(script|style|noscript|iframe|svg|audio|video)[^>]*>.*?</\1>", "", raw_html, flags=re.S | re.I)
    cleaned = re.sub(r"<br\s*/?>", "\n", cleaned, flags=re.I)

    blocks = re.findall(r"<p[^>]*>(.*?)</p>", cleaned, flags=re.S | re.I)
    if not blocks:
        blocks = re.split(r"\n{2,}", re.sub(r"</(?:div|li|h\d|blockquote)>", "\n\n", cleaned, flags=re.I))

    paras: list[str] = []
    for blk in blocks:
        lines = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", ln))).strip() for ln in blk.splitlines()]
        text = clean_typography("\n".join(ln for ln in lines if ln))
        if not text:
            continue
        low = norm(text)
        if any(
            bad in low
            for bad in (
                "publicitat",
                "subscriu-te",
                "comparteix aquest conte",
                "cookie",
                "politica de privacitat",
                "tambe et pot agradar",
                "i conte contat, aquest conte s'ha acabat! un altre conte",
                "descarrega el pdf",
                "escolta l'audioconte",
                "audioconte",
                "llegeix tambe",
            )
        ):
            continue
        if len(text) < 4 or not domain_tokens(text):
            continue
        paras.append(text)
    return paras


def is_catalan(title: str, paragraphs: list[str]) -> bool:
    sample = f"{title} " + " ".join(paragraphs[:8])
    words = re.findall(r"[a-z]+", norm(sample))
    if len(words) < 12:
        return False
    ca_hits = sum(1 for w in words if w in CA_STOPWORDS)
    non_ca_hits = sum(1 for w in words if w in NON_CA_STOPWORDS)
    raw_low = sample.lower()
    ca_chars = sum(raw_low.count(tok) for tok in ("l'", "d'", "s'", "n'", "ç", "l·l", "què", "això", "però", "també"))
    return (ca_hits + ca_chars >= 4) and (ca_hits + ca_chars > non_ca_hits * 1.4)


def word_count(paragraphs: list[str]) -> int:
    return len(re.findall(r"\b\w+\b", " ".join(paragraphs), flags=re.UNICODE))


def reading_minutes(words: int) -> int:
    return max(1, round(words / 110))


def build_summary(paragraphs: list[str], intro: str | None = None, max_chars: int = 190) -> str:
    src = clean_typography(intro or "")
    if len(src) < 25:
        src = " ".join(paragraphs[:3]).replace("\n", " ").strip()
    src = re.sub(r"\s+", " ", src)
    if len(src) <= max_chars:
        return src
    cut = src[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "…"


def infer_genres(title: str, paragraphs: list[str], hints: set[str]) -> list[str]:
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
    if explicit:
        lo, hi = max(3, min(8, explicit[0])), max(3, min(8, explicit[1]))
        if lo > hi:
            lo, hi = hi, lo
        return lo, hi

    text = " ".join(paragraphs)
    sents = [s for s in re.split(r"[.!?…]+", text) if s.strip()]
    avg_sent = words / max(1, len(sents))

    if tipus == "poema_conte":
        return (3, 6) if words <= 90 else (5, 8)
    if words <= 180 and avg_sent <= 11:
        return 3, 5
    if words <= 350 and avg_sent <= 14:
        return 4, 6
    if words <= 650:
        return 5, 7
    if words <= 1050:
        return 6, 8
    return 7, 8


def infer_nivell(edat_min: int, edat_max: int, words: int) -> int:
    """Map age range and length to Saltacontes reading levels (0=P3-P5, 1=1r-2n, 3=3r-4t)."""
    mid = (edat_min + edat_max) / 2.0
    if mid <= 4.5 and words <= 360:
        return 0
    if mid <= 6.5 and words <= 850:
        return 1
    return 3


def _split_long_sentence(sent: str, max_words: int = 34) -> list[str]:
    """Split overly long 19th-century run-on sentences cleanly at semicolons so children can read them."""
    if len(sent.split()) <= max_words or ";" not in sent:
        return [sent]
    parts = [p.strip() for p in sent.split(";") if p.strip()]
    if len(parts) <= 1:
        return [sent]
    out: list[str] = []
    buf = ""
    for part in parts:
        cand = f"{buf}; {part}" if buf else part
        if buf and len(cand.split()) > max_words:
            out.append(buf.rstrip("; ") + ".")
            buf = part[0].upper() + part[1:] if part else part
        else:
            buf = cand
    if buf:
        out.append(buf)
    return out


def estructura_per_app(paragrafs: list[str], nivell: int) -> dict[str, Any]:
    """Structure raw paragraphs into Saltacontes-ready `frases`, `pagines` (1-3 sentences) and scene stats.

    Guarantees `contracts/escena.md` invariants:
    - Every sentence has >= 1 readable token and `len(domain.text.frases(s)) == 1`.
    - `pagines` cover indices `0..len(frases)-1` in exact order, 1-3 sentences per page.
    - Every page's joined text satisfies `1 <= len(domain.text.frases(page_text)) <= 3`.
    """
    frases_netes: list[str] = []
    para_groups: list[list[int]] = []

    for para in paragrafs:
        # Split paragraph into raw sentences using Saltacontes's own `domain.text.frases`.
        raw_sents = domain_frases(para)
        expanded: list[str] = []
        for s in raw_sents:
            # Guard against abbreviations/initials or stray spaces; split long semicolon clauses.
            for sub in _split_long_sentence(s):
                # Re-verify single sentence under `domain_frases` (a semicolon split adds `.`).
                for atom in domain_frases(sub):
                    atom = re.sub(r"\s+", " ", atom).strip()
                    if not atom or not domain_tokens(atom):
                        continue
                    # Ensure terminal punctuation so joining 2-3 sentences into a page keeps sentence count exact.
                    if atom[-1] not in ".!?…":
                        atom += "."
                    expanded.append(atom)
        if not expanded:
            continue
        idxs: list[int] = []
        for s in expanded:
            idxs.append(len(frases_netes))
            frases_netes.append(s)
        para_groups.append(idxs)

    # Fallback if somehow empty.
    if not frases_netes:
        return {
            "frases": [],
            "pagines": [],
            "n_frases": 0,
            "n_pagines": 0,
            "escenes_detectades": 0,
            "lloc_principal": None,
            "personatges_detectats": [],
        }

    # Build pages of 1-3 sentences respecting paragraph boundaries when natural.
    target_per_page = 1 if nivell == 0 else (2 if nivell == 1 else 3)
    max_per_page = 2 if nivell == 0 else 3
    pagines: list[dict[str, Any]] = []

    buf: list[int] = []

    def flush_buf() -> None:
        nonlocal buf
        if buf:
            pagines.append({"frases": buf})
            buf = []

    for idxs in para_groups:
        # If a paragraph has 1-3 sentences, keep it coherent or pair short 1-sentence dialogue turns.
        if len(idxs) <= max_per_page:
            if buf and len(buf) + len(idxs) <= target_per_page:
                buf.extend(idxs)
            elif buf and len(buf) == 1 and len(idxs) == 1 and len(frases_netes[buf[0]].split()) + len(frases_netes[idxs[0]].split()) <= 26:
                buf.extend(idxs)
            else:
                flush_buf()
                buf = list(idxs)
                if len(buf) >= target_per_page:
                    flush_buf()
        else:
            flush_buf()
            step = max_per_page if nivell == 3 else 2
            for i in range(0, len(idxs), step):
                chunk = idxs[i : i + step]
                # Avoid leaving a tiny trailing 1-sentence orphan if previous page has room (<= 3).
                if len(chunk) == 1 and pagines and len(pagines[-1]["frases"]) < max_per_page:
                    pagines[-1]["frases"].extend(chunk)
                else:
                    pagines.append({"frases": chunk})
    flush_buf()

    # Run Saltacontes's rule scene parser across pages to measure scene readiness and extract place/characters.
    anterior = None
    escenes_ok = 0
    lloc_principal: str | None = None
    personatges: list[str] = []
    seen_pers: set[str] = set()

    for pag in pagines:
        text_pag = " ".join(frases_netes[i] for i in pag["frases"])
        esc, _ = escena_de(text_pag, anterior)
        if esc is not None:
            escenes_ok += 1
            if lloc_principal is None and esc.get("lloc"):
                lloc_principal = esc["lloc"]
            for p in esc.get("personatges", []):
                pid = p["id"]
                if pid not in seen_pers:
                    seen_pers.add(pid)
                    personatges.append(pid)
            anterior = continua(anterior, esc)

    return {
        "frases": [{"text": f} for f in frases_netes],
        "pagines": pagines,
        "n_frases": len(frases_netes),
        "n_pagines": len(pagines),
        "escenes_detectades": escenes_ok,
        "lloc_principal": lloc_principal,
        "personatges_detectats": personatges[:6],
    }


def infer_classic_era_and_author(title: str, default_era: str, default_author: str) -> tuple[str, str]:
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


def extract_wp_cover(post: dict[str, Any]) -> str | None:
    """Extract featured media image URL from an embedded WordPress post."""
    embedded = post.get("_embedded") or {}
    media = embedded.get("wp:featuredmedia") or []
    if media and isinstance(media[0], dict):
        # Prefer medium_large/large size when available to avoid downloading huge raw PNGs unnecessarily.
        sizes = (media[0].get("media_details") or {}).get("sizes") or {}
        for key in ("medium_large", "large", "medium", "full"):
            info = sizes.get(key)
            if isinstance(info, dict) and info.get("source_url"):
                url = info["source_url"]
                if not any(bad in url.lower() for bad in GENERIC_COVER_PATTERNS):
                    return url
        src = media[0].get("source_url")
        if src and not any(bad in src.lower() for bad in GENERIC_COVER_PATTERNS):
            return src
    return None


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
    portada_font_url: str | None = None,
    resum: str | None = None,
    etiquetes: list[str] | None = None,
    llicencia: str = "pendent de verificar",
) -> dict[str, Any]:
    clean_title = re.sub(r"\s+", " ", html.unescape(titol)).strip()
    lo = max(3, min(8, int(edat_min)))
    hi = max(lo, min(8, int(edat_max)))
    words = word_count(paragrafs)
    nivell = infer_nivell(lo, hi, words)
    app_struct = estructura_per_app(paragrafs, nivell)
    clean_generes = [g for g in generes if g in CATALEGS["generes"]] or ["quotidia"]
    tags = sorted({t.strip().lower() for t in (etiquetes or []) if t.strip()})[:8]
    uid = slugify(clean_title)
    return {
        "id": uid,
        "titol": clean_title,
        "autor": autor.strip() or "Anònim",
        "edat_min": lo,
        "edat_max": hi,
        "nivell": nivell,
        "tipus": tipus if tipus in CATALEGS["tipus"] else "conte_modern",
        "genere": clean_generes[0],
        "generes": clean_generes,
        "epoca": epoca if epoca in CATALEGS["epoques"] else "contemporani",
        "font_id": font_id,
        "font_nom": font_nom,
        "font_url": font_url,
        "font": font_url,
        "llicencia": llicencia,
        "portada": f"/static/comu/portades/{uid}.webp",
        "portada_origen": "web" if portada_font_url else "generada",
        "portada_font_url": portada_font_url,
        "resum": build_summary(paragrafs, intro=resum),
        "paraules": words,
        "temps_lectura_min": reading_minutes(words),
        "etiquetes": tags,
        "paragrafs": paragrafs,
        **app_struct,
    }


# ---------------------------------------------------------------------------
# Source 1: Racó de Contes (racodecontes.cat) — WP REST API
# ---------------------------------------------------------------------------

RACO_AGE_CATS = {
    195: (3, 4),
    196: (4, 5),
    197: (6, 7),
    198: (7, 8),
}
RACO_NON_CA_SLUGS = ("/es/", "/en/", "/eu/")


def scrape_racodecontes(limit: int = 90) -> list[dict[str, Any]]:
    seen_ids: set[int] = set()
    posts: list[dict[str, Any]] = []

    cat_batches = [
        (37, 20),
        (133, 15),
        (30, 30),
        (195, 30),
        (196, 30),
        (197, 30),
        (198, 20),
        (12, 15),
        (60, 20),
        (46, 25),
        (13, 25),
        (131, 25),
    ]
    for cat_id, per_page in cat_batches:
        url = (
            f"https://racodecontes.cat/wp-json/wp/v2/posts?"
            f"categories={cat_id}&per_page={per_page}&_embed=wp:featuredmedia"
            f"&_fields=id,link,title,content,categories,_links,_embedded"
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

        age_ranges = [RACO_AGE_CATS[c] for c in cats if c in RACO_AGE_CATS]
        explicit_age = (min(r[0] for r in age_ranges), max(r[1] for r in age_ranges)) if age_ranges else None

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
                portada_font_url=extract_wp_cover(p),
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
            f"per_page=50&page={page}&_embed=wp:featuredmedia"
            f"&_fields=id,link,title,content,categories,_links,_embedded"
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

        m = re.search(
            r'<div[^>]*class=["\'][^"\']*dahlia-blocks-story-container[^"\']*["\'][^>]*>(.*?)</div>',
            raw_html,
            flags=re.S | re.I,
        )
        intro_text = ""
        if m:
            before_html = re.sub(r"<h\d[^>]*>.*?</h\d>", "", raw_html[: m.start()], flags=re.S | re.I)
            intro_paras = clean_html_paragraphs(before_html)
            intro_text = " ".join(intro_paras[:2])
            paras = clean_html_paragraphs(m.group(1))
        else:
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

        if 48 in cats:
            explicit_age = (3, 4)
        elif 45 in cats:
            explicit_age = (5, 7)
            tags.append("primers lectors")
        elif 51 in cats:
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
                portada_font_url=extract_wp_cover(p),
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
        words = word_count(paras)
        if words < 20 or words > 1600:
            continue
        if not is_catalan(title, paras) and words >= 45:
            continue

        # Check if story has a non-generic cover image.
        og_m = re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', sh, flags=re.I)
        cover_url = og_m.group(1) if og_m else None
        if cover_url and any(bad in cover_url.lower() for bad in GENERIC_COVER_PATTERNS):
            cover_url = None

        low_title = norm(title)
        hints: set[str] = set()
        tags: list[str] = []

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
                portada_font_url=cover_url,
                etiquetes=tags,
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Source 4: Cultura Pagesa (culturapagesa.cat) — Mallorcan rondalles
# ---------------------------------------------------------------------------

def scrape_culturapagesa(limit: int = 20) -> list[dict[str, Any]]:
    tales: list[dict[str, Any]] = []
    url = (
        "https://culturapagesa.cat/wp-json/wp/v2/posts?"
        "categories=20&per_page=50&_embed=wp:featuredmedia"
        "&_fields=id,link,title,content,categories,_links,_embedded"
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
                portada_font_url=extract_wp_cover(p),
                etiquetes=["rondalla mallorquina", "mallorquí", "folklore"],
            )
        )
    return tales


# ---------------------------------------------------------------------------
# Source 5: Viquitexts (ca.wikisource.org) — Public-domain classics & fables
# ---------------------------------------------------------------------------

# The footer of each page below links to https://creativecommons.org/licenses/by-sa/4.0/deed.ca.
WIKISOURCE_LICENCE = "CC BY-SA 4.0 (edició Viquitexts)"

WIKISOURCE_PAGES: list[dict[str, Any]] = [
    {"page": "Contes (Andersen) - La princesa i el pesol", "titol": "La princesa i el pèsol", "autor": "Hans Christian Andersen", "tipus": "conte_classic", "epoca": "segle_xix", "hints": ["fantasia"], "edat": (4, 7)},
    {"page": "Contes (Andersen) - La venedoreta de mistos", "titol": "La venedoreta de mistos", "autor": "Hans Christian Andersen", "tipus": "conte_classic", "epoca": "segle_xix", "hints": ["emocions_valors", "festes"], "edat": (6, 8)},
    {"page": "Contes (Andersen) - Les Cigonyes", "titol": "Les cigonyes", "autor": "Hans Christian Andersen", "tipus": "conte_classic", "epoca": "segle_xix", "hints": ["animals", "emocions_valors"], "edat": (6, 8)},
    {"page": "Contes. Segona serie/El corb i la guineu", "titol": "El corb i la guineu", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (4, 7)},
    {"page": "Contes. Segona serie/El lleó i el goç", "titol": "El lleó i el gos", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "emocions_valors"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/El llop i l'esquirol", "titol": "El llop i l'esquirol", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (4, 7)},
    {"page": "Contes. Segona serie/El ratolí dins la masia", "titol": "El ratolí dins la masia", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "aventura"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/Els xacals i l'elefant", "titol": "Els xacals i l'elefant", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/L'agró, els peixos i el cranc", "titol": "L'agró, els peixos i el cranc", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals", "humor"], "edat": (5, 8)},
    {"page": "Contes. Segona serie/La serp", "titol": "La serp", "autor": "Faula clàssica (Viquitexts)", "tipus": "faula", "epoca": "antiguitat", "hints": ["animals"], "edat": (5, 8)},
    {"page": "Un tros de paper - Los dos gats", "titol": "Els dos gats", "autor": "Faula popular catalana", "tipus": "faula", "epoca": "segle_xix", "hints": ["animals", "humor"], "edat": (4, 7)},
    {"page": "L'áliga, l'òs y la formiga", "titol": "L'àliga, l'ós i la formiga", "autor": "Faula tradicional", "tipus": "faula", "epoca": "segle_xix", "hints": ["animals", "emocions_valors"], "edat": (5, 8)},
    {"page": "Urashima el pescadoret", "titol": "Urashima el pescadoret", "autor": "Tradició popular japonesa", "tipus": "llegenda", "epoca": "tradicio_oral", "hints": ["aventura", "fantasia", "animals"], "edat": (6, 8)},
    {"page": "Llegendas catalanas/Los quatre dons", "titol": "Els quatre dons", "autor": "Llegendes catalanes (s. XIX)", "tipus": "llegenda", "epoca": "tradicio_oral", "hints": ["fantasia"], "edat": (6, 8)},
]


def modernitza_text(text: str) -> str:
    for pat, rep in ORTHO_FIXES:
        text = re.sub(pat, rep, text)
    return clean_typography(text)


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
                portada_font_url=None,
                etiquetes=["domini públic", "viquitexts"],
                llicencia=WIKISOURCE_LICENCE,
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
    """Deduplicate by normalized title and ensure unique IDs + consistent cover paths."""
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
        if "portada" in t:
            t["portada"] = f"/static/comu/portades/{uid}.webp"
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
    parser = argparse.ArgumentParser(description="Scrape Catalan children's stories (ages 3-8) into a Saltacontes-ready corpus.")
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
        "culturapagesa": 20,
    }
    limits = {k: (args.max_per_source or v) for k, v in defaults.items()}

    corpus = build_corpus(selected, limits)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(corpus, indent=2, ensure_ascii=False) + "\n"
    args.out.write_text(payload, encoding="utf-8")

    contes = corpus["contes"]
    web_covers = sum(1 for c in contes if c.get("portada_font_url"))
    total_pages = sum(c["n_pagines"] for c in contes)
    total_scenes = sum(c["escenes_detectades"] for c in contes)
    print(f"\nWrote {args.out} ({len(contes)} contes, {len(payload) / 1024:.1f} KB)")
    print(f"  portades web: {web_covers}/{len(contes)} | pagines: {total_pages} | escenes 2D detectades: {total_scenes}")
    for dim in ("nivell", "tipus", "epoca", "font_id"):
        counts: dict[str, int] = {}
        for c in contes:
            k = str(c[dim])
            counts[k] = counts.get(k, 0) + 1
        print(f"  {dim}: {dict(sorted(counts.items(), key=lambda kv: -kv[1]))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
