"""Build the verb, relation and emotion word forms of backend/app/data/cataleg.json from a readable table.

Run after changing the tables below: `python scripts/verbs_ca.py` (no network). It conjugates each Catalan verb
(infinitive for «va + infinitiu», present, imperfect, preterite, gerund, participle; spelling changes like
pujar → pugen, tocar → toquen; inchoative -ir: llegir → llegeix) and writes the forms of every action id, keeping
any form a person added by hand. Forms that would also read as something else (possessives, nouns already in the
catalogue) are left out. Each new action id needs a case in frontend/comu/escena.js (`fes`).
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALEG = ROOT / "backend/app/data/cataleg.json"

# infinitive -> action id. Synonyms of the 17 base actions first, then the actions added on 11 Dec (#116).
VERBS: dict[str, str] = {
    # volar
    "volar": "volar", "revolotejar": "volar", "planar": "volar", "enlairar": "volar", "aterrar": "volar",
    # caminar
    "caminar": "caminar", "passejar": "caminar", "anar": "caminar", "tornar": "caminar", "marxar": "caminar",
    "avançar": "caminar", "travessar": "caminar", "creuar": "caminar", "seguir": "caminar", "acompanyar": "caminar",
    "trepitjar": "caminar", "desfilar": "caminar", "viatjar": "caminar", "visitar": "caminar", "acostar": "caminar",
    "apropar": "caminar", "allunyar": "caminar", "dirigir": "caminar", "recórrer": "caminar", "venir": "caminar",
    # correr
    "córrer": "correr", "fugir": "correr", "escapar": "correr", "trotar": "correr", "galopar": "correr",
    "perseguir": "correr", "empaitar": "correr", "afanyar": "correr", "rodar": "correr", "patinar": "correr",
    "pedalar": "correr", "lliscar": "correr",
    # saltar
    "saltar": "saltar", "botar": "saltar", "brincar": "saltar", "rebotar": "saltar", "saltironar": "saltar",
    "saltironejar": "saltar", "aixecar": "saltar",
    # nedar
    "nedar": "nedar", "bussejar": "nedar", "capbussar": "nedar", "remar": "nedar", "navegar": "nedar",
    "surar": "nedar", "submergir": "nedar",
    # dormir
    "dormir": "dormir", "descansar": "dormir", "reposar": "dormir", "adormir": "dormir", "roncar": "dormir",
    "somiar": "dormir", "badallar": "dormir", "estirar": "dormir", "jeure": "dormir", "ajeure": "dormir",
    # menjar
    "menjar": "menjar", "mossegar": "menjar", "tastar": "menjar", "berenar": "menjar", "esmorzar": "menjar",
    "dinar": "menjar", "sopar": "menjar", "beure": "menjar", "devorar": "menjar", "llepar": "menjar",
    "rosegar": "menjar", "picar": "menjar", "xuclar": "menjar",
    # parlar
    "parlar": "parlar", "dir": "parlar", "explicar": "parlar", "preguntar": "parlar", "respondre": "parlar",
    "contestar": "parlar", "cridar": "parlar", "xiuxiuejar": "parlar", "xerrar": "parlar", "conversar": "parlar",
    "demanar": "parlar", "contar": "parlar", "trucar": "parlar", "anunciar": "parlar", "avisar": "parlar",
    "proposar": "parlar", "prometre": "parlar", "agrair": "parlar", "ensenyar": "parlar", "lladrar": "parlar",
    "miolar": "parlar", "rugir": "parlar", "piular": "parlar", "udolar": "parlar", "bramar": "parlar",
    # cantar
    "cantar": "cantar", "xiular": "cantar", "tararejar": "cantar", "refilar": "cantar",
    # ballar
    "ballar": "ballar", "dansar": "ballar", "girar": "ballar", "giravoltar": "ballar", "voltar": "ballar",
    "bellugar": "ballar", "remenar": "ballar",
    # riure
    "riure": "riure", "somriure": "riure", "divertir": "riure", "alegrar": "riure", "gaudir": "riure",
    "aplaudir": "riure",
    # plorar
    "plorar": "plorar", "sanglotar": "plorar", "gemegar": "plorar", "queixar": "plorar", "lamentar": "plorar",
    "entristir": "plorar", "enyorar": "plorar",
    # amagar
    "amagar": "amagar", "ocultar": "amagar", "tapar": "amagar", "cobrir": "amagar", "protegir": "amagar",
    # mirar
    "mirar": "mirar", "veure": "mirar", "observar": "mirar", "contemplar": "mirar", "escoltar": "mirar",
    "olorar": "mirar", "ensumar": "mirar", "descobrir": "mirar", "trobar": "mirar", "vigilar": "mirar",
    "espiar": "mirar", "admirar": "mirar", "notar": "mirar", "reconèixer": "mirar", "conèixer": "mirar",
    # abracar
    "abraçar": "abracar", "petonejar": "abracar", "besar": "abracar", "acariciar": "abracar", "acaronar": "abracar",
    "estimar": "abracar", "consolar": "abracar", "ajudar": "abracar", "cuidar": "abracar", "salvar": "abracar",
    "rescatar": "abracar", "curar": "abracar",
    # arribar
    "arribar": "arribar", "aparèixer": "arribar", "néixer": "arribar", "presentar": "arribar",
    # caure
    "caure": "caure", "ensopegar": "caure", "relliscar": "caure", "tombar": "caure", "entrebancar": "caure",
    "desmaiar": "caure", "rodolar": "caure", "trencar": "caure", "vessar": "caure",
    # new actions (#116)
    "pujar": "pujar", "enfilar": "pujar", "escalar": "pujar", "grimpar": "pujar", "muntar": "pujar",
    "cavalcar": "pujar", "embarcar": "pujar",
    "baixar": "baixar", "davallar": "baixar", "descendir": "baixar", "desmuntar": "baixar",
    "entrar": "entrar", "ficar": "entrar", "endinsar": "entrar", "tancar": "entrar",
    "sortir": "sortir", "eixir": "sortir", "emergir": "sortir", "obrir": "sortir",
    "seure": "seure", "asseure": "seure", "ajupir": "seure", "agenollar": "seure", "aturar": "seure",
    "saludar": "saludar", "acomiadar": "saludar", "benvingut": "saludar",
    "agafar": "agafar", "collir": "agafar", "recollir": "agafar", "prendre": "agafar", "atrapar": "agafar",
    "caçar": "agafar", "aconseguir": "agafar", "guanyar": "agafar", "robar": "agafar", "comprar": "comprar",
    "donar": "donar", "regalar": "donar", "oferir": "donar", "entregar": "donar", "prestar": "donar",
    "llançar": "donar", "tirar": "donar", "enviar": "donar", "compartir": "donar", "repartir": "donar",
    "jugar": "jugar", "entretenir": "jugar", "juganejar": "jugar",
    "buscar": "buscar", "cercar": "buscar", "explorar": "buscar", "investigar": "buscar", "perdre": "buscar",
    "pensar": "pensar", "imaginar": "pensar", "recordar": "pensar", "dubtar": "pensar", "decidir": "pensar",
    "preocupar": "pensar", "entendre": "pensar", "aprendre": "pensar", "saber": "pensar", "inventar": "pensar",
    "esperar": "esperar", "quedar": "esperar", "romandre": "esperar", "restar": "esperar",
    "empènyer": "empenyer", "tocar": "empenyer", "estirar-se": "empenyer", "moure": "empenyer", "arrossegar": "empenyer",
    "llegir": "llegir", "escriure": "escriure", "pintar": "pintar", "dibuixar": "pintar", "acolorir": "pintar",
    "cuinar": "cuinar", "coure": "cuinar", "fornejar": "cuinar", "rentar": "rentar", "banyar": "rentar",
    "dutxar": "rentar", "netejar": "rentar", "escombrar": "rentar", "construir": "construir", "arreglar": "construir",
    "reparar": "construir", "fabricar": "construir", "treballar": "construir", "estudiar": "estudiar",
    "plantar": "plantar", "regar": "plantar", "sembrar": "plantar", "créixer": "plantar", "florir": "plantar",
    "pescar": "pescar", "celebrar": "celebrar", "festejar": "celebrar", "fotografiar": "fotografiar",
    "telefonar": "telefonar", "cosir": "cosir", "teixir": "cosir", "tocar-música": "musica",
}

# Irregular or non-inchoative verbs: every form by hand (normalised later; accents may be written).
IRREGULARS: dict[str, list[str]] = {
    "anar": ["anar", "va", "van", "anava", "anaven", "anà", "anaren", "anant", "anat", "anada", "vaig"],
    "venir": ["venir", "vindre", "ve", "vénen", "venia", "venien", "vingué", "vingueren", "venint", "vingut", "vinguda"],
    "córrer": ["córrer", "corre", "corren", "corria", "corrien", "corregué", "corregueren", "corrent", "corregut"],
    "recórrer": ["recórrer", "recorre", "recorren", "recorria", "recorrien", "recorregut"],
    "fugir": ["fugir", "fuig", "fugen", "fugia", "fugien", "fugí", "fugiren", "fugint", "fugit", "fugida"],
    "seguir": ["seguir", "segueix", "segueixen", "seguia", "seguien", "seguí", "seguiren", "seguint", "seguit"],
    "dormir": ["dormir", "dorm", "dormen", "dormia", "dormien", "dormí", "dormiren", "dormint", "dormit"],
    "adormir": ["adormir", "adorm", "adormen", "adormia", "adormien", "adormí", "adormint", "adormit", "adormida"],
    "jeure": ["jeure", "jau", "jeuen", "jeia", "jeien", "jaient", "jagut"],
    "ajeure": ["ajeure", "ajeu", "ajeuen", "ajeia", "ajeien", "ajagut", "ajaguda"],
    "beure": ["beure", "beu", "beuen", "bevia", "bevien", "begué", "begueren", "bevent", "begut"],
    "dir": ["dir", "diu", "diuen", "deia", "deien", "digué", "digueren", "dient", "dit"],
    "respondre": ["respondre", "respon", "responen", "responia", "responien", "respongué", "responent", "respost"],
    "prometre": ["prometre", "promet", "prometen", "prometia", "prometien", "prometé", "prometent", "promès"],
    "riure": ["riure", "riu", "riuen", "reia", "reien", "rigué", "rigueren", "rient", "rigut"],
    "somriure": ["somriure", "somriu", "somriuen", "somreia", "somreien", "somrigué", "somrient", "somrigut"],
    "veure": ["veure", "veu", "veuen", "veia", "veien", "veié", "veieren", "veient", "vist", "vista"],
    "conèixer": ["conèixer", "coneix", "coneixen", "coneixia", "coneixien", "conegué", "coneixent", "conegut"],
    "reconèixer": ["reconèixer", "reconeix", "reconeixen", "reconeixia", "reconegué", "reconegut"],
    "aparèixer": ["aparèixer", "apareix", "apareixen", "apareixia", "apareixien", "aparegué", "aparegueren", "aparegut"],
    "néixer": ["néixer", "neix", "neixen", "naixia", "nasqué", "nascut", "nascuda"],
    "caure": ["caure", "cau", "cauen", "queia", "queien", "caigué", "caigueren", "caient", "caigut", "caiguda"],
    "descobrir": ["descobrir", "descobreix", "descobreixen", "descobria", "descobrien", "descobrí", "descobert", "descoberta"],
    "cobrir": ["cobrir", "cobreix", "cobreixen", "cobria", "cobrien", "cobert", "coberta"],
    "obrir": ["obrir", "obre", "obren", "obria", "obrien", "obrí", "obriren", "obrint", "obert", "oberta"],
    "sortir": ["sortir", "surt", "surten", "sortia", "sortien", "sortí", "sortiren", "sortint", "sortit", "sortida"],
    "eixir": ["eixir", "ix", "ixen", "eixia", "eixien", "eixit"],
    "seure": ["seure", "seuen", "seia", "seien", "segué", "segueren", "seient", "segut", "assegut", "asseguda", "asseguts"],
    "asseure": ["asseure", "asseu", "asseuen", "asseia", "asseien", "assegué", "assegueren", "asseient", "assegut", "asseguda"],
    "prendre": ["prendre", "pren", "prenen", "prenia", "prenien", "prengué", "prenent", "pres", "presa"],
    "collir": ["collir", "cull", "cullen", "collia", "collien", "collí", "collint", "collit", "collida"],
    "recollir": ["recollir", "recull", "recullen", "recollia", "recollien", "recollí", "recollint", "recollit"],
    "perdre": ["perdre", "perd", "perden", "perdia", "perdien", "perdé", "perdent", "perdut", "perduda"],
    "entendre": ["entendre", "entén", "entenen", "entenia", "entenien", "entengué", "entenent", "entès"],
    "aprendre": ["aprendre", "aprèn", "aprenen", "aprenia", "aprenien", "aprengué", "aprenent", "après"],
    "saber": ["saber", "sap", "saben", "sabia", "sabien", "sabé", "sabent", "sabut"],
    "romandre": ["romandre", "roman", "romanen", "romania", "romangué", "romàs"],
    "viure": ["viure", "viu", "viuen", "vivia", "vivien", "visqué", "visqueren", "vivint", "viscut"],
    "empènyer": ["empènyer", "empeny", "empenyen", "empenyia", "empenyien", "empenyé", "empenyent", "empès"],
    "moure": ["moure", "mou", "mouen", "movia", "movien", "mogué", "mogueren", "movent", "mogut"],
    "escriure": ["escriure", "escriu", "escriuen", "escrivia", "escrivien", "escriví", "escrivint", "escrit", "escrita"],
    "coure": ["coure", "cou", "couen", "coïa", "coïen", "cuit", "cuita"],
    "créixer": ["créixer", "creix", "creixen", "creixia", "creixien", "cresqué", "creixent", "crescut"],
    "cosir": ["cosir", "cus", "cusen", "cosia", "cosien", "cosí", "cosint", "cosit"],
    "tocar-música": ["toca música", "toca la flauta", "toca el piano", "toca la guitarra", "toca el tambor"],
    "estirar-se": [],
    "benvingut": ["dona la benvinguda", "fa adeu", "diu adeu", "diu hola"],
    "endinsar": ["endinsa", "endinsen", "endinsava", "endinsar"],
}
# Inchoative -ir verbs (llegir -> llegeix); other -ir verbs not listed as irregular are conjugated the same way.
NO_INCOATIU = {"dormir", "sortir", "fugir", "obrir", "cobrir", "cosir", "collir", "seguir", "adormir"}

# Forms never used for a verb: they read as something else in a child's story.
# (A form that is also a noun is fine: after an article the parser reads it as a noun, «la dona», «la planta».)
EXCLOSES = {"seu", "son", "sol", "cap", "pas", "va", "van", "vaig", "fa", "pres", "presa", "sap", "vista",
            "dit", "passa", "passar", "mou", "viu", "vol", "pot", "resta", "porta",
            "cuit", "cuita", "obert", "oberta", "creix", "estira", "queda", "para", "volta", "riu", "sopar", "dinar"}

# More words for relations and emotions (forms, normalised by the loader).
RELACIONS = {
    "sobre": ["a sobre", "a sobre de", "dalt", "a dalt", "a dalt de", "dalt de", "damunt de", "al damunt", "al cim de"],
    "sota": ["a sota", "a sota de", "sota de", "davall", "per davall", "baix de"],
    "dins": ["dins de", "a dins de", "dintre de", "a dintre", "endins"],
    "cap_a": ["cap a", "fins a", "fins al", "direccio a"],
    "al_costat": ["al costat de", "a prop", "a prop de", "prop de", "vora", "a la vora de", "amb"],
    "davant": ["davant de", "enfront de", "al davant de"],
    "darrere": ["darrere de", "al darrere de", "rere", "darrera de"],
}
EMOCIONS = {
    "content": ["alegria", "feliços", "satisfet", "satisfeta", "encantat", "encantada", "entusiasmat", "entusiasmada",
                "orgullós", "orgullosa", "joiós", "joiosa", "riallera", "rialler", "divertit", "divertida"],
    "trist": ["tristesa", "plorós", "plorosa", "desanimat", "desanimada", "dolgut", "dolguda",
              "decebut", "decebuda", "enyorat", "enyorada"],
    "enfadat": ["emprenyat", "emprenyada", "enrabiat", "enrabiada", "furiós", "furiosa", "molest", "molesta",
                "ràbia", "geni", "rondinaire"],
    "espantat": ["esporuguit", "esporuguida", "atemorit", "atemorida", "aterrit", "aterrida", "poruc", "poruga",
                 "nerviós", "nerviosa", "preocupat", "preocupada", "tremolant"],
    "sorpres": ["meravellat", "meravellada", "bocabadat", "bocabadada", "sorpresa", "astorat", "astorada",
                "impressionat", "impressionada", "estranyat", "estranyada"],
    "cansat": ["esgotat", "esgotada", "adormit", "adormida", "rendit", "rendida", "avorrit", "avorrida",
               "mandrós", "mandrosa"],
}


def _ortografia(arrel: str, fi: str) -> str:
    """Spelling before e/i: pujar → pugen, tocar → toquen, jugar → juguen, abraçar → abracen."""
    if fi[:1] in "ei":
        for a, b in (("ç", "c"), ("c", "qu"), ("gu", "gü"), ("g", "gu"), ("j", "g")):
            if arrel.endswith(a):
                return arrel[: -len(a)] + b + fi
    return arrel + fi


def conjuga(inf: str) -> list[str]:
    if inf in IRREGULARS:
        return IRREGULARS[inf] or []
    if inf.endswith("ar"):
        r = inf[:-2]
        return [inf, r + "a", _ortografia(r, "en"), r + "ava", r + "aven", r + "à", r + "aren", r + "ant",
                r + "at", r + "ada", r + "ats", r + "ades"]
    if inf.endswith("ir"):
        r = inf[:-2]
        if inf in NO_INCOATIU:
            return [inf, r, r + "en", r + "ia", r + "ien", r + "í", r + "iren", r + "int", r + "it", r + "ida"]
        return [inf, r + "eix", r + "eixen", r + "ia", r + "ien", r + "í", r + "iren", r + "int", r + "it", r + "ida",
                r + "its", r + "ides"]
    raise SystemExit(f"Irregular verb without forms: {inf}")


def norm(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return " ".join("".join(ch for ch in w if ch.isalnum()) for w in s.replace("'", " ").replace("’", " ").split())


def main() -> None:
    cat = json.loads(CATALEG.read_text(encoding="utf-8"))
    altres = {norm(f) for t in ("personatges", "llocs") for id_, fs in cat[t].items() for f in [id_, *fs]}
    accions = {id_: list(fs) for id_, fs in cat["accions"].items()}
    for inf, accio in VERBS.items():
        for f in conjuga(inf):
            n = norm(f)
            if not n or n in EXCLOSES or n in altres or n == accio:
                continue
            fs = accions.setdefault(accio, [])
            if n not in {norm(x) for x in fs}:
                fs.append(f)
    vistes: dict[str, str] = {}
    for id_, fs in accions.items():  # a form names one action only: the first one keeps it
        net = []
        for f in fs:
            n = norm(f)
            if vistes.setdefault(n, id_) == id_:
                net.append(f)
        accions[id_] = net
    cat["accions"] = accions
    for tipus, extra in (("relacions", RELACIONS), ("emocions", EMOCIONS)):
        for id_, fs in extra.items():
            ja = {norm(x) for x in cat[tipus][id_]} | {norm(id_)}
            cat[tipus][id_] += [f for f in fs if norm(f) not in ja and not ja.add(norm(f))]
    CATALEG.write_text(json.dumps(cat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n = sum(len(v) for v in accions.values())
    print(f"{len(accions)} actions, {n} verb forms -> {CATALEG.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
