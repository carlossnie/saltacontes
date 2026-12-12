"""Audit & regression tests for curated and corpus tale scene stickers (#394)."""

from __future__ import annotations

import pytest

from app.domain import contes
from app.domain.escena import escena_de
from app.domain.rica import EMOJI_CORREGIT, MAX_EXTRES_CONTE, NO_STICKER, _emoji_no_concret, enriqueix
from app.domain.text import normalitza

# Off-topic, misleading, or kid-inappropriate (normalised_word, emoji) pairs caught in the #394 226-tale audit.
OFF_TOPIC_PAIRS: set[tuple[str, str]] = {
    ("terra", "🌎"),
    ("pinya", "🍍"),
    ("fill", "👪"),
    ("fills", "👪"),
    ("filles", "👪"),
    ("cabina", "🚡"),
    ("blocs", "🗒"),
    ("airefresc", "🪟"),
    ("tinta", "🔏"),
    ("duesnoies", "👯"),
    ("embolcalls", "🍬"),
    ("comerciant", "👩‍🔧"),
    ("comerciants", "👩‍🔧"),
    ("transport", "🚕"),
    ("uniforme", "🥋"),
    ("moble", "🗄"),
    ("mobles", "🗄"),
    ("vidre", "🫙"),
    ("vidres", "🫙"),
    ("sucre", "🧁"),
    ("india", "🪷"),
    ("bola", "🍙"),
    ("barba", "🧔\u200d♂"),
    ("bigotis", "🧔"),
    ("trenes", "👧"),
    ("ullal", "🦣"),
    ("reflexos", "🪞"),
    ("passeig", "🚶"),
    ("cerimonia", "🎑"),
    ("decoracio", "🎍"),
    ("encantament", "🧙"),
    ("construccio", "🏗"),
    ("art", "🖼"),
    ("noticies", "📰"),
    ("casaments", "💒"),
    ("obertura", "🪟"),
    ("espiral", "🐚"),
    ("espurna", "❇"),
    ("depredadors", "🐅"),
    ("criatura", "🧒"),
    ("pet", "💨"),
    ("medicina", "🏥"),
    ("brossa", "🚮"),
    # Misleading CLDR defaults replaced by EMOJI_CORREGIT
    ("formatge", "🍕"),
    ("guant", "🥊"),
    ("cotxes", "🚖"),
    ("camiodebombers", "🧑\u200d🚒"),
    ("pantalons", "🩳"),
    ("blat", "🍞"),
    ("metge", "🏥"),
    ("metges", "🏥"),
    ("monarca", "🫅"),
    ("ballarina", "🥿"),
    ("fonts", "♨"),
}

# Expected clean stickers for the 9 curated tales (including demo tales drac-petit & la-princesa-i-el-pesol).
CURATED_DEMO_CHECK: dict[str, set[tuple[str, str]]] = {
    "drac-petit": set(),
    "la-princesa-i-el-pesol": {
        ("príncep", "🤴"),
        ("rei", "👑"),
        ("vestits", "👗"),
        ("sabates", "👞"),
        ("reina", "👑"),
        ("llit", "🛏"),
        ("pèsol", "🫛"),
    },
}


def test_emoji_corregit_values_are_concrete():
    """Every override in EMOJI_CORREGIT must pass the concrete-emoji check."""
    for word, emoji in EMOJI_CORREGIT.items():
        assert emoji, f"Empty emoji override for {word}"
        assert not _emoji_no_concret(emoji), f"Override {word}->{emoji} is blocked by _emoji_no_concret"


def test_curated_demo_tales_have_clean_scenes():
    """All 9 curated tales — especially demo tales drac-petit and la-princesa-i-el-pesol — stay clean."""
    curated = contes.llista()
    assert len(curated) == 9
    for meta in curated:
        tale = contes.conte(meta["id"])
        assert tale is not None
        seen: set[tuple[str, str]] = set()
        for group in (*tale["frases"], *tale["pagines"]):
            scene = group["escena"]
            assert scene is not None
            stickers = scene.get("extres", [])
            assert len(stickers) <= MAX_EXTRES_CONTE
            for x in stickers:
                w = normalitza(x["paraula"])
                assert w not in NO_STICKER
                assert (w, x["emoji"]) not in OFF_TOPIC_PAIRS
                seen.add((x["paraula"].lower(), x["emoji"]))
        if meta["id"] in CURATED_DEMO_CHECK:
            assert seen == CURATED_DEMO_CHECK[meta["id"]]


