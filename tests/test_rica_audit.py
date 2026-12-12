"""Audit & regression tests for emoji stickers across all 226 active tales (#315)."""

from __future__ import annotations

import pytest

from app.domain import contes
from app.domain.escena import escena_de
from app.domain.rica import MAX_EXTRES_CONTE, NO_STICKER, _emoji_no_concret, enriqueix
from app.domain.text import normalitza

# Representative false positives found in the 226-tale audit that must never appear again.
FORBIDDEN_PAIRS: set[tuple[str, str]] = {
    ("mare", "🤶"),
    ("pare", "🎅"),
    ("pares", "🎅"),
    ("vida", "🧬"),
    ("vides", "☯"),
    ("dos", "💕"),
    ("dues", "⇈"),
    ("tres", "🕒"),
    ("quatre", "🕓"),
    ("flors", "🎴"),
    ("jardi", "🐛"),
    ("placa", "🧫"),
    ("taula", "🏄\u200d♂"),
    ("coses", "👃"),
    ("millor", "❤\u200d🩹"),
    ("felicitat", "🤸\u200d♂"),
    ("mercat", "💹"),
    ("marc", "🪟"),
    ("plat", "🛸"),
    ("plats", "🛸"),
    ("botes", "🚣"),
    ("avis", "⚠"),
    ("golfes", "🏌"),
    ("flames", "🍮"),
    ("roses", "👱\u200d♂"),
    ("fades", "🧌"),
    ("sales", "🧂"),
    ("tros", "⚡"),
    ("boto", "🅿"),
    ("vol", "✈"),
    ("proper", "🚖"),
    ("altes", "📢"),
    ("rapida", "🚤"),
    ("serios", "👔"),
    ("coca", "🥧"),
    ("portadors", "🐍"),
    ("floretes", "🤺"),
    ("conilleta", "👯\u200d♀"),
    ("sirena", "🧜\u200d♀"),
    ("arc", "🏹"),
    ("mars", "🐙"),
    ("ocea", "🐙"),
    ("salut", "🏥"),
    ("veritat", "💯"),
    ("mesos", "➕"),
    ("quart", "🌒"),
    ("barres", "📶"),
    ("saviesa", "🧠"),
    ("igualtat", "🟰"),
    ("focs", "🎆"),
}


def test_all_226_active_tales_have_clean_stickers():
    """Full library audit: every sentence and page across all active tales obeys the sticker filter."""
    tots = contes.llista_tots()
    assert len(tots) >= 226
    levels = {m["nivell"] for m in tots}
    assert {0, 1, 3, 4} <= levels

    total_stickers = 0
    for meta in tots:
        tale = contes.conte(meta["id"])
        assert tale is not None
        for group in (*tale.get("frases", []), *tale.get("pagines", [])):
            scene = group.get("escena")
            if not scene:
                continue
            stickers = scene.get("extres", [])
            assert len(stickers) <= MAX_EXTRES_CONTE, f"{meta['id']}: too many stickers"
            for x in stickers:
                w = normalitza(x["paraula"])
                em = x["emoji"]
                assert em, f"{meta['id']}: tale sticker without emoji: {x}"
                assert w not in NO_STICKER, f"{meta['id']}: excluded word leaked: {x}"
                assert not _emoji_no_concret(em), f"{meta['id']}: non-concrete emoji leaked: {x}"
                assert (w, em) not in FORBIDDEN_PAIRS, f"{meta['id']}: forbidden pair leaked: {x}"
                if w == "ona":
                    assert not x["paraula"][0].isupper(), f"{meta['id']}: proper name Ona leaked: {x}"
                total_stickers += 1
    assert total_stickers > 1000, "Concrete storybook stickers should still be richly populated"


