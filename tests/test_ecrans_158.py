"""1.58 à l'écran : « Pourquoi ce décor ? » sur le téléphone de l'invité."""
from __future__ import annotations

from app import main
from tests.conftest import PRENOMS, Soiree, connecter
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
                cx.execute("UPDATE soiree SET habillage='perso-x', ville='Trifouilly' WHERE id=?", (s.id,))
            t.locator("[data-clins]").wait_for(state="detached", timeout=9000)
        finally:
            f.contexte.close()


def test_lien_ouvert_avant_la_soiree(serveur, navigateur, api):
    """1.59.1 : avant le début, le « 12 » parmi les cœurs et un mot pour patienter, rien d'autre ; la page s'ouvre toute seule ensuite."""
    connecter(api)
    sid, nom = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": "Finale secrète"}).json()["id"], "Finale secrète"
    assert api.put(f"/api/soirees/{sid}/chansons", json={"texte": "Pays 1\tArtiste 1\tTitre 1"}).status_code == 200
    gens = [x["id"] for x in api.get("/api/invites").json()] or [api.post("/api/invites", json={"prenom": PRENOMS[0]}).json()["id"]]
    assert api.put(f"/api/soirees/{sid}/attendus", json={"invites": gens}).status_code == 200
    jeton = api.get(f"/api/soirees/{sid}").json()["jeton_invite"]
    for largeur, hauteur in ((390, 844), (844, 390), (1280, 800)):
        f = Ecran(navigateur, {"width": largeur, "height": hauteur}, tactile=largeur < 1000)
        t = f.page
        try:
            t.goto(f"{serveur}/invite/{jeton}")
            attente = t.locator("[data-pas-commencee]")
            texte = attente.get_by_text("La soirée n'est pas encore commencée")
            texte.wait_for()
            assert attente.get_by_text("Un peu de patience…").is_visible() and attente.locator("canvas").count() == 1
            assert t.locator("main > :not([data-pas-commencee])").count() == 0 and nom not in t.locator("main").inner_text()
            r = attente.get_by_role("status").bounding_box()
            assert r["x"] >= 0 and r["y"] >= 0 and r["x"] + r["width"] <= largeur and r["y"] + r["height"] <= hauteur
            t.wait_for_timeout(1000)
            f.verifier(f"1591-avant-{largeur}")
            if largeur == 1280:
                assert api.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
                t.get_by_role("heading", name=nom).wait_for(timeout=9000)
                assert attente.count() == 0
        finally:
            f.contexte.close()
