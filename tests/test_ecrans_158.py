"""1.58 à l'écran : « Pourquoi ce décor ? » sur le téléphone de l'invité."""
from __future__ import annotations

from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api  # noqa: F401


def test_l_icone_du_decor_sur_le_telephone(serveur, navigateur, api):
    s = Soiree(api, n=6)
    s.entrer(PRENOMS[0])
    s.noter(PRENOMS[0], {1: 12})
    for largeur, hauteur in ((375, 667), (390, 844)):
        with main.base(main.cfg().data) as cx:
            cx.execute("UPDATE soiree SET habillage='2023-liverpool' WHERE id=?", (s.id,))
        f = Ecran(navigateur, {"width": largeur, "height": hauteur}, tactile=True)
        t = f.page
        try:
            t.goto(f"{serveur}/invite/{s.jeton}")                                     # même avant d'avoir dit qui on est
            t.locator("[data-clins]").click()
            feuille = t.get_by_role("dialog", name="Pourquoi ce décor ?")
            feuille.get_by_role("heading", name="Liverpool 2023").wait_for()
            assert "Beatles" in feuille.inner_text() and "Les clins d'œil à repérer" in feuille.inner_text()
            assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")
            t.wait_for_timeout(500)                                                     # la feuille a fini de monter
            r = feuille.bounding_box()
            assert r["y"] >= 0 and r["y"] + r["height"] <= hauteur + 1
            f.verifier(f"158-clins-{largeur}")
            dernier = feuille.locator("dl > div").last
            dernier.scroll_into_view_if_needed()
            assert dernier.bounding_box()["y"] < feuille.get_by_role("button", name="Fermer").bounding_box()["y"]
            f.verifier(f"158-clins-bas-{largeur}")
            feuille.get_by_role("button", name="Fermer").click()
            assert t.locator("[data-clins-feuille]").count() == 0
            t.evaluate(f"localStorage.setItem('douze-points:{s.jeton}', '{s.tel[PRENOMS[0]]['X-Telephone']}')")
            t.reload()
            t.get_by_role("button", name="Pays 3").wait_for()                       # pendant la notation aussi
            t.locator("[data-clins]").click()
            t.keyboard.press("Escape")
            assert t.locator("[data-clins-feuille]").count() == 0
            f.verifier(f"158-notation-{largeur}")
            with main.base(main.cfg().data) as cx:
                cx.execute("UPDATE soiree SET habillage='perso-x' WHERE id=?", (s.id,))
            t.locator("[data-clins]").wait_for(state="detached", timeout=9000)
        finally:
            f.contexte.close()
