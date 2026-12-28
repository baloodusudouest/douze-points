"""1.48 : le PC endormi se réveille, « Tout est prêt ? » essaie le salon avant la soirée, et le rappel part une heure avant."""
from datetime import datetime, timedelta

import pytest

from app import lumieres, main, pc
from tests.conftest import Soiree, connecter
from tests.test_deroule_146 import allumer, etat, geste, temps  # noqa: F401
from tests.test_pc_147 import poste  # noqa: F401


@pytest.fixture()
def maison(client, monkeypatch):
    """Un faux Home Assistant : rend les ordres reçus ; `maison.dit(quoi, ok)` répond au dernier."""
    connecter(client)
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=lambda u, m: maison_.ordres.append(m) or 200))
    monkeypatch.setattr(main, "_en_fond", lambda f: f())

    class Maison:
        ordres = []

        def quoi(self):
            return [m["salon"] for m in self.ordres if m["contrat"] == 3]

        def dit(self, quoi, ok=True):
            m = [x for x in self.ordres if x["contrat"] == 3 and "retour" in x][-1]
            assert m["salon"] == quoi
            assert client.post("/ha/salon/" + m["retour"].rsplit("/", 1)[1], json={"ok": ok}).status_code == 200
    maison_ = Maison()
    maison_.ordres = []
    assert client.put("/api/reglages", json={"ha_webhook": "http://ha.exemple/api/webhook/essai"}).status_code == 200
    return maison_


def essai(client, s, action=None, code=200):
    r = client.post(f"/api/soirees/{s.id}/controle", json={"action": action}) if action else client.get(f"/api/soirees/{s.id}/controle")
    assert r.status_code == code, r.text
    return r.json().get("controle")


def test_le_pc_endormi_se_reveille_et_l_ordre_repart(client, poste, maison, temps):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    geste(s, "lancer")                                            # le PC n'a jamais parlé : endormi
    assert maison.quoi() == ["reveil", "lancement"] and "retour" not in maison.ordres[-2]
    assert etat(s)["pc"]["reveil"] is True
    geste(s, "relancer")
    assert maison.quoi().count("reveil") == 1                     # déjà en route : pas deux fois
    temps.t += 90                                                 # il démarre : l'ordre a péri, le salon n'a pas répondu
    assert poste(verrouille=True)["numero"] == 0                  # session pas encore ouverte : rien
    avant = len(maison.quoi())
    poste(verrouille=False)
    o = poste()
    assert o["ordre"] == "recopier" and maison.quoi()[avant:] == ["lancement"]
    allumer(s)
    maison.dit("lancement")
    assert etat(s)["phase"] == "accueil"


def test_reveil_trop_long_ou_soiree_deja_repartie(client, poste, maison, temps):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    temps.t += pc.REVEIL_S + 1
    assert etat(s)["pc"]["reveil"] is False
    assert poste()["numero"] == 0 and poste()["numero"] == 0      # la soirée a continué sans lui : aucun ordre surprise


def test_sans_programme_ou_sans_home_assistant_pas_de_reveil(client, maison, temps):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    assert maison.quoi() == ["lancement"]


def test_tout_est_pret(client, poste, maison, temps):
    s = Soiree(client, n=3, ouvrir=False)
    poste()
    c = essai(client, s, "lancer")
    assert c["etape"] == "recopie" and c["pc"] == "ok"
    o = poste()
    assert o["ordre"] == "recopier" and o["veille"] is True
    assert client.get("/api/tele").json()["ecran"] == "controle"
    allumer(s)
    maison.dit("lancement")
    c = essai(client, s)
    assert (c["etape"], c["ecran"], c["recopie"]) == ("son", "ok", "ok")
    essai(client, s, "son_ok")
    assert maison.quoi()[-1] == "fin"
    maison.dit("fin")
    c = essai(client, s)
    assert c["etape"] == "fini" and [c[k] for k in ("pc", "ecran", "recopie", "son", "appli")] == ["ok"] * 5 and c["fini_le"]
    assert client.get("/api/tele").json()["ecran"] == "veille"
    assert poste(o["numero"], "fait")["ordre"] == "couper"
    d = client.get(f"/api/soirees/{s.id}").json()
    assert d["etat"] == "brouillon" and etat(s)["phase"] == "programmation"      # rien n'est lancé
    geste(s, "lancer")                                            # et la vraie soirée part comme d'habitude
    essai(client, s, "lancer", 409)


