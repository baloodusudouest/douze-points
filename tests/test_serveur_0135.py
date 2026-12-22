"""1.35.0, partie serveur : l'heure de la soirée (facultative), sa migration, le message d'invitation, et la ligne du
Journal dont l'annulation efface (socle 0.18.0). Personnes inventées ; aucun réseau."""
from __future__ import annotations

import asyncio
import re
import sqlite3

import pytest

from app import base, invitation
from tests.test_serveur_0134 import composer, preparer


def test_migration_d_une_base_sans_colonne_heure(tmp_path):
    base.preparer(tmp_path)
    cx = sqlite3.connect(base.fichier(tmp_path))
    cx.execute("ALTER TABLE soiree DROP COLUMN heure")          # la base telle qu'en 1.34
    cx.execute("INSERT INTO soiree(concours, annee, emission, date, nom, jeton_invite, cree_le) "
               "VALUES('Eurovision', 2014, 'finale', '2027-05-14', 'Ancienne', 'jeton-essai', '2027-01-01')")
    cx.commit()
    cx.close()
    base.preparer(tmp_path)
    base.preparer(tmp_path)                                      # rejouée sans erreur
    cx = base.ouvrir(tmp_path)
    r = cx.execute("SELECT nom, date, heure FROM soiree").fetchone()
    cx.close()
    assert tuple(r) == ("Ancienne", "2027-05-14", None)


def test_heure_saisie_exposee_modifiee_effacee(client):
    sid = preparer(client, date="2027-05-14")
    url = f"/api/soirees/{sid}"
    assert client.get(url).json()["heure"] is None
    assert client.put(url, json={"heure": "20:30"}).status_code == 200
    assert client.get(url).json()["heure"] == "20:30"
    assert client.get("/api/soirees").json()[0]["heure"] == "20:30"
    assert client.put(url, json={"nom": "Autre titre"}).status_code == 200     # ni la date ni l'heure ne bougent
    s = client.get(url).json()
    assert (s["date"], s["heure"]) == ("2027-05-14", "20:30")
    assert client.put(url, json={"heure": "", "date": "2027-05-15"}).status_code == 200
    s = client.get(url).json()
    assert (s["date"], s["heure"]) == ("2027-05-15", None)
    neuve = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale",
                                              "date": "2027-05-14", "heure": "21:00"}).json()["id"]
    assert client.get(f"/api/soirees/{neuve}").json()["heure"] == "21:00"


@pytest.mark.parametrize("corps", [{"heure": "24:00"}, {"heure": "8:30"}, {"heure": "20h30"}, {"date": "2027-13-01"}])
def test_saisie_fausse_refusee(client, corps):
    sid = preparer(client)
    assert client.put(f"/api/soirees/{sid}", json=corps).status_code == 422
    r = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale", **corps})
    assert r.status_code == 422


def test_les_messages_tout_faits_disent_l_heure(client):
    sid = preparer(client, date="2027-05-14")
    client.put(f"/api/soirees/{sid}", json={"heure": "20:30"})
    for ton in invitation.TONS:
        for v in range(invitation.NOMBRE_MODELES):
            assert "vendredi 14 mai 2027 à 20 h 30" in composer(client, sid, ton=ton, version=v)["texte"]


def test_sans_heure_la_date_seule(client):
    sid = preparer(client, date="2027-05-14")
    for ton in invitation.TONS:
        for v in range(invitation.NOMBRE_MODELES):
            t = composer(client, sid, ton=ton, version=v)["texte"]
            assert "vendredi 14 mai 2027" in t and not re.search(r"\d h", t)


def test_heure_sans_date(client):
    sid = preparer(client)
    client.put(f"/api/soirees/{sid}", json={"heure": "20:00"})
    assert "[DATE] à 20 h" in composer(client, sid, ton="Court")["texte"]


