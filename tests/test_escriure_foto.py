"""The phone's photo button: /api/escriure/foto (core.ocr in memory, ALIA fixes reading errors only)."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.core import ocr
from app.features.escriure.foto import arregla, neteja, valida_text
from app.main import app, ctx
from conftest import ScriptedLLM

client = TestClient(app, raise_server_exceptions=False)
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


def envia(data=JPEG):
    return client.post("/api/escriure/foto", files={"imatge": ("p.jpg", data, "image/jpeg")})


def test_neteja_joins_lines_drops_noise_and_sentence_cases_capitals():
    cru = "EL DRAC VO-\nLA SOBRE EL\n|| ~~ ##\nCASTEL . LA NENA RIU\n"
    assert neteja(cru) == "El drac vola sobre el castel. La nena riu"
    assert neteja("el gat\x00 salta\n\n") == "el gat salta"
    assert neteja("|/=\n--\n") == ""


def test_valida_text_keeps_the_same_text_only():
    net = "el drac vo1a sobre el castel"
    assert valida_text(net, "el drac vola sobre el castel") == "el drac vola sobre el castel"
    assert valida_text(net, "Hi havia una vegada una princesa que vivia en un palau molt gran") is None
    assert valida_text(net, "") is None and valida_text(net, 42) is None


def test_arregla_uses_alia_and_falls_back_to_rules():
    llm = ScriptedLLM({"escriure_foto": json.dumps({"text": "el drac vola sobre el castel"})})
    assert arregla(llm, "el drac vo1a sobre el castel") == ("el drac vola sobre el castel", "model")
    assert arregla(ScriptedLLM({}), "el drac vo1a") == ("el drac vo1a", "regles")  # mock LLM never answers


def test_endpoint_reads_in_memory(monkeypatch):
    rebut = []
    monkeypatch.setattr(ocr, "disponible", lambda: True)
    monkeypatch.setattr(ocr, "llegeix", lambda data: rebut.append(data) or "EL GAT SALTA\nAL BOSC.")
    r = envia()
    assert r.status_code == 200
    assert r.json() == {"text": "El gat salta al bosc.", "via": "regles"}
    assert rebut == [JPEG]


def test_endpoint_model_path(monkeypatch):
    monkeypatch.setattr(ocr, "disponible", lambda: True)
    monkeypatch.setattr(ocr, "llegeix", lambda data: "la nena riu a1 bosc")
    monkeypatch.setattr(ctx.models, "llm", ScriptedLLM({"escriure_foto": json.dumps({"text": "la nena riu al bosc"})}))
    assert envia().json() == {"text": "la nena riu al bosc", "via": "model"}


def test_endpoint_errors(monkeypatch):
    assert envia(b"").status_code == 400
    assert envia(b"not an image at all").status_code == 400
    assert envia(JPEG + b"\x00" * ocr.MAX_IMATGE).status_code == 413
    monkeypatch.setattr(ocr, "disponible", lambda: False)
    r = envia()
    assert r.status_code == 503 and "Escriu-ho" in r.json()["error"]
    monkeypatch.setattr(ocr, "disponible", lambda: True)

    def falla(_):
        raise ocr.OcrError("x")

    monkeypatch.setattr(ocr, "llegeix", falla)
    assert envia().status_code == 503
    monkeypatch.setattr(ocr, "llegeix", lambda _: "|| ~~\n")
    assert envia().json() == {"text": "", "via": "regles"}


def test_ocr_module_without_tesseract(monkeypatch):
    monkeypatch.setenv("TESSERACT_CMD", "/no/such/tesseract")
    ocr._binari.cache_clear(); ocr.llengues.cache_clear()
    try:
        assert ocr.es_imatge(JPEG) and ocr.es_imatge(b"\x89PNG\r\n\x1a\n...") and not ocr.es_imatge(b"GIF89a")
        try:
            ocr.llegeix(JPEG)
        except ocr.OcrError:
            pass
        else:
            raise AssertionError("expected OcrError")
    finally:
        ocr._binari.cache_clear(); ocr.llengues.cache_clear()


def test_reads_a_page_the_phone_cleaned():
    """Pages photographed at an angle, in uneven light, with a drawing or ruled lines, after the phone's cleanup
    (tests/fixtures/ocr): the server's reader gets the sentences back."""
    from difflib import SequenceMatcher
    from pathlib import Path

    import pytest

    ocr._binari.cache_clear(); ocr.llengues.cache_clear()
    if not ocr.disponible():
        pytest.skip("Tesseract is not installed here")
    dir_ = Path(__file__).parent / "fixtures" / "ocr"
    norm = lambda s: " ".join("".join(c.lower() if c.isalnum() else " " for c in s).split())
    for nom, text in json.loads((dir_ / "textos.json").read_text(encoding="utf-8")).items():
        llegit = neteja(ocr.llegeix((dir_ / f"{nom}.png").read_bytes()))
        assert SequenceMatcher(None, norm(text), norm(llegit)).ratio() >= 0.9, (nom, llegit)
