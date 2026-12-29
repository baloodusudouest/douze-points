"""1.60, retours du propriétaire du 29/12/2026 : le film s'efface devant la télé, la télécommande voit la vraie scène, le PC passe sur un
seul écran, et Comptoir sait qu'une soirée est en route."""
from app import main, pc
from tests.test_cloture_19 import JETON, commun  # noqa: F401
from tests.test_film_139 import avec_carnet, photo, preparer, suivre  # noqa: F401
from tests.conftest import Soiree, connecter

JPEG = b"\xff\xd8\xff" + b"x" * 200


def allumer(c, onglet="tele"):
    assert c.post("/api/tele", json={"action": "allumer", "onglet": onglet}).status_code == 200


def test_le_film_attend_pendant_que_la_tele_joue(avec_carnet, monkeypatch):  # noqa: F811
    c, t = avec_carnet, [1000.0]
    monkeypatch.setattr(main, "horloge_tele", lambda: t[0])
    sid = preparer(c)
    allumer(c)
    assert c.put(f"/api/soirees/{sid}/apero", content=photo()).status_code == 200
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] == sid
    demande = suivre(c, sid, "prendre", "regie").json()["demande"]
    assert suivre(c, sid, "avance", "regie", demande=demande).json()["attendre"] is False
    c.get("/api/tele?onglet=un-autre&joue=1")                                 # pas l'écran de la télé : ignoré
    assert suivre(c, sid, "avance", "regie", demande=demande).json()["attendre"] is False
    c.get("/api/tele?onglet=tele&joue=1")                                     # une arrivée joue dans l'autre fenêtre du PC
    r = suivre(c, sid, "avance", "regie", demande=demande).json()
    assert r["attendre"] is True and r["continuer"] is True
    suivre(c, sid, "lacher", "regie", demande=demande)
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] is None      # et personne ne commence
    t[0] += 5
    assert c.get("/api/ouverture/a-tourner").json()["soiree_id"] == sid


def test_la_telecommande_voit_la_scene_de_la_tele(client, monkeypatch):
    t = [1000.0]
    monkeypatch.setattr(main, "horloge_tele", lambda: t[0])
    connecter(client)
    allumer(client)
    e = client.get("/api/tele?onglet=tele").json()
    assert e["regarde"] is False and e["vue"] == 0 and client.get("/api/tele/vue").status_code == 404
    client.get("/api/tele?regarde=1")
    assert client.get("/api/tele?onglet=tele").json()["regarde"] is True
    assert client.post("/api/tele/vue?onglet=autre", content=JPEG).status_code == 409
    assert client.post("/api/tele/vue?onglet=tele", content=b"<svg>").status_code == 422
    assert client.post("/api/tele/vue?onglet=tele", content=JPEG + b"x" * main.VUE_MAX).status_code == 413
    assert client.post("/api/tele/vue?onglet=tele", content=JPEG).status_code == 200
    assert client.get("/api/tele").json()["vue"] > 0
    r = client.get("/api/tele/vue")
    assert r.content == JPEG and r.headers["content-type"] == "image/jpeg" and r.headers["cache-control"] == "no-store"
    t[0] += main.REGARD_S + 1                                                 # la télé est passée à un écran habituel, la télécommande est fermée
    e = client.get("/api/tele?onglet=tele").json()
    assert e["regarde"] is False and e["vue"] == 0 and client.get("/api/tele/vue").status_code == 404
    client.cookies.clear()
    assert client.get("/api/tele/vue").status_code == client.post("/api/tele/vue?onglet=tele", content=JPEG).status_code == 401


def test_comptoir_sait_qu_une_soiree_est_en_route(client, commun):  # noqa: F811
    s = Soiree(client, n=3, ouvrir=False)
    lire = lambda: client.get("/externe/calendrier", headers=JETON).json()["en_cours"]                      # noqa: E731
    assert lire() is False
    assert client.post(f"/api/soirees/{s.id}/deroule", json={"action": "lancer"}).status_code == 200
    assert lire() is True


def test_le_programme_du_pc_passe_sur_un_seul_ecran():
    p = pc.programme("http://exemple:8088", "jeton").decode("utf-8")
    ouvrir, couper = p.index("function Ouvrir-Ecran"), p.index("function Couper")
    assert p.index("  Un-Seul-Ecran\r\n", ouvrir) < p.index("Start-Process", ouvrir) < couper          # avant d'ouvrir Chrome
    assert "Reprendre-Les-Ecrans" in p[couper:couper + 400] and "'--window-position=0,0', '--kiosk'" in p and pc.VERSION == "2"
