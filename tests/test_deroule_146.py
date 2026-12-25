"""1.46 : le déroulé de la soirée tenu par le serveur (partie 1 de « la soirée en cinq étapes »). Personnes inventées."""
import pytest

from app import deroule, main
from tests.conftest import PRENOMS, Soiree
from tests.test_tele_120 import Horloge, commande, lire


@pytest.fixture()
def temps(monkeypatch):
    """L'heure du serveur et celle de l'écran télé avancent ensemble."""
    h = Horloge()
    monkeypatch.setattr(main, "horloge", h)
    monkeypatch.setattr(main, "horloge_tele", h)
    monkeypatch.setattr(main, "_hymne_manquant", lambda: False)
    return h


def etat(s):
    r = s.c.get(f"/api/soirees/{s.id}/deroule")
    assert r.status_code == 200, r.text
    return r.json()


def geste(s, action, code=200, **corps):
    r = s.c.post(f"/api/soirees/{s.id}/deroule", json={"action": action, **corps})
    assert r.status_code == code, (action, r.status_code, r.text)
    return r.json()


def allumer(s):
    assert commande(s.c, action="allumer", onglet="pc").status_code == 200


def arriver(s, *prenoms):
    for p in prenoms:
        s.entrer(p)
        s.noter(p, {1: 12})


def tout_envoyer(s):
    for p in PRENOMS:
        s.noter(p, {1: 10, 2: 12, 3: 14})
        s.envoyer(p)


def attendre(s, temps, secondes):
    """Le temps passe, l'écran télé lit chaque seconde."""
    for _ in range(int(secondes)):
        temps.t += 1
        lire(s.c, "pc")