def test_l_essai_dit_ce_qui_manque(client, poste, maison, temps):
    s = Soiree(client, n=3, ouvrir=False)
    c = essai(client, s, "lancer")                                # PC endormi : on le réveille, puis on n'attend plus
    assert c["etape"] == "pc" and maison.quoi() == ["reveil"]
    temps.t += pc.REVEIL_S + 1
    c = essai(client, s)
    assert c["pc"] == "echec" and c["etape"] == "recopie"
    maison.dit("lancement", ok=False)
    assert essai(client, s)["recopie"] == "refus"
    temps.t += main.CONTROLE_ECRAN_S + 1
    c = essai(client, s)
    assert c["etape"] == "appli" and (c["ecran"], c["son"]) == ("echec", "sans")
    maison.dit("fin", ok=False)
    assert essai(client, s)["appli"] == "refus"
    essai(client, s, "son_ok", 409)
    essai(client, s, "danser", 422)


def test_l_essai_sans_rien_puis_arrete(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    c = essai(client, s, "lancer")
    assert c["etape"] == "recopie" and c["pc"] == "sans"
    allumer(s)
    c = essai(client, s)
    assert c["etape"] == "son" and c["recopie"] == "sans"
    c = essai(client, s, "arreter")
    assert c["etape"] == "fini" and c["appli"] == "sans"
    assert client.get("/api/tele").json()["ecran"] == "veille"


def test_le_son_sans_reponse(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    essai(client, s, "lancer")
    allumer(s)
    assert essai(client, s)["etape"] == "son"
    temps.t += main.CONTROLE_SON_S + 1
    allumer(s)
    assert essai(client, s)["son"] == "echec"


def test_le_rappel_une_heure_avant_une_seule_fois(client, maison):
    s = Soiree(client, n=3, ouvrir=False)
    debut = datetime(2027, 5, 15, 21, 0)
    assert client.patch(f"/api/soirees/{s.id}", json={"date": "2027-05-15", "heure": "21:00"}).status_code in (200, 405)
    if client.get(f"/api/soirees/{s.id}").json()["heure"] != "21:00":
        assert client.put(f"/api/soirees/{s.id}", json={"date": "2027-05-15", "heure": "21:00"}).status_code == 200
    assert main._rappeler(debut - timedelta(minutes=61)) == 0
    assert main._rappeler(debut - timedelta(minutes=60)) == 1
    m = maison.ordres[-1]
    assert m["salon"] == "rappel" and "21 h 00" in m["message"] and "retour" not in m
    assert main._rappeler(debut - timedelta(minutes=30)) == 0
    assert main._rappeler(debut + timedelta(minutes=1)) == 0


def test_pas_de_rappel_soiree_lancee_ou_sans_home_assistant(client, maison):
    s = Soiree(client, n=3, ouvrir=False)
    client.put(f"/api/soirees/{s.id}", json={"date": "2027-05-15", "heure": "21:00"})
    a = datetime(2027, 5, 15, 20, 30)
    client.put("/api/reglages", json={"ha_webhook": None})
    assert main._rappeler(a) == 0
    client.put("/api/reglages", json={"ha_webhook": "http://ha.exemple/api/webhook/essai"})
    client.post(f"/api/soirees/{s.id}/ouvrir")
    assert main._rappeler(a) == 0


def test_le_jour_de_la_soiree_se_dit_a_onze_heures(client, maison):
    """1.58 : « jour » à 11 h, une fois par date, avec ou sans heure de soirée ; rattrapé dans la journée ; jamais pour une soirée test."""
    s = Soiree(client, n=3, ouvrir=False)
    client.put(f"/api/soirees/{s.id}", json={"date": "2027-05-15"})
    assert main._annoncer_jour(datetime(2027, 5, 15, 10, 59)) == 0
    assert main._annoncer_jour(datetime(2027, 5, 14, 12, 0)) == 0
    assert main._annoncer_jour(datetime(2027, 5, 15, 11, 0)) == 1
    m = maison.ordres[-1]
    assert (m["type"], m["contrat"], m["salon"]) == ("douze_points", 3, "jour") and "retour" not in m
    assert main._annoncer_jour(datetime(2027, 5, 15, 11, 1)) == 0
    client.put(f"/api/soirees/{s.id}", json={"date": "2027-05-16"})              # soirée déplacée : on le redit
    assert main._annoncer_jour(datetime(2027, 5, 16, 18, 30)) == 1
    client.put(f"/api/soirees/{s.id}", json={"date": "2027-05-17"})
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET test=1 WHERE id=?", (s.id,))
    assert main._annoncer_jour(datetime(2027, 5, 17, 12, 0)) == 0
    client.put("/api/reglages", json={"ha_webhook": None})
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET test=0 WHERE id=?", (s.id,))
    assert main._annoncer_jour(datetime(2027, 5, 17, 12, 0)) == 0                # pas de Home Assistant : rien n'est noté comme dit