def test_ia_la_consigne_porte_l_heure_et_une_accroche_sans_heure_est_rejetee():
    ligne = {"nom": "Soirée d'essai", "date": "2027-05-14", "heure": "20:30"}
    c = invitation.contexte_de(ligne, [], "http://192.0.2.10/invite/x")
    assert "Heure : 20 h 30" in invitation.consigne(c, "Court")
    assert invitation._assembler("Venez le vendredi 14 mai 2027 !\n[LIEN]", c) is None
    for ecrit in ("20 h 30", "20h30", "20:30"):
        assert invitation._assembler(f"Venez vendredi à {ecrit} !\n[LIEN]", c)
    pile = invitation.contexte_de({**ligne, "heure": "20:00"}, [], "")
    for ecrit in ("20 h", "20h00", "20 heures", "20:00"):
        assert invitation._assembler(f"Venez vendredi à {ecrit} !\n[LIEN]", pile)
    assert invitation._assembler("Venez à 20 h 30 !\n[LIEN]", pile) is None
    sans = invitation.contexte_de({**ligne, "heure": None}, [], "")
    assert "Heure :" not in invitation.consigne(sans, "Court")


def test_annuler_un_reglage_qui_effacerait_une_valeur_demande_l_appui_maintenu(client):
    preparer(client)
    assert client.put("/api/reglages", json={"hymne_tag": ""}).status_code == 200
    assert "maintenir" not in client.get("/api/journal").json()["lignes"][0]
    assert client.put("/api/reglages", json={"hymne_tag": "Essai"}).status_code == 200
    ligne = client.get("/api/journal").json()["lignes"][0]
    assert ligne["maintenir"] is True
    assert client.put("/api/reglages", json={"hymne_tag": "Autre"}).status_code == 200
    assert "maintenir" not in client.get("/api/journal").json()["lignes"][0]


def _ligne(client):
    return client.get("/api/journal").json()["lignes"][0]


def test_ia_heure_avec_zero_initial_ou_ajoutee_apres_date_sinon_raison():
    tot = invitation.contexte_de({"nom": "Essai", "date": "2027-05-14", "heure": "08:30"}, [], "")
    for ecrit in ("8 h 30", "08 h 30", "08h30", "08:30", "8:30"):
        assert invitation._assembler(f"Venez vendredi à {ecrit} !\n[LIEN]", tot)
    assert invitation._assembler("Venez à 18 h 30 !\n[LIEN]", tot) is None
    sans_date = invitation.contexte_de({"nom": "Essai", "date": None, "heure": "20:30"}, [], "")
    assert "Venez le [DATE] à 20 h 30 !" in invitation._assembler("Venez le **[DATE]** !\n[LIEN]", sans_date)
    assert invitation._assembler("Venez le [DATE] à 21 h !\n[LIEN]", sans_date) is None

    async def oublie(consigne, delai):
        return "Venez nombreux !\n[LIEN]"

    r = asyncio.run(invitation.composer(tot, "Court", 0, oublie))
    assert r["source"] == "modele" and r["raison"] == "L'IA a oublié l'heure."


def test_message_tout_fait_commence_par_une_majuscule():
    for d in ("2027-05-14", None):
        c = invitation.contexte_de({"nom": "soirée d'essai", "date": d, "heure": None}, [], "")
        for ton in invitation.TONS:
            for v in range(invitation.NOMBRE_MODELES):
                t = invitation.modele(c, ton, v)
                assert t[0] == t[0].upper()


def test_titre_date_heure_annulables_au_journal(client):
    sid = preparer(client, date="2027-05-14")
    url = f"/api/soirees/{sid}"
    avant = client.get(url).json()["nom"]
    assert client.put(url, json={"nom": "Autre titre", "heure": "20:30"}).status_code == 200
    ligne = _ligne(client)
    assert ligne["annulable"] and ligne["maintenir"] is True and "titre, heure" in ligne["phrase"]
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    s = client.get(url).json()
    assert (s["nom"], s["date"], s["heure"]) == (avant, "2027-05-14", None)
    assert client.put(url, json={"date": "2027-05-15"}).status_code == 200
    ligne = _ligne(client)
    assert ligne["annulable"] and "maintenir" not in ligne
    assert client.put(url, json={"date": "2027-05-16"}).status_code == 200
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 409        # changée depuis
    assert client.get(url).json()["date"] == "2027-05-16"
