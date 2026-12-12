"""The full scene of a sentence (#153): what the rules or the model found, plus what Escriure first learnt to draw —
things beyond the catalogue as stickers (`dibuixos.extres`), stickers that act or are targets (`dibuixos.lliga`), and
size, colour, number, negation, time and weather (`atributs`). Shared by Escriure and every tale in Llegir, so a
sentence animates the same wherever a child meets it. Code only: nothing the sentence does not say is added."""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

from .atributs import atributs
from .cataleg import formes
from .dibuixos import extres, id_extra, lliga
from .escena import regles
from .text import normalitza


MAX_EXTRES_CONTE = 3  # a tale's page stays readable: the catalogue characters first, a few things around them

# Words that must never become stickers in scenes: numbers/ordinals, function words, time/season words,
# adjectives/verbs colliding with CLDR keywords, abstract nouns, and misleading Catalan CLDR homographs (#315).
NO_STICKER = {
    # Numbers, ordinals, function words, time units and seasons
    "dos", "dues", "tres", "quatre", "cinc", "sis", "set", "vuit", "nou", "deu", "onze", "dotze",
    "primer", "primera", "primers", "primeres", "segon", "segona", "segons", "tercer", "tercera", "tercers", "terceres",
    "quart", "quarta", "quarts", "quartes",
    "unic", "unica", "unics", "uniques", "seguent", "seguents", "anterior", "anteriors",
    "aixo", "allo", "prou", "potser", "tothom", "gracies", "hola", "bondia", "malasort", "sos", "fet", "fets",
    "hora", "hores", "minut", "minuts", "mesos", "estiu", "hivern", "primavera", "tardor", "estacio", "estacions",
    "futur", "passat", "present", "crepuscle", "alba",
    # Adjectives and verbs colliding with CLDR emoji keywords
    "millor", "millors", "pitjor", "pitjors", "estrany", "estranya", "estranys", "estranyes",
    "terrible", "terribles", "horrible", "horribles", "antic", "antiga", "antics", "antigues",
    "dur", "dura", "durs", "dures", "magic", "magica", "magics", "magiques",
    "solitari", "solitaria", "noble", "nobles", "fosc", "fosca", "foscs", "fosques",
    "rodo", "rodona", "brillant", "brillants", "ple", "plena", "plens", "plenes",
    "net", "neta", "nets", "netes", "mitja", "mitjana", "insegur", "insegura", "invisible", "invisibles",
    "jove", "joves", "vol", "vols", "aixecas",
    "perillos", "perillosa", "perillosos", "perilloses", "obert", "oberta", "oberts", "obertes",
    "proper", "propera", "propers", "properes", "alt", "alta", "alts", "altes",
    "delicios", "deliciosa", "rapid", "rapida", "rapids", "rapides", "ric", "rica", "rics", "riques",
    "serios", "seriosa", "dolc", "dolca", "cert", "certa", "nous", "nova", "noves", "roig", "roja",
    "enamorat", "enamorada", "enamorats", "enamorades", "pelut", "peluda",
    # Abstract nouns and non-drawable concepts
    "vida", "vides", "amor", "silenci", "silencis", "secret", "secrets", "magia", "aventura", "aventures",
    "idea", "idees", "punt", "punts", "natura", "conte", "contes", "felicitat", "somni", "somnis",
    "illusio", "calma", "problema", "problemes", "amistat", "sort", "paciencia", "lluita", "promesa", "promeses",
    "desig", "desigs", "desitjos", "admiracio", "gratitud", "entusiasme", "respecte", "ordres", "ordre",
    "preocupacio", "perseveranca", "furia", "simbol", "missatge", "missatges", "xiuxiueig", "rialla", "rialles",
    "ferida", "victoria", "premi", "meta", "perill", "perills", "descans", "celebracio", "orgull",
    "justicia", "llibertat", "seguretat", "pau", "nom", "noms", "paraula", "paraules", "lletra", "lletres",
    "identitat", "marca", "marques", "pausa", "prova", "proves", "recerca", "feina", "negoci",
    "velocitat", "entrenament", "entrenaments", "arribada", "sortida", "entrada", "afores", "interior", "centre", "paisatge",
    "nord", "sud", "est", "oest", "espai", "matematiques", "gust", "olor", "vista", "batec", "pes",
    "color", "colors", "ritme", "cursa", "ball", "salt", "salts", "mirada", "reflex", "ombra", "ombres",
    "silueta", "sons", "so", "persona", "persones", "personatge", "personatges", "parella", "equip",
    "milloramic", "peto", "abracada", "llagrimes", "festa", "festes", "festival", "joc", "jocs",
    "diners", "dinar", "esmorzar", "sopar", "menjar", "aliments",
    "salut", "fortuna", "saviesa", "coneixements", "veritat", "talent", "direccio", "esclat",
    "renaixement", "transformacio", "vergonya", "naixement", "naixements", "urgencia", "accident", "accidents",
    "canvi", "resposta", "igualtat", "informacio", "fantasia", "esport", "brillantor",
    "dret", "drets", "dreta", "senyal", "senyals", "repartiment", "recollida", "llancament",
    "terra", "reflexos", "passeig", "cerimonia", "decoracio", "encantament", "construccio",
    "art", "noticies", "casaments", "obertura", "espiral", "espurna", "transport",
    "depredadors", "criatura", "pet", "medicina", "brossa",
    # Detached body parts / facial hair
    "barba", "bigotis", "trenes", "ullal",
    # Catalan CLDR homographs and off-tone icon mappings (mare→🤶, pare→🎅, flors→🎴, plaça→🧫, taula→🏄, plat→🛸…)
    "mare", "pare", "pares", "fill", "fills", "filles", "flors", "jardi", "placa", "taula", "coses", "granja", "cara", "aire", "aires",
    "ossos", "mercat", "mercats", "marc", "pell", "coll", "plat", "plats", "fum", "banda", "golfes",
    "botes", "bot", "avis", "palla", "tros", "boto", "botons", "parada", "rodes", "flames", "roses", "fades",
    "monitor", "monitores", "full", "banc", "pols", "taques", "bala", "bola", "boles", "pic", "francesos", "llet", "cuina",
    "forn", "mel", "nadal", "petals", "sant", "cercle", "puntes", "japo", "sales",
    "mars", "ocea", "coca", "portador", "portadors", "floretes", "conilleta", "costes", "partits", "partida",
    "obra", "cresta", "para", "boletes", "ratlla", "corrents", "guia", "barres", "barra", "maquina",
    "mofeta", "gel", "vel", "sirena", "arc", "focs", "gralles", "gols",
    "pinya", "cabina", "blocs", "airefresc", "tinta", "duesnoies", "embolcalls",
    "comerciant", "comerciants", "uniforme", "moble", "mobles", "vidre", "vidres", "sucre", "india",
    "mon",  # «el món» is an idea, not a map (#373)
}

