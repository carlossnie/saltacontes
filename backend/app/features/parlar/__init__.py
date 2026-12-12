"""Parlar: the child retells a tale by voice to one of its characters, who then asks 2-3 of the tale's questions.

Whisper hears the child (audio never stored); ALIA reacts kindly and picks the questions about what the retelling
left out (`parlar_explica`), then judges each spoken answer against the pinned one (`parlar_respon`). Every reply is
validated; without the model, rules match tale words and the pinned answers. API: docs/API.md#parlar.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ...core.api import read_audio
from ...core.audio_conv import transcriu_async
from ...core.context import Context
from ...core.interactive import interactiu
from ...core.consens import ask_json_consens
from ...core.models import ModelBusy, ModelError
from ...core.security import heavy
from ...domain import contes
from ...domain.cataleg import formes, ids
from ...domain.text import parells, per_al_model, tokens

log = logging.getLogger(__name__)

MAX_PREGUNTES = 3
# Kind replies when Whisper cannot hear the child: the flow stays on the same step (`repeteix`), typed mode offered.
NO_SENTIT = "Ui, ara no t'he pogut sentir bé. M'ho tornes a dir, o m'ho escrius a «Sense micròfon»?"
OCUPAT = "Ara mateix hi ha molts nens parlant amb mi. Torna-ho a provar d'aquí a una estona, o escriu-m'ho!"
BUIT = "No t'he sentit cap paraula. M'ho tornes a dir una mica més fort?"
MAX_RESPOSTA = 300  # characters of a model reply read aloud to a child
MAX_TEXT = 1000  # characters kept from a child's typed or spoken turn
MAX_TEXT_RAW = 10000  # hard cap before rejecting as oversized payload (matches SafeInputRoute)
MAX_CONTE_ID = 64
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MIME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9!#$&^_.+-]{0,30}/[a-zA-Z0-9][a-zA-Z0-9!#$&^_.+-]{0,30}$")
# Short function words that never count as "remembering" the tale (normalised, no accents).
BUIDES = {"el", "la", "els", "les", "un", "una", "uns", "unes", "i", "o", "de", "del", "dels", "a", "al", "als",
          "en", "per", "que", "qui", "es", "se", "va", "van", "hi", "ha", "havia", "amb", "mes", "molt", "no", "si",
          "perque", "com", "on", "quan", "seu", "seva", "li", "ho", "ell", "ella", "dia", "vegada", "llavors",
          "despres", "des", "tot", "tota", "estava", "era", "tenia", "posar", "creus", "sobre", "jo", "em", "me"}


def _neteja_control(text: str) -> str:
    return _CTRL_RE.sub("", text)


def _conte(conte_id: str) -> dict:
    if not isinstance(conte_id, str) or not conte_id.strip() or len(conte_id) > MAX_CONTE_ID or _CTRL_RE.search(conte_id):
        raise HTTPException(422, "Conte no vàlid.")
    c = contes.conte(conte_id)
    if not c:
        raise HTTPException(404, "No trobo aquest conte.")
    if not c["preguntes"]:
        raise HTTPException(404, "Aquest conte encara no té preguntes.")
    return c


def _claus(text: str) -> set[str]:
    """Content words of a text: catalogue words become their id (so "trista" meets "trist"), others stay as is."""
    out = set()
    for t in tokens(text):
        cands = formes().get((t,))
        if cands:
            out.add(cands[0][1])
        elif len(t) > 2 and t not in BUIDES:
            out.add(t)
    return out


def personatge(c: dict) -> dict:
    """The tale's protagonist (the character on most scenes), named as the tale writes it ("el drac")."""
    vist = Counter(p["id"] for f in c["frases"] for p in (f["escena"] or {}).get("personatges", []))
    if not vist:
        return {"id": None, "nom": "el conte"}
    pid = vist.most_common(1)[0][0]
    ps = parells(" ".join(f["text"] for f in c["frases"]))
    noms = []
    for i, (n, w) in enumerate(ps):
        if (formes().get((n,)) or [(None, None)])[0][1] == pid:
            art = ps[i - 1][0] if i and ps[i - 1][0] in ("el", "la", "l") else ""
            noms.append(f"l'{w.lower()}" if art == "l" else f"{art} {w.lower()}".strip())
    # Prefer "el drac" (definite article) over "un drac petit"'s bare "drac".
    return {"id": pid, "nom": next((x for x in noms if " " in x or "'" in x), noms[0] if noms else pid)}


