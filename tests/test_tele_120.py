"""1.20 : l'écran télé (PC recopié sur la télé) et la télécommande du téléphone (dossier 1.20.0, arbitrages d'Ultron).
Aucun réseau : un faux Home Assistant reçoit « soirée démarrée ». Personnes inventées (conftest)."""
import json

import pytest

from app import lumieres, main
from tests.conftest import PRENOMS, Soiree, connecter

URL = "http://ha.exemple/api/webhook/essai"


class Horloge:
    def __init__(self, t=1796400000.0):
        self.t = t

    def __call__(self):
        return self.t


class FauxHA:
    def __init__(self):
        self.recues = []

    def __call__(self, url, charge):
        assert url == URL
        self.recues.append(json.loads(json.dumps(charge)))
        return 200


@pytest.fixture()
def horloge(monkeypatch):
    h = Horloge()
    monkeypatch.setattr(main, "horloge_tele", h)
    return h


@pytest.fixture()
def ha(client, monkeypatch):
    faux = FauxHA()
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=faux, horloge=lambda: 1796400000.0))
    monkeypatch.setattr(main, "_en_fond", lambda f: f())
    connecter(client)
    client.put("/api/reglages", json={"ha_webhook": URL})
    return faux


def lire(client, onglet=""):
    r = client.get("/api/tele" + (f"?onglet={onglet}" if onglet else ""))
    assert r.status_code == 200, r.text
    return r.json()


def commande(client, **corps):
    return client.post("/api/tele", json=corps)


def tout_envoyer(s):
    for p in PRENOMS:
        s.entrer(p)
        s.noter(p, {i: 10 + i % 7 for i in range(1, len(s.chansons) + 1)})
        s.envoyer(p)


def test_veille_au_depart(client, horloge):
    connecter(client)
    e = lire(client)
    assert e["ecran"] == "veille" and e["soiree_id"] is None and e["connecte"] is False


def test_afficher_accueil_augmente_la_version(client, horloge):
    s = Soiree(client)
    avant = lire(client)["version"]
    r = commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    assert r.status_code == 200, r.text
    e = lire(client)
    assert e["ecran"] == "accueil" and e["soiree_id"] == s.id and e["version"] > avant


def test_connecte_seulement_apres_allumer_et_lecture_recente(client, horloge):
    connecter(client)
    lire(client, "onglet-a")                                    # avant le clic « Allumer » : pas connecté
    assert lire(client)["connecte"] is False
    assert commande(client, action="allumer", onglet="onglet-a").json()["maitre"] is True
    assert lire(client)["connecte"] is True
    horloge.t += main.TELE_VU_S + 1                             # plus de lecture de l'écran
    lire(client)                                                # l'aperçu lit sans onglet : ne compte pas
    assert lire(client)["connecte"] is False
    lire(client, "onglet-a")
    assert lire(client)["connecte"] is True


def test_le_dernier_allume_gagne(client, horloge):
    connecter(client)
    commande(client, action="allumer", onglet="ancien")
    commande(client, action="allumer", onglet="nouveau")
    assert lire(client, "ancien")["maitre"] is False
    assert lire(client, "nouveau")["maitre"] is True
    horloge.t += main.TELE_VU_S + 1
    lire(client, "ancien")                                      # l'ancien lit encore : il ne tient plus le voyant
    assert lire(client)["connecte"] is False


def test_demarrer_ouvre_la_soiree_et_previent_home_assistant(client, horloge, ha):
    s = Soiree(client, ouvrir=False)
    r = commande(client, action="demarrer", soiree_id=s.id)
    assert r.status_code == 200, r.text
    assert r.json()["ecran"] == "projecteurs"
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "ouverte"
    assert ha.recues == [{"type": "douze_points", "contrat": 1, "phase": "soiree", "soiree": s.id, "lumieres": True}]
    horloge.t += main.PROJECTEURS_S
    e = lire(client)
    assert e["ecran"] == "accueil"
    # rejouer puis redémarrer une soirée déjà ouverte : pas de 409, seulement les projecteurs (Ultron, constat 2)
    assert commande(client, action="rejouer", soiree_id=s.id).json()["ecran"] == "eteint"
    r = commande(client, action="demarrer", soiree_id=s.id)
    assert r.status_code == 200, r.text
    assert r.json()["ecran"] == "projecteurs" and r.json()["version"] > e["version"]
    assert len(ha.recues) == 2                                  # la pause de la garde repart


def test_ouvrir_depuis_la_regie_previent_aussi_home_assistant(client, ha):
    s = Soiree(client)
    assert ha.recues == [{"type": "douze_points", "contrat": 1, "phase": "soiree", "soiree": s.id, "lumieres": True}]


def test_sans_webhook_rien_ne_part(client, monkeypatch):
    envois = []
    monkeypatch.setattr(main, "_liens_en_fond", lambda _: None)          # 1.73 : les liens d'écoute se cherchent aussi en fond
    monkeypatch.setattr(main, "_en_fond", lambda f: envois.append(f))
    Soiree(client)
    assert envois == []


def test_home_assistant_eteint_ne_casse_rien(client, monkeypatch):
    def panne(url, charge):
        raise OSError("éteint")
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=panne))
    monkeypatch.setattr(main, "_en_fond", lambda f: f())
    connecter(client)
    client.put("/api/reglages", json={"ha_webhook": URL})
    s = Soiree(client, ouvrir=False)
    assert commande(client, action="demarrer", soiree_id=s.id).status_code == 200


