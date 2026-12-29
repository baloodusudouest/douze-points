"""1.53 : la soirée inventée de « Voir animé » a la forme d'une vraie, et ne touche à rien."""
from app import habillages, visite
from tests.conftest import Soiree, connecter


def test_la_forme_d_une_vraie_soiree(client):
    s = Soiree(client, n=12)
    connecter(client)
    v = client.get("/api/visite").json()
    vraie = client.get(f"/api/soirees/{s.id}").json()
    assert set(vraie["images"]) == set(v["soiree"]["images"]) and {"id", "nom", "lien", "chansons", "participants"} <= set(v["soiree"])
    ouverture = client.get(f"/api/soirees/{s.id}/ouverture").json()
    assert set(ouverture) - set(v["ouverture"]) <= {"habillage", "etat", "empreinte", "empreinte_base", "empreinte_socle", "arrivees", "douze"}
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    d = client.get(f"/api/soirees/{s.id}/devoilement").json()
    assert set(v["devoilement"]) == set(d)
    for k in ("chansons", "invites", "classement"):
        assert set(v["devoilement"][k][0]) == set(d[k][0]), k
    assert set(v["devoilement"]["bords"]) == set(d["bords"]) and set(v["devoilement"]["marche"]) == set(d["marche"]) and set(v["devoilement"]["revelation"]) == set(d["revelation"])
    assert client.post(f"/api/soirees/{s.id}/terminer").status_code == 200
    j = client.get(f"/api/soirees/{s.id}/jumeaux").json()
    assert set(v["jumeaux"]) == set(j) and set(v["jumeaux"]["duos"][0]) == set(j["duos"][0])


def test_un_beau_devoilement(client):
    connecter(client)
    d = client.get("/api/visite").json()["devoilement"]
    assert d["classement"][0]["total"] > d["classement"][1]["total"] and len(d["marche"]["public"]) == 25 and d["notre_pays"][0]["moyenne"]
    assert d["bords"]["debuts"][-3:] == [visite.REPERES[k] / 1000 for k in ("revelation", "podium", "fin")]
    assert client.get("/api/visite").json()["devoilement"] == d                      # toujours la même


def test_il_faut_etre_connecte(client):
    assert client.get("/api/visite").status_code == 401


def test_les_styles_sont_partis(client):
    """Une soirée pas encore jouée qui portait un style passe en « Cœurs » ; une soirée jouée garde sa copie."""
    assert habillages.resolu({"habillage": "style-prismatique", "habillage_fige": None}) is None
    copie = '{"nom": "Prismatique", "decor": {"nom": "colonnes"}}'
    assert habillages.resolu({"habillage": "style-prismatique", "habillage_fige": copie})["donnees"]["nom"] == "Prismatique"
    connecter(client)
    assert {h["groupe"] for h in client.get("/api/habillages").json()["habillages"]} == {"coeurs", "themes", "editions"}
