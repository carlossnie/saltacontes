"""Scene scripts: what the 2D engine plays. Shape and rules: contracts/escena.md.

`regles(text)` builds them with no model, word by word against the catalogue; `valida(d)` cleans a model's answer.
Both keep the product promise: the scene shows what the text says, nothing more.
"""

from __future__ import annotations

from typing import Optional

from .cataleg import formes, ids
from .text import frases, normalitza, parells, tokens

MAX_FORMA = 3  # tokens in the longest multi-word form ("per sobre")
MAX_PERSONATGES = 4
MAX_ACCIONS = 4
NOMS = ("personatges", "llocs")  # what an article points to
# Verbs whose next character is their target even without a relation word ("la nena mira el drac").
# Verb forms that are also nouns: after an article they are things to draw («la dona», «la cuina»), not actions.
# (A clitic before a verb, «el drac l'abraça», keeps the verb: only these words switch.)
HOMOGRAFS = {
    "dona", "planta", "pinta", "cuina", "menjar", "sopar", "dinar", "berenar", "esmorzar", "puja", "pujada",
    "baixada", "entrada", "sortida", "tornada", "arribada", "caiguda", "mirada", "crida", "caca", "pesca", "rentada",
    "abracada", "salt", "cant", "ball", "camina", "carta", "toca", "tira", "regal", "joc", "busca", "pensa", "espera",
    "dibuix", "pintura", "lectura", "escrit", "pujat", "plantada", "neda", "volada", "fugida", "regada", "vista",
}
# Short nouns worth drawing (other two-letter words are function words).
CURTES = {"os", "ou"}
# A form that is a verb unless an article comes before it: «el conill seu» (sits) / «el seu barret» (his).
VERB_SENSE_ARTICLE = {"seu": "seure"}
# Movement verbs whose place after the verb is the target even with no relation word: «entra al castell».
AMB_LLOC = {"entrar", "sortir", "pujar", "baixar"}
TRANSITIUS = {"mirar", "abracar", "menjar", "agafar", "donar", "empenyer", "saludar", "buscar", "pujar"}
ARTICLES = {"el", "la", "l", "els", "les", "un", "una", "al", "als", "del", "dels", "pel", "pels", "seu", "seva"}
# Function words never reported as "words I cannot draw yet".
STOP = ARTICLES | {
    "i", "o", "a", "de", "d", "en", "per", "amb", "que", "qui", "com", "on", "quan", "va", "van", "vaig", "vas",
    "es", "s", "se", "si", "no", "molt", "mes", "tambe", "era", "eren", "hi", "havia", "ha", "han", "he", "li", "ho",
    "ja", "tot", "tots", "tota", "totes", "seus", "seves", "aquest", "aquesta", "aquell", "aquella", "dia", "vegada",
    "despres", "llavors", "pero", "perque", "mentre", "fins", "des", "sense", "entre", "cap", "estava", "estaven",
    "tenia", "tenien", "posar", "ell", "ella", "ells", "elles", "em", "et", "ens", "us", "els", "lo", "uns", "unes",
}


