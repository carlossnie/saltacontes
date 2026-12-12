"""Hardening of Parlar, Jocs, and shared comu URL/session helpers (#413):
malformed/oversized inputs, control chars, read-only GETs, minors' privacy, and XSS/URL sanitization.
"""

from __future__ import annotations

import base64
import json
import logging
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.models import Models
from app.core.models.mock import MockASR, MockLLM, MockMT, MockTTS
from app.domain.progres import PROGRES
from app.features.parlar import explica, respon
from app.main import app, ctx
from conftest import ScriptedLLM

client = TestClient(app, raise_server_exceptions=False)
ROOT = Path(__file__).resolve().parents[1]
C = "drac-petit"


def _classe() -> str:
    return "PJ" + uuid.uuid4().hex[:8].upper()


# ---------- Parlar: input validation & bounds (zero 500s) ----------

def test_parlar_conte_id_validation():
    assert client.get(f"/api/parlar/{'x' * 80}").status_code == 422
    assert client.get("/api/parlar/no-existeix").status_code == 404
    assert client.get("/api/parlar/..%2F..%2Fetc%2Fpasswd").status_code == 404
    assert client.post("/api/parlar/explica", data={"conte": "", "text": "hola"}).status_code == 422
    assert client.post("/api/parlar/explica", data={"conte": "   ", "text": "hola"}).status_code == 422
    assert client.post("/api/parlar/explica", data={"conte": "x" * 80, "text": "hola"}).status_code == 422
    assert client.post("/api/parlar/explica", data={"conte": "no-existeix", "text": "hola"}).status_code == 404


def test_parlar_rejects_empty_oversized_and_control_text():
    assert client.post("/api/parlar/explica", data={"conte": C, "text": ""}).status_code == 400
    assert client.post("/api/parlar/explica", data={"conte": C, "text": "   "}).status_code == 400
    # Moderate long text is bounded to 1000 chars; huge payload (>10000) is rejected with 422.
    r_long = client.post("/api/parlar/explica", data={"conte": C, "text": "a" * 1200})
    assert r_long.status_code == 200 and len(r_long.json()["sentit"]) == 1000
    assert client.post("/api/parlar/explica", data={"conte": C, "text": "a" * 10001}).status_code == 422
    assert client.post("/api/parlar/explica", data={"conte": C, "text": "hola\x00mon"}).status_code == 422
    assert client.post("/api/parlar/explica", data={"conte": C, "text": "<script>alert(1)</script>"}).status_code == 422

    assert client.post("/api/parlar/respon", data={"conte": C, "pregunta": "0", "text": ""}).status_code == 400
    assert client.post("/api/parlar/respon", data={"conte": C, "pregunta": "0", "text": "a" * 10001}).status_code == 422
    assert client.post("/api/parlar/respon", data={"conte": C, "pregunta": "0", "text": "ok\x07"}).status_code == 422


@pytest.mark.parametrize("pregunta", ["-1", "99", "abc", "", "1.5"])
def test_parlar_respon_rejects_invalid_pregunta(pregunta):
    r = client.post("/api/parlar/respon", data={"conte": C, "pregunta": pregunta, "text": "al bosc"})
    assert r.status_code in (400, 404, 422)


def test_parlar_audio_edge_cases():
    # Empty audio -> 400
    r_empty = client.post("/api/parlar/explica", data={"conte": C}, files={"audio": ("a.webm", b"", "audio/webm")})
    assert r_empty.status_code == 400

    # Malformed multipart -> 400
    r_bad = client.post("/api/parlar/explica", content=b"not-multipart", headers={"content-type": "multipart/form-data"})
    assert r_bad.status_code == 400

    # Weird part content-type is sanitized instead of crashing. The body is built by hand: newer httpx clients refuse
    # to send a control character in a multipart header, but a raw request (curl, a hostile client) still can.
    frontera = "saltacontesfrontera"
    cos = (
        f'--{frontera}\r\nContent-Disposition: form-data; name="conte"\r\n\r\n{C}\r\n'
        f'--{frontera}\r\nContent-Disposition: form-data; name="audio"; filename="a.webm"\r\n'
        "Content-Type: audio/webm; codecs=opus\x0bX-Inject: 1\r\n\r\n"
    ).encode() + b"\x1aE\xdf\xa3" + f"\r\n--{frontera}--\r\n".encode()
    r_mime = client.post("/api/parlar/explica", content=cos,
                         headers={"content-type": f"multipart/form-data; boundary={frontera}"})
    assert r_mime.status_code == 200


