"""Scraped corpus of Catalan children's tales (ages 3-8) pinned in data/corpus_contes.json.

Read-only loader, filter engine and Saltacontes-ready hydrator: every corpus tale hydrates into
the same shape as curated tales (`frases` with scenes, 1-3 sentence `pagines` with scenes,
3 comprehension `preguntes` for Jocs/Parlar, and a multilingual fallback `glossari` for Llegir).
"""

from __future__ import annotations

import copy
import hashlib
import json
from functools import lru_cache
from typing import Any, Optional

from ..core.config import DATA_DIR
from .escena import continua, escena_de
from .rica import enriqueix
from .text import normalitza, tokens

CORPUS_PATH = DATA_DIR / "corpus_contes.json"

ERA_ORDER = {
    "antiguitat": 0,
    "tradicio_oral": 1,
    "segle_xvii_xviii": 2,
    "segle_xix": 3,
    "segle_xx": 4,
    "contemporani": 5,
}

EMPTY_CORPUS: dict[str, Any] = {
    "generat_a": "",
    "edats": [3, 4, 5, 6, 7, 8],
    "catalegs": {"tipus": {}, "generes": {}, "epoques": {}, "nivells": {}},
    "fonts": [],
    "contes": [],
}

_HEAVY_FIELDS = {"paragrafs", "frases", "pagines", "portada_font_url", "preguntes", "glossari"}

_LLOC_NOMS: dict[str, str] = {
    "bosc": "Al bosc",
    "castell": "Al castell",
    "mar": "Al mar",
    "platja": "A la platja",
    "muntanya": "A la muntanya",
    "casa": "A casa",
    "escola": "A l'escola",
    "ciutat": "Al poble o a la ciutat",
    "riu": "Al riu",
    "cova": "A la cova",
    "cel": "Al cel",
}

_PERS_NOMS: dict[str, str] = {
    "drac": "Un drac",
    "princesa": "Una princesa",
    "cavaller": "Un cavaller",
    "bruixa": "Una bruixa",
    "nena": "Una nena",
    "nen": "Un nen",
    "gat": "Un gat",
    "gos": "Un gos",
    "ocell": "Un ocell",
    "peix": "Un peix",
    "llop": "Un llop",
    "conill": "Un conill",
}

_GENERE_OPCIO: dict[str, str] = {
    "animals": "D'animals i les seves aventures",
    "fantasia": "De fantasia, màgia o personatges meravellosos",
    "aventura": "D'una aventura o un viatge",
    "emocions_valors": "D'emocions, amistat i valors",
    "humor": "D'humor i enginy",
    "natura": "De la natura i les estacions",
    "quotidia": "De la vida quotidiana i la família",
    "festes": "De festes i tradicions com el Nadal",
}

_TIPUS_OPCIO: dict[str, str] = {
    "conte_classic": "Un conte clàssic",
    "rondalla": "Una rondalla tradicional",
    "faula": "Una faula amb ensenyança",
    "llegenda": "Una llegenda o mite",
    "conte_modern": "Un conte contemporani",
    "conte_dormir": "Un conte tranquil per anar a dormir",
    "conte_educatiu": "Un conte educatiu i d'emocions",
    "poema_conte": "Un poema o relat rimat",
}

