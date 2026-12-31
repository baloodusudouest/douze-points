"""1.72 à l'écran : petit plus, « À télécharger », classement par passage / note / classement, liste de fin de soirée, écran Soirées."""
from __future__ import annotations

import pytest

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401

PETIT = {"width": 375, "height": 667}


def telephone(navigateur, serveur, s, prenom, taille):
    f = Ecran(navigateur, taille, tactile=True)
    f.page.goto(f"{serveur}/invite/{s.jeton}")
    f.page.evaluate(f"localStorage.setItem('douze-points:{s.jeton}', '{s.tel[prenom]['X-Telephone']}')")
    f.page.reload()
    return f


@pytest.mark.parametrize("taille", (PETIT, TELEPHONE))
def test_la_soiree_d_un_invite(serveur, navigateur, api, taille):
    s, moi = Soiree(api, n=12), PRENOMS[0]
    s.noter(moi, {1: 15, 2: 15, 3: 17, 5: 8}, "Correct.")
    f = telephone(navigateur, serveur, s, moi, taille)
    t = f.page
    try:
        # le petit plus : le pouce, puis pourquoi ; « À télécharger » tout de suite
        t.get_by_role("button", name="Pays 2 ").first.click()
        t.get_by_role("dialog", name="Noter Pays 2").wait_for()
        assert t.locator("[data-raison]").count() == 0
        t.locator("[data-plus]").click()
        t.locator('[data-raison="voix"]').click()
        t.locator('[data-raison="langue"]').click()
        t.wait_for_timeout(300)
        f.verifier(f"172-raisons-{taille['width']}")
        t.locator("[data-plus-bon]").click()
        with t.expect_response("**/api/envie"):
            t.locator("[data-envie]").click()
        t.locator('[data-envie][aria-pressed="true"]').wait_for()
        # deux touches rapides sur « + » : pas de zoom, la note monte de deux crans
        assert t.get_by_label("Un cran de plus").evaluate("e => getComputedStyle(e).touchAction") == "manipulation"
        assert t.get_by_label("Note sur 20").evaluate("e => getComputedStyle(e).touchAction") == "none"
        t.wait_for_timeout(300)
        f.verifier(f"172-petit-plus-{taille['width']}")
        bas = t.locator("[data-suite]").bounding_box()
        assert bas["y"] + bas["height"] <= taille["height"], bas                     # « Suivante » reste à l'écran
        with t.expect_response("**/api/note"):
            t.locator("[data-suite]").click()
        t.get_by_role("button", name="Retour à la liste").click()
        assert s.etat(moi)["moi"]["notes"][str(s.chansons[1])]["plus"] == ["voix", "langue"]
        # à égalité, le petit plus passe devant ; les raisons se lisent en touchant la ligne
        t.get_by_role("button", name="Mon classement").click()
        lignes = t.locator("li.rang")
        assert [lignes.nth(i).locator("img, svg").count() >= 1 for i in range(2)] and "Pays 2" in lignes.nth(1).inner_text() and "Pays 1" in lignes.nth(2).inner_text()
        t.wait_for_timeout(300)
        f.verifier(f"172-classement-{taille['width']}")
        t.get_by_role("button", name="Voir le commentaire sur Pays 2").click()
        assert "Voix, Chante dans sa langue" in t.get_by_role("dialog", name="Commentaire sur Pays 2").inner_text()
        t.get_by_role("button", name="Fermer", exact=True).click()
        # par passage : tout l'ordre du show, chansons pas notées comprises ; par note : la meilleure d'abord. Rien ne s'y range
        t.locator('[data-tri="passage"]').click()
        lignes = t.locator('[data-liste-triee="passage"] li')
        assert lignes.count() == 12 and "Pays 1" in lignes.nth(0).inner_text() and "Pas encore notée" in lignes.nth(3).inner_text()
        assert t.locator("li.rang").count() == 0
        f.verifier(f"172-passage-{taille['width']}")
        t.locator('[data-tri="note"]').click()
        lignes = t.locator('[data-liste-triee="note"] li')
        assert [lignes.nth(i).inner_text().split("Pays ")[1][:1] for i in range(4)] == ["3", "2", "1", "5"]
        t.locator('[data-tri="classement"]').click()
        assert t.locator("li.rang").count() == 4 and s.etat(moi)["moi"]["classement_main"] is False
        # le dévoilement passé : la liste à emporter, et les photos des invités
        for p in PRENOMS[1:]:
            s.noter(p, {i: 5 + i for i in range(1, 13)})
        api.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True})
        api.post(f"/api/soirees/{s.id}/terminer")
        bloc = t.locator("[data-envies]")
        bloc.wait_for(timeout=8000)
        bloc.scroll_into_view_if_needed()
        assert "Titre 2" in bloc.inner_text() and bloc.locator('a[data-sur="false"]').count() == 3
        assert bloc.get_by_role("link", name="Envoyer par WhatsApp").get_attribute("href").startswith("https://wa.me/?text=Mes%20chansons")
        t.locator("[data-copier-envies]").click()
        t.get_by_text("Liste copiée.").wait_for()
        t.wait_for_timeout(200)
        f.verifier(f"172-liste-{taille['width']}")
        with t.expect_request(lambda r: "/api/portrait/" in r.url):
            t.get_by_role("button", name="Les pays", exact=True).click()
        with t.expect_response("**/api/envie"):
            t.locator('[data-explorer="pays"] [data-envie]').click()
        t.wait_for_timeout(300)
        f.verifier(f"172-pays-{taille['width']}")
        t.get_by_role("button", name="La soirée", exact=True).click()
        assert bloc.locator("li").count() == 2
    finally:
        f.contexte.close()


def test_l_ecran_soirees(serveur, navigateur, api):
    for x in api.get("/api/soirees").json():
        r = api.request("DELETE", f"/api/soirees/{x['id']}", json={"confirmation": True})
        assert r.status_code == 200, r.text
    for _ in range(2):
        s = Soiree(api, n=4)
        s.tout_le_monde()
        api.post(f"/api/soirees/{s.id}/devoiler")
        api.post(f"/api/soirees/{s.id}/terminer")
        assert api.post(f"/api/soirees/{s.id}/archiver").status_code == 200
    f = Ecran(navigateur, PC)
    p = f.page
    try:
        entrer(p, serveur + "/#/soirees")
        nouvelle, passees = p.locator("[data-nouvelle-soiree]"), p.get_by_role("region", name="Soirées passées")
        nouvelle.wait_for()
        passees.wait_for()
        a, b = nouvelle.bounding_box(), passees.bounding_box()
        assert abs(a["x"] - b["x"]) < 2 and abs(a["width"] - b["width"]) < 2, (a, b)          # même largeur
        # le menu « … » : une ligne par geste, sans chevauchement ni nom répété
        p.get_by_role("button", name="Plus d'actions").first.click()
        choix = p.get_by_role("menuitem")
        boites = [choix.nth(i).bounding_box() for i in range(choix.count())]
        assert len(boites) >= 1 and all(x["y"] + x["height"] <= y["y"] + 1 for x, y in zip(boites, boites[1:]))
        assert all(choix.nth(i).evaluate("e => e.scrollHeight <= e.clientHeight + 1") for i in range(choix.count()))
        assert "Finale de démonstration" not in choix.first.inner_text() and "Finale de démonstration" in choix.first.get_attribute("aria-label")
        f.verifier("172-soirees")
    finally:
        f.contexte.close()
