"""1.82.1 (demande du propriétaire du 01/01/2027) : le « 12 » de la ville, du pays ou du décor, au choix pour chaque soirée."""
import json

from app import main
from tests.conftest import Soiree, connecter
from tests.test_ecrans import PC, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


def _burgas(client):
    s = Soiree(client, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Burgas', pays_hote='BG', emission='finale', annee=2027, concours='Eurovision', habillage='lot-et-garonne' WHERE id=?", (s.id,))
    return s


def test_le_choix_de_l_hote(client):
    connecter(client)
    s = _burgas(client)
    u = f"/api/soirees/{s.id}/douze"
    r = client.get(u).json()
    assert r["choix"] == "ville" and r["montre"]["id"] == "2027-burgas" and [(o["cle"], o["id"]) for o in r["options"]] == [("ville", "2027-burgas"), ("pays", "sofia"), ("decor", "lot-et-garonne")]
    film = lambda: client.get(f"/api/soirees/{s.id}/ouverture").json()          # noqa: E731
    avant = film()
    for choix, ident in (("decor", "lot-et-garonne"), ("pays", "sofia"), ("ville", "2027-burgas")):
        assert client.put(u, json={"choix": choix}).json()["montre"]["id"] == ident
        d = film()
        assert d["douze"]["id"] == ident and (d["empreinte"] == avant["empreinte"]) == (choix == "ville")          # l'ouverture tournée est à refaire
    assert client.put(u, json={"choix": "autre"}).status_code == 422
    assert "celui du décor" in json.dumps(client.get("/api/journal").json(), ensure_ascii=False)
    # une ville sans le sien : la capitale le prête, et « ville » ne se choisit pas encore
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Sliven' WHERE id=?", (s.id,))
    r = client.get(u).json()
    assert r["options"][0]["id"] == "" and r["montre"] == {"id": "sofia", "ville": "Sliven", "de": "Sofia"}
    assert client.put(u, json={"choix": "ville"}).status_code == 422
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='devoilement' WHERE id=?", (s.id,))
    assert client.put(u, json={"choix": "pays"}).status_code == 409
    client.cookies.clear()
    assert client.get(u).status_code == client.put(u, json={"choix": "pays"}).status_code == 401


def test_le_choix_a_l_ecran(serveur, navigateur, api):  # noqa: F811
    connecter(api)
    s = _burgas(api)
    for taille, tactile in ((PC, False), ({"width": 390, "height": 844}, True)):
        e = Ecran(navigateur, taille, tactile=tactile)
        p = e.page
        try:
            entrer(p, f"{serveur}/#/habillage?emission=finale")
            p.locator("[data-element=douze]").get_by_text("En place").wait_for()
            p.locator("[data-ouvrir=douze]").click()
            p.locator("[data-douze-choix=decor]").click()
            p.locator("[data-element=douze]").get_by_text("12 du décor : Lot-et-Garonne").wait_for()
            p.wait_for_function("[...document.querySelectorAll('[data-choix-douze] img')].every((i) => i.naturalWidth === 300)")
            p.mouse.move(2, 2)
            p.wait_for_timeout(400)
            e.verifier(f"1821-choix-{taille['width']}")
            p.goto(f"{serveur}/#/soiree/{s.id}")
            p.locator("[data-choix-habillage] [data-choix-douze=decor]").wait_for()
            p.locator("[data-choix-habillage] [data-douze-choix=ville]").click()
            p.locator("[data-choix-douze=ville]").wait_for()
            p.mouse.move(2, 2)
            p.wait_for_timeout(400)
            p.locator("[data-choix-habillage]").scroll_into_view_if_needed()
            e.verifier(f"1821-soiree-{taille['width']}")
        finally:
            e.contexte.close()
