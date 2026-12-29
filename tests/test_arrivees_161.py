"""1.61 : la photo d'arrivée choisie dans Immich par l'hôte (faux carnet, faux Immich, aucun réseau, personnes inventées)."""
import dataclasses
import io
import json
from datetime import date

import httpx
import pytest
from PIL import Image

from app import carnet, ecran, immich, main
from tests.conftest import Soiree

GENS = [{"carnet_id": "C-1", "personne_id": "P-1", "prenom": "Hortense", "nom": "Hortense MARCHAND", "immich_id": "im-1"},
        {"carnet_id": "C-2", "personne_id": "P-2", "prenom": "Isidore", "nom": "Isidore LEROY", "immich_id": ""}]


def photo(l=1440, h=960, visage=(0.6, 0.2, 0.8, 0.6)) -> bytes:
    im = Image.new("RGB", (l, h), (20, 40, 90))
    im.paste((230, 170, 130), tuple(round(v * (l if i % 2 == 0 else h)) for i, v in enumerate(visage)))
    t = io.BytesIO()
    im.save(t, "JPEG", quality=95)
    return t.getvalue()


def visage(personne, x1, y1, x2, y2, l=4000, h=3000):
    return {"id": personne, "faces": [{"imageWidth": l, "imageHeight": h, "boundingBoxX1": x1 * l, "boundingBoxY1": y1 * h,
                                       "boundingBoxX2": x2 * l, "boundingBoxY2": y2 * h}]}


AN = f"{date.today().year}-05-01T12:00:00Z"
TIRAGE = [
    {"id": "groupe", "fileCreatedAt": AN, "people": [visage("im-1", .6, .2, .8, .6), visage("im-9", .1, .2, .3, .6)]},
    {"id": "petit", "fileCreatedAt": AN, "people": [visage("im-1", .5, .5, .53, .54)]},
    {"id": "coupe", "fileCreatedAt": AN, "people": [visage("im-1", .0, .0, .2, .4)]},
    {"id": "bon", "fileCreatedAt": AN, "people": [visage("im-1", .6, .2, .8, .6)]},
    {"id": "ancien", "fileCreatedAt": "2009-05-01T12:00:00Z", "people": [visage("im-1", .6, .2, .8, .6)]},
    {"id": "sans-cadre", "fileCreatedAt": "2001-05-01T12:00:00Z", "people": [{"id": "im-1"}]},
]


class FauxImmich:
    def __init__(self):
        self.appels, self.statut = [], 200
        self.tagues, self.fiches, self.tag_ouvert = {"petit"}, 1, True

    def __call__(self, req):
        self.appels.append((req.method, req.url.path))
        if self.statut != 200:
            return httpx.Response(self.statut, json={"message": "refusé"})
        if req.url.path == "/api/search/random":
            c = json.loads(req.content)
            return httpx.Response(200, json=[a for a in TIRAGE if a["id"] in self.tagues] if c.get("tagIds") else TIRAGE)
        if req.url.path == "/api/search/person":
            return httpx.Response(200, json=[{"id": "im-1", "name": "Hortense Marchand"}, {"id": "im-7", "name": "hortense MARCHAND"}, {"id": "im-8", "name": "Hortense Marchandeau"}][:self.fiches])
        if req.url.path == "/api/tags" and self.tag_ouvert:
            return httpx.Response(200, json=[{"id": "tag-1", "name": "12points", "value": "12points"}])
        if req.url.path == "/api/tags/tag-1/assets":
            ids = set(json.loads(req.content)["ids"])
            self.tagues = self.tagues | ids if req.method == "PUT" else self.tagues - ids
            return httpx.Response(200, json=[{"id": i, "success": True} for i in ids])
        if req.url.path == "/api/faces":
            return httpx.Response(403, json={"message": "Missing required permission: face.read"})
        if req.url.path.startswith("/api/assets/") and req.method == "GET":
            return httpx.Response(200, content=photo(), headers={"content-type": "image/jpeg"})
        return httpx.Response(404)


