"""#386: Catalan alignment vs real Whisper quirks (split elisions/contractions, digits) and child hesitations."""
import pytest

from app.domain import contes
from app.domain.alineacio import alinea, segueix

PRINCESA_0 = contes.conte("la-princesa-i-el-pesol")["frases"][0]["text"]


def _estats(r):
    return [w["estat"] for w in r["paraules"]]


def _cats(r):
    return [c["categoria"] for c in r["classificacio"]]


CORRECTES = [
    ("El drac beu l'aigua.", "el drac beu la aigua"),
    ("El drac beu l'aigua.", "el drac beu l aigua"),
    ("Hi havia d'un drac.", "hi havia de un drac"),
    ("Va al bosc.", "va a el bosc"),
    ("Ve del bosc.", "ve de el bosc"),
    ("Passa pel bosc.", "passa per el bosc"),
    ("Juga amb els nens dels veïns.", "juga amb els nens de els veïns"),
    ("S'ha perdut.", "es ha perdut"),
    ("S'ha perdut.", "se ha perdut"),
    ("L'home riu.", "el home riu"),
    ("Hi ha tres gats.", "hi ha 3 gats"),
    ("Hi ha 3 gats.", "hi ha tres gats"),
    ("Té dues mans.", "té 2 mans"),
    ("Un drac vola.", "1 drac vola"),
    ("Una princesa dorm.", "1 princesa dorm"),
    ("Té vint anys.", "té 20 anys"),
    ("Té cent ovelles.", "té 100 ovelles"),
]


@pytest.mark.parametrize("esperat,sentit", CORRECTES)
def test_whisper_splits_and_digits_are_read_correctly(esperat, sentit):
    final = alinea(esperat, sentit)
    assert _estats(final) == ["ok"] * final["total"]
    assert set(_cats(final)) == {"correcta"}
    assert final["llegida"]
    viu = segueix(esperat, sentit)
    assert _estats(viu) == ["ok"] * viu["total"]
    assert viu["acabada"] and viu["actual"] == viu["total"]


@pytest.mark.parametrize("esperat,sentit", [
    ("S'ha perdut.", "sa perdut"),
    ("Dona-li el pa.", "dona li el pa"),
])
def test_merged_clitics_count_as_read(esperat, sentit):
    for r in (alinea(esperat, sentit), segueix(esperat, sentit)):
        assert "falta" not in _estats(r) and "pendent" not in _estats(r)
        assert "incorrecta" not in [c["estat_visual"] for c in r["classificacio"]]
        assert _cats(r)[0] == "aproximada"


@pytest.mark.parametrize("esperat,sentit", [
    ("El drac vola.", "el el drac vola"),
    ("El drac vola.", "el... el drac vola"),
    ("La princesa dorm.", "la pri- princesa dorm"),
    ("Un drac vola.", "un gat... un drac vola"),
    ("El drac vola.", "eh el drac mmm vola"),
    ("El drac vola.", "ehm el drac, hmm, vola"),
])
def test_child_hesitations_and_self_corrections_never_penalise(esperat, sentit):
    for r in (alinea(esperat, sentit), segueix(esperat, sentit)):
        assert _estats(r) == ["ok"] * r["total"]
        assert "incorrecta" not in [c["estat_visual"] for c in r["classificacio"]]


def test_fillers_do_not_count_as_self_corrections():
    assert set(_cats(alinea("El drac vola.", "eh el drac mmm vola"))) == {"correcta"}


def test_hesitation_partial_preview_keeps_cursor():
    r = segueix("La princesa dorm al castell.", "la pri-")
    assert r["actual"] == 1 and _estats(r)[1:] == ["pendent"] * 4
    r = segueix("La princesa dorm al castell.", "la pri- princesa dorm a el")
    assert _estats(r)[:4] == ["ok"] * 4 and r["actual"] == 4


@pytest.mark.parametrize("esperat,sentit,idx", [
    ("Hi ha tres gats.", "hi ha 4 gats", 2),
    ("Hi ha tres gats.", "hi ha 33 gats", 2),
    ("Va al bosc.", "va a la bosc", 1),
    ("Ve del bosc.", "ve de la bosc", 1),
    ("Beu l'aigua ara.", "beu la vaca ara", 1),
    ("Hi havia d'un drac.", "hi havia de el drac", 2),
    ("Té set anys.", "té 6 anys", 1),
])
def test_unrelated_words_and_wrong_numbers_stay_falta(esperat, sentit, idx):
    final = alinea(esperat, sentit)
    assert _estats(final)[idx] == "falta"
    assert segueix(esperat, sentit)["paraules"][idx]["estat"] not in ("ok", "aprox")


def test_un_and_una_are_not_merged_without_a_digit():
    assert _estats(alinea("Una princesa dorm.", "un princesa dorm"))[0] != "ok"


def test_preview_anti_jump_invariants_hold():
    r = segueix(PRINCESA_0, "Una i")
    assert r["actual"] == 1 and "escolta" not in _estats(r)
    assert all(e == "pendent" for e in _estats(r)[1:])
    for noise in ("1", "eh", "mmm una", "de el"):
        r2 = segueix(PRINCESA_0, noise)
        assert r2["actual"] <= 1
        assert "escolta" not in _estats(r2)


def test_shorter_preview_keeps_confirmed_greens_with_digit():
    long = segueix(PRINCESA_0, "una vegada era 1 príncep")
    assert _estats(long)[:5] == ["ok"] * 5 and long["actual"] == 5
    short = segueix(PRINCESA_0, "una vegada era 1")
    assert _estats(short)[:4] == ["ok"] * 4 and short["actual"] == 4
