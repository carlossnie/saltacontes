"""Classroom: the teacher links a class to Google Classroom (#181). API: docs/API.md#classroom.

The teacher signs in with Google (OAuth web flow, `core.classroom`), links a Saltacontes class code to one of their
Classroom courses, publishes a tale as an assignment (a link to the tale with the class code), and sends the
follow-up report as a *draft* assignment, which in Classroom only teachers see. No roster and no child data is read
from Classroom; what goes there is links, the class code, and nicknames + numbers in the teacher-only draft.
Everything (tokens, links, history) is in memory. Without a Google client the share buttons of #167 still work.
"""
from __future__ import annotations

import re
import secrets
import threading
import time
import unicodedata
import urllib.parse

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from ...core.classroom import ClassroomError, Sessio, client
from ...core import persist
from ...core.context import Context
from ...domain import contes
from ...domain.progres import PROGRES
from ...domain.informe import text_informe

COOKIE = "sc_classroom"
SESSIONS: dict[str, Sessio] = {}  # browser session id -> teacher's Google sign-in (memory only)
ESTATS: dict[str, tuple[str, str, float, str]] = {}  # OAuth state -> (session id, class code, created, flow)
VINCLES: dict[str, dict] = {}  # class code -> {"curs_id", "nom"}
HISTORIAL: dict[str, list[dict]] = {}  # class code -> what was sent to Classroom
DOCENTS: dict[str, list[dict]] = {}  # teacher's e-mail (lower case) -> their classes [{"codi", "nom"}]
CODI = re.compile(r"^[A-Z0-9_-]{1,12}$")  # a class code the student sign-in accepts (its input holds 12 characters)
MAX_CLASSES_DOCENT = 50
FLUX_DOCENT = "docent"  # the teacher signed in with Google from the login page (no class code involved)
FLUX_CLASSE = "classe"  # the teacher connected Classroom from a class page
PAGINA_DOCENT = "/static/mestre/index.html?classroom=1"
PAGINA_ENTRAR_ERROR = "/static/entrar/index.html?google_error=1#docent"
MAX_ESTATS = 500  # pending sign-ins: bounded so repeated /connecta calls cannot grow memory without limit
MAX_SESSIONS = 200  # signed-in teachers on one server


def _limita(d: dict, n: int) -> None:
    """Drop the oldest entries (dicts keep insertion order) until `d` has room for one more."""
    while len(d) >= n:
        del d[next(iter(d))]


class Vincle(BaseModel):
    classe: str = Field(max_length=40)
    curs_id: str = Field(min_length=1, max_length=100)
    nom: str = Field("", max_length=200)


class Tasca(BaseModel):
    classe: str = Field(max_length=40)
    conte: str = Field("", max_length=200)
    titol: str = Field("", max_length=200)  # optional heading prefix, e.g. «Setmana 1»
    tasca: str = Field("", max_length=100)  # a Saltacontes homework id (mestre): its tale, group and due date go to Classroom


class Classes(BaseModel):
    classes: list[dict] = Field(default_factory=list, max_length=200)


class Informe(BaseModel):
    classe: str = Field(max_length=40)


def _codi(classe: str) -> str:
    return (classe or "").strip().upper()[:20] or "DEMO"


def instantania() -> dict:
    """What survives a restart (core/persist.py): links, history and the teachers' class lists. Never tokens."""
    return {"vincles": {k: dict(v) for k, v in VINCLES.items()},
            "historial": {k: [dict(x) for x in v] for k, v in HISTORIAL.items()},
            "docents": {k: [dict(c) for c in v] for k, v in DOCENTS.items()}}


def restaura(d: dict) -> None:
    for nom, desti in (("vincles", VINCLES), ("historial", HISTORIAL), ("docents", DOCENTS)):
        if isinstance(d.get(nom), dict):
            desti.update(d[nom])


def _neteja_classes(llista: list) -> list[dict]:
    """Valid, unique `{codi, nom}` entries only (codes as the student sign-in takes them), at most 50."""
    out, vists = [], set()
    for c in llista:
        codi = str(c.get("codi", "")).strip().upper() if isinstance(c, dict) else ""
        if not CODI.match(codi) or codi in vists:
            continue
        vists.add(codi)
        out.append({"codi": codi, "nom": (str(c.get("nom") or "").strip() or f"Classe {codi}")[:80]})
    return out[:MAX_CLASSES_DOCENT]


