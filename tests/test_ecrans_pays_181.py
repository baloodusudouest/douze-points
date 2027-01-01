"""1.81 à l'écran : une soirée de 1990 préremplie et créée, les drapeaux disparus, les logos des éditions importés puis posés."""
import pytest

from app import main
from tests.test_ecrans import MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_ouverture_121 import api, connecter  # noqa: F401
from tests.test_pays_181 import image, paquet


@pytest.mark.parametrize("nom, taille", [("pc", PC), ("iphone", TELEPHONE)])
def test_edition_disparue_et_logo(serveur, navigateur, api, nom, taille):
    connecter(api)
    api.post("/api/concours", json={"nom": "Intervision"})
    e = Ecran(navigateur, taille, tactile=taille is TELEPHONE)
    p = e.page
    p.route("**/api/editions/1990?*", lambda r: r.fulfill(json={"ville": "Zagreb", "pays_hote": "YU", "dates": {"finale": "1990-05-05"}}))
    try:
        p.goto(f"{serveur}/#/reglages")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("[data-importer-logos]").set_input_files({"name": "logos.zip", "mimeType": "application/zip", "buffer": paquet(**{"esc-1990.png": image(), "junior-2012.png": image()})})
        p.get_by_text("2 logos importés.").wait_for()
        p.locator("[data-logos-message]").scroll_into_view_if_needed()
        e.verifier(f"181-logos-{nom}")
        zipe = api.get("/api/configuration/export").content                 # 1.81.1 : ils reviennent avec la configuration, sur une ligne
        p.locator("[data-importer-config]").set_input_files({"name": "configuration.zip", "mimeType": "application/zip", "buffer": zipe})
        ligne = p.locator("[data-import-logos]")
        ligne.wait_for()
        assert "Logos des éditions : 2" in ligne.inner_text() and "2 remplacés" in ligne.inner_text()
        ligne.scroll_into_view_if_needed()
        e.verifier(f"181-import-{nom}")
        p.locator("[data-appliquer-import]").click()
        p.locator("[data-import-message]").wait_for()
        p.goto(f"{serveur}/#/soiree")
        p.reload()
        forme = p.locator("[data-nouvelle-soiree]")
        p.wait_for_timeout(700)
        if not forme.count():
            p.get_by_role("button", name="Nouvelle soirée").click()
        forme.get_by_role("spinbutton", name="Année").fill("1990")
        p.wait_for_timeout(1200)
        assert p.locator("[data-pays-hote]").get_attribute("data-pays-hote") == "YU"
        assert p.locator("[data-nouvelle-soiree] img.drapeau-image").evaluate("i => i.decode().then(() => i.src.startsWith('data:image/svg') || i.src.includes('yu'))")
        e.verifier(f"181-nouvelle-{nom}")
        forme.locator("[data-creer=plus-tard]").click()
        p.get_by_alt_text("Logo de l'évènement").wait_for()           # 1.82 : il se pose tout seul ; retiré, le bouton le remet
        ident = next(s["id"] for s in api.get("/api/soirees").json() if s["annee"] == 1990)
        assert api.delete(f"/api/soirees/{ident}/image/logo").status_code == 200
        p.reload()
        bouton = p.locator("[data-logo-edition]")
        bouton.wait_for()
        bouton.scroll_into_view_if_needed()
        e.verifier(f"181-bouton-{nom}")
        bouton.click()
        p.get_by_alt_text("Logo de l'évènement").wait_for()
        assert bouton.count() == 0
        e.verifier(f"181-pose-{nom}")
    finally:
        e.contexte.close()
        api.delete("/api/logos-editions")
        with main.base(main.cfg().data) as cx:                       # la liste vide rouvre le formulaire
            cx.execute("DELETE FROM soiree WHERE annee=1990")
