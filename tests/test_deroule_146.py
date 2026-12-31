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
    monkeypatch.setattr(main, "_hymne_manquant", lambda *_: False)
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
    assert etat(s)["phase"] == "mode_emploi" and etat(s)["reste_ms"] == 30000      # 1.58 : le mode d'emploi d'abord
    attendre(s, temps, 29)
    assert etat(s)["phase"] == "mode_emploi"
    attendre(s, temps, 1)
    lire(client, "pc")
    assert etat(s)["phase"] == "depart" and etat(s)["reste_ms"] == 30000
    attendre(s, temps, 29)
    assert etat(s)["phase"] == "depart"
    attendre(s, temps, 1)
    e = lire(client, "pc")
    assert e["deroule"]["phase"] == "ouverture" and e["ouverture"]["etape"] == "generique" and e["ecran"] == "accueil"
    client.post(f"/api/soirees/{s.id}/ouverture/etape", json={"etape": "fini", "version": e["ouverture"]["version"]})
    e = lire(client, "pc")                                       # le générique fini : la télé, tout de suite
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
    assert geste(s, "attendre")["phase"] == "accueil"
    attendre(s, temps, 120)
    assert etat(s)["phase"] == "accueil"                         # « Attendre » : il ne repart pas seul
    assert geste(s, "maintenant")["phase"] == "mode_emploi"
    assert geste(s, "passer")["phase"] == "depart"
    d = geste(s, "attendre")
    assert d["phase"] == "depart" and d["attendre"] and d["reste_ms"] is None
    attendre(s, temps, 120)
    assert etat(s)["phase"] == "depart"                          # le décompte aussi peut attendre, sans revenir en arrière
    assert geste(s, "maintenant")["phase"] == "ouverture"
    assert geste(s, "aller", cible="accueil")["phase"] == "accueil"


def test_commencer_sans_l_absent_ne_l_ecarte_pas(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS[:3])
    geste(s, "maintenant", 409)
    assert geste(s, "maintenant", sans=True)["phase"] == "mode_emploi"
    attendre(s, temps, 31)
    assert etat(s)["phase"] == "depart"                          # l'absent ne fait pas revenir à l'accueil
    assert geste(s, "maintenant")["phase"] == "ouverture"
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
    geste(s, "passer")
    geste(s, "maintenant")
    geste(s, "passer")
    avant = lire(client, "pc")
    main.ETAT.pop("tele")                                        # la mémoire est perdue, la base reste
    main.ETAT.pop("ouverture")
    apres = lire(client, "pc")
    assert apres["ecran"] == "emission" and apres["version"] >= avant["version"]
    assert apres["maitre"] is True and apres["connecte"] is True
    attendre(s, temps, 120)
    assert etat(s)["phase"] == "emission"                        # ni générique ni mode d'emploi rejoués


def test_sans_hymne_l_emission_apres_le_mode_d_emploi(client, temps, monkeypatch):
    monkeypatch.setattr(main, "_hymne_manquant", lambda *_: True)
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    assert geste(s, "maintenant")["phase"] == "mode_emploi"
    geste(s, "passer")
    assert geste(s, "maintenant")["phase"] == "emission"


