"""1.17 : invité qui note sur une grille papier, invité ajouté une fois la soirée démarrée (prénoms inventés)."""
from tests.conftest import PRENOMS, Soiree


def papier(s, prenom, oui=True):
    return s.c.post(f"/api/soirees/{s.id}/papier", json={"participation_id": s.part[prenom], "papier": oui})


def test_papier_retire_des_telephones_et_refuse_la_prise(client):
    s = Soiree(client, n=3)
    p = PRENOMS[0]
    r = papier(s, p)
    assert r.status_code == 200
    assert next(g for g in r.json()["participants"] if g["prenom"] == p)["papier"] is True
    assert p not in [g["prenom"] for g in s.etat()["invites"]]
    pris = client.post(s.url("prenom"), json={"participation_id": s.part[p]})
    assert pris.status_code == 409 and "grille papier" in pris.json()["detail"]
    assert papier(s, p, False).status_code == 200                        # démarqué : il revient
    assert p in [g["prenom"] for g in s.etat()["invites"]]
    s.entrer(p)


def test_papier_libere_le_telephone_sans_effacer_les_notes(client):
    s = Soiree(client, n=3)
    p = PRENOMS[1]
    s.noter(p, {1: 15, 2: 12})
    papier(s, p)
    g = next(g for g in client.get(f"/api/soirees/{s.id}").json()["participants"] if g["prenom"] == p)
    assert g["pris"] is False and g["notees"] == 2 and g["papier"] is True
    assert client.get(s.url("etat"), headers=s.tel[p]).json()["moi"] is None   # ce téléphone a perdu la main
    # l'hôte recopie sa grille : il reprend ses notes
    lien = client.post(f"/api/soirees/{s.id}/saisie", json={"participation_id": s.part[p]}).json()["lien"]
    jeton = lien.split("#saisie=")[1]
    moi = client.get(s.url("etat"), headers={"X-Telephone": jeton}).json()["moi"]
    assert moi is not None


def test_papier_marquable_avant_la_soiree(client):
    s = Soiree(client, n=3, ouvrir=False)
    assert papier(s, PRENOMS[2]).status_code == 200


def test_papier_refuse_apres_le_devoilement(client):
    s = Soiree(client, n=3)
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert papier(s, PRENOMS[0]).status_code == 409


def test_forcer_signale_les_grilles_papier_pas_recopiees(client):
    s = Soiree(client, n=3)
    papier(s, PRENOMS[3])
    apercu = client.get(f"/api/soirees/{s.id}/forcer").json()
    assert apercu["papier"] == [PRENOMS[3]]


def test_papier_route_de_l_hote_seulement(client):
    s = Soiree(client, n=3)
    tel = s.entrer(PRENOMS[0])
    client.post("/api/deconnexion")
    client.cookies.clear()
    assert papier(s, PRENOMS[1]).status_code == 401
    assert client.post(f"/invite/{s.jeton}/api/soirees/{s.id}/papier", headers=tel,
                       json={"participation_id": s.part[PRENOMS[1]], "papier": True}).status_code in (404, 405)


def test_ajouter_un_invite_pendant_la_soiree(client):
    s = Soiree(client, n=3)
    nouveau = client.post("/api/invites", json={"prenom": "Rosalie"}).json()["id"]
    ids = [i["id"] for i in client.get("/api/invites").json() if i["prenom"] in PRENOMS] + [nouveau]
    r = client.put(f"/api/soirees/{s.id}/attendus", json={"invites": ids})
    assert r.status_code == 200
    rosalie = next(g for g in r.json()["participants"] if g["prenom"] == "Rosalie")
    assert "Rosalie" in [g["prenom"] for g in s.etat()["invites"]]
    assert client.post(s.url("prenom"), json={"participation_id": rosalie["id"]}).status_code == 200


def test_ajouter_un_seul_invite_ne_retire_personne(client):
    """1.17 : défaut trouvé par le test d'écran : pendant la soirée, ajouter un invité envoyait une liste réduite au
    nouveau et retirait tous ceux qui n'avaient pas noté. Route d'ajout unitaire : ne retire jamais personne."""
    s = Soiree(client, n=3)
    nouveau = client.post("/api/invites", json={"prenom": "Rosalie"}).json()["id"]
    r = client.post(f"/api/soirees/{s.id}/attendus/{nouveau}")
    assert r.status_code == 200
    noms = {g["prenom"] for g in r.json()["participants"]}
    assert noms == set(PRENOMS) | {"Rosalie"}
    assert client.post(f"/api/soirees/{s.id}/attendus/{nouveau}").status_code == 200     # deux fois : rien de plus
    assert len(client.get(f"/api/soirees/{s.id}").json()["participants"]) == len(PRENOMS) + 1
    assert client.post(f"/api/soirees/{s.id}/attendus/99999").status_code == 404


def test_ajouter_un_seul_invite_refuse_apres_le_devoilement(client):
    s = Soiree(client, n=3)
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    nouveau = client.post("/api/invites", json={"prenom": "Rosalie"}).json()["id"]
    assert client.post(f"/api/soirees/{s.id}/attendus/{nouveau}").status_code == 409
