"""Draw words the scene catalogue does not know: «La nena que portava barret», «Un unicorn salta al bosc».

A scene's `extres` (contracts/escena.md) are things the sentence names that are not catalogue characters or places:
an emoji sticker when Unicode has one with that Catalan name (`data/emoji_ca.json`, built by `scripts/emoji_ca.py`
from CLDR), else a sign with the word that the stage can swap for a sticker drawn by the model (`neteja_svg` keeps
only plain shapes). Code decides what is drawn and where; nothing the sentence does not say is added.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from typing import Optional

from ..core.config import DATA_DIR
from .text import normalitza, parells, tokens

MAX_EXTRES = 4
# A noun is a word after one of these (or two words after, over an adjective: «un gran barret»).
DETERMINANTS = {
    "el", "la", "l", "els", "les", "un", "una", "uns", "unes", "al", "als", "del", "dels", "pel", "pels",
    "seu", "seva", "seus", "seves", "meu", "meva", "teu", "teva", "aquest", "aquesta", "aquell", "aquella",
    "dos", "dues", "tres", "quatre", "cinc", "molts", "moltes", "alguns", "algunes", "cada", "quin", "quina",
}
# Wearing or holding: the thing goes on the character («portava barret», «duia una espasa», «amb un paraigua»).
POSSESSIO = {
    "porta", "portava", "porten", "portaven", "portar", "duu", "du", "duia", "duen", "duien", "dur",
    "te", "tenia", "tenen", "tenien", "tenir", "amb", "agafa", "agafava", "agafen", "agafaven",
    "sosté", "soste", "sostenia", "posa", "posava", "posat", "posada",
}
# Words that read as nouns after a determiner but are not things to draw (adjectives, «tenia por/gana/son»…).
# Also skipped over as pre-nominal adjectives («un gran barret»).
NO_DIBUIX = {
    "gran", "grans", "petit", "petita", "petits", "petites", "vell", "vella", "nou", "nova", "bonic", "bonica",
    "lleig", "lletja", "alt", "alta", "baix", "baixa", "gros", "grossa", "fort", "forta", "rapid", "lent", "lenta",
    "felic", "trist", "content", "desolat", "desolada", "altre", "altra", "altres", "mateix", "mateixa", "primer", "primera", "ultim",
    "por", "gana", "ganes", "son", "fred", "calor", "set", "rao", "temps", "anys", "any", "vegada", "cop", "mica",
    "vermell", "vermella", "blau", "blava", "verd", "verda", "groc", "groga", "negre", "negra", "blanc", "blanca",
    "rosa", "lila", "taronja", "marro", "gris", "dia", "nit", "matí", "mati", "tarda", "moment", "res", "algu",
}
# Abstract nouns, generic categories, detached body parts and CLDR Catalan homographs that must never become stickers
# (kept separate from NO_DIBUIX so they are not skipped over as adjectives before another word: «un cor generós»).
NO_EXTRA = {
    # Abstract / feelings / generic nouns
    "dolor", "cor", "serenitat", "viatge", "viatges", "emocio", "emocions", "bellesa", "lloc", "llocs",
    "gir", "girs", "simpatia", "curiositat", "confianca", "duresa", "autenticitat", "historia", "histories",
    "rumor", "rumors", "defecte", "estat", "manera", "pressa", "cura", "soroll",
    "animal", "animals", "amic", "amics", "amiga", "amigues", "viatger", "viatgers", "visitant", "visitants",
    # Body parts (already part of the characters on stage; CLDR often maps them to odd icons: cos→👃, cua→🦚, ales→🧚)
    "cos", "cua", "ala", "ales", "cabell", "cabells", "ull", "ulls", "pota", "potes", "nas", "cama", "cames",
    # CLDR Catalan homographs / off-tone icons (aigua→🚰, sorra→⌛, pati→🛼, saló→💇‍♂️, pedra→🥌, branca→🪹)
    "aigua", "sorra", "pati", "salo", "pedra", "pedres", "branca", "branques",
}
NEGACIO_POSS = {"no", "mai", "cap", "sense"}
# Hurting words: in a sentence with one of them no weapon is drawn (12 Dec audit: «el llop mata la nena amb un
# ganivet» put a knife in the girl's scene). A knight's sword in a sentence without them is still drawn.
VIOLENCIA = {
    "mata", "maten", "matava", "mataven", "matar", "mato", "mati", "matat", "matada", "mort", "morta", "assassina",
    "assassinar", "assassinava", "apunyala", "apunyalar", "apunyalava", "dispara", "disparar", "disparava", "fereix",
    "ferir", "feria", "ferit", "ferida", "degolla", "degollar", "sang", "sagnava", "sagna",
}
ARMES = set("🗡⚔🔪🔫💣🪓🏹🩸🧨🪚")
# Where a worn or held thing sits on its character.
CAP = set("👒🎩🧢👑⛑🎓👓🕶🥽🎀🪖💍🦻")
COS = set("🧥👗👔👕🦺🥻👘🧣🎽🩳👖🧤🎒👜👛💼📿")


def violentes(frase: str) -> set[str]:
    """In a sentence that hurts someone: the hurting words and the weapons (normalised), never drawn or suggested."""
    toks = tokens(frase)
    if not VIOLENCIA & set(toks):
        return set()
    idx = emojis()
    return (VIOLENCIA & set(toks)) | {t for t in toks if any(idx.get(c, "").replace("\ufe0f", "")[:1] in ARMES
                                                             for c in _singulars(t))}


@lru_cache(maxsize=1)
def emojis() -> dict[str, str]:
    """Normalised Catalan word or name -> emoji (pinned, see scripts/emoji_ca.py)."""
    return json.loads((DATA_DIR / "emoji_ca.json").read_text(encoding="utf-8"))


def _singulars(w: str) -> list[str]:
    out = [w]
    if w.endswith("es") and len(w) > 4:
        out += [w[:-2], w[:-1]]
    if w.endswith("os") and len(w) > 4:
        out.append(w[:-2])
    if w.endswith("s") and len(w) > 3:
        out.append(w[:-1])
    return out


def emoji_de(toks: list[str], i: int) -> tuple[Optional[str], int]:
    """The emoji named at word i (longest name first: «vareta màgica», «barret de copa») and how many words."""
    idx = emojis()
    for n in (3, 2, 1):
        if i + n > len(toks):
            continue
        frase = " ".join(toks[i:i + n])
        for cand in (_singulars(frase) if n == 1 else [frase]):
            if cand in idx:
                return idx[cand], n
    return None, 1


def no_dibuixable(paraula: str) -> bool:
    """A word that is never a thing to draw (wearing verbs, adjectives, «tenia por»): not worth reporting."""
    w = normalitza(paraula)
    return w in POSSESSIO or w in NO_DIBUIX


def _on(emoji: Optional[str]) -> str:
    e = (emoji or "").replace("️", "")
    return "cap" if e and e[0] in CAP else "cos" if e and e[0] in COS else "ma"


def _possessio_negada(toks: list[str], i: int) -> bool:
    """True when the word at `i` is introduced by a negated possession («no tenia amics», «sense barret»)."""
    if i > 0 and toks[i - 1] == "sense":
        return True
    if i > 1 and toks[i - 2] == "sense" and toks[i - 1] in DETERMINANTS:
        return True
    for j in range(max(0, i - 3), i):
        if toks[j] in POSSESSIO and j > 0 and toks[j - 1] in NEGACIO_POSS:
            return True
    return False


def extres(frase: str, desconegudes: list[str], personatges: list[str], formes_personatge: dict[str, str],
           nomes_emoji: bool = False) -> list[dict]:
    """Things a sentence names that the catalogue does not: `{"paraula", "emoji" or None, "qui" or None, "on"}`.

    `desconegudes` are the sentence's unknown words (as written, from the rule parser), `personatges` the scene's
    characters in order, `formes_personatge` normalised word form -> character id (to find who wears it).
    Only a word that reads as a noun (after a determiner or a wearing verb) is drawn; `on` is "cap", "cos", "ma"
    for a worn or held thing, "terra" for a thing or creature on its own. When `nomes_emoji=True` (tales), words
    without an emoji are skipped before applying `MAX_EXTRES` so they do not crowd out real stickers."""
    ps = parells(frase)
    toks = [n for n, _ in ps]
    no = {normalitza(w) for w in desconegudes}
    out: list[dict] = []
    vistes: set[str] = set()
    portador, fi_anterior = None, -1  # «tenia un paraigua i una pilota»: the second is hers too
    violenta = bool(VIOLENCIA & set(toks))
    i = 0
    while i < len(toks) and len(out) < MAX_EXTRES:
        w = toks[i]
        abans = toks[max(0, i - 2):i]
        es_nom = bool(abans) and (abans[-1] in DETERMINANTS | POSSESSIO
                                  or (len(abans) == 2 and abans[0] in DETERMINANTS and abans[1] in NO_DIBUIX))
        if w not in no or w in NO_DIBUIX or w in NO_EXTRA or w in POSSESSIO or not es_nom or _possessio_negada(toks, i):
            i += 1
            continue
        emoji, n = emoji_de(toks, i)
        if violenta and emoji and emoji.replace("\ufe0f", "")[:1] in ARMES:
            i += n
            continue
        if nomes_emoji and not emoji:
            i += n
            continue
        paraula = " ".join(p for _, p in ps[i:i + n])
        clau = " ".join(toks[i:i + n])
        if clau in vistes:
            i += n
            continue
        vistes.add(clau)
        # wearing or holding: a possession word just before (over a determiner/adjective) and a character before it
        posse = any(t in POSSESSIO for t in toks[max(0, i - 3):i])
        lligat = portador and fi_anterior >= 0 and all(t in {"i"} | DETERMINANTS | NO_DIBUIX for t in toks[fi_anterior:i])
        qui = portador if lligat and not posse else None
        if posse:
            for t in reversed(toks[:i]):
                if t in formes_personatge and formes_personatge[t] in personatges:
                    qui = formes_personatge[t]
                    break
            qui = qui or (personatges[0] if personatges else None)
        out.append({"paraula": paraula[:40], "emoji": emoji, "qui": qui, "on": _on(emoji) if qui else "terra"})
        portador, fi_anterior = qui, i + n
        i += n
    return out


# ── drawings by the model: keep only plain shapes ────────────────────────────────────────────────────────────
ETIQUETES = {"g", "path", "circle", "ellipse", "rect", "polygon", "polyline", "line"}
ATRIBUTS = {
    "d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "points", "transform",
    "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "opacity", "fill-opacity", "stroke-opacity",
}
_VALOR = re.compile(r"^[#a-zA-Z0-9 .,\-()%]*$")  # numbers, colours, path commands, transforms; never url(…) or quotes
MAX_SVG = 12000
MAX_ELEMENTS = 160


def neteja_svg(text: Optional[str]) -> Optional[str]:
    """The model's SVG reduced to plain shapes (viewBox 0 0 100 100), as an SVG fragment; None if nothing usable."""
    if not text:
        return None
    m = re.search(r"<svg[\s\S]*?</svg>", text)
    if not m or len(m.group(0)) > MAX_SVG:
        return None
    try:
        arrel = ET.fromstring(m.group(0))
    except ET.ParseError:
        return None
    n = 0

    def neta(el: ET.Element) -> Optional[str]:
        nonlocal n
        tag = el.tag.split("}")[-1]
        if tag not in ETIQUETES or n >= MAX_ELEMENTS:
            return None
        n += 1
        attrs = []
        for k, v in el.attrib.items():
            k = k.split("}")[-1]
            if k in ATRIBUTS and _VALOR.match(v) and "url" not in v.lower():
                attrs.append(f'{k}="{v}"')
        fills = "".join(x for x in (neta(c) for c in el) if x)
        return f"<{tag} {' '.join(attrs)}>{fills}</{tag}>" if tag == "g" else f"<{tag} {' '.join(attrs)}/>"

    cos = "".join(x for x in (neta(c) for c in arrel) if x)
    return cos or None


