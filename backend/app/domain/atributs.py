"""What a sentence says about how things look and when (Escriure, #132): size and colour («un gat gegant», «un barret
vermell», «el drac era blau»), how many («tres gats»), what does not happen («el drac no vola») and the time and the
weather («era de nit», «plovia»). Code only, never the model; each attribute comes from a word in the sentence."""
from __future__ import annotations

from .text import normalitza, parells

_COLORS = {
    "#D94436": "vermell vermella vermells vermelles roig roja rojos roges",
    "#3D7FD9": "blau blava blaus blaves",
    "#4FA65A": "verd verda verds verdes",
    "#F2C230": "groc groga grocs grogues",
    "#F5F2EA": "blanc blanca blancs blanques",
    "#33302C": "negre negra negres",
    "#F08FB5": "rosa roses rosat rosada",
    "#9B6BC9": "lila lilas morat morada morats morades violeta",
    "#F08A30": "taronja taronges",
    "#8B5A33": "marro marrons",
    "#8C8C8C": "gris grisa grisos grises",
    "#D9A520": "daurat daurada daurats daurades",
    "#C0C6CC": "platejat platejada platejats platejades",
}
COLORS = {normalitza(w): c for c, ws in _COLORS.items() for w in ws.split()}
MIDES = {normalitza(w): "gran" for w in "gran grans gegant gegants enorme enormes altissim altissima grandot grandota grandas".split()}
MIDES |= {normalitza(w): "petit" for w in
          "petit petita petits petites petito petitona petitons minuscul minuscula diminut diminuta diminuts".split()}
NOMBRES = {"dos": 2, "dues": 2, "2": 2, "tres": 3, "3": 3, "quatre": 4, "4": 4, "cinc": 5, "5": 5}
COPULES = {"es", "era", "eren", "son", "estava", "estaven", "esta", "estan", "sembla", "semblava", "semblaven", "fou"}
MOLT = {"molt", "tan", "mes", "super", "bastant", "una", "mica"}  # «molt gran», «una mica petit»
# Weather and time words: they set the sky, so they are understood (not stickers, not «Encara no sé…»).
HORA = {w: "nit" for w in ("nit", "nits", "fosc", "fosca", "lluna", "estrelles", "mitjanit")}
HORA |= {w: "vespre" for w in ("vespre", "capvespre", "posta", "tardet")}
HORA |= {w: "dia" for w in ("mati", "dia", "matinada", "migdia", "clar", "clara")}
TEMPS = {w: "pluja" for w in ("pluja", "plou", "plovia", "ploure", "plogut", "plujos", "tempesta", "llamps", "trons")}
TEMPS |= {w: "neu" for w in ("neu", "neva", "nevava", "nevar", "nevat", "nevada", "nevades", "flocs")}
TEMPS |= {w: "vent" for w in ("vent", "ventava", "venta", "bufava", "ventada")}
TEMPS |= {w: "sol" for w in ("assolellat", "assolellada", "solejat")}
# «feia sol», «sortia el sol»: «sol» alone is too ambiguous («sol» = alone)
SOL = {("feia", "sol"), ("fa", "sol"), ("surt", "sol"), ("sortia", "sol"), ("brillava", "sol"), ("brilla", "sol")}
# Clitics and helpers that may stand between «no» and its verb («no es va moure», «no vol volar», «no el mira»).
ENTRE_NO = {"es", "s", "em", "et", "ens", "us", "el", "la", "l", "els", "les", "li", "hi", "ho", "en", "n", "va",
            "van", "vaig", "vol", "volia", "volen", "pot", "podia", "poden", "sap", "sabia", "gens", "pas", "mai"}
MAX_QUANTS = 5


def entesos(paraules: list[str]) -> set[str]:
    """The words of a list this module understands (normalised), so Escriure does not report them as unknown."""
    ns = {normalitza(w) for w in paraules}
    return ns & (set(COLORS) | set(MIDES) | set(NOMBRES) | set(HORA) | set(TEMPS) | {"sol", "no", "molt"})


