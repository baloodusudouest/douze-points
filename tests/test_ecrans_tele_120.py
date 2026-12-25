"""1.20 : tests d'écran de l'écran télé (PC en 1920 × 1080) et de la télécommande (téléphone 390 × 844).

Le PC et le téléphone sont deux navigateurs séparés (deux sessions), comme dans le salon. Le serveur de démonstration
et le navigateur sont ceux de tests/test_ecrans.py (personnes inventées). Aucune erreur de page, aucun débordement.
"""
import httpx
import pytest

from tests.conftest import Soiree
from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, TELEPHONE, Ecran, navigateur, serveur, jouer_ici  # noqa: F401

TELE = {"width": 1920, "height": 1080}


def se_connecter(page):
    page.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    page.get_by_role("button", name="Se connecter").click()


def etat_tele(api):
    return api.get("/api/tele").json()


@pytest.fixture()
def api(serveur):
    with httpx.Client(base_url=serveur, timeout=10) as c:
        yield c


def test_ecran_tele_et_telecommande(serveur, navigateur, api):
    soiree = Soiree(api, n=6, ouvrir=False)

    # ---------------- le PC : l'écran télé, puis « Allumer »
    pc = Ecran(navigateur, TELE)
    pc.contexte.add_init_script(FAUX_AUDIO)
    pc.page.goto(serveur + "/#/tele")
    se_connecter(pc.page)
    allumer = pc.page.locator("[data-allumer]")
    allumer.wait_for()
    assert pc.page.get_by_role("navigation", name="Sections").count() == 0          # ni rail ni pilule
    pc.verifier("tele-0-allumer")
    assert etat_tele(api)["connecte"] is False                                     # pas avant le clic (Ultron 6)
    allumer.click()
    pc.page.locator("[data-veille]").wait_for()
    pc.page.wait_for_timeout(1300)
    assert etat_tele(api)["connecte"] is True
    pc.verifier("tele-1-veille")

    # ---------------- le téléphone : la soirée, puis la télécommande
    tel = Ecran(navigateur, TELEPHONE, tactile=True)
    tel.contexte.add_init_script(FAUX_AUDIO)
    ecritures_apercu = []
    tel.page.on("request", lambda r: ecritures_apercu.append(r.url)
                if r.method != "GET" and r.frame != tel.page.main_frame else None)
    tel.page.goto(serveur + f"/#/soiree/{soiree.id}")
    se_connecter(tel.page)
    tel.page.locator("[data-ouvrir-telecommande]").first.click()
    tel.page.locator("[data-telecommande]").wait_for()
    tel.page.locator('[data-connecte="oui"]').wait_for(timeout=5000)
    apercu = tel.page.frame_locator("iframe[title=\"Aperçu de l'écran télé\"]")
    apercu.locator('[data-tele="apercu"]').wait_for(state="attached")
    tel.verifier("telecommande-0-veille")

    # 1.46 : « Lancer la soirée » : les cœurs à la télé, puis « C'est sur la télé » : l'accueil
    tel.page.locator('[data-geste="lancer"]').click()
    pc.page.locator("[data-preparation-tele]").wait_for(timeout=6000)
    pc.verifier("tele-1b-preparation")
    tel.verifier("telecommande-0b-preparation")
    tel.page.locator('[data-geste="continuer"]').click()
    pc.page.locator('[data-ecran="accueil"]').wait_for(state="attached", timeout=6000)
    assert api.get(f"/api/soirees/{soiree.id}").json()["etat"] == "ouverte"
    pc.page.get_by_alt_text("QR code du lien des invités").wait_for()
    assert pc.page.get_by_role("button", name="Copier le lien").count() == 0       # aucun bouton de régie
    pc.verifier("tele-2-accueil")
    apercu.locator('[data-ecran="accueil"]').wait_for(state="attached", timeout=6000)
    tel.verifier("telecommande-1-accueil")
    # l'aperçu est muet ; la télé, elle, a demandé la musique d'attente
    frame = next(f for f in tel.page.frames if f != tel.page.main_frame)
    assert frame.evaluate("window.__DOUZE_POINTS_SONS") == []
    assert "attente" in pc.page.evaluate("window.__DOUZE_POINTS_SONS")

    # ---------------- tout le monde envoie, puis « Lancer le dévoilement » depuis la télécommande
    assert api.post(f"/api/soirees/{soiree.id}/deroule", json={"action": "aller", "cible": "emission"}).status_code == 200
    pc.page.locator("[data-emission]").wait_for(timeout=6000)
    pc.verifier("tele-2b-emission")
    tel.verifier("telecommande-1b-emission-sans-classement")
    soiree.tout_le_monde()
    tel.page.locator('[data-geste="devoiler"]:not([disabled])').click()
    pc.page.locator("[data-preparation-tele]").wait_for(timeout=6000)
    assert api.get(f"/api/soirees/{soiree.id}").json()["etat"] == "ouverte"       # rien n'est figé pendant la préparation
    tel.page.locator('[data-geste="partir"]').click()
    pc.page.locator('[data-ecran="devoilement"]').wait_for(state="attached", timeout=6000)
    assert api.get(f"/api/soirees/{soiree.id}").json()["etat"] == "devoilement"
    pc.page.wait_for_timeout(800)
    assert pc.page.get_by_role("button", name="Tout afficher").count() == 0
    pc.verifier("tele-3-devoilement")
    tel.page.locator("[data-suivant]").wait_for()
    avant = api.get(f"/api/soirees/{soiree.id}/devoilement").json()["pas"]
    tel.page.locator("[data-suivant]").click()
    pc.page.wait_for_function(
        f"() => fetch('/api/soirees/{soiree.id}/devoilement').then(r => r.json()).then(d => d.pas > {avant})", timeout=2000)
    tel.page.locator("[data-pas]").wait_for()
    tel.page.wait_for_timeout(1700)
    assert tel.page.locator("[data-revenir]").is_enabled()
    tel.verifier("telecommande-2-devoilement")

    # l'aperçu n'a rien écrit de toute la soirée (Ultron 1)
    assert ecritures_apercu == []

    # ---------------- un deuxième écran télé allumé : le premier se tait
    pc2 = pc.autre_page(TELE)
    pc2.page.goto(serveur + "/#/tele")
    pc2.page.locator("[data-allumer]").click()
    pc.page.locator("[data-repris]").wait_for(timeout=4000)
    pc.verifier("tele-4-repris")
    pc2.verifier("tele-5-nouvel-ecran")
    pc.contexte.close()
    tel.contexte.close()


