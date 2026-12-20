"""1.23.0 (contrat 4) : l'Anneau ouvre « #/a-traiter?tuile=a-cloturer » ; l'écran « À traiter » s'affiche (le routeur
coupe au « ? »), la tuile `#a-cloturer` existe et reçoit la mise en avant. Soirée inventée, mise à « dévoilée »."""
import pytest

from app import main
from tests.conftest import connecter
from tests.test_ecrans import MOT_DE_PASSE, PC, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_ouverture_121 import api  # noqa: F401


def test_ouvrir_l_ecran_sur_la_tuile(serveur, navigateur, api):
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale",
                                         "nom": "Finale à traiter"}).json()["id"]
    with main.base(main.cfg().data) as cx:                   # le serveur de test tourne dans ce processus
        cx.execute("UPDATE soiree SET etat='devoilee' WHERE id=?", (sid,))
    ecran = Ecran(navigateur, PC)
    p = ecran.page
    p.goto(serveur + "/#/a-traiter?tuile=a-cloturer")
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.get_by_role("heading", name="À traiter").wait_for(timeout=10000)
    p.locator("#a-cloturer").wait_for(timeout=10000)
    p.locator("#a-cloturer.tuile-visee").wait_for(timeout=5000)
    # 1.33 : la tuile porte le nom et le nombre ; la liste de la tuile ouverte nomme la soirée
    assert "Soirées à clôturer" in p.locator("#a-cloturer").inner_text() and p.locator("#a-cloturer .chiffre").inner_text() == "1"
    p.get_by_role("region", name="Soirées à clôturer").get_by_text("Finale à traiter").wait_for()
    ecran.verifier("pc-123-a-traiter-tuile")
    ecran.contexte.close()
