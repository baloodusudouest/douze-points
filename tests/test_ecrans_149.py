"""1.49 à l'écran : la soirée test créée depuis « Soirées », et la frise que l'on touche."""
from __future__ import annotations

import pytest

from tests.conftest import Soiree
from tests.test_ecrans import FAUX_AUDIO, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


@pytest.mark.parametrize("taille", [TELEPHONE, {"width": 1280, "height": 900}], ids=["tel", "pc"])
def test_soiree_test_et_frise(serveur, navigateur, api, taille):  # noqa: F811
    nom = "tel" if taille is TELEPHONE else "pc"
    if not api.get("/api/soirees").json():
        Soiree(api, n=6, ouvrir=False)
    tel, tele = Ecran(navigateur, taille, tactile=nom == "tel"), Ecran(navigateur, {"width": 1920, "height": 1080})
    try:
        tele.contexte.add_init_script(FAUX_AUDIO)
        entrer(tele.page, serveur + "/#/tele")
        tele.page.locator("[data-allumer]").click()
        p = tel.page
        entrer(p, serveur + "/#/soirees")
        # une seule soirée : l'appli l'ouvre tout droit
        p.wait_for_timeout(800)
        if p.get_by_role("button", name="Toutes les soirées").count():
            p.get_by_role("button", name="Toutes les soirées").click()
        neuve, essai = p.get_by_role("button", name="Nouvelle soirée"), p.locator("[data-soiree-test]")
        essai.wait_for(timeout=5000)
        a, b = neuve.bounding_box(), essai.bounding_box()
        assert b["y"] >= a["y"] + a["height"]                                      # sous « Nouvelle soirée »
        tel.verifier(f"149-1-soirees-{nom}")
        essai.click()
        p.locator("[data-form-test]").wait_for()
        tel.verifier(f"149-2-formulaire-{nom}")
        p.get_by_role("button", name="Créer la soirée test").click()
        p.locator("[data-bandeau-test]").wait_for(timeout=6000)
        tel.verifier(f"149-3-programmation-{nom}")
        # une étape impossible dit pourquoi
        p.locator('[data-aller="devoilement"]').click()
        p.get_by_text("personne n'a pu noter").wait_for()
        assert p.locator("[data-vers-oui]").count() == 0
        # une étape possible demande confirmation, puis la télé suit
        p.locator('[data-aller="lancement"]').click()
        p.locator('[data-vers="lancement"]').wait_for()
        tel.verifier(f"149-4-confirmer-{nom}")
        p.locator("[data-vers-oui]").click()
        p.locator('[data-pilote="preparation"]').wait_for(timeout=5000)
        assert p.locator("[data-vers]").count() == 0
        tele.page.locator("[data-preparation-tele]").wait_for(timeout=6000)
        p.locator('[data-geste="continuer"]').click()
        tele.page.locator("[data-album]").wait_for(timeout=8000)
        tele.page.wait_for_timeout(2500)                                           # l'accueil a lu qui est déjà là
        p.locator('[data-simuler="arriver"]').click()
        tele.page.locator("[data-sachet]").wait_for(timeout=8000)                  # les vrais sachets, à la télé
        p.locator('[data-aller="emission"]').click()
        p.locator("[data-vers-oui]").click()
        p.locator('[data-simuler="voter"]').wait_for(timeout=5000)
        tel.verifier(f"149-5-emission-{nom}")
        p.locator('[data-simuler="voter"]').click()
        p.locator('[data-geste="devoiler"]:not([disabled])').wait_for(timeout=5000)
        p.locator('[data-aller="programmation"]').click()
        p.locator("[data-vers-oui]").click()
        p.locator('[data-pilote="programmation"]').wait_for(timeout=5000)
        p.get_by_role("button", name="Toutes les soirées").click()
        p.locator("[data-badge-test]").first.wait_for(timeout=5000)
        tel.verifier(f"149-6-liste-{nom}")
    finally:
        tel.contexte.close()
        tele.contexte.close()