def test_parlar_strips_control_chars_from_model_and_asr(monkeypatch):
    m = Models(asr=MockASR(), llm=MockLLM(), mt=MockMT(), tts=MockTTS())
    monkeypatch.setattr(ctx.models, "asr", m.asr)
    monkeypatch.setattr(m.asr, "transcribe", lambda *a, **k: "el drac\x00\x07 al bosc")
    r = client.post("/api/parlar/explica", data={"conte": C}, files={"audio": ("a.webm", b"\x1aE\xdf\xa3", "audio/webm")})
    assert r.status_code == 200
    assert "\x00" not in r.json()["sentit"] and "\x07" not in r.json()["sentit"]

    from app.domain import contes

    c = contes.conte(C)
    llm = ScriptedLLM({"parlar_explica": json.dumps({"resposta": "Molt\x00 bé!\x07", "preguntes": [0, 1]}),
                       "parlar_respon": json.dumps({"encert": True, "resposta": "Genial\x00!"})})
    e = explica(llm, c, "drac")
    assert e["resposta"] == "Molt bé!"
    res = respon(llm, c, 0, "bosc")
    assert res["resposta"] == "Genial!"


# ---------- Parlar: privacy (never persist raw audio or child text in logs or memory) ----------

def test_parlar_never_persists_text_or_audio_in_memory_or_logs(monkeypatch, caplog):
    secret_text = "el drac guarda un secret unic zxq987654"
    secret_audio = b"RIFF-parlar-secret-audio-bytes-999"
    before = repr(PROGRES.__dict__)

    # Even if the LLM raises an exception containing the child's text, logs must not echo it.
    m = Models(asr=MockASR(), llm=MockLLM(), mt=MockMT(), tts=MockTTS())
    monkeypatch.setattr(ctx.models, "llm", m.llm)

    def boom(*args, **kwargs):
        raise RuntimeError(f"upstream failed on: {secret_text}")

    monkeypatch.setattr(m.llm, "chat", boom)

    with caplog.at_level(logging.INFO):
        r1 = client.post("/api/parlar/explica", data={"conte": C, "text": secret_text})
        r2 = client.post("/api/parlar/respon", data={"conte": C, "pregunta": "0", "text": secret_text})
        r3 = client.post("/api/parlar/explica", data={"conte": C}, files={"audio": ("v.webm", secret_audio, "audio/webm")})

    assert r1.status_code == 200 and r2.status_code == 200 and r3.status_code == 200
    assert repr(PROGRES.__dict__) == before
    assert secret_text not in caplog.text
    assert "parlar-secret-audio-bytes" not in caplog.text


# ---------- Jocs: input validation & bounds (zero 500s) ----------

def test_jocs_preguntes_and_resposta_validation():
    assert client.get("/api/jocs/preguntes/no-existeix").status_code == 404
    assert client.get(f"/api/jocs/preguntes/{'x' * 80}").status_code == 422

    c = _classe()
    # Out-of-range opcio -> 422 (must not record progress)
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 0, "opcio": -1, "alumne": "A", "classe": c}).status_code == 422
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 0, "opcio": 99, "alumne": "A", "classe": c}).status_code == 422
    # Out-of-range pregunta -> 404
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": -1, "opcio": 0, "alumne": "A", "classe": c}).status_code == 404
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 99, "opcio": 0, "alumne": "A", "classe": c}).status_code == 404
    # Empty/oversized alumne or classe -> 422
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 0, "opcio": 0, "alumne": "", "classe": c}).status_code == 422
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 0, "opcio": 0, "alumne": "a" * 50, "classe": c}).status_code == 422
    assert client.post("/api/jocs/resposta", json={"conte": C, "pregunta": 0, "opcio": 0, "alumne": "A", "classe": "c" * 25}).status_code == 422
    assert PROGRES.classe(c) == {}


def test_jocs_partida_validation_and_bounds():
    c = _classe()
    assert client.post("/api/jocs/partida", json={"joc": "desconegut", "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "encerts": -1, "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "intents": -5, "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "paraules": ["gat"] * 101, "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "paraules": ["x" * 50], "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "paraules": ["gat\x00"], "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "alumne": "   ", "classe": c}).status_code == 422
    assert client.post("/api/jocs/partida", json={"joc": "troba", "alumne": "A", "classe": "   "}).status_code == 422
    assert client.post("/api/jocs/partida", content=b"{bad json", headers={"content-type": "application/json"}).status_code in (400, 422)
    assert PROGRES.classe(c) == {}


