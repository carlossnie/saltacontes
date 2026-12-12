"""Swappable model layer (code only, no weights).

`build_models(settings)` picks one implementation per piece from `*_PROVIDER`:
- mock (default): no network; the LLM never answers, so every flow runs on rules.
- aina: the event gateway (HelmCode). The normal path for ASR, LLM, MT and TTS.
- local: a server on our machine (any OpenAI-compatible URL for LLM/MT; a Matxa server that answers WAV for TTS,
  e.g. the 4-accent Matxa the gateway lacks).
A piece whose provider is not configured falls back to mock with a warning.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from .base import ASR, LLM, MATXA_VOICES, MT, TTS, ModelBusy, ModelError
from .mock import MockASR, MockLLM, MockMT, MockTTS

log = logging.getLogger(__name__)

__all__ = ["ASR", "LLM", "MT", "TTS", "MATXA_VOICES", "ModelBusy", "ModelError", "Models", "build_models"]


@dataclass
class Models:
    asr: ASR
    llm: LLM
    mt: MT
    tts: TTS
    decisor: object = None  # catdecide.CatDecide; None = rules only

    def describe(self) -> dict[str, str]:
        d = {k: getattr(getattr(self, k), "name", type(getattr(self, k)).__name__) for k in ("asr", "llm", "mt", "tts")}
        d["decisor"] = getattr(self.decisor, "name", "regles")
        return d


# `*_PROVIDER=aina` + HELMCODE_API_KEY is the whole switch (the event gateway). An explicit AINA_<PIECE>_URL still wins
# (older per-model endpoints). ALIA and Prelude reason by default: switch it off for our short JSON answers.
_NO_THINKING = {"chat_template_kwargs": {"enable_thinking": False}}


def _gateway(s) -> bool:
    return bool(s.helmcode_api_key and s.helmcode_base_url)


def _asr(s) -> ASR:
    from .http_models import GatewayASR, HFEndpointASR

    if s.asr_provider == "aina":
        if s.aina_asr_url:
            return HFEndpointASR(s.aina_asr_url, s.helmcode_api_key, s.request_timeout)
        if _gateway(s):
            return GatewayASR(s.helmcode_base_url, s.gateway_asr_model, s.helmcode_api_key, s.request_timeout)
    return MockASR()


def _llm(s) -> LLM:
    llm = _llm_base(s)
    if not isinstance(llm, MockLLM):
        llm.consens = max(1, s.llm_consens)  # parallel samples per call, voted in core.consens (1 = off)
    return llm


def _llm_base(s) -> LLM:
    from .http_models import OpenAICompatLLM

    if s.llm_provider == "local":
        return OpenAICompatLLM(s.local_llm_url, s.local_llm_model, None, s.request_timeout)
    if s.llm_provider == "aina":
        if s.aina_llm_url:
            return OpenAICompatLLM(s.aina_llm_url, s.aina_llm_model, s.helmcode_api_key, s.request_timeout)
        if _gateway(s):
            return OpenAICompatLLM(s.helmcode_base_url, s.gateway_llm_model, s.helmcode_api_key, s.request_timeout,
                                   extra=_NO_THINKING)
    return MockLLM()


def _mt(s) -> MT:
    from .http_models import SalamandraTA

    if s.mt_provider == "local":
        return SalamandraTA(s.local_mt_url, s.local_mt_model, None, s.request_timeout)
    if s.mt_provider == "aina":
        if s.aina_mt_url:
            return SalamandraTA(s.aina_mt_url, s.aina_mt_model, s.helmcode_api_key, s.request_timeout)
        if _gateway(s):
            return SalamandraTA(s.helmcode_base_url, s.gateway_mt_model, s.helmcode_api_key, s.request_timeout)
    return MockMT()


def _tts(s) -> TTS:
    from .http_models import GatewayTTS, HTTPMatxaTTS

    if s.tts_provider == "local" and s.local_tts_url:
        return HTTPMatxaTTS(s.local_tts_url, None, s.request_timeout)
    if s.tts_provider == "aina":
        if s.aina_tts_url:
            return HTTPMatxaTTS(s.aina_tts_url, s.helmcode_api_key, s.request_timeout)
        if _gateway(s):
            return GatewayTTS(s.helmcode_base_url, s.gateway_tts_model, s.gateway_tts_voice, s.helmcode_api_key,
                              s.request_timeout)
    return MockTTS()


def _decisor(s):
    from .catdecide import CatDecide

    if s.llm_provider == "aina" and _gateway(s) and s.gateway_decide_model:
        return CatDecide(s.helmcode_base_url, s.gateway_decide_model, s.helmcode_api_key, s.request_timeout)
    return None


def build_models(settings) -> Models:
    m = Models(asr=_asr(settings), llm=_llm(settings), mt=_mt(settings), tts=_tts(settings),
               decisor=_decisor(settings))
    for piece, provider in (("asr", settings.asr_provider), ("llm", settings.llm_provider),
                            ("mt", settings.mt_provider), ("tts", settings.tts_provider)):
        if provider != "mock" and getattr(m, piece).name == "mock":
            log.warning("%s: proveïdor '%s' sense configurar; faig servir mock", piece, provider)
    return m
