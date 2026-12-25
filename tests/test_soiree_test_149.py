"""1.49 : la soirée test (tout marche en vrai, rien ne part ailleurs) et les étapes de la frise que l'on touche."""
from datetime import date, datetime, timedelta

import pytest

from app import deroule, main
from tests.conftest import PRENOMS, Soiree
from tests.test_cloture_19 import JETON, commun, photo  # noqa: F401
from tests.test_controle_148 import maison  # noqa: F401
from tests.test_deroule_146 import allumer, etat, geste, temps, tout_envoyer  # noqa: F401
from tests.test_photos_16 import faux  # noqa: F401
from tests.test_tele_120 import lire


class Copie(Soiree):
    """La soirée test copiée d'une vraie, avec les mêmes aides que `Soiree`."""

    def __init__(self, s):
        r = s.c.post(f"/api/soirees/{s.id}/test")
        assert r.status_code == 200, r.text
        self.c, self.id, self.tel = s.c, r.json()["id"], {}
        d = self.lu = s.c.get(f"/api/soirees/{self.id}").json()
        self.jeton, self.chansons = d["jeton_invite"], [x["id"] for x in d["chansons"]]
        self.part = {g["prenom"]: g["id"] for g in d["participants"]}


def simuler(s, quoi, code=200):
    r = s.c.post(f"/api/soirees/{s.id}/test/{quoi}")
    assert r.status_code == code, r.text
    return r.json()


def test_copie_d_une_vraie_soiree(client):
    s = Soiree(client, n=5)
    s.tout_le_monde()
    client.put(f"/api/soirees/{s.id}/apero", content=photo())
    t = Copie(s)
    d, vraie = t.lu, client.get(f"/api/soirees/{s.id}").json()
    assert d["test"] is True and d["etat"] == "brouillon" and vraie["test"] is False
    assert d["nom"] == vraie["nom"] and d["jeton_invite"] != vraie["jeton_invite"]
    assert [(c["pays"], c["artiste"], c["titre"]) for c in d["chansons"]] == [(c["pays"], c["artiste"], c["titre"]) for c in vraie["chansons"]]
    assert {g["prenom"] for g in d["participants"]} == set(PRENOMS) and all(g["etat"] == "attendu" and not g["notees"] for g in d["participants"])
    assert d["images"]["apero"] and d["images"]["apero"] != vraie["images"]["apero"]                  # sa propre copie
    assert d["effacee_le"] == (date.today() + timedelta(days=7)).isoformat()
    assert client.post(f"/api/soirees/{t.id}/test").status_code == 409
    client.request("DELETE", f"/api/soirees/{t.id}", json={"confirmation": True})
    assert client.get(f"/api/soirees/{s.id}/image/apero").status_code == 200                       # la vraie n'a rien perdu
    assert client.get(f"/api/soirees/{s.id}").json()["participants"] == vraie["participants"]


def test_rien_ne_part_ailleurs(client, temps, commun, faux, monkeypatch):  # noqa: F811
    envois = []
    monkeypatch.setattr(main, "ENVOYER_CARNET", lambda *a: envois.append(a) or (200, {}))
    monkeypatch.setattr(main.carnet, "regle", lambda c: True)
    monkeypatch.setattr(main.carnet, "personnes", lambda c, frais=False: [])
    t = Copie(Soiree(client, n=5, ouvrir=False))
    avant = client.get("/health").json()
    allumer(t)
    geste(t, "lancer")
    geste(t, "continuer")
    assert client.put(f"/api/soirees/{t.id}/apero", content=photo()).status_code == 200
    r = client.put(t.url("photo"), headers={**t.entrer(PRENOMS[0]), "Content-Type": "application/octet-stream"}, content=photo())
    assert r.status_code == 200, r.text
    r = main.envoyer_photos()
    assert (r["envoyees"], r["en_attente"], r["erreur"]) == (0, 0, "") and not faux.envois
    assert client.get("/health").json()["soiree_en_cours"] is False
    simuler(t, "voter")
    t.noter(PRENOMS[0], {1: 12})
    t.envoyer(PRENOMS[0])
    geste(t, "devoiler")
    geste(t, "partir")
    client.post(f"/api/soirees/{t.id}/terminer")
    photos = client.get(f"/api/soirees/{t.id}/jumeaux").json()["photos"]
    assert photos["possibles"] is True and photos["actives"] is False            # 1.50 : la télé invite au selfie, Immich ne reçoit rien
    geste(t, "fin")
    assert client.get("/api/a-traiter").json()["nombre"] == 0
    assert client.post(f"/api/soirees/{t.id}/cloturer").status_code == 409
    client.post(f"/api/soirees/{t.id}/archiver")
    client.post("/api/carnet/envoyer")
    assert main.envoyer_soiree(t.id) == "" and envois == []
    assert client.get("/externe/soirees", headers=JETON).json() == []
    apres = client.get("/health").json()
    assert apres["soirees"] == avant["soirees"] and not faux.envois


def test_les_lampes_et_le_pc_marchent_en_vrai_sans_rappel(client, temps, maison):  # noqa: F811
    t = Copie(Soiree(client, n=3, ouvrir=False))
    client.put(f"/api/soirees/{t.id}", json={"date": "2027-05-15", "heure": "21:00"})
    assert main._rappeler(datetime(2027, 5, 15, 20, 30)) == 0
    allumer(t)
    geste(t, "lancer")
    assert maison.quoi() == ["lancement"]