# Fallback multilingual glossary for common children's story words when SalamandraTA is offline.
_GLOSSARI_BASE: dict[str, dict[str, str]] = {
    "bosc": {"es": "bosque", "en": "forest", "fr": "forêt", "ar": "غابة", "uk": "ліс", "ro": "pădure", "ru": "лес", "zh": "森林", "pt": "floresta", "ur": "جنگل", "am": "ጫካ"},
    "castell": {"es": "castillo", "en": "castle", "fr": "château", "ar": "قلعة", "uk": "замок", "ro": "castel", "ru": "замок", "zh": "城堡", "pt": "castelo", "ur": "قلعہ", "am": "ቤተ መንግሥት"},
    "casa": {"es": "casa", "en": "house", "fr": "maison", "ar": "بيت", "uk": "дім", "ro": "casă", "ru": "дом", "zh": "房子", "pt": "casa", "ur": "گھر", "am": "ቤት"},
    "mar": {"es": "mar", "en": "sea", "fr": "mer", "ar": "بحر", "uk": "море", "ro": "mare", "ru": "море", "zh": "海", "pt": "mar", "ur": "سمندر", "am": "ባሕር"},
    "riu": {"es": "río", "en": "river", "fr": "rivière", "ar": "نهر", "uk": "річка", "ro": "râu", "ru": "река", "zh": "河", "pt": "rio", "ur": "دریا", "am": "ወንዝ"},
    "muntanya": {"es": "montaña", "en": "mountain", "fr": "montagne", "ar": "جبل", "uk": "гора", "ro": "munte", "ru": "гора", "zh": "山", "pt": "montanha", "ur": "پہاڑ", "am": "ተራራ"},
    "nit": {"es": "noche", "en": "night", "fr": "nuit", "ar": "ليل", "uk": "ніч", "ro": "noapte", "ru": "ночь", "zh": "夜晚", "pt": "noite", "ur": "رات", "am": "ሌሊት"},
    "dia": {"es": "día", "en": "day", "fr": "jour", "ar": "يوم", "uk": "день", "ro": "zi", "ru": "день", "zh": "白天", "pt": "dia", "ur": "دن", "am": "ቀን"},
    "sol": {"es": "sol", "en": "sun", "fr": "soleil", "ar": "شمس", "uk": "сонце", "ro": "soare", "ru": "солнце", "zh": "太阳", "pt": "sol", "ur": "سورج", "am": "ፀሐይ"},
    "lluna": {"es": "luna", "en": "moon", "fr": "lune", "ar": "قمر", "uk": "місяць", "ro": "lună", "ru": "луна", "zh": "月亮", "pt": "lua", "ur": "چاند", "am": "ጨረቃ"},
    "estrelles": {"es": "estrellas", "en": "stars", "fr": "étoiles", "ar": "نجوم", "uk": "зірки", "ro": "stele", "ru": "звёзды", "zh": "星星", "pt": "estrelas", "ur": "ستارے", "am": "ኮከቦች"},
    "aigua": {"es": "agua", "en": "water", "fr": "eau", "ar": "ماء", "uk": "вода", "ro": "apă", "ru": "вода", "zh": "水", "pt": "água", "ur": "پانی", "am": "ውኃ"},
    "arbre": {"es": "árbol", "en": "tree", "fr": "arbre", "ar": "شجرة", "uk": "дерево", "ro": "copac", "ru": "дерево", "zh": "树", "pt": "árvore", "ur": "درخت", "am": "ዛፍ"},
    "flor": {"es": "flor", "en": "flower", "fr": "fleur", "ar": "زهرة", "uk": "квітка", "ro": "floare", "ru": "цветок", "zh": "花", "pt": "flor", "ur": "پھول", "am": "አበባ"},
    "pluja": {"es": "lluvia", "en": "rain", "fr": "pluie", "ar": "مطر", "uk": "дощ", "ro": "ploaie", "ru": "дождь", "zh": "雨", "pt": "chuva", "ur": "بارش", "am": "ዝናብ"},
    "neu": {"es": "nieve", "en": "snow", "fr": "neige", "ar": "ثلج", "uk": "сніг", "ro": "zăpadă", "ru": "снег", "zh": "雪", "pt": "neve", "ur": "برف", "am": "በረዶ"},
    "vent": {"es": "viento", "en": "wind", "fr": "vent", "ar": "ريح", "uk": "вітер", "ro": "vânt", "ru": "ветер", "zh": "风", "pt": "vento", "ur": "ہوا", "am": "ነፋስ"},
    "foc": {"es": "fuego", "en": "fire", "fr": "feu", "ar": "نار", "uk": "вогонь", "ro": "foc", "ru": "огонь", "zh": "火", "pt": "fogo", "ur": "آگ", "am": "እሳት"},
    "drac": {"es": "dragón", "en": "dragon", "fr": "dragon", "ar": "تنين", "uk": "дракон", "ro": "dragon", "ru": "дракон", "zh": "龙", "pt": "dragão", "ur": "ڈریگن", "am": "ዘንዶ"},
    "princesa": {"es": "princesa", "en": "princess", "fr": "princesse", "ar": "أميرة", "uk": "принцеса", "ro": "prințesă", "ru": "принцесса", "zh": "公主", "pt": "princesa", "ur": "شہزادی", "am": "ልዕልት"},
    "rei": {"es": "rey", "en": "king", "fr": "roi", "ar": "ملك", "uk": "король", "ro": "rege", "ru": "король", "zh": "国王", "pt": "rei", "ur": "بادشاہ", "am": "ንጉሥ"},
    "reina": {"es": "reina", "en": "queen", "fr": "reine", "ar": "ملكة", "uk": "королева", "ro": "regină", "ru": "королева", "zh": "王后", "pt": "rainha", "ur": "ملکہ", "am": "ንግሥት"},
    "gat": {"es": "gato", "en": "cat", "fr": "chat", "ar": "قط", "uk": "кіт", "ro": "pisică", "ru": "кот", "zh": "猫", "pt": "gato", "ur": "بلی", "am": "ድመት"},
    "gos": {"es": "perro", "en": "dog", "fr": "chien", "ar": "كلب", "uk": "собака", "ro": "câine", "ru": "собака", "zh": "狗", "pt": "cão", "ur": "کتا", "am": "ውሻ"},
    "llop": {"es": "lobo", "en": "wolf", "fr": "loup", "ar": "ذئب", "uk": "вовк", "ro": "lup", "ru": "волк", "zh": "狼", "pt": "lobo", "ur": "بھیڑیا", "am": "ተኩላ"},
    "conill": {"es": "conejo", "en": "rabbit", "fr": "lapin", "ar": "أرنب", "uk": "кролик", "ro": "iepure", "ru": "кролик", "zh": "兔子", "pt": "coelho", "ur": "خرگوش", "am": "ጥንቸል"},
    "ocell": {"es": "pájaro", "en": "bird", "fr": "oiseau", "ar": "طائر", "uk": "птах", "ro": "pasăre", "ru": "птица", "zh": "鸟", "pt": "pássaro", "ur": "پرندہ", "am": "ወፍ"},
    "peix": {"es": "pez", "en": "fish", "fr": "poisson", "ar": "سمكة", "uk": "риба", "ro": "pește", "ru": "рыба", "zh": "鱼", "pt": "peixe", "ur": "مچھلی", "am": "ዓሣ"},
    "guineu": {"es": "zorro", "en": "fox", "fr": "renard", "ar": "ثعلب", "uk": "лисиця", "ro": "vulpe", "ru": "лиса", "zh": "狐狸", "pt": "raposa", "ur": "لومڑی", "am": "ቀበሮ"},
    "os": {"es": "oso", "en": "bear", "fr": "ours", "ar": "دب", "uk": "ведмідь", "ro": "urs", "ru": "медведь", "zh": "熊", "pt": "urso", "ur": "ریچھ", "am": "ድብ"},
    "nen": {"es": "niño", "en": "boy", "fr": "garçon", "ar": "ولد", "uk": "хлопчик", "ro": "băiat", "ru": "мальчик", "zh": "男孩", "pt": "menino", "ur": "لڑکا", "am": "ልጅ"},
    "nena": {"es": "niña", "en": "girl", "fr": "fille", "ar": "بنت", "uk": "дівчинка", "ro": "fată", "ru": "девочка", "zh": "女孩", "pt": "menina", "ur": "لڑکی", "am": "ልጃገረድ"},
    "mare": {"es": "madre", "en": "mother", "fr": "mère", "ar": "أم", "uk": "мати", "ro": "mamă", "ru": "мама", "zh": "妈妈", "pt": "mãe", "ur": "ماں", "am": "እናት"},
    "pare": {"es": "padre", "en": "father", "fr": "père", "ar": "أب", "uk": "батько", "ro": "tată", "ru": "папа", "zh": "爸爸", "pt": "pai", "ur": "باپ", "am": "አባት"},
    "amic": {"es": "amigo", "en": "friend", "fr": "ami", "ar": "صديق", "uk": "друг", "ro": "prieten", "ru": "друг", "zh": "朋友", "pt": "amigo", "ur": "دوست", "am": "ጓደኛ"},
    "amics": {"es": "amigos", "en": "friends", "fr": "amis", "ar": "أصدقاء", "uk": "друзі", "ro": "prieteni", "ru": "друзья", "zh": "朋友们", "pt": "amigos", "ur": "دوست", "am": "ጓደኞች"},
    "petit": {"es": "pequeño", "en": "small", "fr": "petit", "ar": "صغير", "uk": "маленький", "ro": "mic", "ru": "маленький", "zh": "小", "pt": "pequeno", "ur": "چھوٹا", "am": "ትንሽ"},
    "gran": {"es": "grande", "en": "big", "fr": "grand", "ar": "كبير", "uk": "великий", "ro": "mare", "ru": "большой", "zh": "大", "pt": "grande", "ur": "بڑا", "am": "ትልቅ"},
    "por": {"es": "miedo", "en": "fear", "fr": "peur", "ar": "خوف", "uk": "страх", "ro": "frică", "ru": "страх", "zh": "害怕", "pt": "medo", "ur": "خوف", "am": "ፍርሃት"},
    "trist": {"es": "triste", "en": "sad", "fr": "triste", "ar": "حزين", "uk": "сумний", "ro": "trist", "ru": "грустный", "zh": "难过", "pt": "triste", "ur": "اداس", "am": "አዝኖ"},
    "content": {"es": "contento", "en": "happy", "fr": "content", "ar": "سعيد", "uk": "радісний", "ro": "fericit", "ru": "радостный", "zh": "开心", "pt": "feliz", "ur": "خوش", "am": "ደስተኛ"},
    "dormir": {"es": "dormir", "en": "to sleep", "fr": "dormir", "ar": "ينام", "uk": "спати", "ro": "a dormi", "ru": "спать", "zh": "睡觉", "pt": "dormir", "ur": "سونا", "am": "መተኛት"},
    "volar": {"es": "volar", "en": "to fly", "fr": "voler", "ar": "يطير", "uk": "літати", "ro": "a zbura", "ru": "летать", "zh": "飞", "pt": "voar", "ur": "اڑنا", "am": "መብረር"},
    "caminar": {"es": "caminar", "en": "to walk", "fr": "marcher", "ar": "يمشي", "uk": "йти", "ro": "a merge", "ru": "идти", "zh": "走", "pt": "caminhar", "ur": "چلنا", "am": "መሄድ"},
    "cantar": {"es": "cantar", "en": "to sing", "fr": "chanter", "ar": "يغني", "uk": "співати", "ro": "a cânta", "ru": "петь", "zh": "唱歌", "pt": "cantar", "ur": "گانا", "am": "መዘመር"},
    "riure": {"es": "reír", "en": "to laugh", "fr": "rire", "ar": "يضحك", "uk": "сміятися", "ro": "a râde", "ru": "смеяться", "zh": "笑", "pt": "rir", "ur": "ہنسنا", "am": "መሳቅ"},
    "llit": {"es": "cama", "en": "bed", "fr": "lit", "ar": "سرير", "uk": "ліжко", "ro": "pat", "ru": "кровать", "zh": "床", "pt": "cama", "ur": "بستر", "am": "አልጋ"},
    "escola": {"es": "escuela", "en": "school", "fr": "école", "ar": "مدرسة", "uk": "школа", "ro": "școală", "ru": "школа", "zh": "学校", "pt": "escola", "ur": "اسکول", "am": "ትምህርት ቤት"},
    "poble": {"es": "pueblo", "en": "village", "fr": "village", "ar": "قرية", "uk": "село", "ro": "sat", "ru": "деревня", "zh": "村庄", "pt": "vila", "ur": "گاؤں", "am": "መንደር"},
    "cami": {"es": "camino", "en": "path", "fr": "chemin", "ar": "طريق", "uk": "дорога", "ro": "drum", "ru": "дорога", "zh": "小路", "pt": "caminho", "ur": "راستہ", "am": "መንገድ"},
    "porta": {"es": "puerta", "en": "door", "fr": "porte", "ar": "باب", "uk": "двері", "ro": "ușă", "ru": "дверь", "zh": "门", "pt": "porta", "ur": "دروازہ", "am": "በር"},
    "somni": {"es": "sueño", "en": "dream", "fr": "rêve", "ar": "حلم", "uk": "сон", "ro": "vis", "ru": "сон", "zh": "梦", "pt": "sonho", "ur": "خواب", "am": "ሕልም"},
    "cor": {"es": "corazón", "en": "heart", "fr": "cœur", "ar": "قلب", "uk": "серце", "ro": "inimă", "ru": "сердце", "zh": "心", "pt": "coração", "ur": "دل", "am": "ልብ"},
    "conte": {"es": "cuento", "en": "story", "fr": "conte", "ar": "قصة", "uk": "казка", "ro": "poveste", "ru": "сказка", "zh": "故事", "pt": "conto", "ur": "کہانی", "am": "ተረት"},
}