def _codi_de(nom: str, usats: set[str]) -> str:
    """A short class code from a course name: capital letters and digits, ≤ 12, not in `usats`."""
    net = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().upper()
    base = re.sub(r"[^A-Z0-9]", "", net)[:12] or "CLASSE"
    if base not in usats:
        return base
    for n in range(2, 1000):
        c = base[:12 - len(str(n))] + str(n)
        if c not in usats:
            return c
    return secrets.token_hex(5).upper()


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    lock = threading.Lock()
    if persist.ACTUAL is not None:
        persist.ACTUAL.registra("classroom", instantania, restaura)
    cr = client(ctx.settings)

    def base(req: Request) -> str:
        return ctx.settings.public_base_url or str(req.base_url).rstrip("/")

    def redirect_uri(req: Request) -> str:
        return f"{base(req)}/api/classroom/callback"

    def sessio(req: Request) -> Sessio:
        s = SESSIONS.get(req.cookies.get(COOKIE, ""))
        if s is None:
            raise HTTPException(401, "Connecta primer amb Google Classroom.")
        return s

    def crida(fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except ClassroomError as e:
            raise HTTPException(e.estat, e.missatge) from e

    def apunta(classe: str, tipus: str, titol: str, res: dict) -> dict:
        item = {"tipus": tipus, "titol": titol, "estat": res.get("estat"), "url": res.get("url"), "t": round(time.time())}
        HISTORIAL.setdefault(classe, []).insert(0, item)
        del HISTORIAL[classe][30:]
        return item

    @r.get("/api/classroom/estat")
    def estat(req: Request, classe: str = "DEMO"):
        s = SESSIONS.get(req.cookies.get(COOKIE, ""))
        c = _codi(classe)
        return {"proveidor": cr.name, "configurat": cr.configurat, "connectat": s is not None,
                "nom": s.nom if s else "", "vincle": VINCLES.get(c), "historial": HISTORIAL.get(c, [])}

    def inicia(req: Request, classe: str, flux: str) -> RedirectResponse:
        sid = req.cookies.get(COOKIE) or secrets.token_urlsafe(24)
        state = secrets.token_urlsafe(24)
        ara = time.time()
        for k in [k for k, v in ESTATS.items() if ara - v[2] > 900]:
            del ESTATS[k]
        _limita(ESTATS, MAX_ESTATS)
        ESTATS[state] = (sid, _codi(classe), ara, flux)
        resp = RedirectResponse(crida(cr.url_autoritzacio, state, redirect_uri(req)), status_code=303)
        resp.set_cookie(COOKIE, sid, httponly=True, samesite="lax", secure=req.url.scheme == "https", max_age=8 * 3600)
        return resp

    @r.get("/api/classroom/connecta")
    def connecta(req: Request, classe: str = "DEMO"):
        return inicia(req, classe, FLUX_CLASSE)

    @r.get("/api/docent/google")
    def docent_google(req: Request):
        """One click: sign the teacher in with Google and connect Classroom (same callback as `connecta`)."""
        try:
            return inicia(req, "DEMO", FLUX_DOCENT)
        except HTTPException:
            return RedirectResponse(PAGINA_ENTRAR_ERROR, status_code=303)

    @r.get("/api/classroom/callback")
    def callback(req: Request, state: str = "", code: str = "", error: str = ""):
        dades = ESTATS.pop(state, None)
        if not dades or dades[0] != req.cookies.get(COOKIE):
            raise HTTPException(400, "Aquest inici de sessió no és vàlid o ha caducat. Torna-ho a provar.")
        sid, classe, _, flux = dades
        docent = flux == FLUX_DOCENT
        desti = PAGINA_DOCENT if docent else \
            f"/static/mestre/index.html?classe={urllib.parse.quote(classe, safe='')}&classroom=1"
        if error or not code:
            return RedirectResponse(PAGINA_ENTRAR_ERROR if docent else desti + "&classroom_error=1", status_code=303)
        try:
            nova = crida(cr.intercanvia, code, redirect_uri(req))
        except HTTPException:
            if docent:  # the login page shows a kind message instead of a raw error
                return RedirectResponse(PAGINA_ENTRAR_ERROR, status_code=303)
            raise
        SESSIONS.pop(sid, None)
        _limita(SESSIONS, MAX_SESSIONS)
        SESSIONS[sid] = nova
        return RedirectResponse(desti, status_code=303)

    @r.post("/api/classroom/desconnecta")
    def desconnecta(req: Request):
        SESSIONS.pop(req.cookies.get(COOKIE, ""), None)
        return {"connectat": False}

    @r.get("/api/docent/jo")
    def docent_jo(req: Request):
        s = SESSIONS.get(req.cookies.get(COOKIE, ""))
        return {"connectat": s is not None, "nom": s.nom if s else "", "correu": s.correu if s else "",
                "proveidor": cr.name, "configurat": cr.configurat}

    @r.post("/api/docent/surt")
    def docent_surt(req: Request):
        return desconnecta(req)

    def clau_docent(req: Request) -> str:
        correu = sessio(req).correu.strip().lower()
        if not correu:
            raise HTTPException(409, "Google no ens ha donat el teu correu: torna a entrar amb Google.")
        return correu

    @r.get("/api/docent/classes")
    def docent_classes(req: Request):
        return {"classes": [dict(c) for c in DOCENTS.get(clau_docent(req), [])]}

    @r.post("/api/docent/classes")
    def docent_posa_classes(c: Classes, req: Request):
        k = clau_docent(req)
        with lock:
            if k not in DOCENTS:
                _limita(DOCENTS, 500)
            DOCENTS[k] = _neteja_classes(c.classes)
            return {"classes": [dict(x) for x in DOCENTS[k]]}

    @r.post("/api/classroom/importa")
    def importa(req: Request):
        """Make a Saltacontes class of each of the teacher's active Classroom courses (no roster is ever read)."""
        s = sessio(req)
        cursos = crida(cr.cursos, s)
        k = clau_docent(req)
        with lock:
            propies = _neteja_classes(DOCENTS.get(k, []))
            usats = set(VINCLES) | PROGRES.codis() | {c["codi"] for v in DOCENTS.values() for c in v} | {"DEMO"}
            per_curs = {v["curs_id"]: codi for codi, v in VINCLES.items()}
            out = []
            for curs in cursos[:MAX_CLASSES_DOCENT]:
                codi = per_curs.get(curs["id"])
                nova = codi is None
                if nova:
                    codi = _codi_de(curs["nom"], usats)
                    usats.add(codi)
                    VINCLES[codi] = {"curs_id": curs["id"], "nom": curs["nom"]}
                    per_curs[curs["id"]] = codi
                ja = next((c for c in propies if c["codi"] == codi), None)
                if ja is None and len(propies) < MAX_CLASSES_DOCENT:
                    ja = {"codi": codi, "nom": (curs["nom"] or f"Classe {codi}")[:80]}
                    propies.append(ja)
                out.append({"codi": codi, "nom": ja["nom"] if ja else curs["nom"][:80], "curs_id": curs["id"], "nova": nova})
            DOCENTS[k] = propies
        return {"classes": out}

    @r.get("/api/classroom/cursos")
    def cursos(req: Request):
        return {"cursos": crida(cr.cursos, sessio(req))}

    @r.post("/api/classroom/vincula")
    def vincula(v: Vincle, req: Request):
        s = sessio(req)
        curs = next((c for c in crida(cr.cursos, s) if c.get("id") == v.curs_id), None)
        if curs is None:
            raise HTTPException(404, "No trobo aquest curs entre els teus de Classroom.")
        VINCLES[_codi(v.classe)] = {"curs_id": curs["id"], "nom": curs["nom"]}
        return {"vincle": VINCLES[_codi(v.classe)]}

    def curs_vinculat(classe: str) -> str:
        v = VINCLES.get(classe)
        if not v:
            raise HTTPException(409, "Vincula primer aquesta classe amb un curs de Classroom.")
        return v["curs_id"]

    @r.post("/api/classroom/tasca")
    def tasca(t: Tasca, req: Request):
        s, classe = sessio(req), _codi(t.classe)
        deure = next((x for x in PROGRES.tasques(classe) if x.get("id") == t.tasca), None) if t.tasca else None
        if t.tasca and deure is None:
            raise HTTPException(404, "Aquesta tasca ja no hi és.")
        c = contes.conte(deure["conte"] if deure else t.conte)
        if not c:
            raise HTTPException(404, "No trobo aquest conte.")
        prefix = t.titol.strip()[:60] or (f"Grup {deure['grup']}" if deure and deure["grup"] else "")
        titol = f"{prefix + ' · ' if prefix else ''}Llegim: {c['titol']}"
        enllac = f"{base(req)}/static/llegir/index.html?conte={c['id']}&classe={classe}"
        desc = (f"Llegeix «{c['titol']}» en veu alta a Saltacontes. Entra amb el teu nom i el codi de classe {classe}. "
                "Després fes-ne els jocs i parla amb el seu personatge.")
        if deure and deure.get("nota"):
            desc = f"{deure['nota']}\n\n{desc}"
        if deure and deure["grup"]:
            desc += f"\n\nÉs per al grup {deure['grup']}: a Classroom pots triar només els seus alumnes."
        data = deure["data"] if deure else None
        res = crida(cr.crea_tasca, s, curs_vinculat(classe), titol=titol, descripcio=desc, enllac=enllac, data=data)
        item = apunta(classe, "tasca", titol, res)
        if deure:
            PROGRES.actualitza_tasca(classe, deure["id"], classroom=item)
        return {"tasca": item}

    @r.post("/api/classroom/informe")
    def informe(i: Informe, req: Request):
        s, classe = sessio(req), _codi(i.classe)
        enllac = f"{base(req)}/static/mestre/index.html?classe={classe}"
        titol = f"Informe de seguiment Saltacontes · {time.strftime('%d/%m/%Y')}"
        res = crida(cr.crea_tasca, s, curs_vinculat(classe), titol=titol, descripcio=text_informe(classe, enllac),
                    enllac=enllac, esborrany=True)
        return {"informe": apunta(classe, "informe", titol, res)}

    return r