def test_les_absents_arrivent_et_votent(client, temps):
    vraie = Soiree(client, n=6)
    simuler(vraie, "voter", 409)
    simuler(vraie, "arriver", 409)
    t = Copie(vraie)
    simuler(t, "arriver", 409)                                    # pas encore lancée
    allumer(t)
    geste(t, "lancer")
    geste(t, "continuer")
    t.noter(PRENOMS[0], {1: 12})                                  # un vrai téléphone
    assert etat(t)["sans_telephone"] == 3
    assert simuler(t, "arriver")["invites"] == 3 and etat(t)["arrives"] == 4 and etat(t)["envoyes"] == 0
    assert simuler(t, "arriver")["invites"] == 0
    assert simuler(t, "voter")["invites"] == 3
    d = etat(t)
    assert d["envoyes"] == 3 and [m["prenom"] for m in d["manquants"]] == [PRENOMS[0]] and d["a_voter"] == 0
    assert t.etat(PRENOMS[0])["moi"]["etat"] != "envoye"          # lui, personne ne vote à sa place
    with main.lecture(main.cfg().data) as cx:
        notes = [r[0] for r in cx.execute("SELECT n.valeur FROM note n JOIN participation p ON p.id=n.participation_id WHERE p.soiree_id=?", (t.id,))]
    assert len(notes) == 3 * 6 + 1 and all(0 <= n <= 80 and n % 4 == 0 for n in notes)
    simuler(t, "danser", 404)


def test_effacee_au_bout_de_sept_jours(client, temps):
    vraie = Soiree(client, n=3)
    t = Copie(vraie)
    assert main.effacer_tests(date.today() + timedelta(days=6)) == 0
    assert main.effacer_tests(date.today() + timedelta(days=7)) == 1
    assert [x["id"] for x in client.get("/api/soirees").json()] == [vraie.id]
    assert client.get(f"/api/soirees/{t.id}").status_code == 404
    assert not list(main.cfg().data.rglob(f"soiree-{t.id}-*"))


def test_la_video_de_l_ouverture_est_reprise(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    d = client.get(f"/api/soirees/{s.id}/ouverture").json()
    r = client.put(f"/api/soirees/{s.id}/ouverture/film?empreinte={d['empreinte']}&base_film={d['empreinte_base']}&duree=99", content=b"\x1a\x45\xdf\xa3" + b"0" * 99)
    assert r.status_code == 200, r.text
    t = Copie(s)
    assert client.get(f"/api/soirees/{t.id}/ouverture").json()["film"]["a_jour"] is True
    client.request("DELETE", f"/api/soirees/{t.id}", json={"confirmation": True})
    assert client.get(f"/api/soirees/{s.id}/ouverture/film").status_code == 200


# ---------------------------------------------------------------- la frise

def aller(s, cible, code=200):
    return geste(s, "etape", code, cible=cible)


def test_toucher_les_etapes_en_avant_puis_en_arriere(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    a = etat(s)["allers"]
    assert set(a) == {"lancement", "emission", "devoilement", "conclusion"}
    assert [a[k]["possible"] for k in a] == [True, True, False, False]
    aller(s, "devoilement", 409)
    aller(s, "programmation", 409)
    assert aller(s, "lancement")["phase"] == "preparation"
    aller(s, "devoilement", 409)                                  # personne n'a noté
    assert aller(s, "emission")["phase"] == "emission" and lire(client, "pc")["ecran"] == "emission"
    s.noter(PRENOMS[0], {1: 12, 2: 8})
    assert PRENOMS[1] in etat(s)["allers"]["devoilement"]["dit"]
    assert aller(s, "devoilement")["phase"] == "preparation_devoilement"
    aller(s, "conclusion", 409)
    assert aller(s, "emission")["phase"] == "emission"
    tout_envoyer(s)
    aller(s, "devoilement")
    geste(s, "partir")
    client.post(f"/api/soirees/{s.id}/terminer")
    assert aller(s, "conclusion")["etape"] == "conclusion"
    assert aller(s, "devoilement")["phase"] == "jumeaux"
    d = aller(s, "lancement")
    assert d["phase"] == "preparation" and d["envoyes"] == 4      # les votes restent
    assert aller(s, "programmation")["phase"] == "programmation"
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "brouillon"


def test_directement_a_l_emission_depuis_la_programmation(client, temps, maison):  # noqa: F811
    s = Soiree(client, n=3, ouvrir=False)
    assert aller(s, "emission")["phase"] == "emission" and maison.quoi()[-1] == "emission"
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "ouverte"


def test_un_double_appui_sur_une_etape(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    vu = etat(s)["version"]
    geste(s, "etape", cible="lancement", vu=vu)
    geste(s, "etape", 409, cible="emission", vu=vu)


@pytest.mark.parametrize("phase", list(deroule.PHASES))
def test_chaque_etape_dit_ce_qui_va_se_passer(phase):
    for ferme in (False, True):
        a = deroule.allers(phase, "ouverte", ferme, True, True, ["Lou", "Max", "Zoé"])
        assert len(a) == 4 and all(x["dit"].endswith((".",)) for x in a.values())
        assert not ferme or not any(x["possible"] for x in a.values())
