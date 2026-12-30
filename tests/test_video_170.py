"""1.70 : le dévoilement en vidéo : l'aperçu (calculé sur une copie, sans rien écrire), le tournage, le dépôt, la lecture. Personnes inventées."""
import json

import pytest

from app import main
from app.base import lecture
from tests.conftest import PRENOMS, Soiree
from tests.test_deroule_146 import allumer, etat, geste, temps, tout_envoyer  # noqa: F401

WEBM = b"\x1a\x45\xdf\xa3" + b"0" * 64


def base_entiere():
    with lecture(main.cfg().data) as cx:
        return {t: [tuple(r) for r in cx.execute(f"SELECT * FROM {t}")] for t in ("soiree", "participation", "points", "chanson", "note")}


@pytest.fixture()
def emission(client, temps, monkeypatch):  # noqa: F811
    monkeypatch.setattr(main, "VIDEO_CACHE_S", 0)
    s = Soiree(client, n=5)
    allumer(s)
    geste(s, "etape", cible="emission")
    assert etat(s)["phase"] == "emission"
    return s


def suivre(s, action, onglet="a", **plus):
    return s.c.post(f"/api/soirees/{s.id}/devoilement/film/tournage", json={"action": action, "onglet": onglet, **plus}).json()


def filmer(s):
    v = s.c.get(f"/api/soirees/{s.id}/devoilement/apercu").json()["empreinte"]
    assert s.c.put(f"/api/soirees/{s.id}/devoilement/film?empreinte={v}&duree=12.5", content=WEBM).status_code == 200
    return v


def test_apercu_pareil_que_le_direct_sans_rien_ecrire(emission):
    s = emission
    tout_envoyer(s)
    avant = base_entiere()
    a = s.c.get(f"/api/soirees/{s.id}/devoilement/apercu").json()
    assert base_entiere() == avant, "l'aperçu n'écrit rien"
    assert "note" not in json.dumps(a["invites"]) and "commentaire" not in json.dumps(a["invites"])
    filmer(s)
    assert etat(s)["video"]["etat"] == "prete"
    s.c.post(f"/api/soirees/{s.id}/devoiler", json={})
    d = s.c.get(f"/api/soirees/{s.id}/devoilement").json()
    assert d["film"]["duree"] == 12.5
    for k in ("marche", "classement", "chansons", "revelation", "mode"):
        assert d[k] == a[k], k
    assert d["bords"]["reperes"] == a["bords"]["reperes"]
    assert [i["id"] for i in d["invites"]] == [i["id"] for i in a["invites"]]
    r = s.c.get(f"/api/soirees/{s.id}/devoilement/film")
    assert r.status_code == 200 and r.content == WEBM


def test_au_dernier_vote_puis_un_vote_change(emission):
    s = emission
    assert etat(s)["video"] == {"etat": "attente", "pourcent": 0}
    assert "devoilement" not in s.c.get("/api/ouverture/a-tourner").json()
    tout_envoyer(s)
    r = s.c.get("/api/ouverture/a-tourner").json()
    assert r["soiree_id"] is None and r["devoilement"]["soiree_id"] == s.id
    pris = suivre(s, "prendre")
    assert pris["continuer"] and pris["demande"] == r["devoilement"]["demande"]
    assert "devoilement" not in s.c.get("/api/ouverture/a-tourner").json(), "une page à la fois"
    assert not suivre(s, "prendre", "b")["continuer"]
    assert suivre(s, "avance", demande=pris["demande"], pourcent=40)["continuer"]
    assert etat(s)["video"] == {"etat": "tournage", "pourcent": 40}
    # un vote change : le tournage s'arrête, un autre est demandé, et la vidéo d'avant ne se joue pas
    s.c.put(f"/api/soirees/{s.id}/devoilement/film?empreinte={pris['demande']}&duree=9", content=WEBM)
    s.noter(PRENOMS[0], {1: 20, 2: 2, 3: 1})
    s.envoyer(PRENOMS[0])
    assert not suivre(s, "avance", demande=pris["demande"], pourcent=60)["continuer"]
    assert s.c.get("/api/ouverture/a-tourner").json()["devoilement"]["demande"] != pris["demande"]
    s.c.post(f"/api/soirees/{s.id}/devoiler", json={})
    assert s.c.get(f"/api/soirees/{s.id}/devoilement").json()["film"] is None


def test_sans_attendre_un_vote(emission):
    s = emission
    assert s.c.post(f"/api/soirees/{s.id}/devoilement/film/preparer").status_code == 409, "personne n'a noté"
    s.noter(PRENOMS[0], {1: 10, 2: 12, 3: 14})
    s.envoyer(PRENOMS[0])
    assert "devoilement" not in s.c.get("/api/ouverture/a-tourner").json()
    assert s.c.post(f"/api/soirees/{s.id}/devoilement/film/preparer").status_code == 200
    assert s.c.get("/api/ouverture/a-tourner").json()["devoilement"]["soiree_id"] == s.id
    filmer(s)
    assert etat(s)["video"]["etat"] == "prete"
    s.noter(PRENOMS[1], {1: 3, 2: 4, 3: 5})
    assert etat(s)["video"]["etat"] == "perimee"


def test_reglage_non_tout_en_direct(emission):
    s = emission
    tout_envoyer(s)
    filmer(s)
    assert s.c.put("/api/reglages", json={"devoilement_video": "non"}).status_code == 400
    assert s.c.put("/api/reglages", json={"devoilement_video": False}).status_code == 200
    assert etat(s)["video"] is None
    assert "devoilement" not in s.c.get("/api/ouverture/a-tourner").json()
    s.c.post(f"/api/soirees/{s.id}/devoiler", json={})
    assert s.c.get(f"/api/soirees/{s.id}/devoilement").json()["film"] is None


def test_depot_refuse_et_effacee_avec_la_soiree(emission):
    s = emission
    tout_envoyer(s)
    u = f"/api/soirees/{s.id}/devoilement/film"
    assert s.c.put(f"{u}?empreinte=../x&duree=1", content=WEBM).status_code == 422
    assert s.c.put(f"{u}?empreinte={'a' * 20}&duree=1", content=b"pas une video").status_code == 415
    assert s.c.get(u).status_code == 404
    filmer(s)
    main._effacer_video(s.id)
    assert s.c.get(u).status_code == 404
