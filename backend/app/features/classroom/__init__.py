"""Classroom: the teacher links a class to Google Classroom (#181). API: docs/API.md#classroom.

The teacher signs in with Google (OAuth web flow, `core.classroom`), links a Saltacontes class code to one of their
Classroom courses, publishes a tale as an assignment (a link to the tale with the class code), and sends the
follow-up report as a *draft* assignment, which in Classroom only teachers see. No roster and no child data is read
from Classroom; what goes there is links, the class code, and nicknames + numbers in the teacher-only draft.
Everything (tokens, links, history) is in memory. Without a Google client the share buttons of #167 still work.
"""
from __future__ import annotations

import secrets
import time
import urllib.parse

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from ...core.classroom import ClassroomError, Sessio, client
from ...core.context import Context
from ...domain import contes
from ...domain.progres import PROGRES
from ...domain.informe import text_informe

COOKIE = "sc_classroom"
SESSIONS: dict[str, Sessio] = {}  # browser session id -> teacher's Google sign-in (memory only)
ESTATS: dict[str, tuple[str, str, float]] = {}  # OAuth state -> (session id, class code, created)
VINCLES: dict[str, dict] = {}  # class code -> {"curs_id", "nom"}
HISTORIAL: dict[str, list[dict]] = {}  # class code -> what was sent to Classroom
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


class Informe(BaseModel):
    classe: str = Field(max_length=40)


def _codi(classe: str) -> str:
    return (classe or "").strip().upper()[:20] or "DEMO"


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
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

    @r.get("/api/classroom/connecta")
    def connecta(req: Request, classe: str = "DEMO"):
        sid = req.cookies.get(COOKIE) or secrets.token_urlsafe(24)
        state = secrets.token_urlsafe(24)
        ara = time.time()
        for k in [k for k, v in ESTATS.items() if ara - v[2] > 900]:
            del ESTATS[k]
        _limita(ESTATS, MAX_ESTATS)
        ESTATS[state] = (sid, _codi(classe), ara)
        resp = RedirectResponse(crida(cr.url_autoritzacio, state, redirect_uri(req)), status_code=303)
        resp.set_cookie(COOKIE, sid, httponly=True, samesite="lax", secure=req.url.scheme == "https", max_age=8 * 3600)
        return resp

    @r.get("/api/classroom/callback")
    def callback(req: Request, state: str = "", code: str = "", error: str = ""):
        dades = ESTATS.pop(state, None)
        if not dades or dades[0] != req.cookies.get(COOKIE):
            raise HTTPException(400, "Aquest inici de sessió no és vàlid o ha caducat. Torna-ho a provar.")
        sid, classe, _ = dades
        desti = f"/static/mestre/index.html?classe={urllib.parse.quote(classe, safe='')}&classroom=1"
        if error or not code:
            return RedirectResponse(desti + "&classroom_error=1", status_code=303)
        nova = crida(cr.intercanvia, code, redirect_uri(req))
        SESSIONS.pop(sid, None)
        _limita(SESSIONS, MAX_SESSIONS)
        SESSIONS[sid] = nova
        return RedirectResponse(desti, status_code=303)

    @r.post("/api/classroom/desconnecta")
    def desconnecta(req: Request):
        SESSIONS.pop(req.cookies.get(COOKIE, ""), None)
        return {"connectat": False}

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
