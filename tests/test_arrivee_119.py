"""1.19 : arrivée d'un invité depuis son téléphone (photo de l'album ou photo prise), photos sur « Qui es-tu ? ».
Faux Immich de tests/test_photos_16.py ; personnes inventées ; images fabriquées par Pillow."""
import io

from PIL import Image

from app import main
from tests.conftest import Soiree
from tests.test_photos_16 import FauxImmich, faux  # noqa: F401  (fixture)


def image(couleur=(200, 60, 120), taille=(900, 1200), forme="JPEG") -> bytes:
    tampon = io.BytesIO()
    Image.new("RGB", taille, couleur).save(tampon, forme)
    return tampon.getvalue()


def arriver(client, s, prenom, contenu=b""):
    return client.put(s.url("arrivee"), headers={**s.tel[prenom], "Content-Type": "application/octet-stream"}, content=contenu)


def gens(client, s):
    return {g["prenom"]: g for g in client.get(f"/api/soirees/{s.id}").json()["participants"]}


def test_prendre_son_prenom_ne_suffit_plus_pour_arriver(client):
    s = Soiree(client, n=3)
    s.entrer("Aglaé")
    assert gens(client, s)["Aglaé"]["arrive"] is False           # elle choisit encore sa photo
    assert arriver(client, s, "Aglaé").status_code == 200          # corps vide : la photo de l'album
    assert gens(client, s)["Aglaé"]["arrive"] is True
    s.entrer("Barnabé")
    s.noter("Barnabé", {1: 12})                                    # ou déjà des notes
    assert gens(client, s)["Barnabé"]["arrive"] is True


def test_arrivee_exige_son_telephone(client):
    s = Soiree(client, n=3)
    assert client.put(s.url("arrivee"), content=b"").status_code in (401, 403)


def test_photo_prise_devient_la_carte_et_part_dans_immich(client, faux):  # noqa: F811
    s = Soiree(client, n=3)
    s.entrer("Célestine")
    r = arriver(client, s, "Célestine", image())
    assert r.status_code == 200 and r.json()["photo"] == "prise"
    pid = s.part["Célestine"]
    hote = client.get(f"/api/soirees/{s.id}/invites/{pid}/portrait")
    assert hote.status_code == 200 and hote.headers["content-type"] == "image/jpeg"
    tel = client.get(f"/invite/{s.jeton}/api/portrait/{pid}")
    assert tel.status_code == 200 and tel.content == hote.content
    assert main.envoyer_photos()["envoyees"] == 1
    (album,) = faux.albums.values()
    assert faux.tags["Arrivée"]["ids"] == album["ids"] and faux.tags["Douze points"]["ids"] == album["ids"]
    assert any("arrivée de Célestine" in d for d in faux.descriptions.values())
    # l'original est effacé du NAS après l'envoi, la vignette de la carte reste
    assert client.get(f"/api/soirees/{s.id}/invites/{pid}/portrait").status_code == 200
    assert s.etat("Célestine")["photos"]["miennes"] == 0              # pas comptée dans ses photos de la soirée


def test_photo_gardee_si_immich_ne_repond_pas(client, faux):  # noqa: F811
    s = Soiree(client, n=3)
    s.entrer("Désiré")
    faux.panne = True
    assert arriver(client, s, "Désiré", image()).status_code == 200
    assert client.get(f"/api/soirees/{s.id}/invites/{s.part['Désiré']}/portrait").status_code == 200   # la carte l'a déjà
    r = main.envoyer_photos()
    assert r["en_attente"] == 1
    faux.panne = False
    assert main.envoyer_photos()["envoyees"] == 1


def test_photo_prise_sans_immich_regle_reste_sur_la_carte(client):
    s = Soiree(client, n=3)
    s.entrer("Aglaé")
    assert arriver(client, s, "Aglaé", image(forme="PNG")).status_code == 200
    assert client.get(f"/api/soirees/{s.id}/invites/{s.part['Aglaé']}/portrait").status_code == 200


def test_photo_illisible_refusee(client):
    s = Soiree(client, n=3)
    s.entrer("Aglaé")
    assert arriver(client, s, "Aglaé", b"pas une photo").status_code == 415
    assert arriver(client, s, "Aglaé", b"\xff\xd8\xff\xe0" + b"\x00" * 50).status_code == 415   # en-tête JPEG, image cassée
    assert gens(client, s)["Aglaé"]["arrive"] is False


def test_portraits_sur_qui_es_tu(client):
    s = Soiree(client, n=3)
    assert client.get(f"/invite/{s.jeton}/api/portrait/{s.part['Aglaé']}").status_code == 404     # pas de photo : initiale
    assert client.get(f"/invite/mauvais-jeton/api/portrait/{s.part['Aglaé']}").status_code in (403, 404)
    autre = Soiree(client, n=3, prenoms=["Fulbert", "Gisèle", "Honorine"]) if "prenoms" in Soiree.__init__.__code__.co_varnames else None
    if autre:
        assert client.get(f"/invite/{s.jeton}/api/portrait/{autre.part['Fulbert']}").status_code == 404
    invites = s.etat()["invites"]
    assert all("jury" in g for g in invites)


def test_arrivee_refusee_apres_le_devoilement(client):
    s = Soiree(client, n=3)
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert client.put(s.url("arrivee"), headers={**s.tel["Aglaé"]}, content=b"").status_code == 409