def test_jocs_query_params_and_read_only_gets():
    c = _classe()
    # Oversized / empty / control query params -> 422
    for url in ("/api/jocs/vocabulari", "/api/jocs/repas"):
        assert client.get(url, params={"alumne": "", "classe": c}).status_code == 422
        assert client.get(url, params={"alumne": "a" * 50, "classe": c}).status_code == 422
        assert client.get(url, params={"alumne": "A", "classe": "c" * 25}).status_code == 422
        assert client.get(url, params={"alumne": "A\x00B", "classe": c}).status_code == 422
    assert client.get("/api/jocs/vocabulari", params={"llengua": "es\x00", "classe": c}).status_code == 422

    # Unknown or long language falls back safely to "es"
    r_lang = client.get("/api/jocs/vocabulari", params={"llengua": "xx", "alumne": "Fantasma", "classe": c})
    assert r_lang.status_code == 200 and r_lang.json()["llengua"] == "es"
    r_long_lang = client.get("/api/jocs/vocabulari", params={"llengua": "x" * 250, "alumne": "Fantasma", "classe": c})
    assert r_long_lang.status_code == 200 and r_long_lang.json()["llengua"] == "es"

    # Both GET endpoints must be strictly read-only (never create phantom pupils in memory)
    r_rep = client.get("/api/jocs/repas", params={"alumne": "Fantasma", "classe": c})
    assert r_rep.status_code == 200 and r_rep.json() == {"consultades": [], "encallades": []}
    assert PROGRES.classe(c) == {}


def test_jocs_partida_never_persists_child_free_text():
    c = _classe()
    secret = "paraulasecreta999"
    r = client.post(
        "/api/jocs/partida",
        json={"joc": "completa", "encerts": 2, "intents": 3, "paraules": ["gat", secret, "poma"],
              "alumne": "Nora", "classe": c},
    )
    assert r.status_code == 200
    a = PROGRES.busca(c, "Nora")
    assert a is not None
    assert set(a.practicades) == {"gat", "poma"}
    assert secret not in repr(a)


# ---------- Frontend comu helpers: XSS, URL, and query-param hardening ----------

