"""1.42 : « Essayer le dévoilement » sur une soirée finie : comme en direct, sans rien écrire."""
from __future__ import annotations

import pytest

from app import main
from tests.conftest import connecter
from tests.test_auto_18 import Horloge, jury_puis_public


@pytest.fixture()
def temps(monkeypatch):
    h = Horloge(1000.0)
    monkeypatch.setattr(main, "horloge", h)
    return h


def photo_base(client):
    with main.lecture(main.cfg().data) as cx:
        return [tuple(r) for t in ("soiree", "participation", "points", "note") for r in cx.execute(f"SELECT * FROM {t}")]


def test_essai_comme_en_direct_sans_rien_ecrire(client, soiree, temps, monkeypatch):
    envois = []
    monkeypatch.setattr(main.LUMIERES, "signaler", lambda *a: envois.append(a))
    racine = f"/api/devoilement/essai/{soiree.id}"
    assert client.post(racine).status_code == 409                          # pas encore dévoilée
    jury_puis_public(client, soiree)
    assert client.post(racine).status_code == 409                          # en cours : jamais par-dessus le vrai
    client.post(f"/api/soirees/{soiree.id}/terminer")
    assert client.get(racine + "/devoilement").status_code == 409          # pas commencé
    client.put("/api/reglages", json={"ha_webhook": "http://ha.exemple/api/webhook/x", "lumieres_salon": True})
    avant = photo_base(client)
    vrai = client.get(f"/api/soirees/{soiree.id}/devoilement").json()        # (la lecture du vrai signale la scène, comme avant)
    envois.clear()

    assert client.post(racine).status_code == 200
    d = client.get(racine + "/devoilement").json()
    assert d["etat"] == "devoilement" and d["pas"] == 0 and d["auto"]["musique_ms"] == 0
    assert vrai["etat"] == "devoilee" and vrai["classement"] == d["classement"] and vrai["marche"] == d["marche"]
    # le temps passe : mêmes pas et même musique que le vrai
    debuts = main._debuts(d["marche"])
    for _ in range(6):
        temps.t += 2
        assert client.post(racine + "/regard").status_code == 200
    d = client.get(racine + "/devoilement").json()
    assert d["auto"]["musique_ms"] == 12000 and d["pas"] == sum(1 for x in debuts[1:] if x <= 12)
    # pause, reprise, suivant, tout afficher
    assert client.post(racine + "/pas", json={"action": "pause"}).json()["auto"]["pause"] is True
    assert client.post(racine + "/pas", json={"action": "reprendre"}).json()["auto"]["pause"] is False
    p = client.post(racine + "/pas", json={"action": "suivant"}).json()["pas"]
    assert p == d["pas"] + 1
    assert client.post(racine + "/pas", json={"action": "bond"}).status_code == 422
    # personne ne regarde : l'essai s'arrête en pause
    temps.t += 60
    client.post(racine + "/regard")
    assert client.get(racine + "/devoilement").json()["auto"]["pause"] is True
    assert client.post(racine + "/pas", json={"action": "aller", "pas": d["marche"]["fin"]}).json()["pas"] == d["marche"]["fin"]
    client.post(racine + "/pas", json={"action": "reprendre"})
    for _ in range(int(main._duree_pas(d["marche"]["fin"], d["marche"]) // 2) + 1):      # au bout du podium, le serveur termine seul
        temps.t += 2
        client.post(racine + "/regard")
    assert client.get(racine + "/devoilement").json()["etat"] == "devoilee"
    client.post(racine + "/terminer")
    assert client.get(racine + "/devoilement").json()["etat"] == "devoilee"
    # recommencer repart du début ; la base n'a pas bougé d'un octet, aucune lumière n'a été demandée
    client.post(racine)
    assert client.get(racine + "/devoilement").json()["pas"] == 0
    assert photo_base(client) == avant and envois == []


def test_essai_reserve_a_l_hote(client, soiree):
    client.cookies.clear()
    for chemin in ("", "/pas", "/regard", "/terminer"):
        assert client.post(f"/api/devoilement/essai/{soiree.id}{chemin}", json={}).status_code == 401
    assert client.get(f"/api/devoilement/essai/{soiree.id}/devoilement").status_code == 401
    connecter(client)
    assert client.post("/api/devoilement/essai/99999").status_code == 404
