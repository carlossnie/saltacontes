"""The home at / (frontend/inici/): two doors that are real links, the session door and the theme before paint."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_has_two_door_links_and_paper_head():
    html = client.get("/").text
    assert 'href="/static/llegir/biblioteca.html"' in html and 'aria-label="Llegir: obre la biblioteca"' in html
    assert 'href="/static/escriure/index.html"' in html and 'aria-label="Escriure: obre el quadern"' in html
    assert html.index("/static/comu/porta.js") < html.index("/static/comu/tema.js") < html.index("/static/comu/paper.css")
    assert "<script>" not in html  # CSP: no inline scripts
    for asset in ("inici.js", "inici.css", "salutacions.js"):
        assert client.get(f"/static/inici/{asset}").status_code == 200


def test_greetings_are_gender_neutral_and_cover_the_calendar():
    js = client.get("/static/inici/salutacions.js").text
    assert "Encara despert" not in js
    for clau in ("sant-jordi", "nadal", "castanyada", "primera", "torna-avui", "torna-dies", "dissabte", "diumenge",
                 "dia-1", "migdia-1", "tarda-1", "nit-1", "tard-1"):
        assert f'"{clau}"' in js or f"{clau}:" in js, clau
