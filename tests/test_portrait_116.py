"""1.16 : portrait de la carte d'arrivée (faux carnet d'après /douze-points/personnes de carnet 3.8, faux Immich
d'après GET /api/people/{id}/thumbnail ; aucun réseau, personnes inventées)."""
import dataclasses

import httpx
import pytest

from app import carnet, immich, main
from tests.conftest import Soiree

JPEG = b"\xff\xd8\xff\xe0" + b"\x01" * 120

FAUX_CARNET = [
    {"carnet_id": "C-1", "personne_id": "P-1", "prenom": "Hortense", "nom": "Hortense MARCHAND", "immich_id": "im-1"},
    {"carnet_id": "C-2", "personne_id": "P-2", "prenom": "Isidore", "nom": "Isidore LEROY", "immich_id": ""},
    {"carnet_id": "C-3", "personne_id": "P-3", "prenom": "Justine", "nom": "Justine DURAND", "immich_id": "im-inconnu"},
]


class FauxImmich:
    def __init__(self):
        self.appels, self.panne, self.refus = [], False, False

    def __call__(self, req: httpx.Request) -> httpx.Response:
        if self.panne:
            raise httpx.ConnectError("Immich arrêté (essai)")
        assert req.headers["x-api-key"] == "cle-de-test"
        self.appels.append(req.url.path)
        if self.refus:
            return httpx.Response(403, json={"message": "Missing required permission: person.read"})
        if req.url.path == "/api/people/im-1/thumbnail":
            return httpx.Response(200, content=JPEG, headers={"content-type": "image/jpeg"})
        if req.url.path.startswith("/api/people/"):
            return httpx.Response(404, json={"message": "Not found"})
        if req.url.path == "/api/server/version":
            return httpx.Response(200, json={"major": 2, "minor": 3, "patch": 1})
        if req.url.path == "/api/api-keys/me":
            return httpx.Response(200, json={"permissions": list(immich.PERMISSIONS)})
        return httpx.Response(404)