def _baralla_opcio(seed_key: str, correcta_text: str, distractors: list[str]) -> tuple[list[str], int]:
    """Place the correct option at a deterministic position 0..2 so answers aren't always index 0."""
    pos = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:4], 16) % 3
    opts = list(distractors[:2])
    opts.insert(pos, correcta_text)
    return opts, pos


def preguntes_de(c: dict[str, Any]) -> list[dict[str, Any]]:
    """Build 3 deterministic, validated comprehension questions (2 literal + 1 inference) for a corpus tale."""
    if c.get("preguntes"):
        return copy.deepcopy(c["preguntes"])

    cid = c["id"]
    titol = c["titol"]
    qs: list[dict[str, Any]] = []

    # Question 1 (literal): setting or character detected in the tale.
    lloc = c.get("lloc_principal")
    pers = c.get("personatges_detectats") or []
    if lloc and lloc in _LLOC_NOMS:
        altres = [v for k, v in _LLOC_NOMS.items() if k != lloc]
        off = int(hashlib.sha256((cid + ":lloc").encode()).hexdigest()[:4], 16) % max(1, len(altres) - 1)
        opts, idx = _baralla_opcio(cid + ":q1", _LLOC_NOMS[lloc], [altres[off], altres[(off + 3) % len(altres)]])
        qs.append({"tipus": "literal", "pregunta": f"On passa una part important del conte «{titol}»?", "opcions": opts, "correcta": idx})
    elif pers and pers[0] in _PERS_NOMS:
        p0 = pers[0]
        altres = [v for k, v in _PERS_NOMS.items() if k not in pers]
        off = int(hashlib.sha256((cid + ":pers").encode()).hexdigest()[:4], 16) % max(1, len(altres) - 1)
        opts, idx = _baralla_opcio(cid + ":q1", _PERS_NOMS[p0], [altres[off], altres[(off + 2) % len(altres)]])
        qs.append({"tipus": "literal", "pregunta": f"Quin d'aquests personatges apareix a «{titol}»?", "opcions": opts, "correcta": idx})
    else:
        tip = c.get("tipus", "conte_modern")
        altres = [v for k, v in _TIPUS_OPCIO.items() if k != tip]
        off = int(hashlib.sha256((cid + ":tip").encode()).hexdigest()[:4], 16) % max(1, len(altres) - 1)
        opts, idx = _baralla_opcio(cid + ":q1", _TIPUS_OPCIO.get(tip, "Un conte infantil"), [altres[off], altres[(off + 2) % len(altres)]])
        qs.append({"tipus": "literal", "pregunta": f"Quin tipus d'història és «{titol}»?", "opcions": opts, "correcta": idx})

    # Question 2 (literal): character if Q1 was place, else opening/title detail.
    if lloc and pers and pers[0] in _PERS_NOMS:
        p0 = pers[0]
        altres = [v for k, v in _PERS_NOMS.items() if k not in pers]
        off = int(hashlib.sha256((cid + ":p2").encode()).hexdigest()[:4], 16) % max(1, len(altres) - 1)
        opts, idx = _baralla_opcio(cid + ":q2", _PERS_NOMS[p0], [altres[off], altres[(off + 3) % len(altres)]])
        qs.append({"tipus": "literal", "pregunta": f"Quin d'aquests personatges surt al conte «{titol}»?", "opcions": opts, "correcta": idx})
    else:
        frases = c.get("frases") or []
        primera = (frases[0]["text"] if frases else c.get("resum", titol)).strip()
        if len(primera) > 95:
            primera = primera[:92].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
        distractors_pool = [
            "Un coet viatja fins a un planeta de xocolata.",
            "Tres pirates busquen un tresor al fons d'un volcà.",
            "Un robot aprèn a fer pastissos a la lluna.",
            "Una balena blava aprèn a tocar el violí al desert.",
        ]
        off = int(hashlib.sha256((cid + ":s2").encode()).hexdigest()[:4], 16) % len(distractors_pool)
        opts, idx = _baralla_opcio(cid + ":q2", primera, [distractors_pool[off], distractors_pool[(off + 1) % len(distractors_pool)]])
        qs.append({"tipus": "literal", "pregunta": f"Quina d'aquestes frases passa a «{titol}»?", "opcions": opts, "correcta": idx})

    # Question 3 (inference): main theme / genre of the tale.
    gen = c.get("genere", "quotidia")
    generes_set = set(c.get("generes") or [gen])
    altres_g = [v for k, v in _GENERE_OPCIO.items() if k not in generes_set]
    off = int(hashlib.sha256((cid + ":gen").encode()).hexdigest()[:4], 16) % max(1, len(altres_g) - 1)
    opts, idx = _baralla_opcio(cid + ":q3", _GENERE_OPCIO.get(gen, "D'una història infantil"), [altres_g[off], altres_g[(off + 2) % len(altres_g)]])
    qs.append({"tipus": "inferencia", "pregunta": f"De què tracta sobretot «{titol}»?", "opcions": opts, "correcta": idx})

    return qs