# CLDR picks a near-miss emoji for a few concrete words (rei→🤴 prince, reina→👸 princess, sabates→👢 boots,
# formatge→🍕 pizza, blat→🍞 bread…): swap them for the faithful one so the sticker never contradicts the text (#373, #394).
EMOJI_CORREGIT = {
    "rei": "👑",
    "reis": "👑",
    "reina": "👑",
    "reines": "👑",
    "monarca": "👑",
    "sabata": "👞",
    "sabates": "👞",
    "formatge": "🧀",
    "guant": "🧤",
    "cotxes": "🚗",
    "camiodebombers": "🚒",
    "pantalons": "👖",
    "blat": "🌾",
    "metge": "🧑‍⚕️",
    "metges": "🧑‍⚕️",
    "ballarina": "💃",
    "fonts": "⛲",
}

# Proper names that collide with concrete CLDR nouns when capitalised («L'Ona» ≠ wave, «L'Estel» ≠ kite, «El Ram» ≠ bouquet).
_NOMS_PROPIS_HOMOGRAFS = {"ona", "estel", "ram"}


def _emoji_no_concret(emoji: str) -> bool:
    """True for Unicode emoji blocks that represent faces, gestures, hearts, detached body parts,
    UI/media/arrow/zodiac/badge symbols, clocks or medals rather than concrete storybook objects (#315)."""
    cp = ord(emoji[0])
    return (
        0x1F600 <= cp <= 0x1F64F  # smileys, emotion faces, cat faces, person gestures
        or 0x1F910 <= cp <= 0x1F92F  # supplemental faces
        or 0x1F970 <= cp <= 0x1F97A  # supplemental emotion faces
        or 0x1FAE0 <= cp <= 0x1FAE9  # melting/saluting/peeking/dotted faces
        or cp in (0x2764, 0x2665, 0x1F5A4, 0x1F90D, 0x1F90E)  # hearts
        or 0x1F493 <= cp <= 0x1F49F  # heart variants
        or 0x1FA75 <= cp <= 0x1FA77  # coloured hearts
        or 0x1F440 <= cp <= 0x1F450  # detached body parts & hand gestures
        or cp in (0x1F4AA, 0x261D, 0x1F485)
        or 0x270A <= cp <= 0x270D  # hand gestures
        or 0x1F590 <= cp <= 0x1F596  # hand gestures
        or 0x1F90C <= cp <= 0x1F90F  # pinched/pinching hand
        or 0x1F918 <= cp <= 0x1F91F  # hand signs
        or 0x1F9B0 <= cp <= 0x1F9B9  # hair, bone, leg, foot, tooth
        or cp == 0x1F9E0  # anatomical brain
        or 0x1FAC0 <= cp <= 0x1FAC2  # anatomical heart, lungs, hugging
        or 0x1FAF0 <= cp <= 0x1FAF8  # hand gestures
        or cp in (0x1F481, 0x1F932, 0x1F933, 0x1F937, 0x1F938, 0x1F93C)  # tipping hand, palms up, selfie, shrug, cartwheel, wrestling
        or 0x2190 <= cp <= 0x21FF  # arrows
        or 0x23E9 <= cp <= 0x23FA  # media controls
        or cp in (0x25B6, 0x25C0, 0x25CF, 0x262E, 0x262F, 0x26A0, 0x26D3,
                  0x2705, 0x2714, 0x2716, 0x271D, 0x274C, 0x274E, 0x2795, 0x2796, 0x2797,
                  0x2934, 0x2935, 0x2B05, 0x2B06, 0x2B07, 0x1F7F0)
        or 0x2648 <= cp <= 0x2653  # zodiac signs
        or 0x1F170 <= cp <= 0x1F19A  # enclosed alphanumerics (🅿, Ⓜ, 🆘, 🆖, 🆔)
        or 0x1F500 <= cp <= 0x1F50E  # shuffle/repeat/magnifying glass
        or 0x1F516 <= cp <= 0x1F524  # bookmark, directional labels, input symbols (🔢, 🔠-🔤)
        or 0x1F550 <= cp <= 0x1F567  # clock faces
        or 0x1F6B9 <= cp <= 0x1F6BE  # restroom / WC signs
        or 0x1F6C2 <= cp <= 0x1F6C5  # passport / customs / baggage claim signs
        or 0x1F7E0 <= cp <= 0x1F7EB  # plain colour circles/squares
        or 0x1F947 <= cp <= 0x1F949  # medals
        or cp in (0x1F464, 0x1F465, 0x1F4A0, 0x1F4A4, 0x1F4AC, 0x1F4AD, 0x1F4AF, 0x1F4B1,
                  0x1F4B9, 0x1F4CD, 0x1F4DB, 0x1F4E4, 0x1F4E5, 0x1F4F6, 0x1F530, 0x1F549, 0x1F9FE)
    )