def _noms(toks: list[str], e: dict) -> dict[int, tuple[str, int]]:
    """Token position -> what it names in the scene: ("p", index in personatges) or ("x", index in extres)."""
    from .cataleg import formes  # local: the catalogue loads data

    idx = formes()
    pers = [p["id"] for p in e.get("personatges", [])]
    out: dict[int, tuple[str, int]] = {}
    for i, t in enumerate(toks):
        for tipus, id_ in idx.get((t,), []):
            if tipus == "personatges" and id_ in pers:
                out[i] = ("p", pers.index(id_))
                break
    for j, x in enumerate(e.get("extres") or []):
        claus = [normalitza(w) for w in x["paraula"].split()]
        for i in range(len(toks)):
            if toks[i:i + len(claus)] == claus and i not in out:
                out[i + len(claus) - 1] = ("x", j)
                break
    return out


def atributs(frase: str, e: dict | None) -> dict | None:
    """Add `mida`, `color`, `quants` to characters and stickers, `no` to actions, `ambient` to the scene."""
    if not e:
        return e
    from .cataleg import formes

    toks = [n for n, _ in parells(frase)]
    noms = _noms(toks, e)
    e = {**e, "personatges": [dict(p) for p in e.get("personatges", [])], "accions": [dict(a) for a in e.get("accions", [])]}
    if e.get("extres"):
        e["extres"] = [dict(x) for x in e["extres"]]

    def coses(k: tuple[str, int]) -> dict:
        return e["personatges"][k[1]] if k[0] == "p" else e["extres"][k[1]]

    def nom_al_costat(i: int) -> tuple[str, int] | None:
        """The thing an adjective at i describes: the noun just before it (over «molt»), the noun just after it
        («un gran drac»), or the subject before a copula («el drac era molt gran»)."""
        j = i - 1
        while j >= 0 and toks[j] in MOLT | set(COLORS) | set(MIDES):  # «un gat negre i gran»: over other adjectives
            j -= 1
        if j >= 0 and j in noms:
            return noms[j]
        if i + 1 in noms and toks[i] in MIDES:  # only size goes before the noun in Catalan
            return noms[i + 1]
        if j >= 0 and toks[j] in COPULES:
            for k in range(j - 1, -1, -1):
                if k in noms:
                    return noms[k]
        return None

    for i, t in enumerate(toks):
        if t in COLORS or t in MIDES:
            k = nom_al_costat(i)
            if k:
                coses(k)["color" if t in COLORS else "mida"] = COLORS.get(t) or MIDES[t]
        elif t in NOMBRES:
            for j in range(i + 1, min(i + 3, len(toks))):  # «tres gats», «dues petites pomes»
                if j in noms:
                    coses(noms[j])["quants"] = min(NOMBRES[t], MAX_QUANTS)
                    break

    # «no» + (clitics/helpers) + verb: that action does not happen (the actor shakes its head instead)
    idx = formes()
    for i, t in enumerate(toks):
        if t != "no":
            continue
        j = i + 1
        while j < len(toks) and toks[j] in ENTRE_NO:
            j += 1
        for n in (3, 2, 1):
            verbs = {id_ for tipus, id_ in idx.get(tuple(toks[j:j + n]), []) if tipus == "accions"}
            if verbs:
                for a in e["accions"]:
                    if a["fa"] in verbs:
                        a["no"] = True
                break

    hora = next((HORA[t] for t in toks if t in HORA), None)
    temps = next((TEMPS[t] for t in toks if t in TEMPS), None)
    if not temps and any(p in SOL for p in zip(toks, toks[1:])):
        temps = "sol"
    if hora or temps:
        e["ambient"] = {"hora": hora, "temps": temps}
        # «la lluna», «la neu» set the sky; they are not stickers too
        e["extres"] = [x for x in e.get("extres") or [] if normalitza(x["paraula"]) not in HORA | TEMPS] or None
        if e["extres"] is None:
            del e["extres"]
    return e