def _troba(frase: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Catalogue items named in a sentence, in order (unknown content words as ("desconegut", word)), and the
    unknown words alone."""
    idx, ps = formes(), parells(frase)
    toks = [n for n, _ in ps]
    out: list[tuple[str, str]] = []
    no: list[str] = []
    i = 0
    while i < len(toks):
        if toks[i] in VERB_SENSE_ARTICLE and i > 0 and toks[i - 1] not in ARTICLES:
            out.append(("accions", VERB_SENSE_ARTICLE[toks[i]]))
            i += 1
            continue
        for n in range(MAX_FORMA, 0, -1):
            cands = idx.get(tuple(toks[i:i + n])) if i + n <= len(toks) else None
            if cands and n == 1 and i > 0 and toks[i - 1] in ARTICLES and toks[i] in HOMOGRAFS:
                cands = None  # after an article this verb form is a noun: «la dona», «la planta», «la cuina»
            if cands:
                noun = i > 0 and toks[i - 1] in ARTICLES
                tria = next((c for c in cands if (c[0] in NOMS) == noun), cands[0])
                out.append(tria)
                i += n
                break
        else:
            if toks[i] not in STOP and (len(toks[i]) > 2 or toks[i] in CURTES) and not toks[i].isdigit():
                no.append(ps[i][1])
                out.append(("desconegut", ps[i][1]))
            i += 1
    return out, no


def escena_de(frase: str, anterior: Optional[dict] = None) -> tuple[Optional[dict], list[str]]:
    """One sentence -> one scene by rules. `anterior` carries the place and the protagonist across sentences."""
    trobats, no = _troba(frase)
    pers: list[dict] = []
    lloc = None
    accions: list[dict] = []
    segment: list[str] = []  # characters named since the last verb
    ultims: list[dict] = []  # actions of the last verb (one per coordinated subject), waiting for relation and target
    relacio = None
    desconegut = False  # an unknown word since the last verb: it may be the subject we cannot draw
    prota = anterior["personatges"][0]["id"] if anterior and anterior["personatges"] else None

    def afegeix(pid: str) -> None:
        if pid not in [p["id"] for p in pers] and len(pers) < MAX_PERSONATGES:
            pers.append({"id": pid, "emocio": None})

    for tipus, id_ in trobats:
        if tipus == "desconegut":
            desconegut = desconegut or not segment
        elif tipus == "llocs":
            lloc = lloc or id_
            if ultims and (relacio or ultims[0]["fa"] in AMB_LLOC) and not ultims[0]["desti"]:
                for a in ultims:
                    a["desti"] = id_
        elif tipus == "personatges":
            afegeix(id_)
            if ultims and not ultims[0]["desti"] and (relacio or ultims[0]["fa"] in TRANSITIUS):
                for a in ultims:
                    a["desti"] = id_
            else:
                segment.append(id_)
        elif tipus == "relacions":
            relacio = id_
            for a in ultims:
                a["relacio"] = id_
        elif tipus == "accions":
            # No named subject: the last character on stage, else the previous protagonist, unless an unknown word
            # stood where the subject goes ("Un unicorn menja": never make someone else eat).
            implicit = [] if desconegut else ([pers[-1]["id"]] if pers else ([prota] if prota else []))
            subjectes = segment or implicit
            ultims = []
            for s in subjectes:
                afegeix(s)
                if len(accions) < MAX_ACCIONS:
                    ultims.append({"qui": s, "fa": id_, "relacio": None, "desti": None})
                    accions.append(ultims[-1])
            segment, relacio = [], None
            desconegut = desconegut and not subjectes
        elif tipus == "emocions":
            target = pers[-1]["id"] if pers else (prota if not desconegut else None)
            if target:
                afegeix(target)
                next(p for p in pers if p["id"] == target)["emocio"] = id_
    lloc = lloc or (anterior or {}).get("lloc")
    if not pers and not lloc:
        return None, no
    return {"text": frase, "lloc": lloc, "personatges": pers, "accions": accions}, no


def continua(anterior: Optional[dict], e: Optional[dict]) -> Optional[dict]:
    """What the next sentence inherits: the latest place and the latest scene that had characters."""
    if not e:
        return anterior
    if e["personatges"] or not anterior:
        return e
    return {**anterior, "lloc": e["lloc"]}


def regles(text: str, anterior: Optional[dict] = None) -> tuple[list[Optional[dict]], list[str]]:
    """Every sentence of a text -> its scene (None when it names nothing drawable), plus the unknown words.
    `anterior`: where the story already is (the state `continua` left after earlier pages), so a page that starts
    with «Llavors salta.» keeps the same place and protagonist."""
    escenes: list[Optional[dict]] = []
    no: list[str] = []
    for f in frases(text):
        e, n = escena_de(f, anterior)
        escenes.append(e)
        anterior = continua(anterior, e)
        no += [w for w in n if w.lower() not in {x.lower() for x in no}]
    return escenes, no


def valida(d: object, text: str = "") -> Optional[dict]:
    """A model's scene, cleaned: unknown ids dropped, actions only by characters on stage. None if nothing is left."""
    if not isinstance(d, dict):
        return None
    P, L, A, E, R = (ids(t) for t in ("personatges", "llocs", "accions", "emocions", "relacions"))
    en = lambda x, S: isinstance(x, str) and x in S  # model JSON may hold lists/dicts: unhashable in a set
    lloc = d.get("lloc") if en(d.get("lloc"), L) else None
    pers: list[dict] = []
    for p in d.get("personatges") or []:
        if isinstance(p, dict) and en(p.get("id"), P) and p["id"] not in [x["id"] for x in pers]:
            pers.append({"id": p["id"], "emocio": p.get("emocio") if en(p.get("emocio"), E) else None})
    pers = pers[:MAX_PERSONATGES]
    noms = {p["id"] for p in pers}
    # a sticker the sentence names may act or be a target (`extra:<word>`, #116); `paraula` is the sentence's word the
    # model read as this verb (#132), checked by `ancora`
    paraules = {normalitza(w) for w in tokens(text)} if text else set()
    extra = lambda x: isinstance(x, str) and x.startswith("extra:") and normalitza(x[6:]) in paraules
    accions = []
    for a in d.get("accions") or []:
        if isinstance(a, dict) and en(a.get("fa"), A) and (en(a.get("qui"), noms) or extra(a.get("qui"))):
            ac = {"qui": a["qui"] if a["qui"] in noms else "extra:" + a["qui"][6:].lower(), "fa": a["fa"],
                  "relacio": a.get("relacio") if en(a.get("relacio"), R) else None,
                  "desti": a.get("desti") if en(a.get("desti"), P | L) else
                  ("extra:" + a["desti"][6:].lower() if extra(a.get("desti")) else None)}
            if isinstance(a.get("paraula"), str) and normalitza(a["paraula"]) in paraules:
                ac["paraula"] = normalitza(a["paraula"])
            accions.append(ac)
    if not pers and not lloc:
        return None
    return {"text": (text or str(d.get("text", "")))[:300], "lloc": lloc, "personatges": pers,
            "accions": accions[:MAX_ACCIONS]}


def _peces(e: Optional[dict]) -> set:
    """Everything a scene shows, to compare what two scenes cover: ids, plus each action counted ("they both run" is
    two runs, so a model that makes only one of them run covers less)."""
    if not e:
        return set()
    out: set = {e["lloc"]} if e["lloc"] else set()
    for p in e["personatges"]:
        out |= {p["id"], p["emocio"]} - {None}
    vegades: dict[str, int] = {}
    for a in e["accions"]:
        vegades[a["fa"]] = vegades.get(a["fa"], 0) + 1
        out.add((a["fa"], vegades[a["fa"]]))
        out |= {("relacio", a["relacio"]), ("desti", a["desti"])} - {("relacio", None), ("desti", None)}
    return out


def estat_de(text: str) -> Optional[dict]:
    """Where a story is after `text` (place and cast, as `continua` carries them), by rules; None if nothing is drawn."""
    anterior = None
    for f in frases(text):
        e, _ = escena_de(f, anterior)
        anterior = continua(anterior, e)
    return anterior


def ancora(model: Optional[dict], per_regles: Optional[dict], frase: str,
           anterior: Optional[dict] = None) -> tuple[Optional[dict], bool]:
    """Ground a model's (already `valida`ted) scene in its sentence: the model organises, the text decides.

    Kept only if the sentence names it with a catalogue word form: characters (or, when the sentence names none, those
    of the previous scene for an implicit subject), emotions, actions, relations and targets. The place is the model's
    if named, else the rules' (named or inherited). If the grounded scene misses anything the rules found, the rules'
    scene wins. Returns (scene, True when the model's scene was used)."""
    if not model:
        return per_regles, False
    trobats, desconeguts = _troba(frase)
    noms = {i for t, i in trobats if t != "desconegut"}
    # With unknown words, carry the cast only if the rules identified an implicit subject.
    subjecte_implicit = not desconeguts or (per_regles or {}).get("personatges")
    if subjecte_implicit and not any(t == "personatges" for t, _ in trobats):
        noms |= {p["id"] for p in (anterior or {}).get("personatges", [])}
    lloc = model["lloc"] if model["lloc"] in noms else (per_regles or {}).get("lloc")
    pers = [{"id": p["id"], "emocio": p["emocio"] if p["emocio"] in noms else None}
            for p in model["personatges"] if p["id"] in noms]
    en_escena = {p["id"] for p in pers}
    # a verb the catalogue does not know («s'enfilà», «galopava») is the model's to map to the nearest action, when it
    # says which unknown word of the sentence it read (#132); stickers named in the sentence may act or be targets
    no_sabudes = {normalitza(w) for w in desconeguts}
    nom_ok = lambda x: x in noms or (isinstance(x, str) and x.startswith("extra:") and normalitza(x[6:]) in no_sabudes)
    accions, mapejades = [], set()
    for a in model["accions"]:
        if not (a["qui"] in en_escena or nom_ok(a["qui"]) and a["qui"].startswith("extra:")):
            continue
        if a["fa"] not in noms and a.get("paraula") not in no_sabudes:
            continue
        if a["fa"] not in noms:
            mapejades.add(a["paraula"])
        accions.append({"qui": a["qui"], "fa": a["fa"], "relacio": a["relacio"] if a["relacio"] in noms else None,
                        "desti": a["desti"] if nom_ok(a["desti"]) else None})
    e = {"text": frase, "lloc": lloc, "personatges": pers, "accions": accions[:MAX_ACCIONS]} if pers or lloc or accions else None
    if e is not None and mapejades:
        e["mapejades"] = sorted(mapejades)  # read by Escriure to stop reporting these words; never sent
    if e is None or not _peces(per_regles) <= _peces(e):
        return per_regles, False
    return e, True