@pytest.fixture()
def monde(client, monkeypatch):
    lectures = []

    def faux_carnet(url, jeton):
        lectures.append(url)
        return FAUX_CARNET
    monkeypatch.setattr(carnet, "appeler", faux_carnet)
    carnet.oublier()
    main.PORTRAITS.clear()
    faux = FauxImmich()
    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], carnet_url="http://carnet.exemple", carnet_jeton="j",
                                           immich_url="http://immich.exemple", immich_cle="cle-de-test")
    s = Soiree(client, n=3)
    ids = {p["carnet_id"]: client.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"] for p in FAUX_CARNET}
    tous = [i["id"] for i in client.get("/api/invites").json()]
    gens = client.put(f"/api/soirees/{s.id}/attendus", json={"invites": tous}).json()["participants"]
    part = {g["prenom"]: g["id"] for g in gens}
    s.part = part
    yield s, part, faux, lectures, ids
    carnet.oublier()
    main.PORTRAITS.clear()


def url(s, p):
    return f"/api/soirees/{s.id}/invites/{p}/portrait"


def test_portrait_lu_chez_immich_et_garde(client, monde):
    s, part, faux, lectures, _ = monde
    r = client.get(url(s, part["Hortense"]))
    assert r.status_code == 200 and r.content == JPEG and r.headers["content-type"] == "image/jpeg"
    assert client.get(url(s, part["Hortense"])).content == JPEG
    assert faux.appels.count("/api/people/im-1/thumbnail") == 1          # gardé en mémoire
    assert len(lectures) == 1                                           # carnet lu une fois (liste de dix minutes)


def test_sans_portrait_la_carte_montre_l_initiale(client, monde):
    s, part, faux, _, _ = monde
    assert client.get(url(s, part["Isidore"])).status_code == 404       # pas de personne Immich liée
    assert client.get(url(s, part["Justine"])).status_code == 404     # Immich ne la connaît pas
    assert client.get(url(s, part["Désiré"])).status_code == 404        # prénom tapé à la main, sans carnet
    assert client.get(url(s, 99999)).status_code == 404                 # inconnu
    assert client.get(f"/api/soirees/{s.id + 1}/invites/{part['Hortense']}/portrait").status_code == 404   # autre soirée
    assert "/api/people//thumbnail" not in faux.appels


def test_panne_ou_permission_absente_rendent_404_sans_erreur(client, monde):
    s, part, faux, _, _ = monde
    faux.refus = True                                                   # clé sans person.read
    assert client.get(url(s, part["Hortense"])).status_code == 404
    main.PORTRAITS.clear()
    faux.refus, faux.panne = False, True                                # Immich éteint
    assert client.get(url(s, part["Hortense"])).status_code == 404
    n = len(faux.appels)
    faux.panne = False
    assert client.get(url(s, part["Hortense"])).status_code == 404         # échec gardé une minute : pas de nouvel appel
    assert len(faux.appels) == n
    cle = next(iter(main.PORTRAITS))
    le, duree, octets, genre = main.PORTRAITS[cle]
    assert duree == main.PORTRAIT_ECHEC and octets is None
    main.PORTRAITS[cle] = (le - main.PORTRAIT_ECHEC - 1, duree, octets, genre)
    assert client.get(url(s, part["Hortense"])).status_code == 200         # au bout d'une minute, on réessaie


def test_portrait_jamais_servi_aux_invites(client, monde):
    s, part, _, _, _ = monde
    tel = s.entrer("Hortense")
    client.post("/api/deconnexion")
    client.cookies.clear()
    assert client.get(url(s, part["Hortense"]), headers=tel).status_code == 401
    assert client.get(f"/invite/{s.jeton}/api/soirees/{s.id}/invites/{part['Hortense']}/portrait", headers=tel).status_code == 404
    etat = client.get(s.url("etat"), headers=tel).text
    assert "im-1" not in etat


def test_identifiant_immich_jamais_rendu_au_navigateur(client, monde):
    s, _, _, _, _ = monde
    assert "im-1" not in client.get(f"/api/soirees/{s.id}").text
    assert "im-1" not in client.get("/api/invites").text
    assert "im-1" not in client.get("/api/carnet/personnes", params={"q": "hor"}).text


def test_memoire_limitee(client, monde, monkeypatch):
    monkeypatch.setattr(main, "PORTRAIT_MAX", 2)
    for i in range(5):
        main._garder_portrait(f"x{i}", 10, None)
    assert len(main.PORTRAITS) == 2 and set(main.PORTRAITS) == {"x3", "x4"}


def test_connexion_dit_la_permission_manquante(client, monde):
    _, _, faux, _, _ = monde
    v = immich.verifier(main.cfg())
    assert v["ok"] is True and v["sans_portraits"] == ["person.read"]          # facultative : la fiche reste verte
    assert "person.read" in v["message"]


def test_son_ouverture_remplacable(client, monde, monkeypatch):
    monkeypatch.setattr(main.niveau, "disponible", lambda: False)      # 1.21 : faux fichier, pas de mise au niveau
    assert "ouverture" in main.SONS
    assert any(x["nom"] == "ouverture" for x in client.get("/api/sons").json())
    mp3 = b"ID3" + b"\x00" * 64
    assert client.put("/api/sons/ouverture", content=mp3).status_code == 200
    assert next(x for x in client.get("/api/sons").json() if x["nom"] == "ouverture")["fichier"] is True


def test_verifier_immich_oublie_les_portraits(client, monde):
    """1.16.1 : après avoir ajouté person.read, « Vérifier » vide la mémoire : le portrait arrive tout de suite."""
    s, part, faux, _, _ = monde
    faux.refus = True
    assert client.get(url(s, part["Hortense"])).status_code == 404
    faux.refus = False
    assert client.get(url(s, part["Hortense"])).status_code == 404        # échec encore gardé
    main._essai_immich()
    assert main.PORTRAITS == {}
    assert client.get(url(s, part["Hortense"])).status_code == 200
