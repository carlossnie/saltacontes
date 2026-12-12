"""The teacher's follow-up report as plain text (#181), for places outside the app (a Classroom draft only teachers
see). Built by code from the progress numbers; nicknames only (the app never knows real names)."""
from __future__ import annotations

import time

from .metriques import BAREMS, banda
from .progres import PROGRES


def _pct(x) -> str:
    return "—" if x is None else f"{round(x * 100)} %"


def _num(x) -> str:
    return "—" if x is None else f"{x:g}"


def text_informe(classe: str, enllac: str = "") -> str:
    curs = PROGRES.curs(classe)
    alumnes = PROGRES.classe(classe)
    data = time.strftime("%d/%m/%Y")
    linies = [f"Informe de seguiment de lectura i escriptura · Saltacontes · classe {classe.upper()} · {data}",
              "Només el veuen els docents (esborrany de Classroom). Dades en memòria de l'aplicació, sense noms reals.", ""]
    if curs:
        linies.append(f"Curs: {curs}. Referent orientatiu de fluïdesa a final de curs (XTEC): {BAREMS[curs]} paraules correctes/minut.")
    else:
        linies.append("Curs sense definir: tria'l a l'informe per veure el referent orientatiu de fluïdesa.")
    linies.append("")
    actius = 0
    for nom in sorted(alumnes, key=str.lower):
        r = alumnes[nom].resum()
        if not r["intents"] and not r["respostes"] and not r["escriptura"]:
            continue
        actius += 1
        b = banda(r["ppm_global"], curs)
        np = r["nivell_precisio"]
        ct = r["comprensio_tipus"]
        creix = r["creixement_setmanal"]
        linies.append(f"• {nom}")
        linies.append(f"  Lectura: {_num(r['ppm_global'])} paraules correctes/min"
                      + (f" ({b['text'].lower()})" if b else "")
                      + f", precisió {_pct(r['precisio'])}" + (f" ({np['text'].lower()})" if np else "")
                      + (f", creixement {creix:+g} p/min per setmana" if creix is not None else "")
                      + f", {r['pagines_llegides']} pàgines.")
        if r["respostes"]:
            linies.append(f"  Comprensió: literal {_pct(ct['literal'])}, inferencial {_pct(ct['inferencia'])}.")
        e = r["escriptura"]
        if e:
            linies.append(f"  Escriptura: {e['paraules']} paraules en {e['frases']} frases "
                          f"(mitjana {_num(e['longitud_frase'])} paraules/frase), varietat {_pct(e['varietat'])}, "
                          f"{e['connectors']} connectors, {_pct(e['frases_animades'])} de frases animades.")
        if r["encallades"]:
            linies.append(f"  Paraules on s'encalla: {', '.join(r['encallades'][:5])}.")
    if not actius:
        linies.append("Encara no hi ha activitat a la classe.")
    linies += ["", "Les xifres orienten, no etiqueten: la velocitat de l'app es mesura frase a frase, no amb una prova d'un minut."]
    if enllac:
        linies.append(f"Informe complet i fitxes individuals: {enllac}")
    return "\n".join(linies)
