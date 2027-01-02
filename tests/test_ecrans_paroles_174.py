"""1.74 à l'écran : les trois onglets de l'écran de note, sur petit et grand téléphone ; le bloc « Paroles » de la régie."""
import pytest

from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_retours_172 import PETIT, telephone
from tests.test_paroles_174 import GENS, archive


@pytest.fixture()
def depot(serveur, monkeypatch):
    monkeypatch.setattr(main, "_telecharger_github", lambda a, c: archive(c, GENS))
    monkeypatch.setattr(main, "_lire_oembed", lambda _: (200, {"title": "Fyrlys"}))
    main.ETAT.pop("paroles", None)
    yield
    main.ETAT.pop("paroles", None)


def soiree(api):
    s = Soiree(api, n=1, ouvrir=False)
    texte = "Suède;Artiste SE;Rien\nNorvège;Artiste NO;Fyrlys;;;;;https://youtu.be/dQw4w9WgXcQ\nEstonie;Artiste EE;Tuletorn\nItalie;Artiste IT;Rien"
    s.chansons = [c["id"] for c in api.put(f"/api/soirees/{s.id}/chansons", json={"texte": texte}).json()["chansons"]]
    main._relire_paroles(s.id)
    return s


@pytest.mark.parametrize("taille", (PETIT, TELEPHONE))
def test_les_trois_onglets(serveur, navigateur, api, depot, taille):
    s, moi = soiree(api), PRENOMS[0]
    assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
    s.noter(moi, {1: 16, 4: 9}, "Un mot assez long pour tenir sur deux lignes, avec ce que j'en pense vraiment.")
    f = telephone(navigateur, serveur, s, moi, taille)
    t = f.page
    suite = lambda: t.locator("[data-suite]").bounding_box()                              # noqa: E731
    try:
        t.get_by_role("button", name="Norvège").first.click()
        d = t.get_by_role("dialog", name="Noter Norvège")
        d.locator('[data-lire]').wait_for()
        y = suite()["y"]
        assert y + suite()["height"] <= taille["height"]
        f.verifier(f"174-note-{taille['width']}")
        d.get_by_label("Un mot sur cette chanson").fill("Le refrain me reste.")
        d.get_by_label('Un mot sur cette chanson').blur()
        d.locator('[data-lire]').click()
        assert "Havet synger lavt" in d.inner_text() and "La mer chante bas" in d.inner_text() and suite()["y"] == y
        f.verifier(f"174-paroles-{taille['width']}")
        d.locator('[data-volet="fr"]').click()
        assert "Havet" not in d.inner_text() and "Phare, phare" in d.inner_text()
        # la note se donne depuis les paroles
        t.get_by_label("Un cran de plus").click()
        assert t.locator("[data-note]").inner_text() == "10,25"
        d.locator('[data-volet="infos"]').click()
        x = d.inner_text()
        assert "Norvégien" in x and "Jon Modèle, Solveig Exemple" in x and "128 battements par minute, la mineur" in x
        assert d.get_by_role("link", name="Réécouter sur YouTube").count() == 1
        f.verifier(f"174-infos-{taille['width']}")
        with t.expect_response("**/api/note"):
            t.locator("[data-suite]").click()
        n = s.etat(moi)["moi"]["notes"][str(s.chansons[1])]
        assert n["valeur"] == 10.25 and n["commentaire"] == "Le refrain me reste."
        # la suivante repart de ses voisines ; sans français, l'original et on le dit ; le choix de langue ne bloque rien
        e = t.get_by_role("dialog", name="Noter Estonie")
        e.locator('[data-lire]').click()
        assert "Pas encore de traduction" in e.inner_text() and "Havet" in e.inner_text()
        # sans note, « Suivante » ne bouge pas, aussi depuis les paroles
        t.locator("[data-suite]").click()
        e.get_by_text("Note Estonie pour continuer").wait_for()
        t.get_by_label("Un cran de plus").click()
        t.locator("[data-suite]").click()
        # une chanson inconnue du dépôt : l'écran d'avant, sans onglet
        i = t.get_by_role("dialog", name="Noter Italie")
        i.wait_for()
        t.wait_for_timeout(400)
        assert i.locator("[data-lire]").count() == 0
        f.verifier(f"174-sans-{taille['width']}")
    finally:
        f.contexte.close()
        api.delete(f"/api/soirees/{s.id}")


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)))
def test_la_regie_dit_ou_en_sont_les_paroles(serveur, navigateur, api, depot, taille, tactile):
    s = soiree(api)
    f = Ecran(navigateur, taille, tactile=tactile)
    p = f.page
    try:
        entrer(p, f"{serveur}/#/soiree/{s.id}")
        b = p.locator("[data-paroles-soiree]")
        b.wait_for()
        assert "2 chansons sur 4 avec leurs paroles. 1 chanson à traduire." in b.inner_text() and "n'est pas réglée" in b.inner_text()
        f.verifier(f"174-regie-{taille['width']}")
        p.goto(f"{serveur}/#/reglages")
        r = p.locator("[data-paroles-toutes]")
        r.scroll_into_view_if_needed()
        assert "L'IA du PC n'est pas réglée." in r.inner_text() and r.locator("input").is_disabled()
        f.verifier(f"174-reglages-{taille['width']}")
    finally:
        f.contexte.close()
        api.delete(f"/api/soirees/{s.id}")
