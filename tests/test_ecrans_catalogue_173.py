"""1.73 à l'écran : « Importer la liste » dans la soirée en brouillon, « Chercher les vrais votes » à la clôture (PC et téléphone)."""
import pytest

from app import catalogue, main
from tests.test_catalogue_173 import CODES, FauxGitHub
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


@pytest.fixture()
def github(serveur, monkeypatch):
    g = FauxGitHub()
    monkeypatch.setattr(main, "_lire_github", g)
    monkeypatch.setattr(main, "_lire_oembed", lambda _: (200, {"title": "ESC"}))
    main.ETAT.pop("catalogue", None)
    yield g
    main.ETAT.pop("catalogue", None)


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)))
def test_importer_la_liste(serveur, navigateur, api, github, taille, tactile):
    i = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2019, "emission": "finale", "ville": "Essai"}).json()["id"]
    f = Ecran(navigateur, taille, tactile=tactile)
    p = f.page
    try:
        entrer(p, f"{serveur}/#/soiree/{i}")
        bloc = p.locator('[data-import-liste="liste"]')
        bloc.wait_for()
        assert "26 chansons, vrais votes compris, 26 liens YouTube, 26 Spotify." in bloc.inner_text()
        p.wait_for_timeout(300)
        f.verifier(f"173-import-{taille['width']}")
        bloc.get_by_role("button", name="Importer la liste").click()
        p.get_by_text("Chansons enregistrées").wait_for()
        assert len(api.get(f"/api/soirees/{i}").json()["chansons"]) == 26
        # une seconde fois : on prévient avant de remplacer
        bloc.get_by_role("button", name="Importer la liste").click()
        bloc.get_by_role("button", name="Remplacer la liste").wait_for()
        assert "26 chansons) sera remplacée" in bloc.inner_text()
        f.verifier(f"173-remplacer-{taille['width']}")
        bloc.get_by_role("button", name="Annuler").click()
        bloc.get_by_role("button", name="Importer la liste").wait_for()
    finally:
        f.contexte.close()
        api.delete(f"/api/soirees/{i}")


def test_avant_le_concours_et_en_panne(serveur, navigateur, api, github):
    i = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "ville": "Essai"}).json()["id"]
    f = Ecran(navigateur, TELEPHONE, tactile=True)
    p = f.page
    try:
        entrer(p, f"{serveur}/#/soiree/{i}")
        p.locator('[data-import-liste="sans_ordre"]').wait_for()
        assert p.get_by_role("button", name="Importer la liste").count() == 0
        p.wait_for_timeout(300)
        f.verifier("173-sans-ordre")
    finally:
        f.contexte.close()
        api.delete(f"/api/soirees/{i}")


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)))
def test_chercher_les_vrais_votes(serveur, navigateur, api, github, taille, tactile):
    from tests.conftest import Soiree
    s = Soiree(api, n=2, ouvrir=False)
    api.put(f"/api/soirees/{s.id}", json={"annee": 2019})
    s.chansons = [c["id"] for c in api.put(f"/api/soirees/{s.id}/chansons", json={
        "texte": "\n".join(f"{catalogue.NOMS[k]};Artiste {k};Chanson" for k in CODES[:12])}).json()["chansons"]]
    api.post(f"/api/soirees/{s.id}/ouvrir")
    s.tout_le_monde()
    assert api.post(f"/api/soirees/{s.id}/devoiler").status_code == 200 and api.post(f"/api/soirees/{s.id}/terminer").status_code == 200
    api.put(f"/api/soirees/{s.id}/officiel", json={"resultats": [{"chanson_id": s.chansons[0], "jury": 7, "public": None, "rang": None}]})
    f = Ecran(navigateur, taille, tactile=tactile)
    p = f.page
    try:
        entrer(p, f"{serveur}/#/a-traiter")
        p.get_by_role("button", name="Saisir les vrais votes").first.click()
        p.locator("[data-trouver-votes]").click()
        p.get_by_text("12 pays sur 12 remplis").wait_for()
        assert "Tes saisies différentes sont gardées" in p.locator("[role=status]").filter(has_text="remplis").inner_text()
        assert p.get_by_label(f"{catalogue.NOMS[CODES[0]]} : vrais points du jury").input_value() == "7"
        assert p.get_by_label(f"{catalogue.NOMS[CODES[1]]} : vrais points du jury").input_value() == "198"
        assert api.get(f"/api/soirees/{s.id}").json()["chansons"][1]["officiel_jury"] is None          # rien d'écrit avant « Enregistrer »
        f.verifier(f"173-votes-{taille['width']}")
        p.get_by_role("button", name="Enregistrer", exact=True).click()
        p.get_by_text("Vrais votes enregistrés.").wait_for()
        assert api.get(f"/api/soirees/{s.id}").json()["chansons"][1]["officiel_jury"] == 198
    finally:
        f.contexte.close()
        api.delete(f"/api/soirees/{s.id}")