def escena(c: dict, pid: Optional[str], emocio: Optional[str]) -> Optional[dict]:
    """The character alone on the tale's first place, talking, with the emotion of its reply."""
    if not pid:
        return None
    lloc = next((f["escena"]["lloc"] for f in c["frases"] if f["escena"] and f["escena"].get("lloc")), None)
    return {"text": "", "lloc": lloc, "personatges": [{"id": pid, "emocio": emocio}],
            "accions": [{"qui": pid, "fa": "parlar", "relacio": None, "desti": None}]}


def _text_model(d: Optional[dict], clau: str) -> Optional[str]:
    v = d.get(clau) if d else None
    if not isinstance(v, str):
        return None
    v = _neteja_control(v).strip()
    if not 0 < len(v) <= MAX_RESPOSTA:
        return None
    try:
        v.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return v


def _tria(d: Optional[dict], n: int) -> list[int]:
    """The model's valid question numbers, in its order, without repeats."""
    tria = d.get("preguntes") if d and isinstance(d.get("preguntes"), list) else []
    return list(dict.fromkeys(i for i in tria if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n))


def explica(llm, c: dict, sentit: str) -> dict:
    """React to a retelling and choose the questions: ALIA when its reply is valid, rules otherwise."""
    qs = c["preguntes"]
    nom = personatge(c)["nom"]
    dit = _claus(sentit)
    recordats = sorted(dit & _claus(" ".join(f["text"] for f in c["frases"])))
    coses = [w for w in recordats if w in ids("personatges") | ids("llocs")]
    peticio = (f"Ets {nom}.\nConte:\n" + "\n".join(f["text"] for f in c["frases"])
               + f"\n\nEl que ha explicat l'infant:\n{per_al_model(sentit)}\n\nPreguntes:\n"
               + "\n".join(f"{i}. {q['pregunta']} (resposta: {q['opcions'][q['correcta']]})" for i, q in enumerate(qs)))
    # Parallel samples vote on the questions to ask; only kind, valid replies vote (core.consens).
    d = None if llm is None else ask_json_consens(
        llm, "parlar_explica", peticio, required=("resposta", "preguntes"), max_tokens=300,
        valid=lambda x: _text_model(x, "resposta") is not None,
        clau=lambda x: tuple(sorted(_tria(x, len(qs)))))
    resposta = _text_model(d, "resposta")
    tria = _tria(d, len(qs))
    via = "model" if resposta else "regles"
    if not 2 <= len(tria) <= MAX_PREGUNTES:
        # Rules: first the questions whose answer the child did not say, literal before inference, in tale order.
        no_dites = [i for i, q in enumerate(qs) if not _claus(q["opcions"][q["correcta"]]) & dit]
        resta = [i for i in range(len(qs)) if i not in no_dites]
        tria = sorted(no_dites, key=lambda i: qs[i]["tipus"] != "literal")[:MAX_PREGUNTES]
        tria = sorted(tria + resta[:max(0, min(2, len(qs)) - len(tria))])
    if not resposta:
        if coses:
            resposta = f"Que bé! M'has parlat de: {', '.join(coses[:4])}. Ara et faré unes preguntes."
        elif sentit.strip():
            resposta = "Gràcies per explicar-m'ho! Ara et faré unes preguntes."
        else:
            resposta = "No passa res! T'ajudo amb unes preguntes."
    return {"resposta": resposta, "via": via, "recordats": recordats,
            "preguntes": [{"n": i, "pregunta": qs[i]["pregunta"]} for i in tria],
            "emocio": "content" if recordats or via == "model" else "sorpres"}


def _encert_regles(q: dict, sentit: str) -> bool:
    """The answer names the pinned option's words, and no wrong option matches better."""
    dit = _claus(sentit)
    punts = [len(_claus(o) & dit) for o in q["opcions"]]
    return punts[q["correcta"]] > 0 and punts[q["correcta"]] == max(punts)