def test_un_invite_ajoute_pendant_le_mode_d_emploi(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    lire(client, "pc")
    assert etat(s)["phase"] == "mode_emploi"
    nouveau = client.post("/api/invites", json={"prenom": "Edmond"}).json()["id"]
    ids = [i["id"] for i in client.get("/api/invites").json() if i["prenom"] in PRENOMS]
    assert client.put(f"/api/soirees/{s.id}/attendus", json={"invites": [*ids, nouveau]}).status_code == 200
    attendre(s, temps, 5)
    assert etat(s)["phase"] == "accueil" and etat(s)["absents"] == ["Edmond"]


def test_le_mode_d_emploi_attend_le_film_mais_pas_sans_fin(client, temps, monkeypatch):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    monkeypatch.setattr(main, "_film_se_prepare", lambda _i: {"etat": "tournage", "pourcent": 40})
    lire(client, "pc")
    attendre(s, temps, 45)
    assert etat(s)["phase"] == "mode_emploi" and etat(s)["film"]["pourcent"] == 40 and etat(s)["reste_ms"] == 0
    monkeypatch.setattr(main, "_film_se_prepare", lambda _i: None)
    attendre(s, temps, 1)
    assert etat(s)["phase"] == "depart"                          # prêt : on enchaîne aussitôt
    geste(s, "reculer")
    monkeypatch.setattr(main, "_film_se_prepare", lambda _i: {"etat": "tournage", "pourcent": 40})
    attendre(s, temps, 59)
    assert etat(s)["phase"] == "mode_emploi"
    attendre(s, temps, 1)
    assert etat(s)["phase"] == "depart"                          # trente secondes de plus, jamais davantage


def test_tout_le_monde_est_la_part_avant_la_fin_du_film(client, temps, monkeypatch):
    """1.69.2 : le décompte couvre la fin du tournage ; mal estimé, le générique attend encore un peu, sans afficher zéro."""
    s, reste = Soiree(client, n=3), {"s": 60.0}
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    monkeypatch.setattr(main, "_film_se_prepare", lambda _i: {"etat": "tournage", "pourcent": 40})
    monkeypatch.setattr(main, "_film_reste", lambda f: reste["s"] if f else None)
    lire(client, "pc")
    attendre(s, temps, 29)
    reste["s"] = 20.0
    assert etat(s)["phase"] == "mode_emploi"                     # le mode d'emploi garde ses trente secondes
    reste["s"] = 26.0
    attendre(s, temps, 5)
    assert etat(s)["phase"] == "mode_emploi"
    reste["s"] = 24.0
    attendre(s, temps, 1)
    assert etat(s)["phase"] == "depart" and etat(s)["reste_ms"] > 25000
    attendre(s, temps, 35)
    assert etat(s)["phase"] == "depart" and etat(s)["reste_ms"] is None and etat(s)["film"] == {"etat": "tournage", "pourcent": 40}
    monkeypatch.setattr(main, "_film_se_prepare", lambda _i: None)
    attendre(s, temps, 1)
    assert etat(s)["phase"] == "ouverture"


def test_ce_qu_il_reste_au_film(monkeypatch):
    monkeypatch.setattr(main.time, "monotonic", lambda: 110.0)
    film = lambda *m: main._film_reste({"etat": "tournage", "pourcent": 0, "mesures": list(m)})            # noqa: E731
    assert film((100.0, 35), (110.0, 65)) == 10.0 + main.FILM_FIN_S
    assert film((100.0, 35)) is None and film((100.0, 35), (110.0, 35)) is None                            # en pause : on ne sait pas
    assert main._film_reste(None) is None and main._film_reste({"etat": "montage", "pourcent": 100}) == main.FILM_FIN_S


def test_l_accueil_attend_la_fin_des_cartes(client, temps):
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    arriver(s, *PRENOMS)
    adresse = f"/api/soirees/{s.id}/deroule/sachet"
    assert client.post(adresse, json={"ms": 13360}).status_code == 200                   # la télé montre leurs cartes
    attendre(s, temps, 13)
    assert etat(s)["phase"] == "accueil"
    attendre(s, temps, 1)
    assert etat(s)["phase"] == "mode_emploi"
    assert main._sachets_en_cours(s.id, [main.maintenant()])                             # arrivé à l'instant : la télé ne l'a pas encore vu
    assert not main._sachets_en_cours(s.id, ["2026-12-28T10:00:00+01:00"]) and not main._sachets_en_cours(s.id, [])
    assert client.post(adresse, json={"ms": "x"}).status_code == 422
    assert main.ECRAN_PERMIS["POST"].fullmatch(adresse)                                  # l'écran ouvert par le PC a le droit de le dire


def test_l_etat_de_la_soiree_a_toujours_raison():
    assert deroule.recaler("emission", "devoilement", False) == "devoilement"
    assert deroule.recaler("emission", "devoilee", False) == "jumeaux"
    assert deroule.recaler("conclusion", "devoilee", False) == "conclusion"
    assert deroule.recaler("jumeaux", "devoilee", True) == "conclusion"
    assert deroule.recaler("emission", "brouillon", False) == "programmation"
    assert deroule.depart("ouverte", True, False) == "emission"
    assert deroule.depart("ouverte", False, False) == "accueil"


# ---------------------------------------------------------------- partie 2 : le salon suit (contrat 3)

@pytest.fixture()
def salon(client, temps, monkeypatch):
    """Home Assistant : garde les ordres reçus ; `repondre` joue la réponse du dernier (tests de test_tele_120.FauxHA)."""
    from app import lumieres
    from tests.test_tele_120 import URL, FauxHA
    faux = FauxHA()
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=faux, horloge=temps))
    monkeypatch.setattr(main, "_en_fond", lambda f: f())
    from tests.conftest import connecter
    connecter(client)
    client.put("/api/reglages", json={"ha_webhook": URL})
    faux.ordres = lambda: [m for m in faux.recues if m["contrat"] == 3]
    faux.repondre = lambda ok=True, n=-1: client.post(
        "/ha/salon/" + faux.ordres()[n]["retour"].rsplit("/", 1)[1], json={"ok": ok, "recopie": ok, "lampes": True}).status_code
    return faux