def _sticker_fidel(x: dict) -> bool:
    """Keep only concrete, faithful stickers: drop abstract/homograph words and non-concrete emoji symbols."""
    paraula = x.get("paraula", "")
    w = normalitza(paraula)
    if w in NO_STICKER:
        return False
    if w in _NOMS_PROPIS_HOMOGRAFS and paraula and paraula[0].isupper():
        return False
    if w == "llac" and "ç" not in paraula.lower():
        return False  # «el llac» (lake) must not match CLDR «llaç» (🎀 ribbon)
    emoji = x.get("emoji")
    if emoji and _emoji_no_concret(emoji):
        return False
    return True


@lru_cache(maxsize=1)
def _formes_personatge() -> dict[str, str]:
    """Normalised one-word form -> character id (built once: the catalogue has thousands of forms)."""
    return {k[0]: c[1] for k, cs in formes().items() if len(k) == 1 for c in cs if c[0] == "personatges"}


def enriqueix(e: Optional[dict], frase: str, anterior: Optional[dict], conte: bool = False) -> Optional[dict]:
    """`e` (a catalogue scene or None) with stickers, sticker actions and attributes; None if nothing is drawable.

    `conte=True` (a tale in Llegir, written by adults, longer sentences): only things with a picture (no word signs:
    those are for the child's own words in Escriure) and at most MAX_EXTRES_CONTE of them."""
    e = amb_extres(e, frase, anterior, nomes_emoji=conte)
    if conte and e and e.get("extres"):
        ex = [x for x in e["extres"] if x["emoji"]][:MAX_EXTRES_CONTE]
        e = {**e, "extres": ex} if ex else {k: v for k, v in e.items() if k != "extres"}
    e = sense_extres_orfes(atributs(frase, e or buida(frase)))
    if e and not (e["lloc"] or e["personatges"] or e.get("extres") or e.get("ambient")):
        return None  # nothing to draw («I llavors...»)
    return e