def test_all_active_tales_never_emit_audited_off_topic_stickers():
    """Full 226-tale audit: none of the flagged off-topic pairs or proper-name/diacritic homographs leak."""
    tots = contes.llista_tots()
    assert len(tots) >= 226
    for meta in tots:
        tale = contes.conte(meta["id"])
        assert tale is not None
        for group in (*tale.get("frases", []), *tale.get("pagines", [])):
            scene = group.get("escena") or {}
            for x in scene.get("extres") or []:
                raw = x["paraula"]
                w = normalitza(raw)
                em = x["emoji"]
                assert (w, em) not in OFF_TOPIC_PAIRS, f"{meta['id']}: off-topic sticker {x} in {group['text']!r}"
                if w in ("ona", "estel", "ram"):
                    assert not raw[0].isupper(), f"{meta['id']}: proper name {raw!r} emitted {em}"
                if w == "llac":
                    assert "ç" in raw.lower(), f"{meta['id']}: lake 'llac' emitted ribbon {em}"


@pytest.mark.parametrize(
    "sentence",
    [
        "La va deixar caure damunt la terra.",
        "Mentre mirava una branca nua, va veure una pinya.",
        "La mare cabra reunia les seves filles i els seus fills.",
        "El bomber el va seure a la cabina.",
        "Construïen castells amb blocs de colors.",
        "La primavera porta aire fresc.",
        "Les dues noies van somriure al jardí.",
        "Uns comerciants van arribar al poble.",
        "I l'agró va començar el transport.",
        "El soldadet portava un uniforme brillant.",
        "El gat tenia els bigotis llargs i un ullal trist.",
        "Es va acabar fent un pet com un aglà.",
        "Van tornar del seu passeig pel bosc.",
        "Era una construcció imponent amb murs grisos.",
        "El blau tenia reflexos verds.",
        "A través del vidre van veure la neu.",
        "El gegant va quedar blanc com el sucre.",
        "Era un llac envoltat de flors i arbres verds.",
        "En Biel i l'Estel van arribar a la platja.",
    ],
)
def test_flagged_off_topic_sentences_emit_no_bad_stickers(sentence: str):
    e, _ = escena_de(sentence)
    rich = enriqueix(e, sentence, None, conte=True)
    for x in (rich or {}).get("extres", []):
        w = normalitza(x["paraula"])
        assert w not in NO_STICKER, f"NO_STICKER word leaked: {x} in {sentence!r}"
        assert (w, x["emoji"]) not in OFF_TOPIC_PAIRS, f"Off-topic pair leaked: {x} in {sentence!r}"
        assert not (w == "llac" and "ç" not in x["paraula"].lower())
        assert not (w == "estel" and x["paraula"][0].isupper())


@pytest.mark.parametrize(
    ("sentence", "expected_word", "expected_emoji"),
    [
        ("Li va donar pa amb un formatge tou.", "formatge", "🧀"),
        ("La sabata li queda com un guant.", "guant", "🧤"),
        ("Entre tots els cotxes, li agradava el camió de bombers.", "cotxes", "🚗"),
        ("Un camió de bombers va aparèixer al carrer.", "camiodebombers", "🚒"),
        ("El pagès portava uns pantalons nous.", "pantalons", "👖"),
        ("Pel foradet anava caient el blat.", "blat", "🌾"),
        ("Quan van entrar els metges, el rei els va mirar.", "metges", "🧑‍⚕️"),
        ("Va aparèixer el Monarca davant del castell.", "monarca", "👑"),
        ("Estava enamorat de la ballarina de paper.", "ballarina", "💃"),
        ("El drac assecava les fonts del poble.", "fonts", "⛲"),
        # Preserved faithful homographs
        ("La rateta va comprar un llaç rosa.", "llac", "🎀"),
        ("Els seus somnis volen com un estel.", "estel", "🪁"),
    ],
)
def test_corrected_and_faithful_stickers(sentence: str, expected_word: str, expected_emoji: str):
    e, _ = escena_de(sentence)
    rich = enriqueix(e, sentence, None, conte=True)
    assert rich is not None
    got = [(normalitza(x["paraula"]), x["emoji"]) for x in rich.get("extres", [])]
    assert (expected_word, expected_emoji) in got, f"Expected {(expected_word, expected_emoji)} in {got}"
