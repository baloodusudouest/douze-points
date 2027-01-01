"""1.63 : dans la soirée, une ligne par édition et trois cases ; celles qui ne sont pas faites ne se choisissent pas."""
from tests.conftest import connecter
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


def test_trois_cases_par_edition(serveur, navigateur, api):
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2024, "emission": "finale", "nom": "Soirée des modes"}).json()["id"]
    for taille, nom in ((PC, "pc"), (TELEPHONE, "tel")):
        e = Ecran(navigateur, taille)
        try:
            p = e.page
            entrer(p, serveur + f"/#/soiree/{sid}")
            bloc = p.locator("[data-choix-habillage]")
            bloc.locator("[data-changer-habillage]").click()
            ligne = bloc.locator('[data-lieu="2024-malmo"]')
            ligne.wait_for()
            assert ligne.locator("[data-mode]").count() == 3
            assert ligne.locator('[data-etat="en-cours"]').count() == 0        # 1.64 : ses trois modes sont faits
            autre = bloc.locator('[data-lieu="2023-liverpool"]')
            assert autre.locator('[data-mode="volume"] [data-habillage="2023-liverpool-3d"]').count() == 1        # 1.79 : la dernière case « En cours » est faite
            assert bloc.locator('[data-mode="volume"][data-etat="en-cours"]').count() == 0
            ligne.scroll_into_view_if_needed()
            p.wait_for_timeout(1500)
            e.verifier(f"163-modes-{nom}")
            bloc.locator('[data-lieu="paris"]').scroll_into_view_if_needed()
            p.wait_for_timeout(1200)
            e.verifier(f"163-modes-{nom}-capitales")
            ligne.locator('[data-habillage="2024-malmo-photo"]').click()
            bloc.locator("[data-habillage-actuel]", has_text="train de nuit").wait_for()
            assert api.get(f"/api/soirees/{sid}").json()["habillage"]["id"] == "2024-malmo-photo"
            api.put(f"/api/soirees/{sid}/habillage", json={"habillage": ""})
        finally:
            e.contexte.close()
