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
            # 1.82 : « Importer l'habillage » : l'édition officielle et ses trois versions ; le reste par mode
            o = p.locator('[data-officiel="2024-malmo"]')
            o.wait_for()
            assert o.locator("[data-version]").count() == 3 and o.locator("[data-version]:disabled").count() == 0
            p.locator("[data-filtre=volume]").click()
            assert p.locator('[data-habillage="2023-liverpool-3d"]').count() == 1
            p.wait_for_timeout(1500)
            e.verifier(f"163-modes-{nom}")
            p.locator("[data-filtre=photo]").click()
            p.locator("[data-habillage*=paris]").first.scroll_into_view_if_needed()
            p.wait_for_timeout(1200)
            e.verifier(f"163-modes-{nom}-capitales")
            o.locator("[data-version=photo]").click()
            o.locator("[data-prendre-officiel]").click()
            p.locator('[data-ton-choix="2024-malmo-photo"] [data-importer-decor]').click()
            bloc.locator("[data-habillage-actuel]", has_text="train de nuit").wait_for()
            assert api.get(f"/api/soirees/{sid}").json()["habillage"]["id"] == "2024-malmo-photo"
            api.put(f"/api/soirees/{sid}/habillage", json={"habillage": ""})
        finally:
            e.contexte.close()