def test_projecteurs_pas_rejoues_au_passage_a_l_accueil(client, horloge):
    s = Soiree(client)
    v = commande(client, action="demarrer", soiree_id=s.id).json()["version"]
    horloge.t += main.PROJECTEURS_S + 0.5
    e = lire(client)
    assert e["ecran"] == "accueil" and e["version"] == v and e["ecoule_ms"] == 500


def test_devoiler_refuse_sans_forcer_puis_force_avec_mode(client, horloge):
    s = Soiree(client)
    s.entrer(PRENOMS[0])
    s.noter(PRENOMS[0], {i: 12 for i in range(1, len(s.chansons) + 1)})
    s.envoyer(PRENOMS[0])
    r = commande(client, action="devoiler", soiree_id=s.id)
    assert r.status_code == 409
    assert lire(client)["ecran"] == "veille"
    assert commande(client, action="devoiler", soiree_id=s.id, forcer=True, mode="nimporte").status_code == 422
    r = commande(client, action="devoiler", soiree_id=s.id, forcer=True, mode="court")
    assert r.status_code == 200, r.text
    assert r.json()["ecran"] == "devoilement"
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "devoilement"


def test_ecran_qui_ne_va_pas_avec_la_soiree(client, horloge):
    s = Soiree(client, ouvrir=False)
    assert commande(client, action="afficher", soiree_id=s.id, ecran="devoilement").status_code == 409
    assert commande(client, action="afficher", soiree_id=s.id, ecran="projecteurs").status_code == 409
    assert commande(client, action="afficher", soiree_id=s.id, ecran="cuisine").status_code == 422
    assert commande(client, action="afficher", soiree_id=999, ecran="accueil").status_code == 404
    assert commande(client, action="voler").status_code == 422
    assert lire(client)["ecran"] == "veille"


def test_soiree_supprimee_renvoie_en_veille(client, horloge):
    s = Soiree(client)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    r = client.request("DELETE", f"/api/soirees/{s.id}", json={"confirmation": True})
    assert r.status_code == 200, r.text
    e = lire(client)
    assert e["ecran"] == "veille" and e["soiree_id"] is None


def test_jumeaux_termine_le_devoilement(client, horloge):
    s = Soiree(client)
    tout_envoyer(s)
    commande(client, action="devoiler", soiree_id=s.id)
    assert commande(client, action="jumeaux", soiree_id=s.id).status_code == 200
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "devoilee"
    assert lire(client)["ecran"] == "devoilement"               # l'écran télé reste, il passe seul aux jumeaux


def test_porte_fermee_sans_mot_de_passe_et_aux_invites(client, horloge):
    s = Soiree(client)
    tel = s.entrer(PRENOMS[0])
    client.post("/api/deconnexion")
    assert client.get("/api/tele").status_code == 401
    assert client.post("/api/tele", json={"action": "afficher", "ecran": "veille"}).status_code == 401
    assert client.get("/api/tele", headers=tel).status_code == 401
    assert client.get(f"/invite/{s.jeton}/api/tele", headers=tel).status_code in (404, 405)


def test_veille(client, horloge):
    s = Soiree(client)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    assert commande(client, action="afficher", ecran="veille").json()["ecran"] == "veille"


def test_allumer_met_aussi_la_garde_en_pause(client, horloge, ha):
    """Ultron (phase 4, constat 1) : Windows + K vient juste après « Allumer », avant « Démarrer »."""
    commande(client, action="allumer", onglet="pc")
    assert ha.recues == [{"type": "douze_points", "contrat": 1, "phase": "soiree", "soiree": 0, "lumieres": False}]


def test_devoile_par_la_regie_la_tele_suit(client, horloge):
    """Ultron (phase 4, constat 3) : l'écran télé est recalé sur la soirée."""
    s = Soiree(client)
    tout_envoyer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    v = lire(client)["version"]
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    e = lire(client)
    assert e["ecran"] == "devoilement" and e["version"] > v
    # archivée pendant qu'elle est montrée : veille
    client.post(f"/api/soirees/{s.id}/terminer")
    assert lire(client)["ecran"] == "devoilement"               # dévoilée : le podium puis les jumeaux restent
    assert client.post(f"/api/soirees/{s.id}/archiver").status_code == 200
    assert lire(client)["ecran"] == "veille"


def test_double_devoiler_bascule_quand_meme(client, horloge):
    s = Soiree(client)
    tout_envoyer(s)
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    commande(client, action="afficher", ecran="veille")
    r = commande(client, action="devoiler", soiree_id=s.id)
    assert r.status_code == 200, r.text
    assert r.json()["ecran"] == "devoilement"


def test_jumeaux_refuse_si_la_tele_montre_une_autre_soiree(client, horloge):
    a = Soiree(client)
    commande(client, action="afficher", soiree_id=a.id, ecran="accueil")
    connecter(client)
    b = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale"}).json()["id"]
    assert commande(client, action="jumeaux", soiree_id=b).status_code == 409


def test_soiree_id_illisible(client, horloge):
    connecter(client)
    assert commande(client, action="afficher", soiree_id="abc", ecran="accueil").status_code == 422
