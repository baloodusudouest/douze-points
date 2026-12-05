"""1.18 : modifier une soirée (informations, ajouter / retirer une chanson, ordre de passage). Prénoms inventés."""
from tests.conftest import PRENOMS, Soiree


def pays(client, s):
    return [c["pays"] for c in client.get(f"/api/soirees/{s.id}").json()["chansons"]]


def ordres(client, s):
    return [c["ordre"] for c in client.get(f"/api/soirees/{s.id}").json()["chansons"]]


def test_informations_modifiables_puis_titre_seul(client):
    s = Soiree(client, n=3)
    r = client.put(f"/api/soirees/{s.id}", json={"ville": "Vienne", "annee": 2026, "emission": "demi1", "nom": ""})
    assert r.status_code == 200 and "Vienne" in r.json()["nom"]          # titre vide : refait
    d = client.get(f"/api/soirees/{s.id}").json()
    assert d["emission"] == "demi1" and d["annee"] == 2026
    assert client.put(f"/api/soirees/{s.id}", json={"emission": "inconnue"}).status_code == 422
    assert client.put(f"/api/soirees/{s.id}", json={"concours": "Pas dans la liste"}).status_code == 422
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert client.put(f"/api/soirees/{s.id}", json={"ville": "Bâle"}).status_code == 409
    assert client.put(f"/api/soirees/{s.id}", json={"nom": "Ma soirée"}).json()["nom"] == "Ma soirée"


def test_ajouter_une_chanson_a_sa_place(client):
    s = Soiree(client, n=3)
    ids = s.chansons
    client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Suède", "artiste": "X", "titre": "Y"})
    client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Norvège", "apres": 0})
    r = client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Islande", "apres": ids[0]})
    assert r.status_code == 200
    assert pays(client, s) == ["Norvège", "Pays 1", "Islande", "Pays 2", "Pays 3", "Suède"]
    assert ordres(client, s) == [1, 2, 3, 4, 5, 6]
    assert client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": ""}).status_code == 422
    assert client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Malte", "apres": 99999}).status_code == 404


def test_ajout_pendant_la_soiree_rouvre_les_envois(client):
    s = Soiree(client, n=3)
    s.tout_le_monde()
    assert client.get(f"/api/soirees/{s.id}").json()["tous_envoye"] is True
    r = client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Malte"})
    assert r.json()["rouverts"] == len(PRENOMS)
    s.chansons.append(r.json()["id"])
    d = client.get(f"/api/soirees/{s.id}").json()
    assert d["tous_envoye"] is False and all(g["etat"] == "en_cours" for g in d["participants"])
    moi = s.etat(PRENOMS[0])["moi"]
    assert moi["chanson_ajoutee"] is True
    s.noter(PRENOMS[0], {4: 14})
    assert s.envoyer(PRENOMS[0]).status_code == 200
    assert s.etat(PRENOMS[0])["moi"]["chanson_ajoutee"] is False       # renvoyé : bandeau parti
    for p in PRENOMS[1:]:
        s.envoyer(p)
    assert client.get(f"/api/soirees/{s.id}").json()["tous_envoye"] is True


def test_ajout_avant_la_soiree_ne_rouvre_rien(client):
    s = Soiree(client, n=3, ouvrir=False)
    assert client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Malte"}).json()["rouverts"] == 0


def test_retirer_une_chanson_efface_ses_notes(client):
    s = Soiree(client, n=3)
    s.noter(PRENOMS[0], {2: 15})
    s.envoyer(PRENOMS[0])                    # n'a noté que la chanson qui va partir
    s.noter(PRENOMS[1], {1: 10, 2: 12})
    assert client.get(f"/api/chansons/{s.chansons[1]}/notes").json() == {"notes": 2}
    r = client.delete(f"/api/chansons/{s.chansons[1]}")
    assert r.status_code == 200 and r.json()["notes_effacees"] == 2
    assert pays(client, s) == ["Pays 1", "Pays 3"] and ordres(client, s) == [1, 2]
    gens = {g["prenom"]: g for g in client.get(f"/api/soirees/{s.id}").json()["participants"]}
    assert gens[PRENOMS[0]]["etat"] == "en_cours" and gens[PRENOMS[0]]["notees"] == 0
    assert gens[PRENOMS[1]]["notees"] == 1
    assert client.delete(f"/api/chansons/{s.chansons[1]}").status_code == 404


def test_ordre_de_passage(client):
    s = Soiree(client, n=3)
    s.noter(PRENOMS[0], {1: 18})
    a, b, c = s.chansons
    assert client.put(f"/api/soirees/{s.id}/ordre", json={"chansons": [c, a, b]}).status_code == 200
    assert pays(client, s) == ["Pays 3", "Pays 1", "Pays 2"]
    assert client.put(f"/api/soirees/{s.id}/ordre", json={"chansons": [c, a]}).status_code == 409       # périmée
    assert client.put(f"/api/soirees/{s.id}/ordre", json={"chansons": [c, a, a]}).status_code == 409
    gens = {g["prenom"]: g for g in client.get(f"/api/soirees/{s.id}").json()["participants"]}
    assert gens[PRENOMS[0]]["notees"] == 1


def test_chansons_figees_apres_le_devoilement(client):
    s = Soiree(client, n=3)
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert client.post(f"/api/soirees/{s.id}/chansons/ajouter", json={"pays": "Malte"}).status_code == 409
    assert client.delete(f"/api/chansons/{s.chansons[0]}").status_code == 409
    assert client.put(f"/api/soirees/{s.id}/ordre", json={"chansons": s.chansons[::-1]}).status_code == 409