def test_comu_helpers_have_no_unsafe_innerhtml_with_query_params():
    for rel in ("frontend/comu/classroom.js", "frontend/comu/api.js"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "innerHTML" not in src, f"Unexpected innerHTML in {rel}"
    cap = (ROOT / "frontend/comu/capcalera.js").read_text(encoding="utf-8")
    # Only the whitelisted capSVG avatar uses innerHTML; never user text or query params.
    assert cap.count("innerHTML") == 1 and "capSVG(ajust(\"avatar\"))" in cap


def _b64(rel: str) -> str:
    return base64.b64encode((ROOT / rel).read_bytes()).decode("ascii")


@pytest.mark.skipif(not shutil.which("node"), reason="Node is optional")
def test_classroom_js_rejects_unsafe_urls_and_sanitizes():
    mod = _b64("frontend/comu/classroom.js")
    script = f'''
globalThis.location = {{ origin: "https://saltacontes.example", search: "?classe=<script>alert(1)</script>" }};
const m = await import("data:text/javascript;base64,{mod}");
for (const bad of ["javascript:alert(1)", "data:text/html,<svg>", "https://evil.example/", "//evil.example/", "", "   ", null, "/a\\x00b"]) {{
  let ok = false;
  try {{ m.enllacSaltacontes(bad); }} catch {{ ok = true; }}
  if (!ok) throw Error("enllacSaltacontes accepted: " + String(bad));
}}
for (const bad of ["javascript:alert(1)", "data:text/html,x", "vbscript:msgbox(1)", "", null, "https://saltacontes.example/\\x00"]) {{
  let ok = false;
  try {{ m.enllacClassroom({{ url: bad }}); }} catch {{ ok = true; }}
  if (!ok) throw Error("enllacClassroom accepted: " + String(bad));
}}
const share = new URL(m.enllacClassroom({{
  url: "https://saltacontes.example/static/llegir/?conte=drac-petit",
  titol: "Hola\\x00",
  text: "Cos\\x07",
  tipus: "evil",
}}));
if (share.origin !== "https://classroom.google.com") throw Error("bad share origin");
if (share.searchParams.get("title") !== "Hola" || share.searchParams.get("body") !== "Cos") throw Error("ctrl not stripped");
if (share.searchParams.has("itemtype")) throw Error("unknown itemtype accepted");
'''
    subprocess.run(["node", "--input-type=module", "-e", script], check=True, capture_output=True)


@pytest.mark.skipif(not shutil.which("node"), reason="Node is optional")
def test_api_js_sanitizes_query_params_profile_and_paths():
    mod = _b64("frontend/comu/api.js")
    # Stub micro.js import by stripping the re-export line for isolated Node verification
    src = (ROOT / "frontend/comu/api.js").read_text(encoding="utf-8")
    src = src.replace('export { mantenPerGravar } from "./micro.js";', "")
    mod = base64.b64encode(src.encode("utf-8")).decode("ascii")
    script = f'''
const store = new Map([
  ["alumne", "  <b>Aya</b>\\x00  "],
  ["classe", "<script>x</script>"],
  ["llengua", "es;drop"],
  ["accent", "javascript:1"],
  ["estil", "../evil"],
]);
globalThis.localStorage = {{
  getItem: (k) => store.has(k) ? store.get(k) : null,
  setItem: (k, v) => store.set(k, String(v)),
}};
globalThis.location = {{ origin: "https://saltacontes.example", search: "?classe=<img src=x>" }};
const m = await import("data:text/javascript;base64,{mod}");
// Malicious ?classe= must not overwrite localStorage
if (store.get("classe") === "<img src=x>") throw Error("bad classe stored");
const p = m.perfil();
if (p.alumne.includes("<") || p.alumne.includes(">") || p.alumne.includes("\\x00")) throw Error("unsafe alumne: " + p.alumne);
if (p.classe !== "DEMO" || p.llengua !== "es" || p.accent !== "central" || p.estil !== "drac_pintat") {{
  throw Error("unsafe profile fallback: " + JSON.stringify(p));
}}
// Query param sanitizer handles ?pagina=, ?classe=, ?conte=, ?estil=, ?nivell=
const q = "?pagina=<script>1</script>&classe=3B&conte=drac-petit&estil=bad/style&nivell=2";
if (m.parametreSegur("classe", {{ regex: /^[\\p{{L}}\\p{{N}}_-]{{1,20}}$/u, search: q }}) !== "3B") throw Error("classe");
if (m.parametreSegur("conte", {{ regex: /^[a-z0-9-]+$/, search: q }}) !== "drac-petit") throw Error("conte");
if (m.parametreSegur("estil", {{ regex: /^[a-z0-9_-]+$/, defecte: "drac_pintat", search: q }}) !== "drac_pintat") throw Error("estil");
if (m.parametreSegur("nivell", {{ regex: /^[1-3]$/, search: q }}) !== "2") throw Error("nivell");
if (m.parametreSegur("pagina", {{ search: q }}).includes("<")) throw Error("pagina");
// api() must reject javascript: and cross-origin URLs
for (const bad of ["javascript:alert(1)", "https://evil.example/api/estat", "//evil.example/api/estat", ""]) {{
  let rejected = false;
  try {{ await m.api(bad); }} catch {{ rejected = true; }}
  if (!rejected) throw Error("api() accepted: " + bad);
}}
'''
    subprocess.run(["node", "--input-type=module", "-e", script], check=True, capture_output=True)


@pytest.mark.skipif(not shutil.which("node"), reason="Node is optional")
def test_capcalera_js_urlsegura_rejects_javascript_and_external_urls():
    src = (ROOT / "frontend/comu/capcalera.js").read_text(encoding="utf-8")
    # Extract urlSegura standalone to test without DOM/browser imports
    start = src.index("const CTRL_RE =")
    end = src.index("\nconst nou =")
    snippet = src[start:end]
    mod = base64.b64encode(snippet.encode("utf-8")).decode("ascii")
    script = f'''
globalThis.location = {{ origin: "https://saltacontes.example" }};
const {{ urlSegura }} = await import("data:text/javascript;base64,{mod}");
if (urlSegura("/") !== "/") throw Error("root rejected");
if (urlSegura("/static/llegir/biblioteca.html?nivell=1") !== "/static/llegir/biblioteca.html?nivell=1") throw Error("valid path rejected");
for (const bad of ["javascript:alert(1)", "JAVASCRIPT:alert(1)", "data:text/html,<script>", "https://evil.example/", "//evil.example/x", "/a\\x00b", "", null]) {{
  if (urlSegura(bad) !== null) throw Error("unsafe URL accepted: " + String(bad));
}}
'''
    subprocess.run(["node", "--input-type=module", "-e", script], check=True, capture_output=True)