def respon(llm, c: dict, n: int, sentit: str) -> dict:
    """Kind feedback on a spoken answer: ALIA judges and phrases it when valid, rules otherwise."""
    q = c["preguntes"][n]
    bona = q["opcions"][q["correcta"]]
    peticio = (f"Ets {personatge(c)['nom']}.\nConte:\n" + "\n".join(f["text"] for f in c["frases"])
               + f"\n\nPregunta: {q['pregunta']}\nResposta del conte: {bona}\nResposta de l'infant: {per_al_model(sentit)}")
    # Parallel samples vote on `encert`: one sample misjudging a child's odd wording is outvoted. A tie goes to what
    # the rules found in the child's words (core.consens).
    per_regles = _encert_regles(q, sentit)
    d = None if llm is None else ask_json_consens(
        llm, "parlar_respon", peticio, required=("encert", "resposta"), max_tokens=200,
        valid=lambda x: isinstance(x["encert"], bool) and _text_model(x, "resposta") is not None,
        clau=lambda x: x["encert"], desempat=lambda k: float(k == per_regles))
    resposta = _text_model(d, "resposta")
    if resposta and isinstance(d["encert"], bool):
        encert, via = d["encert"], "model"
    else:
        encert, via = _encert_regles(q, sentit), "regles"
        resposta = f"Molt bé! {bona}." if encert else f"Bona idea! Al conte diu: {bona}."
    return {"resposta": resposta, "via": via, "encert": encert, "solucio": bona,
            "emocio": "content" if encert else "sorpres"}


def router(ctx: Context) -> APIRouter:
    r = APIRouter()
    heavy("/api/parlar/")

    async def _feedback(fn, *args):
        """ALIA's feedback within 8 s; on any model failure (outage, busy, timeout, bad reply) the rule path."""
        try:
            return await interactiu(8, fn, ctx.models.llm, *args)
        except ModelError as e:
            log.info("parlar: model unavailable (%s), rules", type(e).__name__)
        except Exception as e:  # noqa: BLE001 - a demo must never leave the child without an answer
            log.warning("parlar: unexpected model failure (%s), rules", type(e).__name__)
        return fn(None, *args)

    async def _sentit(audio: Optional[UploadFile], text: str):
        """(what the child said, kind retry message or None). Whisper on the audio (never stored, never logged),
        or the typed text (no-microphone mode)."""
        if audio is not None:
            data = await read_audio(audio)
            raw_mime = (audio.content_type or "").split(";", 1)[0].strip()
            mime = raw_mime if _MIME_RE.match(raw_mime) else "audio/webm"
            try:
                sentit = await transcriu_async(ctx.models.asr, data, mime)
            except ModelBusy:
                return "", OCUPAT
            except ModelError:
                return "", NO_SENTIT
            except Exception:  # noqa: BLE001 - e.g. an undecodable recording
                log.warning("parlar: transcription failed")
                return "", NO_SENTIT
            return _neteja_control(sentit or "").strip()[:MAX_TEXT], None
        if _CTRL_RE.search(text):
            raise HTTPException(422, "Entrada no vàlida.")
        if len(text) > MAX_TEXT_RAW:
            raise HTTPException(422, "El text és massa llarg.")
        if text.strip():
            return text.strip()[:MAX_TEXT], None
        raise HTTPException(400, "Explica-m'ho amb la teva veu.")

    def _repeteix(c: dict, missatge: str) -> dict:
        """Stay on the same step: the character kindly asks again (200, so the page keeps the talk going)."""
        return {"sentit": "", "resposta": missatge, "via": "regles", "repeteix": True, "emocio": "sorpres",
                "escena": escena(c, personatge(c)["id"], "sorpres")}

    @r.get("/api/parlar/{conte_id}")
    def inici(conte_id: str):
        c = _conte(conte_id)
        p = personatge(c)
        return {"personatge": p, "titol": c["titol"], "portada": c.get("portada"),
                "escena": escena(c, p["id"], "content"),
                "salutacio": f"Hola! Sóc {p['nom']} del conte «{c['titol']}». M'expliques el conte amb les teves paraules?"}

    @r.post("/api/parlar/explica")
    async def fes_explica(conte: str = Form(...), audio: Optional[UploadFile] = File(None), text: str = Form("")):
        c = _conte(conte)
        sentit, problema = await _sentit(audio, text)
        if problema:
            return _repeteix(c, problema)
        res = await _feedback(explica, c, sentit)
        return {**res, "sentit": sentit, "repeteix": False, "escena": escena(c, personatge(c)["id"], res["emocio"])}

    @r.post("/api/parlar/respon")
    async def fes_respon(conte: str = Form(...), pregunta: int = Form(...), audio: Optional[UploadFile] = File(None),
                         text: str = Form("")):
        c = _conte(conte)
        if not 0 <= pregunta < len(c["preguntes"]):
            raise HTTPException(404, "Aquesta pregunta no existeix.")
        sentit, problema = await _sentit(audio, text)
        if problema or not sentit:  # an empty answer is not a miss: ask again
            return _repeteix(c, problema or BUIT)
        res = await _feedback(respon, c, pregunta, sentit)
        return {**res, "sentit": sentit, "repeteix": False, "escena": escena(c, personatge(c)["id"], res["emocio"])}

    return r
