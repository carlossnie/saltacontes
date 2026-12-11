"""The verb library (#116): conjugated forms reach their action, homographs stay nouns, stickers act and are targets."""
from app.domain.escena import escena_de
from app.features.escriure import amb_extres


def accions(frase):
    e = escena_de(frase)[0]
    return amb_extres(e, frase, None)["accions"]


def test_conjugated_forms_reach_their_action():
    for frase, accio in [("El gat puja.", "pujar"), ("El gat pujava.", "pujar"), ("El gat va pujar.", "pujar"),
                         ("La nena llegeix.", "llegir"), ("El conill s'asseu.", "seure"), ("El gos agafa l'os.", "agafar"),
                         ("Els nens surten.", "sortir"), ("La bruixa cuinava.", "cuinar"), ("El nen pinta.", "pintar")]:
        assert [a["fa"] for a in accions(frase)][:1] == [accio], frase


def test_cat_climbs_onto_the_plane():
    assert accions("El gat va pujar a l'avió.")[0] == {"qui": "gat", "fa": "pujar", "relacio": None, "desti": "extra:avió"}


def test_a_sticker_can_act():
    assert {"qui": "extra:avió", "fa": "volar", "relacio": None, "desti": None} in accions("L'avió vola pel cel.")


def test_giving_puts_the_thing_in_the_givers_hand():
    e = escena_de("La nena dona la pilota al gat.")[0]
    e = amb_extres(e, "La nena dona la pilota al gat.", None)
    assert e["accions"][0]["fa"] == "donar" and e["accions"][0]["desti"] == "gat"
    assert {"paraula": "pilota", "qui": "nena", "on": "ma"}.items() <= e["extres"][0].items()


def test_homographs_after_an_article_are_nouns():
    assert accions("La dona camina pel bosc.")[0]["qui"] == "extra:dona"
    assert accions("El seu barret és vermell.") == []


def test_seu_without_article_is_sitting():
    assert accions("El conill seu sota l'arbre.")[0]["fa"] == "seure"


def test_entering_a_place_targets_it():
    assert accions("El cavaller entra al castell.")[0] == {"qui": "cavaller", "fa": "entrar", "relacio": None, "desti": "castell"}


def test_object_pronoun_points_to_the_previous_thing():
    assert accions("El llop busca el pastís i se'l menja.")[1]["desti"] == "extra:pastís"


def test_ambiguous_words_are_not_verbs():
    for f in ["El sol brilla.", "El gat té son."]:
        assert all(a["fa"] not in ("plorar", "dormir") or a["qui"] != "gat" for a in accions(f)), f