def test_sans_ecran_tele_le_telephone_garde_l_ancien_mode(serveur, navigateur, api):
    # aucun écran télé allumé depuis TELE_VU_S : « Écran d'accueil » s'ouvre sur le téléphone, comme avant
    import time
    from app import main
    time.sleep(main.TELE_VU_S + 0.5)
    from tests.conftest import connecter
    connecter(api)                                  # mêmes invités que le premier test (déjà créés)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale",
                                         "nom": "Deuxième soirée"}).json()["id"]
    api.put(f"/api/soirees/{sid}/chansons", json={"texte": "Pays 1\tArtiste 1\tTitre 1\nPays 2\tArtiste 2\tTitre 2"})
    invites = [i["id"] for i in api.get("/api/invites").json()][:2]
    api.put(f"/api/soirees/{sid}/attendus", json={"invites": invites})
    assert api.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
    tel = Ecran(navigateur, TELEPHONE, tactile=True)
    tel.contexte.add_init_script(FAUX_AUDIO)
    tel.page.goto(serveur + f"/#/soiree/{sid}")
    se_connecter(tel.page)
    jouer_ici(tel.page, "accueil")
    tel.page.get_by_role("button", name="Copier le lien").wait_for()
    assert tel.page.locator("[data-telecommande]").count() == 0
    tel.verifier("ancien-mode-accueil")
    tel.contexte.close()
