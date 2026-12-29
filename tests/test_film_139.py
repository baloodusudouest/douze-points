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


def test_photo_d_arrivee_a_mettre_dans_le_film(avec_carnet):  # noqa: F811
    """1.59.1 : tourné avant les arrivées, le film n'a pas les photos prises par les invités : il est à refaire, invités seulement."""
    c = avec_carnet
    sid = preparer(c)
    d = ouverture(c, sid)
    assert d["empreinte"] == d["empreinte_socle"] and deposer(c, sid, d).json()["a_jour"]
    assert c.post(f"/api/soirees/{sid}/ouvrir").status_code in (200, 409)          # déjà ouverte
    s = c.get(f"/api/soirees/{sid}").json()
    adresse, moi = f"/invite/{s['jeton_invite']}/api", s["participants"][0]["id"]
    tel = c.post(f"{adresse}/prenom", json={"participation_id": moi}).json()["jeton_telephone"]
    assert c.put(f"{adresse}/arrivee", content=b"", headers={"X-Telephone": tel}).status_code == 200
    assert ouverture(c, sid)["film"]["a_jour"]                           # la photo de l'album : rien n'a changé
    assert c.put(f"{adresse}/arrivee", content=photo(), headers={"X-Telephone": tel}).status_code == 200
    d = ouverture(c, sid)
    assert not d["film"]["a_jour"] and d["film"]["raccord"] == "invites" and "?v=" in next(i for i in d["invites"] if i["id"] == moi)["portrait"]
    params = {"empreinte": d["empreinte"], "base_film": d["empreinte_base"], "socle": d["empreinte_socle"], "duree": "99.6", "reperes": "{}"}
    assert c.put(f"/api/soirees/{sid}/ouverture/film", content=WEBM, params={**params, "socle": "non"}).status_code == 422
    assert c.put(f"/api/soirees/{sid}/ouverture/film", content=WEBM, params=params).json()["a_jour"]
    # l'apéro ensuite : seul « tous ensemble » ; une photo d'arrivée de plus : les invités
    c.put(f"/api/soirees/{sid}/apero", content=photo((1, 2, 3)))
    assert ouverture(c, sid)["film"]["raccord"] is True
    c.put(f"{adresse}/arrivee", content=photo((9, 9, 200)), headers={"X-Telephone": tel})
    assert ouverture(c, sid)["film"]["raccord"] == "invites"


def test_la_video_se_prepare_d_avance(avec_carnet, monkeypatch):  # noqa: F811
    """1.69.1 : une soirée proche, pas commencée, dont rien ne bouge : son film est demandé sans rien faire, une seule fois."""
    c, jour = avec_carnet, main.date.today()
    monkeypatch.setattr(main, "AVANCE_PAUSE_S", 0.0)
    monkeypatch.setattr(main, "_film_en_fond", lambda sid: demandes.append(sid))
    demandes, sid = [], preparer(c)
    demander = lambda: c.get("/api/ouverture/a-tourner")                    # noqa: E731
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='brouillon', date=? WHERE id=?", ((jour + main.timedelta(days=30)).isoformat(), sid))
    monkeypatch.setattr(main, "AVANCE_STABLE_S", 0.0)
    demander()
    assert demandes == []                                                    # trop loin
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='brouillon', date=? WHERE id=?", ((jour + main.timedelta(days=1)).isoformat(), sid))
    monkeypatch.setattr(main, "AVANCE_STABLE_S", 60.0)
    demander()
    assert demandes == []                                                    # on vient peut-être d'y toucher
    monkeypatch.setattr(main, "AVANCE_STABLE_S", 0.0)
    demander(), demander()
    assert demandes == [sid]
    d = ouverture(c, sid)
    assert deposer(c, sid, d).json()["a_jour"]
    c.put("/api/reglages", json={"signature": "Une idée de Ninon"})          # il n'est plus à jour : redemandé
    demander()
    assert demandes == [sid, sid]