def glossari_de(c: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Build a fallback multilingual glossary matching words that actually appear in the tale."""
    if c.get("glossari"):
        return copy.deepcopy(c["glossari"])
    text = " ".join(f["text"] for f in (c.get("frases") or [])) or " ".join(c.get("paragrafs") or [])
    presents = set(tokens(text))
    out = {w: tr for w, tr in _GLOSSARI_BASE.items() if w in presents}
    if not out:
        out["conte"] = _GLOSSARI_BASE["conte"]
    return out


@lru_cache(maxsize=1)
def _dades() -> dict[str, Any]:
    if not CORPUS_PATH.is_file():
        return copy.deepcopy(EMPTY_CORPUS)
    raw = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    for c in raw.get("contes", []):
        text_parts = [f.get("text", "") for f in c.get("frases", [])] or c.get("paragrafs", [])
        blob = " ".join([
            c.get("titol", ""),
            c.get("autor", ""),
            c.get("resum", ""),
            " ".join(c.get("etiquetes", [])),
            " ".join(c.get("personatges_detectats", [])),
            " ".join(text_parts),
        ])
        c["_cerca"] = normalitza(blob)
        c["_titol_norm"] = normalitza(c.get("titol", ""))
    return raw


@lru_cache(maxsize=1)
def _per_id() -> dict[str, dict[str, Any]]:
    return {c["id"]: c for c in _dades().get("contes", [])}


def catalegs() -> dict[str, dict[str, str]]:
    return copy.deepcopy(_dades().get("catalegs", {}))


def _resum_public(c: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in c.items() if k not in _HEAVY_FIELDS and not k.startswith("_")}


def _hidrata_detall(c: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy with Saltacontes-ready sentences, hydrated pages, scenes, questions and glossary."""
    out = copy.deepcopy({k: v for k, v in c.items() if not k.startswith("_")})
    raw_frases = out.get("frases") or [{"text": p} for p in out.get("paragrafs", [])]
    frases_hid: list[dict[str, Any]] = []
    ant_f = None
    for f in raw_frases:
        txt = f["text"]
        esc = f.get("escena")
        if esc is None:
            esc, _ = escena_de(txt, ant_f)
        esc = enriqueix(esc, txt, ant_f, conte=True)  # stickers, sizes, sky… as in Escriure (#153)
        ant_f = continua(ant_f, esc)
        frases_hid.append({"text": txt, "escena": esc})

    grups = out.get("pagines") or [{"frases": [i]} for i in range(len(frases_hid))]
    pagines_hid: list[dict[str, Any]] = []
    ant_p = None
    for g in grups:
        idxs = g["frases"]
        text = " ".join(frases_hid[i]["text"] for i in idxs if 0 <= i < len(frases_hid))
        if len(idxs) == 1 and 0 <= idxs[0] < len(frases_hid):
            escena = frases_hid[idxs[0]]["escena"]
        else:
            escena, _ = escena_de(text, ant_p)
            escena = enriqueix(escena, text, ant_p, conte=True)
        ant_p = continua(ant_p, escena)
        pagines_hid.append({"frases": idxs, "text": text, "escena": escena})

    out["frases"] = frases_hid
    out["pagines"] = pagines_hid
    out["preguntes"] = preguntes_de(out)
    out["glossari"] = glossari_de(out)
    return out


def _comptadors(contes: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    tipus: dict[str, int] = {}
    generes: dict[str, int] = {}
    epoques: dict[str, int] = {}
    fonts: dict[str, int] = {}
    nivells: dict[str, int] = {}
    edats: dict[str, int] = {str(a): 0 for a in range(3, 9)}

    for c in contes:
        t = c.get("tipus", "")
        if t:
            tipus[t] = tipus.get(t, 0) + 1
        for g in c.get("generes", []):
            generes[g] = generes.get(g, 0) + 1
        e = c.get("epoca", "")
        if e:
            epoques[e] = epoques.get(e, 0) + 1
        f = c.get("font_id", "")
        if f:
            fonts[f] = fonts.get(f, 0) + 1
        nv = c.get("nivell")
        if nv is not None:
            k = str(nv)
            nivells[k] = nivells.get(k, 0) + 1
        lo, hi = c.get("edat_min", 3), c.get("edat_max", 8)
        for a in range(3, 9):
            if lo <= a <= hi:
                edats[str(a)] += 1

    return {"tipus": tipus, "generes": generes, "epoques": epoques, "fonts": fonts, "nivells": nivells, "edats": edats}


def cerca(
    *,
    q: str = "",
    edat: Optional[int] = None,
    edat_min: Optional[int] = None,
    edat_max: Optional[int] = None,
    nivell: Optional[int] = None,
    tipus: str = "",
    genere: str = "",
    epoca: str = "",
    font: str = "",
    ordena: str = "edat",
) -> dict[str, Any]:
    """Filter and sort the pinned corpus, returning metadata, facet counts and tale cards."""
    data = _dades()
    tots = data.get("contes", [])
    q_norm = normalitza(q)
    termes = [t for t in q_norm.split() if t]

    filtrats: list[dict[str, Any]] = []
    for c in tots:
        if edat is not None and not (c["edat_min"] <= edat <= c["edat_max"]):
            continue
        if edat_min is not None and c["edat_max"] < edat_min:
            continue
        if edat_max is not None and c["edat_min"] > edat_max:
            continue
        if nivell is not None and c.get("nivell") != nivell:
            continue
        if tipus and c.get("tipus") != tipus:
            continue
        if genere and genere not in c.get("generes", ()):
            continue
        if epoca and c.get("epoca") != epoca:
            continue
        if font and c.get("font_id") != font:
            continue
        if termes and not all(term in c["_cerca"] for term in termes):
            continue
        filtrats.append(c)

    if ordena == "titol":
        filtrats.sort(key=lambda c: c["_titol_norm"])
    elif ordena == "curts":
        filtrats.sort(key=lambda c: (c.get("paraules", 0), c["_titol_norm"]))
    elif ordena == "llargs":
        filtrats.sort(key=lambda c: (-c.get("paraules", 0), c["_titol_norm"]))
    elif ordena == "epoca":
        filtrats.sort(key=lambda c: (ERA_ORDER.get(c.get("epoca", ""), 99), c["_titol_norm"]))
    else:
        filtrats.sort(key=lambda c: (c.get("edat_min", 3), c.get("edat_max", 8), c["_titol_norm"]))

    return {
        "generat_a": data.get("generat_a", ""),
        "total": len(tots),
        "filtrats": len(filtrats),
        "edats": data.get("edats", [3, 4, 5, 6, 7, 8]),
        "catalegs": copy.deepcopy(data.get("catalegs", {})),
        "fonts": copy.deepcopy(data.get("fonts", [])),
        "faceta": _comptadors(filtrats),
        "contes": [_resum_public(c) for c in filtrats],
    }


def tots_resum() -> list[dict[str, Any]]:
    """Lightweight metadata cards for every tale in the scraped corpus."""
    return [_resum_public(c) for c in _dades().get("contes", [])]


def conte(id_: str) -> Optional[dict[str, Any]]:
    """Return a single full Saltacontes-ready tale (hydrated pages, scenes, questions, glossary), or None."""
    c = _hidrata(id_)
    return copy.deepcopy(c) if c else None


@lru_cache(maxsize=256)
def _hidrata(id_: str) -> Optional[dict[str, Any]]:
    """A tale is hydrated once (scenes are code over pinned text); callers get a copy."""
    c = _per_id().get(id_)
    return _hidrata_detall(c) if c else None