def test_le_salon_suit_toute_la_soiree(client, temps, salon):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    assert client.put(f"/api/soirees/{s.id}/emission", json={"appli": "CANAL+"}).json()["appli"] == "CANAL+"
    assert client.put(f"/api/soirees/{s.id}/emission", json={"appli": "Netflix"}).status_code == 422
    assert client.put(f"/api/soirees/{s.id}/emission", json={"appli": "Plex"}).json()["appli"] == "Plex"
    client.put(f"/api/soirees/{s.id}/emission", json={"appli": "CANAL+"})
    assert geste(s, "lancer")["salon"] == {"quoi": "lancement", "etat": "attente"}
    o = salon.ordres()[0]
    assert (o["salon"], o["appli"], o["lumieres"]) == ("lancement", "CANAL+", True) and o["expire"] == temps.t + 60
    assert not any(m["lumieres"] for m in salon.recues if m["contrat"] == 1)           # les lampes ne sont demandées qu'une fois
    lire(client, "pc")
    assert etat(s)["phase"] == "preparation"
    assert salon.repondre() == 200 and etat(s)["phase"] == "accueil"                   # la recopie est là : l'accueil arrive seul
    assert salon.repondre() == 404                                                     # adresse à usage unique
    arriver(s, *PRENOMS)
    geste(s, "maintenant")
    geste(s, "passer")
    geste(s, "maintenant")
    assert geste(s, "passer")["phase"] == "bascule"
    attendre(s, temps, 9)
    assert etat(s)["phase"] == "bascule" and len(salon.ordres()) == 1
    attendre(s, temps, 1)
    assert etat(s)["phase"] == "emission" and salon.ordres()[-1]["salon"] == "emission"
    attendre(s, temps, 30)
    assert len(salon.ordres()) == 2                                                    # un seul ordre par bascule
    tout_envoyer(s)
    geste(s, "devoiler")
    attendre(s, temps, 20)
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "ouverte"
    assert salon.repondre() == 200
    attendre(s, temps, 300)                                                           # 1.72 : l'écran et les lampes sont prêts, rien ne part seul
    assert etat(s)["phase"] == "preparation_devoilement" and lire(client, "pc")["ecran"] == "preparation"
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "ouverte"
    assert geste(s, "partir")["phase"] == "devoilement" and lire(client, "pc")["ecran"] == "devoilement"
    client.post(f"/api/soirees/{s.id}/terminer")
    geste(s, "fin")
    assert [m["salon"] for m in salon.ordres() if m["salon"] != "rappel"] == ["lancement", "emission", "preparation", "fin"]


def test_rester_ici_puis_passer_a_la_tele(client, temps, salon):
    s = Soiree(client, n=3)
    allumer(s)
    geste(s, "aller", cible="accueil")
    geste(s, "maintenant", sans=True)
    geste(s, "passer")
    geste(s, "maintenant")
    geste(s, "passer")
    assert geste(s, "rester")["phase"] == "emission"
    attendre(s, temps, 60)
    assert salon.ordres() == []
    geste(s, "tele")
    assert [m["salon"] for m in salon.ordres()] == ["emission"]


def test_home_assistant_muet_ou_recopie_absente(client, temps, salon):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    geste(s, "lancer")
    assert salon.repondre(ok=False) == 200
    assert etat(s)["phase"] == "preparation" and etat(s)["salon"]["etat"] == "refus"
    assert geste(s, "continuer")["phase"] == "accueil"                                 # à la main, toujours
    geste(s, "aller", cible="emission")
    s.noter(PRENOMS[0], {1: 12})
    geste(s, "devoiler", sans=True)
    temps.t += 61
    lire(client, "pc")
    assert etat(s)["salon"]["etat"] == "muet"
    assert geste(s, "annuler")["phase"] == "emission"
    assert salon.repondre(n=-2) == 404                                                 # la réponse d'un ordre remplacé


def test_la_reponse_sans_ecran_tele_n_avance_rien(client, temps, salon):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    assert salon.repondre() == 200 and etat(s)["phase"] == "preparation"
    allumer(s)
    lire(client, "pc")
    assert etat(s)["phase"] == "accueil"