def buida(frase: str) -> dict:
    """A scene with nothing yet: what the sentence says about the sky («Era de nit.») may still fill it."""
    return {"text": frase[:300], "lloc": None, "personatges": [], "accions": []}


def sense_extres_orfes(e: Optional[dict]) -> Optional[dict]:
    """Drop actions whose `extra:` subject or target has no sticker in the scene (a model naming a word the sticker
    finder did not take as a thing)."""
    if not e:
        return e
    hi_son = {id_extra(x) for x in e.get("extres") or []}
    ok = lambda x: not (isinstance(x, str) and x.startswith("extra:")) or x in hi_son
    accions = [a if ok(a["desti"]) else {**a, "desti": None, "relacio": None} for a in e["accions"] if ok(a["qui"])]
    return {**e, "accions": accions}


def amb_extres(e: Optional[dict], frase: str, anterior: Optional[dict], nomes_emoji: bool = False) -> Optional[dict]:
    """Add what the sentence names beyond the catalogue (`domain.dibuixos.extres`): worn, held or on its own.
    A sentence with only such things still gets a scene; a worn thing's implicit wearer comes from the previous
    scene («Portava un barret.»)."""
    _, no = regles(frase)
    if not no:
        return e
    pers = [p["id"] for p in (e or {}).get("personatges", [])] or [p["id"] for p in (anterior or {}).get("personatges", [])]
    formes_pers = _formes_personatge()
    ex = [x for x in extres(frase, no, pers, formes_pers, nomes_emoji=nomes_emoji) if _sticker_fidel(x)]
    ex = [{**x, "emoji": EMOJI_CORREGIT[normalitza(x["paraula"])]} if x.get("emoji") and normalitza(x["paraula"]) in EMOJI_CORREGIT else x
          for x in ex]
    if not ex:
        return e
    e = dict(e) if e else {"text": frase[:300], "lloc": None, "personatges": [], "accions": []}
    ids = [p["id"] for p in e["personatges"]]
    for x in ex:
        if x["qui"] and x["qui"] not in ids:
            e["personatges"] = [*e["personatges"], {"id": x["qui"], "emocio": None}]
            ids.append(x["qui"])
    e["extres"] = ex
    return lliga(frase, e)
