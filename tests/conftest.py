"""Outils communs aux tests : une appli sur un dossier vide, et une soirée inventée (personnes inventées)."""
import os

import pytest
from fastapi.testclient import TestClient

from app import main, maison
from app.config import Config

MOT_DE_PASSE = "mot-de-passe-de-test"
PRENOMS = ["Aglaé", "Barnabé", "Célestine", "Désiré"]


def _pas_de_github(adresse):
    raise OSError("pas de réseau dans les tests")


main._telecharger_github = lambda adresse, chemin: _pas_de_github(adresse)       # 1.74
main._lire_github = _pas_de_github        # 1.73 : un test qui veut le catalogue y met son faux GitHub


def faux_annuaire(services):
    """L'annuaire de l'Anneau sans réseau (adresses de la plage de documentation)."""
    return maison.Annuaire(url="http://anneau.exemple", jeton="jeton-commun", lire=lambda: services)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    main.ETAT.clear()
    monkeypatch.setattr(main, "ANNUAIRE", faux_annuaire([{"nom": "Douze points", "locale": "http://192.0.2.10:8088"}]))
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=tmp_path, static=tmp_path / "static",
                              attente_connexion=False, limite_invite=100000)
    with TestClient(main.app) as c:
        yield c
    main.ETAT.clear()


def connecter(client):
    assert client.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200


# 1.41 : les temps du dévoilement sont des repères (ms) sur sa musique. Ici, ceux d'avant la 1.41 pour douze chansons : départ
# 10 s, jury 15 s, 5 s par pays du public (onze), révélation 73,2 s, podium 15 s.
REPERES_1_40 = {"jury": 10000, "public": 25000, "revelation": 80000, "remontee": 88200, "victoire": 148200,
                "podium": 153200, "fin": 168200}
# Tests d'écran menés au toucher : rien ne passe seul pendant le test, sauf la révélation, courte
REPERES_AU_TOUCHER = {"jury": 600000, "public": 1200000, "revelation": 3000000, "remontee": 3006600, "victoire": 3008600,
                      "podium": 3038600, "fin": 3053600}


def poser_reperes(client, reperes=REPERES_1_40):
    assert client.put("/api/reglages", json={"devoilement_reperes": reperes}).status_code == 200


class Soiree:
    """Une soirée de démonstration : `n` chansons (Pays 1…n) et quatre invités inventés."""

    def __init__(self, client, n=12, ouvrir=True):
        self.c = client
        connecter(client)
        self.id = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale",
                                                    "nom": "Finale de démonstration"}).json()["id"]
        texte = "\n".join(f"Pays {i}\tArtiste {i}\tTitre {i}" for i in range(1, n + 1))
        self.chansons = [x["id"] for x in client.put(f"/api/soirees/{self.id}/chansons", json={"texte": texte}).json()["chansons"]]
        deja = {i["prenom"]: i["id"] for i in client.get("/api/invites").json()}                   # une autre soirée sur le même serveur
        ids = [deja.get(p) or client.post("/api/invites", json={"prenom": p}).json()["id"] for p in PRENOMS]
        gens = client.put(f"/api/soirees/{self.id}/attendus", json={"invites": ids}).json()["participants"]
        self.part = {g["prenom"]: g["id"] for g in gens}
        self.jeton = client.get(f"/api/soirees/{self.id}").json()["jeton_invite"]
        self.tel = {}
        if ouvrir:
            assert client.post(f"/api/soirees/{self.id}/ouvrir").status_code == 200

    def url(self, suite):
        return f"/invite/{self.jeton}/api/{suite}"

    def entrer(self, prenom):
        r = self.c.post(self.url("prenom"), json={"participation_id": self.part[prenom]})
        assert r.status_code == 200, r.text
        self.tel[prenom] = {"X-Telephone": r.json()["jeton_telephone"]}
        return self.tel[prenom]

    def noter(self, prenom, notes, commentaire=""):
        """notes : {rang de passage (1…n): note sur 20}"""
        tel = self.tel.get(prenom) or self.entrer(prenom)
        for passage, valeur in notes.items():
            r = self.c.put(self.url("note"), headers=tel, json={"chanson_id": self.chansons[passage - 1],
                                                                 "valeur": valeur, "commentaire": commentaire})
            assert r.status_code == 200, r.text

    def envoyer(self, prenom):
        return self.c.post(self.url("envoyer"), headers=self.tel[prenom])

    def etat(self, prenom=None):
        return self.c.get(self.url("etat"), headers=self.tel.get(prenom, {})).json()

    def tout_le_monde(self):
        """Chacun note toutes les chansons, différemment, et envoie."""
        n = len(self.chansons)
        for k, prenom in enumerate(PRENOMS):
            self.noter(prenom, {i: ((i * (k + 3)) % 41) / 2 for i in range(1, n + 1)}, commentaire=f"Avis de {prenom}")
            assert self.envoyer(prenom).status_code == 200


@pytest.fixture()
def soiree(client):
    return Soiree(client)


# 1.53 : sur GitHub, les tests se partagent entre plusieurs machines (PARTIE = « 2/6 », tests.yml) ; sans PARTIE, tout se joue.
def pytest_collection_modifyitems(config, items):
    """Les soirées entières des habillages, de loin les plus longues, une à une sur les quatre premières machines ; les autres
    fichiers, entiers, d'abord sur les suivantes."""
    partie = os.environ.get("PARTIE")
    if not partie:
        return
    ici, sur = (int(x) for x in partie.split("/"))
    longs, tour, places = 0, [*range(5, sur + 1), *range(1, sur + 1)], {}
    gardes, laisses = [], []
    for i in items:
        nom = i.path.name
        if nom == "test_ecrans_habillages_151.py":
            place, longs = longs % 4 + 1, longs + 1
        else:
            place = places.setdefault(nom, tour[len(places) % len(tour)] if nom.startswith("test_ecrans") else sur)
        (gardes if place == ici else laisses).append(i)
    items[:] = gardes
    config.hook.pytest_deselected(items=laisses)
