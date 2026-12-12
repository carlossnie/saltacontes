"""Google Classroom API client (idea-agnostic), for a teacher who signs in with Google (OAuth 2.0 web flow).

Two providers, picked by `CLASSROOM_PROVIDER`:
- `mock` (default): a fake teacher with two courses; nothing leaves the machine. Tests and demos.
- `google`: the real Classroom API with the OAuth client of the school's own Google Cloud project
  (`GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` in the backend's .env, never in git or the browser).

Scopes are the minimum for what the app does: list the teacher's courses, and create coursework (a published
assignment with a link, or a draft only teachers see). No roster, no student data is ever read.
Tokens live in memory, per signed-in browser session, and go when the server stops.
"""
from __future__ import annotations

import datetime
import itertools
import time
import urllib.parse
from dataclasses import dataclass, field
from typing import Optional

import httpx

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://classroom.googleapis.com/v1"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
SCOPES = (
    "openid", "email", "profile",  # who the teacher is: name and e-mail only (one-click sign-in)
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.students",
)


class ClassroomError(Exception):
    """A Classroom call failed; `missatge` is safe to show to the teacher."""

    def __init__(self, missatge: str, estat: int = 502):
        super().__init__(missatge)
        self.missatge = missatge
        self.estat = estat


@dataclass
class Sessio:
    """One teacher's sign-in (memory only)."""
    access_token: str = ""
    refresh_token: str = ""
    caduca: float = 0.0
    nom: str = ""
    correu: str = ""


@dataclass
class MockClassroom:
    """A fake Classroom: two courses; created coursework is kept in memory so the page can show it."""
    name: str = "mock"
    publicacions: list[dict] = field(default_factory=list)
    _ids: itertools.count = field(default_factory=lambda: itertools.count(1))

    configurat = True

    def url_autoritzacio(self, state: str, redirect_uri: str) -> str:
        q = urllib.parse.urlencode({"code": "mock-code", "state": state})
        return f"{redirect_uri}?{q}"

    def intercanvia(self, code: str, redirect_uri: str) -> Sessio:
        if code != "mock-code":
            raise ClassroomError("Codi d'autorització no vàlid.", 400)
        return Sessio(access_token="mock-token", caduca=time.time() + 3600, nom="Mestra de prova",
                      correu="mestra@prova.cat")

    def cursos(self, s: Sessio) -> list[dict]:
        return [{"id": "mock-5a", "nom": "5è A · Llengua (prova)", "seccio": "Curs de prova"},
                {"id": "mock-acollida", "nom": "Aula d'acollida (prova)", "seccio": "Curs de prova"}]

    def crea_tasca(self, s: Sessio, curs_id: str, *, titol: str, descripcio: str, enllac: str,
                   esborrany: bool = False, data: Optional[str] = None) -> dict:
        p = {"id": f"mock-{next(self._ids)}", "curs_id": curs_id, "titol": titol, "descripcio": descripcio,
             "enllac": enllac, "estat": "DRAFT" if esborrany else "PUBLISHED", "url": None, "t": time.time(),
             "data": data}
        self.publicacions.append(p)
        return {"id": p["id"], "estat": p["estat"], "url": None}


