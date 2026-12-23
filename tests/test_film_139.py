"""1.39.0, partie serveur : la photo apéro demande le film de l'ouverture ; une page de l'hôte à la fois le tourne ; le
film à jour sert la demande ; `raccord` dit que seule la photo apéro manque. Personnes et fichiers inventés."""
import io
import json

from PIL import Image

from app import main
from tests.test_ouverture_121 import WEBM, avec_carnet, soiree_avec  # noqa: F401
from tests.test_ecrans import wav_de_demo


def photo(couleur=(200, 150, 60)):
    t = io.BytesIO()
    Image.new("RGB", (640, 480), couleur).save(t, "JPEG")
    return t.getvalue()


def preparer(c, hymne=True):
    sid = soiree_avec(c)
    if hymne:
        assert c.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
        assert c.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    return sid


def ouverture(c, sid):
    return c.get(f"/api/soirees/{sid}/ouverture").json()


def deposer(c, sid, d):
    return c.put(f"/api/soirees/{sid}/ouverture/film", content=WEBM, params={
        "empreinte": d["empreinte"], "base_film": d["empreinte_base"], "duree": "99.6", "reperes": "{}"})


def suivre(c, sid, action, onglet="pc", **plus):
    return c.post(f"/api/soirees/{sid}/ouverture/film/tournage", json={"action": action, "onglet": onglet, **plus})


def test_photo_apero_demande_puis_film_servi(avec_carnet):  # noqa: F811
    c = avec_carnet
    sid = preparer(c)
    assert c.get("/api/ouverture/a-tourner").json() == {"soiree_id": None}
    d = ouverture(c, sid)
    assert d["empreinte"] == d["empreinte_base"]                         # pas encore de photo apéro
    assert deposer(c, sid, d).json()["a_jour"]
    assert c.put(f"/api/soirees/{sid}/apero", content=photo()).status_code == 200
    d = ouverture(c, sid)
    assert d["film"]["present"] and not d["film"]["a_jour"] and d["film"]["raccord"] is True
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] == sid
    assert c.get(f"/api/soirees/{sid}/ouverture/film/tournage").json() == {"demande": True, "en_cours": False, "pourcent": 0, "erreur": ""}
    demande = suivre(c, sid, "prendre").json()["demande"]
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] is None      # prise : personne d'autre
    assert suivre(c, sid, "prendre", "autre").json() == {"continuer": False}
    assert suivre(c, sid, "avance", demande=demande, pourcent=42).json()["continuer"] is True
    assert c.get(f"/api/soirees/{sid}/ouverture/film/tournage").json()["pourcent"] == 42
    assert deposer(c, sid, d).json()["a_jour"]
    assert c.get(f"/api/soirees/{sid}/ouverture/film/tournage").json()["demande"] is False
    # une seconde photo : la base du film dit encore que seul ce passage est à refaire
    c.put(f"/api/soirees/{sid}/apero", content=photo((10, 200, 90)))
    assert ouverture(c, sid)["film"]["raccord"] is True
    # un invité de plus : plus de raccord possible, le film entier
    nouveau = c.post("/api/invites", json={"prenom": "Ninon"}).json()["id"]
    c.put(f"/api/soirees/{sid}/attendus", json={"invites": [g["id"] for g in c.get("/api/invites").json() if g["id"]] + [nouveau]})
    assert ouverture(c, sid)["film"]["raccord"] is False


def test_photo_remplacee_pendant_le_tournage(avec_carnet):  # noqa: F811
    c = avec_carnet
    sid = preparer(c)
    c.put(f"/api/soirees/{sid}/apero", content=photo())
    d = ouverture(c, sid)
    ancienne = suivre(c, sid, "prendre").json()["demande"]
    c.put(f"/api/soirees/{sid}/apero", content=photo((1, 2, 3)))
    assert suivre(c, sid, "avance", demande=ancienne).json() == {"continuer": False}
    assert deposer(c, sid, d).json()["present"]                          # le film de l'ancienne photo arrive quand même
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] == sid  # la demande reste


def test_echecs_page_muette_et_bouton(avec_carnet, monkeypatch):  # noqa: F811
    c = avec_carnet
    sid = preparer(c)
    c.put(f"/api/soirees/{sid}/apero", content=photo())
    suivre(c, sid, "prendre")
    monkeypatch.setattr(main, "TOURNAGE_MUET_S", -1.0)                   # la page ne répond plus
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] == sid
    monkeypatch.setattr(main, "TOURNAGE_MUET_S", 45.0)
    assert suivre(c, sid, "prendre", "bouton", force=True).json()["continuer"]      # le bouton passe devant
    demande = suivre(c, sid, "prendre", "bouton").json()["demande"]
    assert suivre(c, sid, "echec", "bouton", demande=demande, erreur="Plus de place").json() == {"continuer": False}
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] is None            # trois essais : la main à l'hôte
    assert c.get(f"/api/soirees/{sid}/ouverture/film/tournage").json()["erreur"] == "Plus de place"
    assert suivre(c, sid, "danser").status_code == 422
    assert suivre(c, sid, "prendre", "").status_code == 422


def test_pas_de_demande_sans_hymne_ni_session(avec_carnet):  # noqa: F811
    c = avec_carnet
    sid = preparer(c, hymne=False)
    c.put(f"/api/soirees/{sid}/apero", content=photo())
    assert c.get("/api/ouverture/a-tourner").json() == {"soiree_id": None}
    assert suivre(c, sid, "prendre").json() == {"continuer": False}
    c.cookies.clear()
    assert c.get("/api/ouverture/a-tourner").status_code == 401
    assert suivre(c, sid, "prendre").status_code == 401


def test_film_d_avant_la_139(avec_carnet, tmp_path):  # noqa: F811
    """Un film fait par une version plus ancienne, avant la photo apéro, sert aussi de base."""
    c = avec_carnet
    sid = preparer(c)
    deposer(c, sid, ouverture(c, sid))
    m = tmp_path / "films" / f"ouverture-{sid}.json"
    meta = json.loads(m.read_text())
    del meta["base"]
    m.write_text(json.dumps(meta))
    c.put(f"/api/soirees/{sid}/apero", content=photo())
    assert ouverture(c, sid)["film"]["raccord"] is True
