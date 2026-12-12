"""core.consens: parallel LLM samples, vote, merge and race; never slower than needed; one sample on mock."""

import json
import threading
import time

from app.core import consens as C
from app.core.consens import ask_json_consens, consens, temperatures
from app.core.models.base import LLM, ModelError
from app.domain.text import per_al_model
from app.features import escriure, parlar


class Seq(LLM):
    """Sample k (temperature base + 0.25 k, see `temperatures`) answers replies[k]: a string, an exception, or
    (seconds, string). Records the temperatures asked."""

    def __init__(self, replies, consens=3, base=0.1):
        self.replies, self.consens, self.base = list(replies), consens, base
        self.temps, self.lock, self.i = [], threading.Lock(), 0

    def chat(self, messages, *, task=None, temperature=0.2, max_tokens=512):
        with self.lock:
            r = self.replies[min(len(self.replies) - 1, round((temperature - self.base) / 0.25))]
            self.i += 1
            self.temps.append(temperature)
        if isinstance(r, tuple):
            time.sleep(r[0])
            r = r[1]
        if isinstance(r, Exception):
            raise r
        return r


def _reset():
    C._extres.clear()


def test_one_sample_is_plain_ask():
    _reset()
    llm = Seq(['{"encert": true, "resposta": "Sí!"}'], consens=1)
    assert ask_json_consens(llm, "parlar_respon", "x", required=("encert",)) == {"encert": True, "resposta": "Sí!"}
    assert llm.i == 1 and llm.temps == [0.1]


def test_majority_wins_and_invalid_answers_never_vote():
    _reset()
    si, no = '{"encert": true, "resposta": "a"}', '{"encert": false, "resposta": "b"}'
    llm = Seq([no, si, si])
    d = ask_json_consens(llm, "parlar_respon", "x", required=("encert", "resposta"), clau=lambda d: d["encert"])
    assert d["encert"] is True and llm.i == 3
    assert sorted(llm.temps) == temperatures(0.1, 3) == [0.1, 0.35, 0.6]
    _reset()
    llm = Seq([no, "no és JSON", '{"encert": "potser", "resposta": "c"}'])
    d = ask_json_consens(llm, "parlar_respon", "x", required=("encert",), clau=lambda d: d["encert"],
                         valid=lambda d: isinstance(d["encert"], bool))
    assert d["encert"] is False  # the only valid answer


def test_tie_breaks_with_desempat_then_coolest_sample():
    _reset()
    si, no = '{"encert": true, "resposta": "a"}', '{"encert": false, "resposta": "b"}'
    llm = Seq([no, si, ModelError("caigut")])
    d = ask_json_consens(llm, "parlar_respon", "x", clau=lambda d: d["encert"], desempat=lambda k: float(k is True))
    assert d["encert"] is True
    _reset()
    d = ask_json_consens(Seq([no, si, ModelError("x")]), "parlar_respon", "x", clau=lambda d: d["encert"])
    assert d["encert"] is False  # no tie-break: the first sample (lowest temperature)


def test_quorum_returns_before_the_slowest_sample():
    _reset()
    ok = '{"v": 1}'
    llm = Seq([(0.05, ok), (0.05, ok), (3.0, '{"v": 2}')])
    t = time.monotonic()
    assert ask_json_consens(llm, "parlar_respon", "x", clau=lambda d: d["v"]) == {"v": 1}
    assert time.monotonic() - t < 1.0


def test_tail_wait_is_bounded_when_votes_disagree():
    _reset()
    llm = Seq([(0.05, '{"v": 1}'), (0.1, '{"v": 2}'), (5.0, '{"v": 3}')])
    t = time.monotonic()
    assert ask_json_consens(llm, "parlar_respon", "x", clau=lambda d: d["v"]) == {"v": 1}
    assert time.monotonic() - t < C.ESPERA_MAX + 0.5


def test_race_takes_the_first_valid_answer():
    _reset()
    llm = Seq([(2.0, "lent"), (0.05, "dolent"), (0.1, "bo")], base=0.1)
    t = time.monotonic()
    assert consens(llm, "parlar_respon", "x", analitza=lambda s: s if s == "bo" else None) == "bo"
    assert time.monotonic() - t < 1.0


def test_all_samples_fail_gives_none():
    _reset()
    assert ask_json_consens(Seq([ModelError("x")]), "parlar_respon", "x") is None


def test_budget_drops_to_one_sample():
    _reset()
    C._extres.extend([time.monotonic()] * C.EXTRES_PER_MINUT)
    llm = Seq(['{"v": 1}'])
    assert ask_json_consens(llm, "parlar_respon", "x", clau=lambda d: d["v"]) == {"v": 1} and llm.i == 1
    _reset()


def test_parlar_respon_votes_on_encert():
    _reset()
    c = {"titol": "t", "frases": [{"text": "El drac vola al castell.", "escena": None}],
         "preguntes": [{"tipus": "literal", "pregunta": "On vola el drac?", "opcions": ["al castell", "al mar"],
                        "correcta": 0}]}
    si, no = '{"encert": true, "resposta": "Molt bé!"}', '{"encert": false, "resposta": "Al castell."}'
    r = parlar.respon(Seq([no, si, si]), c, 0, "castel")
    assert r["encert"] is True and r["via"] == "model"


def test_escriure_votes_scene_per_sentence():
    _reset()
    vola = {"lloc": "castell", "personatges": [{"id": "drac", "emocio": None}],
            "accions": [{"qui": "drac", "fa": "volar", "relacio": None, "desti": None}]}
    nada = {"lloc": "mar", "personatges": [{"id": "drac", "emocio": None}],
            "accions": [{"qui": "drac", "fa": "nedar", "relacio": None, "desti": None}]}
    fr = ["El drac vola al castell."]
    ds = [{"escenes": [nada]}, {"escenes": [vola]}, {"escenes": [vola]}]
    assert escriure.vota_escenes(ds, fr)["escenes"][0] == vola
    llm = Seq([json.dumps(d) for d in ds])
    out = escriure.escenes(llm, fr[0])
    assert out["via"] == "model" and out["escenes"][0]["lloc"] == "castell"


def test_per_al_model_tidies_child_text():
    assert per_al_model("siiiii el dracccc!!!!") == "si el drac!"
    assert per_al_model("EL DRAC VOLA") == "El drac vola"
    assert per_al_model("el drac 🐉  vola\x07") == "el drac 🐉 vola"
    assert per_al_model("La Núria") == "La Núria"  # normal capitals stay