def test_une_soiree_entiere(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    assert etat(s)["etape"] == "programmation"
    assert geste(s, "lancer")["phase"] == "preparation"
    assert lire(client, "pc")["ecran"] == "preparation"
    assert geste(s, "continuer")["phase"] == "accueil"
    assert lire(client, "pc")["ecran"] == "accueil"
    arriver(s, *PRENOMS[:3])
    attendre(s, temps, 60)
    d = etat(s)
    assert d["phase"] == "accueil" and d["arrives"] == 3 and d["absents"] == [PRENOMS[3]]     # on attend le dernier
    arriver(s, PRENOMS[3])
    lire(client, "pc")
    assert etat(s)["phase"] == "depart" and etat(s)["reste_ms"] == 30000
    attendre(s, temps, 29)
    assert etat(s)["phase"] == "depart"
    attendre(s, temps, 1)
    e = lire(client, "pc")
    assert e["deroule"]["phase"] == "ouverture" and e["ouverture"]["etape"] == "generique" and e["ecran"] == "accueil"
    client.post(f"/api/soirees/{s.id}/ouverture/etape", json={"etape": "fini", "version": e["ouverture"]["version"]})
    assert lire(client, "pc")["deroule"]["phase"] == "mode_emploi"
    attendre(s, temps, 59)
    assert etat(s)["phase"] == "mode_emploi"
    attendre(s, temps, 1)
    e = lire(client, "pc")
    assert e["ecran"] == "emission" and e["deroule"]["etape"] == "emission"
    geste(s, "devoiler", 409)                                    # personne n'a encore envoyé
    tout_envoyer(s)
    assert etat(s)["envoyes"] == 4 and etat(s)["manquants"] == []
    assert geste(s, "devoiler")["phase"] == "preparation_devoilement"
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "ouverte"        # rien n'est figé pendant la préparation
    attendre(s, temps, 40)                                       # l'écran met longtemps à revenir : rien ne se met en pause
    assert geste(s, "partir")["phase"] == "devoilement"
    assert lire(client, "pc")["ecran"] == "devoilement"
    assert client.get(f"/api/soirees/{s.id}/devoilement").json()["auto"]["pause"] is False
    client.post(f"/api/soirees/{s.id}/terminer")
    assert etat(s)["phase"] == "jumeaux" and lire(client, "pc")["ecran"] == "devoilement"
    assert geste(s, "fin")["etape"] == "conclusion"
    e = lire(client, "pc")
    assert e["ecran"] == "veille" and e["soiree_id"] is None


def test_un_double_appui_ne_compte_qu_une_fois(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    vu = etat(s)["version"]
    geste(s, "lancer", vu=vu)
    geste(s, "lancer", 409, vu=vu)                               # l'autre télécommande, en retard
    assert etat(s)["phase"] == "preparation"


def test_attendre_puis_maintenant_et_commencer_sans(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    lire(client, "pc")
    assert geste(s, "attendre")["phase"] == "accueil"
    attendre(s, temps, 120)
    assert etat(s)["phase"] == "accueil"                         # « Attendre » : il ne repart pas seul
    assert geste(s, "maintenant")["phase"] == "ouverture"
    assert geste(s, "aller", cible="accueil")["phase"] == "accueil"


def test_commencer_sans_l_absent_ne_l_ecarte_pas(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS[:3])
    geste(s, "maintenant", 409)
    assert geste(s, "maintenant", sans=True)["phase"] == "ouverture"
    assert all(p["etat"] != "ecarte" for p in client.get(f"/api/soirees/{s.id}").json()["participants"])
    arriver(s, PRENOMS[3])                                       # il arrive pendant le générique : il peut noter


def test_devoiler_sans(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    geste(s, "aller", cible="emission")
    s.entrer(PRENOMS[0])
    s.noter(PRENOMS[0], {1: 10, 2: 12, 3: 14})
    s.envoyer(PRENOMS[0])
    s.entrer(PRENOMS[1])
    s.noter(PRENOMS[1], {1: 8})
    assert [m["prenom"] for m in etat(s)["manquants"]] == PRENOMS[1:]
    geste(s, "devoiler", 409)
    geste(s, "devoiler", sans=True)
    assert geste(s, "annuler")["phase"] == "emission"
    geste(s, "devoiler", sans=True)
    assert geste(s, "partir")["phase"] == "devoilement"


def test_sans_ecran_tele_rien_ne_part(client, temps):
    s = Soiree(client, n=3)
    arriver(s, *PRENOMS)
    temps.t += 600
    assert etat(s)["phase"] == "accueil"
    geste(s, "maintenant", 409)
    tout_envoyer(s)
    geste(s, "devoiler")
    geste(s, "partir", 409)
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "ouverte"


def test_le_serveur_redemarre_en_pleine_soiree(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    lire(client, "pc")
    geste(s, "maintenant")
    geste(s, "passer")
    geste(s, "passer")
    avant = lire(client, "pc")
    main.ETAT.pop("tele")                                        # la mémoire est perdue, la base reste
    main.ETAT.pop("ouverture")
    apres = lire(client, "pc")
    assert apres["ecran"] == "emission" and apres["version"] >= avant["version"]
    assert apres["maitre"] is True and apres["connecte"] is True
    attendre(s, temps, 120)
    assert etat(s)["phase"] == "emission"                        # ni générique ni mode d'emploi rejoués


def test_sans_hymne_le_mode_d_emploi_tout_de_suite(client, temps, monkeypatch):
    monkeypatch.setattr(main, "_hymne_manquant", lambda: True)
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    assert geste(s, "maintenant")["phase"] == "mode_emploi"


def test_l_etat_de_la_soiree_a_toujours_raison():
    assert deroule.recaler("emission", "devoilement", False) == "devoilement"
    assert deroule.recaler("emission", "devoilee", False) == "jumeaux"
    assert deroule.recaler("conclusion", "devoilee", False) == "conclusion"
    assert deroule.recaler("jumeaux", "devoilee", True) == "conclusion"
    assert deroule.recaler("emission", "brouillon", False) == "programmation"
    assert deroule.depart("ouverte", True, False) == "emission"
    assert deroule.depart("ouverte", False, False) == "accueil"
