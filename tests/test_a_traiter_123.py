"""1.23.0 (contrat 4, socle 0.12.0) : l'Anneau lit les nombres de l'écran « À traiter » (GET /api/maison/a-traiter).
Une tuile, « Soirées à clôturer » (id « a-cloturer »), du même calcul que /api/a-traiter. Données inventées."""
import pytest

from app import main, maison
from tests.conftest import Soiree, connecter
from tests.test_cloture_19 import devoilee, vrais_votes

CLE = {"Authorization": "Bearer cle-anneau"}


@pytest.fixture()
def cles(monkeypatch):
    monkeypatch.setenv("ANNEAU_CLE", "cle-anneau")
    monkeypatch.setenv("MAISON_JETON", "jeton-commun")


def lire(client):
    client.cookies.clear()                                   # l'Anneau n'a pas de session : la clé seule
    r = client.get("/api/maison/a-traiter", headers=CLE)
    assert r.status_code == 200
    return r.json()


def test_acces_refuse_sans_cle(client, cles):
    assert client.get("/api/maison/a-traiter").status_code == 401
    assert client.get("/api/maison/a-traiter", headers={"Authorization": "Bearer jeton-commun"}).status_code == 401
    connecter(client)                                        # une session de l'appli passe aussi
    assert client.get("/api/maison/a-traiter").status_code == 200


def test_tuile_publiee_et_meme_nombre_que_l_ecran(client, cles):
    s = Soiree(client)
    d = lire(client)
    assert d["contrat"] == maison.CONTRAT_A_TRAITER and d["lien"] == "#/a-traiter"
    assert [t["id"] for t in d["tuiles"]] == ["a-cloturer", "hymne", "donnees"]
    assert d["tuiles"][0]["nom"] == "Soirées à clôturer" and d["tuiles"][0]["nombre"] == 0
    connecter(client)
    devoilee(client, s)
    ecran = client.get("/api/a-traiter").json()["nombre"]
    assert ecran == 1
    d = lire(client)
    assert d["tuiles"][0]["nombre"] == ecran and d["total"] == ecran
    assert d["tuiles"][0]["lien"] == "#/a-traiter?tuile=a-cloturer"


def test_un_geste_change_le_nombre_vu_par_l_anneau(client, cles):
    s = Soiree(client)
    devoilee(client, s)
    assert lire(client)["tuiles"][0]["nombre"] == 1          # lu, donc gardé 60 s
    connecter(client)
    vrais_votes(client, s)
    assert client.post(f"/api/soirees/{s.id}/cloturer").status_code == 200
    assert lire(client)["tuiles"][0]["nombre"] == 0          # la clôture a oublié le calcul gardé
    assert main.A_TRAITER is not None