@pytest.fixture()
def monde(client, monkeypatch):
    monkeypatch.setattr(carnet, "appeler", lambda url, jeton: GENS)
    carnet.oublier()
    main.PORTRAITS.clear()
    main.ARRIVEES_PROPOSEES.clear()
    faux = FauxImmich()
    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], carnet_url="http://carnet.exemple", carnet_jeton="j",
                                           immich_url="http://immich.exemple", immich_cle="cle-de-test")
    s = Soiree(client, n=3)
    ids = {p["prenom"]: client.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"] for p in GENS}
    tous = [i["id"] for i in client.get("/api/invites").json()]
    s.part = {g["prenom"]: g["id"] for g in client.put(f"/api/soirees/{s.id}/attendus", json={"invites": tous}).json()["participants"]}
    yield s, ids, faux
    carnet.oublier()
    main.PORTRAITS.clear()
    main.ARRIVEES_PROPOSEES.clear()


def test_les_meilleures_photos_d_abord(client, monde):
    _, ids, faux = monde
    d = client.get(f"/api/invites/{ids['Hortense']}/photos-arrivee").json()
    noms = [p["id"] for p in d["photos"]]
    assert noms[0] == "bon" and d["choisie"] is None
    assert noms.index("groupe") < noms.index("petit") and noms.index("ancien") < noms.index("sans-cadre")
    assert {p["id"]: p["seul"] for p in d["photos"]}["groupe"] is False
    assert set(d["photos"][0]) == {"id", "seul", "annee", "tag"}                       # ni place du visage, ni personne : au navigateur, rien de plus
    assert all((m == "GET" or c == "/api/search/random") and "/people/" not in c for m, c in faux.appels)


def test_choix_cadre_et_ordre_des_photos(client, monde):
    s, ids, _ = monde
    h, part = ids["Hortense"], s.part["Hortense"]
    url = f"/api/soirees/{s.id}/invites/{part}/portrait"
    client.get(f"/api/invites/{h}/photos-arrivee")
    apercu = client.get(f"/api/invites/{h}/photos-arrivee/bon")
    assert Image.open(io.BytesIO(apercu.content)).size == (320, 320)
    assert client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "bon"}).json() == {"choisie": "bon", "tag": True, "refus": ""}
    im = Image.open(io.BytesIO(client.get(url + "?arrivee=1").content))
    assert im.size == (1024, 1024)
    assert im.getpixel((512, 470))[0] > 200 and im.getpixel((20, 20))[2] > im.getpixel((20, 20))[0]     # le visage au milieu, le fond autour
    assert client.get(f"/api/soirees/{s.id}/photos-arrivee").json()["invites"][[g["prenom"] for g in client.get(f"/api/soirees/{s.id}/photos-arrivee").json()["invites"]].index("Hortense")]["choisie"] == "bon"
    # la photo du téléphone sert le reste de la soirée, pas l'arrivée
    tel = s.entrer("Hortense")
    assert client.put(s.url("arrivee"), headers=tel, content=photo(400, 300, (0, 0, 1, 1))).status_code == 200
    assert Image.open(io.BytesIO(client.get(url).content)).size == (400, 300)
    assert Image.open(io.BytesIO(client.get(url + "?arrivee=1").content)).size == (1024, 1024)
    # sans choix : celle du téléphone, à l'arrivée aussi
    assert client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": None}).json() == {"choisie": None}
    assert Image.open(io.BytesIO(client.get(url + "?arrivee=1").content)).size == (400, 300)
    assert client.get(f"/api/invites/{h}/photo-arrivee").status_code == 404
    assert not list((main.cfg().data / "photos_arrivee").iterdir())


def test_sans_photo_prise_la_photo_choisie_sert_toute_la_soiree(client, monde):
    """1.62.1 (remarque du propriétaire du 29/12/2026) : le film du générique montrait le portrait de la fiche Immich."""
    s, ids, _ = monde
    h, part = ids["Hortense"], s.part["Hortense"]
    lire = lambda: client.get(f"/api/soirees/{s.id}/ouverture").json()
    adresse = lambda d: next(g["portrait"] for g in d["invites"] if g["id"] == part)
    avant = lire()
    client.get(f"/api/invites/{h}/photos-arrivee")
    client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "bon"})
    choisie = lire()
    assert Image.open(io.BytesIO(client.get(adresse(choisie)).content)).size == (1024, 1024)
    assert adresse(choisie) != adresse(avant) and "bon" not in adresse(choisie)
    # le film est à refaire, mais seulement le passage des invités
    assert choisie["empreinte"] != avant["empreinte"] and choisie["empreinte_socle"] == avant["empreinte_socle"]
    # la photo prise pendant la soirée passe devant
    assert client.put(s.url("arrivee"), headers=s.entrer("Hortense"), content=photo(400, 300, (0, 0, 1, 1))).status_code == 200
    prise = lire()
    assert Image.open(io.BytesIO(client.get(adresse(prise)).content)).size == (400, 300) and prise["empreinte"] != choisie["empreinte"]