@pytest.mark.parametrize(
    "sentence",
    [
        # Catalan CLDR homographs & off-tone icons
        "La mare i el pare caminen pel jardí.",
        "Els germans van portar la carbassa a la plaça.",
        "Es van trobar amb una taula ben parada i dos plats.",
        "El nen mirava les flors i dues coses noves.",
        "Van pujar a les golfes amb les botes brutes.",
        "Va veure unes flames i unes roses vermelles.",
        "El Marc i l'Ona van cridar els avis.",
        "El castell tenia moltes sales grans.",
        # Numbers, ordinals, adjectives, verbs
        "El vermell tenia dos forats i el blau en tenia quatre.",
        "Va respirar una vegada, dues, tres.",
        "El rei diu que sí, que el vol.",
        "La mel compartida sempre té millor gust.",
        "Un terrible drac vivia a les fosques.",
        "El príncep va tornar desolat a casa.",
        # Abstract nouns & feelings
        "La vida, l'amor, la calma i la felicitat del poble.",
        "Tenia un somni, una idea i un secret.",
        "Aquell silenci interior era un problema.",
        "Van valorar la salut, la saviesa, la veritat i la igualtat.",
        # Additional CLDR adjective/homograph collisions
        "Va caminar fins al proper poble amb altes torres.",
        "El pare es va posar seriós i va sentir la sirena.",
        "Les fulles tenien forma de floretes i va pintar un arc de Sant Martí.",
        "La conilleta mare va donar una coça i els portadors van avançar.",
        "Els bombers apaguen els focs i travessen els mars.",
    ],
)
def test_false_positive_sentences_do_not_produce_odd_stickers(sentence: str):
    e, _ = escena_de(sentence)
    rich = enriqueix(e, sentence, None, conte=True)
    for x in (rich or {}).get("extres", []):
        w = normalitza(x["paraula"])
        assert w not in NO_STICKER, f"Unexpected sticker {x} for: {sentence}"
        assert not _emoji_no_concret(x["emoji"]), f"Non-concrete emoji {x} for: {sentence}"
        assert not (w == "ona" and x["paraula"][0].isupper())


@pytest.mark.parametrize(
    ("sentence", "expected_word", "expected_emoji"),
    [
        ("Un unicorn salta al bosc.", "unicorn", "🦄"),
        ("La nena porta un barret vermell.", "barret", "👒"),
        ("La princesa porta una corona.", "corona", "👑"),
        ("La nena dona la pilota al gat.", "pilota", "⚽"),
        ("El coet vola cap al cel.", "coet", "🚀"),
        ("El cavaller porta una espasa.", "espasa", "⚔️"),
        ("Una flor creix al bosc.", "flor", "🌸"),
        ("Una guineu corre pel bosc.", "guineu", "🦊"),
        ("La nena menja una poma.", "poma", "🍎"),
        ("Una ona gran arriba a la platja.", "ona", "🌊"),
    ],
)
def test_concrete_noun_stickers_still_work(sentence: str, expected_word: str, expected_emoji: str):
    e, _ = escena_de(sentence)
    rich = enriqueix(e, sentence, None, conte=False)
    assert rich is not None
    stickers = [(normalitza(x["paraula"]), x["emoji"]) for x in rich.get("extres", [])]
    assert (expected_word, expected_emoji) in stickers, f"Missing {(expected_word, expected_emoji)} in {stickers}"


def test_flagship_demo_tales_keep_concrete_stickers():
    """Key demo tales preserve their concrete story stickers after the audit."""
    princess = contes.conte("la-princesa-i-el-pesol")
    assert princess is not None
    page6_stickers = {(normalitza(x["paraula"]), x["emoji"]) for x in princess["pagines"][6]["escena"].get("extres", [])}
    assert {("reina", "👑"), ("llit", "🛏"), ("pesol", "🫛")} <= page6_stickers

    beach = contes.conte("gat-de-la-platja")
    assert beach is not None
    beach_stickers = {
        (normalitza(x["paraula"]), x["emoji"])
        for p in beach["pagines"]
        for x in (p["escena"] or {}).get("extres", [])
    }
    assert {("galleda", "🪣"), ("sol", "☀"), ("poma", "🍎")} <= beach_stickers