# ── stickers that act and are acted on: «L'avió vola», «El gat va pujar a l'avió» ────────────────────────────
def id_extra(x: dict) -> str:
    """The stage id of a sticker on its own (the frontend uses the same: `extra:` + the word in lower case)."""
    return "extra:" + x["paraula"].lower()


CLITICS = {"l", "el", "la", "lo", "ho"}  # an object pronoun right before the verb


def lliga(frase: str, e: dict) -> dict:
    """Connect a scene's stickers to its verbs: a sticker on its own can be the subject of an action the rules could
    not give a subject («L'avió vola»), or its target («El gat va pujar a l'avió»). What is given away is first held
    by the giver («La nena dona la pilota al gat»). Only what the sentence says; at most MAX_ACCIONS actions."""
    from .cataleg import formes  # local: the catalogue loads data
    from .escena import ARTICLES, HOMOGRAFS, MAX_ACCIONS, MAX_FORMA, NOMS, VERB_SENSE_ARTICLE

    extres_ = e.get("extres") or []
    if not extres_:
        return e
    toks = [n for n, _ in parells(frase)]
    idx = formes()
    items: list[tuple[int, str, object]] = []  # (position, kind, value): kind accio | personatge | extra
    usats: set[int] = set()
    for x in extres_:
        claus = [normalitza(w) for w in x["paraula"].split()]
        for i in range(len(toks)):
            if toks[i:i + len(claus)] == claus and i not in usats:
                items.append((i, "extra", x))
                usats.add(i)
                break
    i = 0
    while i < len(toks):
        if toks[i] in VERB_SENSE_ARTICLE and i > 0 and toks[i - 1] not in ARTICLES:
            items.append((i, "accio", VERB_SENSE_ARTICLE[toks[i]]))
            i += 1
            continue
        for n in range(MAX_FORMA, 0, -1):
            cands = idx.get(tuple(toks[i:i + n])) if i + n <= len(toks) else None
            if cands and n == 1 and i > 0 and toks[i - 1] in ARTICLES and toks[i] in HOMOGRAFS:
                cands = None
            if cands:
                noun = i > 0 and toks[i - 1] in ARTICLES
                tipus, id_ = next((c for c in cands if (c[0] in NOMS) == noun), cands[0])
                if tipus in ("accions", "personatges", "llocs", "relacions"):
                    items.append((i, {"accions": "accio", "personatges": "personatge", "llocs": "lloc", "relacions": "relacio"}[tipus], id_))
                i += n
                break
        else:
            i += 1
    items.sort(key=lambda t: t[0])
    accions = [dict(a) for a in e.get("accions", [])]
    noms = ("personatge", "extra")
    subjecte_ant, objecte_ant = None, None
    for k, (pos, kind, verb) in enumerate(items):
        if kind != "accio":
            continue
        tall = next((j for j in range(k - 1, -1, -1) if items[j][1] == "accio"), -1)
        # the previous verb's object is not this verb's subject («s'enfila a l'arbre i salta»: the cat jumps)
        abans = [it for it in items[tall + 1:k] if it[1] in noms and it is not objecte_ant]
        despres = []
        for it in items[k + 1:]:
            if it[1] == "accio":
                break
            despres.append(it)
        subjecte = abans[-1] if abans else subjecte_ant
        objecte = next((it for it in despres if it[1] in noms), None)
        if not objecte and pos > 0 and toks[pos - 1] in CLITICS:  # «el busca i se'l menja»: «'l» is what came before
            objecte = objecte_ant
        subjecte_ant, objecte_ant = subjecte, objecte
        # a sticker acts only when it stands right before its verb («L'avió vola», «el coet s'enlaira»): in a long
        # sentence a noun far back is rarely the verb's subject
        if subjecte and subjecte[1] == "extra" and subjecte[2]["on"] == "terra" \
                and (not abans or pos - subjecte[0] <= 2):  # an inherited subject («…dorm i salta») still acts
            qui = id_extra(subjecte[2])
            if not any(a["qui"] == qui and a["fa"] == verb for a in accions) and len(accions) < MAX_ACCIONS:
                accions.append({"qui": qui, "fa": verb, "relacio": None, "desti": None})
        elif subjecte and subjecte[1] == "personatge" and not any(a["fa"] == verb for a in accions) \
                and subjecte[2] in [p["id"] for p in e.get("personatges", [])] and len(accions) < MAX_ACCIONS:
            # the rules gave this verb no subject (an unknown word stood before it): its subject is the one we know
            rel = next((it[2] for it in despres if it[1] == "relacio"), None)
            lloc = next((it[2] for it in despres if it[1] in ("lloc", "personatge")), None)
            accions.append({"qui": subjecte[2], "fa": verb, "relacio": rel if lloc else None, "desti": lloc})
        if objecte and objecte[1] == "extra" and objecte[2]["on"] == "terra":
            x = objecte[2]
            mateix = [a for a in accions if a["fa"] == verb]
            if verb == "donar" and subjecte and subjecte[1] == "personatge":
                x["qui"], x["on"] = subjecte[2], "ma"  # the giver holds it first; the engine hands it over
            else:
                for a in mateix:
                    if not a["desti"] and a["qui"] != id_extra(x):
                        a["desti"] = id_extra(x)
    e = dict(e)
    e["accions"] = accions
    return e