class GoogleClassroom:
    """The real Classroom API over plain HTTPS (httpx), no Google SDK."""
    name = "google"

    def __init__(self, client_id: str, client_secret: str, timeout: float = 20.0):
        self.client_id = client_id
        self.client_secret = client_secret
        self.timeout = timeout
        self.configurat = bool(client_id and client_secret)

    def url_autoritzacio(self, state: str, redirect_uri: str) -> str:
        if not self.configurat:
            raise ClassroomError("Classroom no està configurat: falten GOOGLE_CLIENT_ID i GOOGLE_CLIENT_SECRET.", 503)
        q = {"client_id": self.client_id, "redirect_uri": redirect_uri, "response_type": "code",
             "scope": " ".join(SCOPES), "state": state, "access_type": "offline", "include_granted_scopes": "true",
             "prompt": "consent"}
        return f"{AUTH_URL}?{urllib.parse.urlencode(q)}"

    def _token(self, dades: dict) -> dict:
        try:
            r = httpx.post(TOKEN_URL, data={**dades, "client_id": self.client_id,
                                            "client_secret": self.client_secret}, timeout=self.timeout)
        except httpx.HTTPError as e:
            raise ClassroomError("No puc parlar amb Google ara mateix.") from e
        if r.status_code != 200:
            raise ClassroomError("Google no ha acceptat l'inici de sessió. Torna-ho a provar.", 401)
        try:
            t = r.json()
            if not isinstance(t, dict) or not isinstance(t.get("access_token"), str) or not t["access_token"]:
                raise ValueError("no access_token")
            t["expires_in"] = float(t.get("expires_in", 3600))
        except (ValueError, TypeError) as e:  # never echo Google's body: it may carry tokens
            raise ClassroomError("Google ha respost d'una manera inesperada. Torna-ho a provar.") from e
        return t

    def intercanvia(self, code: str, redirect_uri: str) -> Sessio:
        t = self._token({"code": code, "redirect_uri": redirect_uri, "grant_type": "authorization_code"})
        s = Sessio(access_token=t["access_token"], refresh_token=str(t.get("refresh_token") or ""),
                   caduca=time.time() + t["expires_in"] - 60)
        s.nom, s.correu = self._qui(s.access_token)
        return s

    def _qui(self, token: str) -> tuple[str, str]:
        """The teacher's display name and e-mail from Google's userinfo; empty when unavailable (never fatal)."""
        try:
            r = httpx.get(USERINFO_URL, headers={"Authorization": f"Bearer {token}"}, timeout=self.timeout)
            d = r.json() if r.status_code == 200 else {}
        except (httpx.HTTPError, ValueError):
            return "", ""
        if not isinstance(d, dict):
            return "", ""
        return str(d.get("name") or d.get("given_name") or "")[:100], str(d.get("email") or "")[:200]

    def _vigent(self, s: Sessio) -> str:
        if s.access_token and time.time() < s.caduca:
            return s.access_token
        if not s.refresh_token:
            raise ClassroomError("La sessió de Google ha caducat: torna a connectar Classroom.", 401)
        t = self._token({"refresh_token": s.refresh_token, "grant_type": "refresh_token"})
        s.access_token, s.caduca = t["access_token"], time.time() + t["expires_in"] - 60
        return s.access_token

    def _crida(self, s: Sessio, metode: str, path: str, **kw) -> dict:
        try:
            r = httpx.request(metode, f"{API}{path}", headers={"Authorization": f"Bearer {self._vigent(s)}"},
                              timeout=self.timeout, **kw)
        except httpx.HTTPError as e:
            raise ClassroomError("No puc parlar amb Classroom ara mateix.") from e
        if r.status_code == 401:
            raise ClassroomError("La sessió de Google ha caducat: torna a connectar Classroom.", 401)
        if r.status_code == 403:
            raise ClassroomError("Google no et deixa fer-ho en aquest curs (has de ser-ne docent).", 403)
        if r.status_code >= 400:
            raise ClassroomError("Classroom no ha acceptat la petició.")
        if not r.content:
            return {}
        try:
            d = r.json()
        except ValueError as e:
            raise ClassroomError("Classroom ha respost d'una manera inesperada.") from e
        if not isinstance(d, dict):
            raise ClassroomError("Classroom ha respost d'una manera inesperada.")
        return d

    def cursos(self, s: Sessio) -> list[dict]:
        d = self._crida(s, "GET", "/courses", params={"teacherId": "me", "courseStates": "ACTIVE", "pageSize": 50})
        llista = d.get("courses")
        return [{"id": str(c["id"]), "nom": str(c.get("name") or ""), "seccio": str(c.get("section") or "")}
                for c in (llista if isinstance(llista, list) else []) if isinstance(c, dict) and c.get("id")]

    def crea_tasca(self, s: Sessio, curs_id: str, *, titol: str, descripcio: str, enllac: str,
                   esborrany: bool = False, data: Optional[str] = None) -> dict:
        cos = {"title": titol[:300], "description": descripcio[:28000], "workType": "ASSIGNMENT",
               "state": "DRAFT" if esborrany else "PUBLISHED", "materials": [{"link": {"url": enllac}}]}
        dia = data_valida(data)
        if dia:  # due date YYYY-MM-DD; Classroom wants dueDate + dueTime (UTC): 21:59 UTC ≈ end of the day in Catalonia
            cos["dueDate"] = {"year": dia.year, "month": dia.month, "day": dia.day}
            cos["dueTime"] = {"hours": 21, "minutes": 59}
        d = self._crida(s, "POST", f"/courses/{urllib.parse.quote(curs_id, safe='')}/courseWork", json=cos)
        return {"id": d.get("id"), "estat": d.get("state"), "url": d.get("alternateLink")}


def data_valida(data: Optional[str]) -> Optional[datetime.date]:
    """A due date `YYYY-MM-DD`, or None when missing or malformed (the assignment is then sent without one)."""
    try:
        return datetime.date.fromisoformat(data) if isinstance(data, str) and len(data) == 10 else None
    except ValueError:
        return None


def client(settings) -> MockClassroom | GoogleClassroom:
    if settings.classroom_provider == "google":
        return GoogleClassroom(settings.google_client_id, settings.google_client_secret, settings.request_timeout)
    return MockClassroom()


def caducada(s: Optional[Sessio]) -> bool:
    return s is None or (not s.access_token and not s.refresh_token)
