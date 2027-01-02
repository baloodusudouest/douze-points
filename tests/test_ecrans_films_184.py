"""1.84 à l'écran : déposer les films du mode d'emploi d'un coup, confirmer avant de remplacer, l'état des écrans de note. Tout est inventé."""
import time

import pytest

from app import main
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, ouvrir_pave, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_films_assembles_184 import film, telephone
from tests.test_onglet_habillage_182 import LG

FILM = f"mode_emploi_demi1--{LG}"


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_deposer_des_films(serveur, navigateur, api, tmp_path, taille, tactile):  # noqa: F811
    film(tmp_path / "Rituel.mp4")
    telephone(tmp_path / "Ecran.mp4")
    (tmp_path / "zut.mp4").write_bytes((tmp_path / "Rituel.mp4").read_bytes()[:3000])
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    etats = lambda: [x.get_attribute("data-film-envoye") for x in p.locator("[data-film-envoye]").all()]  # noqa: E731
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        bloc = p.locator("[data-films-emploi]")
        bloc.wait_for()
        p.locator("[data-deposer-films]").set_input_files([str(tmp_path / "Rituel.mp4"), str(tmp_path / "Ecran.mp4"), str(tmp_path / "zut.mp4")])
        p.wait_for_function("document.querySelectorAll('[data-film-envoye=fait]').length === 2", timeout=20000)
        assert etats() == ["fait", "fait", "refus"] and "dépose-le dans la case" in bloc.inner_text()
        p.locator("[data-ecran-note=onglets]").get_by_text("Manque : Demi 2, Finale").wait_for()
        bloc.scroll_into_view_if_needed()
        e.verifier(f"184-films-{taille['width']}")
        # le même encore : rien n'est écrasé sans le dire
        p.locator("[data-deposer-films]").set_input_files([str(tmp_path / "Rituel.mp4")])
        p.locator("[data-films-deja]").wait_for()
        e.verifier(f"184-films-deja-{taille['width']}")
        p.get_by_role("button", name="Garder l'ancien").click()
        assert etats() == ["garde"]
        # il se prépare tout seul
        fin = time.monotonic() + 60
        while time.monotonic() < fin:
            o = next(x for x in api.get("/api/emissions", params={"habillage": LG}).json()["emissions"] if x["cle"] == "demi1")
            a = next(x for x in o["elements"] if x["cle"] == "mode_emploi")["film"]["fichier"]["assemblage"]
            if a["etat"] == "pret":
                break
            time.sleep(1)
        assert a["etat"] == "pret"
        p.reload()
        ouvrir_pave(p, "mode_emploi")
        ligne = p.locator(f"[data-film-decor='{LG}']")
        assert ligne.locator("[data-assemblage=pret]").count() == 1
        ligne.locator("input[type=file]").set_input_files(str(tmp_path / "Rituel.mp4"))
        ligne.locator("[data-confirmer]").wait_for()
        e.verifier(f"184-remplacer-{taille['width']}")
        ligne.get_by_role("button", name="Garder").click()
        assert ligne.locator("[data-confirmer]").count() == 0
    finally:
        api.delete(f"/api/videos/{FILM}")
        main._telephone("demi1", "onglets").unlink()
        e.page.context.close()
