"""CatDecide-1 client: `/systemone` form, and the event gateway's chat form after a 404."""

import httpx
import pytest

from backend.app.core.models.catdecide import CatDecide

TIPUS = {"dada": "Afirmació amb una xifra que es pot comprovar", "opinio": "Opinió o valoració personal",
         "promesa": "Promesa o compromís de futur"}


def _decisor(monkeypatch, choice, decided=True, status=200):
    seen = {}

    def post(url, **kw):
        import json
        seen["url"], seen["body"] = url, json.loads(kw["content"])
        return httpx.Response(status, json={"answers": {"q": {"choice": choice, "confidence": 0.9, "decided": decided}}},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return CatDecide("https://gw/v1", "catdecide-1", "k"), seen


def test_request_shape(monkeypatch):
    d, seen = _decisor(monkeypatch, "dada")
    r = d.tria("x", {"a": "A", "b": "B"})
    assert seen["url"] == "https://gw/v1/systemone"
    assert seen["body"]["model"] == "catdecide-1" and seen["body"]["questions"]["q"]["type"] == "choice"
    assert r.decided and r.choice == "dada"


# The event gateway has no /systemone: CatDecide answers through /chat/completions with a markdown table.
CHAT_TIPUS = ("**1. Quina opció descriu millor el text?**\n\n→ **Promesa o compromís de futur** (84.1 %)\n\n"
              "| Opció | Probabilitat |\n|---|---|\n| Promesa o compromís de futur | 84.1 % |")
CHAT_DOS = ("**1. Viu sol?**\n\n→ **No** (91.0 %)\n\n| Opció | Probabilitat |\n|---|---|\n| No | 91.0 % |\n\n"
            "**2. Nivell**\n\n→ **Normal** (55.0 %)\n\n| Opció | Probabilitat |\n|---|---|\n| Normal | 55.0 % |")


def _chat_gateway(monkeypatch, content):
    calls = []

    def post(url, **kw):
        import json
        calls.append((url, json.loads(kw["content"])))
        if url.endswith("/systemone"):
            return httpx.Response(404, json={"error": "not found"}, request=httpx.Request("POST", url))
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": content}}]},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return CatDecide("https://gw/v1", "catdecide-1", "k"), calls


def test_chat_form_after_404(monkeypatch):
    d, calls = _chat_gateway(monkeypatch, CHAT_TIPUS)
    r = d.tria("Farem\n200 pisos; nous.", TIPUS)
    assert r.choice == "promesa" and r.decided
    assert [u for u, _ in calls] == ["https://gw/v1/systemone", "https://gw/v1/chat/completions"]
    prompt = calls[1][1]["messages"][0]["content"]
    assert prompt.splitlines()[0] == "Text: Farem 200 pisos; nous."  # one line: the state cannot open a question
    assert "Opcions: " + "; ".join(TIPUS.values()) in prompt
    d.tria("Una altra frase.", TIPUS)
    assert calls[-1][0].endswith("/chat/completions") and len(calls) == 3  # remembers the gateway has no /systemone


def test_chat_form_yes_no_score_and_threshold(monkeypatch):
    d, calls = _chat_gateway(monkeypatch, CHAT_DOS)
    r = d.pregunta("Visc amb la meva filla.", {"sol": {"type": "noul", "question": "Viu sol?"},
                                               "nivell": {"type": "score", "criteria": ["Baixa", "Normal", "Alta"]}})
    assert r["sol"].choice == "false" and r["sol"].decided
    assert r["nivell"].choice == "1" and not r["nivell"].decided  # 55 % < DECIDED_MIN
    prompt = calls[-1][1]["messages"][0]["content"]
    assert "Pregunta: Viu sol?" in prompt and "Nivells: Baixa; Normal; Alta" in prompt


def test_chat_form_unknown_option_is_undecided(monkeypatch):
    d, _ = _chat_gateway(monkeypatch, CHAT_TIPUS)
    r = d.tria("x", {"a": "Una cosa", "b": "Una altra"})
    assert r.choice is None and not r.decided