def test_seulement_les_photos_proposees(client, monde):
    _, ids, faux = monde
    h = ids["Hortense"]
    assert client.get(f"/api/invites/{h}/photos-arrivee/bon").status_code == 404          # rien n'a encore été proposé
    client.get(f"/api/invites/{h}/photos-arrivee")
    assert client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "autre"}).status_code == 404
    assert client.get(f"/api/invites/{ids['Isidore']}/photos-arrivee/bon").status_code == 404
    assert client.get("/api/invites/9999/photos-arrivee").status_code == 404
    assert client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "sans-cadre"}).status_code == 200    # face.read refusée : le carré du haut
    client.cookies.clear()
    for chemin in (f"/api/invites/{h}/photos-arrivee", f"/api/invites/{h}/photo-arrivee", f"/api/invites/{h}/photos-arrivee/bon"):
        assert client.get(chemin).status_code == 401


def test_sans_immich_ou_en_panne(client, monde):
    _, ids, faux = monde
    d = client.get(f"/api/invites/{ids['Isidore']}/photos-arrivee").json()
    assert d["photos"] == [] and "téléphone" in d["message"]
    faux.statut = 403
    assert client.get(f"/api/invites/{ids['Hortense']}/photos-arrivee").status_code == 502


@pytest.mark.parametrize("cadre", [None, (0, 0, 1, 1), (0.95, 0.9, 1, 1), (0.4, 0.4, 0.41, 0.41)])
def test_cadrer_reste_dans_l_image(tmp_path, cadre):
    for taille in ((300, 900), (900, 300)):
        assert ecran.cadrer(photo(*taille), tmp_path / "a.jpg", cadre, 200)
        assert Image.open(tmp_path / "a.jpg").size == (200, 200)
    assert ecran.cadrer(b"rien", tmp_path / "b.jpg", cadre) is False


def test_reglage(client, monde):
    for genre in ("coffre", "coulee", "alterne", "photo"):
        assert client.put("/api/reglages", json={"carte_arrivee": genre}).status_code == 200


def test_expliquer_et_ajouter_au_generique(client, monde):
    """1.65 (demande du propriétaire du 29/12/2026) : pourquoi si peu de photos, et le tag posé sur celles qu'il choisit."""
    s, ids, faux = monde
    h = ids["Hortense"]
    lire = lambda: client.get(f"/api/invites/{h}/photos-arrivee").json()                                                    # noqa: E731
    film = lambda: client.get(f"/api/soirees/{s.id}/ouverture").json()                                                       # noqa: E731
    d = lire()
    assert d["tag"] == "12points" and [p["id"] for p in d["photos"] if p["tag"]] == ["petit"] and d["photos"][-1]["id"] == "petit"
    assert "que sur 6 photos" in d["conseils"][0] and "fiche sans nom" in d["conseils"][1] and (d["taguees"], d["places"]) == (1, 4)
    faux.fiches = 3                                                      # une fiche en double, et une homonyme qui n'en est pas une
    assert "2 fiches à ce nom" in lire()["conseils"][1]
    avant = film()
    assert client.put(f"/api/invites/{h}/photos-arrivee/ancien/tag", json={"tag": True}).json() == {"tag": True}
    assert faux.tagues == {"petit", "ancien"}
    apres = film()
    assert apres["empreinte"] != avant["empreinte"] and apres["empreinte_socle"] == avant["empreinte_socle"]          # seul le passage des invités
    assert client.put(f"/api/invites/{h}/photos-arrivee/ancien/tag", json={"tag": False}).json() == {"tag": False}
    assert faux.tagues == {"petit"}
    # la photo d'arrivée rejoint le générique ; déjà taguée : aucune écriture de plus
    client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "bon"})
    assert faux.tagues == {"petit", "bon"}
    n = len(faux.appels)
    client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "bon"})
    assert all(c != "/api/tags/tag-1/assets" for _, c in faux.appels[n:])
    # seulement les photos proposées ; et sans tag réglé, rien ne s'écrit
    assert client.put(f"/api/invites/{h}/photos-arrivee/autre/tag", json={"tag": True}).status_code == 404
    client.put("/api/reglages", json={"hymne_tag": ""})
    assert lire()["tag"] == "" and client.put(f"/api/invites/{h}/photos-arrivee/ancien/tag", json={"tag": True}).status_code == 409


def test_tag_refuse_le_choix_reste(client, monde):
    _, ids, faux = monde
    h, faux.tag_ouvert = ids["Hortense"], False
    client.get(f"/api/invites/{h}/photos-arrivee")
    r = client.put(f"/api/invites/{h}/photo-arrivee", json={"photo": "bon"}).json()
    assert r["choisie"] == "bon" and r["tag"] is False and "tag.asset" in r["refus"]
