"""1.76 : l'arrivée d'un invité calée sur la musique de chaque émission : réglages, calage connu, après un import."""
import hashlib
import io
import json
import zipfile

import pytest

from app import main
from tests.conftest import connecter
from tests.test_habillage_emissions_175 import MP3, leger, onglet, son  # noqa: F401

CALE = {"dechire": 3430, "sort": 3900, "visage": 7260, "envol": 11020, "pose": 12290}


def sachet(client, nom="ouverture_demi1"):
    return next(s for s in client.get("/api/sons").json() if s["nom"] == nom)


def test_176_reglages(client):
    connecter(client)
    son(client, "ouverture", b"r", "Sachet")
    assert sachet(client, "ouverture")["reperes"] is None and onglet(client, "repli")[1]["ouverture"]["calage"]["etat"] == "appli"
    client.put("/api/reglages", json={"ouverture_reperes": {"visage": 7000}})
    assert sachet(client)["reperes"]["visage"] == 7000                                   # pas de fichier à elle : celui du repli, avec son calage
    son(client, "ouverture_demi1", b"a", "Sachet rituel")
    c = onglet(client, "demi1")[1]["ouverture"]["calage"]
    assert c == {"etat": "herite", "page": "#/habillage/calage-sachet_demi1"}
    assert client.put("/api/reglages", json={"ouverture_reperes_demi1": CALE}).status_code == 200
    assert sachet(client)["reperes"] == CALE and sachet(client, "ouverture_demi2")["reperes"]["visage"] == 7000
    assert onglet(client, "demi1")[1]["ouverture"]["calage"]["etat"] == "fait"
    son(client, "ouverture_demi1", b"b", "Autre")                                        # la musique change : à refaire
    assert onglet(client, "demi1")[1]["ouverture"]["calage"]["etat"] == "a_refaire" and sachet(client)["reperes"]["visage"] == 7000
    son(client, "ouverture_demi1", b"a", "Sachet rituel")                                # elle revient, son calage aussi
    assert sachet(client)["reperes"] == CALE


@pytest.mark.parametrize("faux", ({"visage": 4000}, {"pose": 10000}, {"sort": "x"}, {"pose": 99999}, {"dechire": True}, "pas du json", [1]))
def test_176_reperes_faux(client, faux):
    connecter(client)
    assert client.put("/api/reglages", json={"ouverture_reperes_demi1": faux}).status_code == 400
    assert client.get("/api/reglages").json()["reglages"]["ouverture_reperes_demi1"] == ""


def test_176_calage_connu_pose_une_fois(client, monkeypatch):
    connecter(client)
    son(client, "ouverture_finale", b"c", "Le sacre")
    monkeypatch.setattr(main, "CALAGES_CONNUS", {main._son_joue("ouverture_finale"): CALE})
    main._caler_connus()
    assert sachet(client, "ouverture_finale")["reperes"] == CALE and onglet(client, "finale")[1]["ouverture"]["calage"]["etat"] == "fait"
    client.put("/api/reglages", json={"ouverture_reperes_finale": ""})                   # effacé par l'hôte : il ne revient pas
    main._caler_connus()
    assert sachet(client, "ouverture_finale")["reperes"] is None
    # un calage fait à la main n'est jamais remplacé
    client.put("/api/reglages", json={"ouverture_reperes_finale": {"visage": 8000}, "calages_musiques": ""})
    main._caler_connus()
    assert sachet(client, "ouverture_finale")["reperes"]["visage"] == 8000
    for c in main.CALAGES_CONNUS.values():
        assert main._reperes_ouverture(c, entier=True)


def test_176_calage_connu_apres_un_import(client, monkeypatch):
    connecter(client)
    contenu = MP3 + b"z" * 9
    monkeypatch.setattr(main, "CALAGES_CONNUS", {hashlib.sha256(contenu).hexdigest()[:16]: CALE})
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("configuration.json", json.dumps({"appli": "douze-points", "reglages": {}}))
        z.writestr("sons/ouverture_demi2.mp3", contenu)
    vu = client.post("/api/configuration/import", content=b.getvalue()).json()
    assert client.post(f"/api/configuration/import/{vu['jeton']}").json()["erreurs"] == []
    assert sachet(client, "ouverture_demi2")["reperes"] == CALE


def test_176_l_export_complet_revient(client, monkeypatch):
    """Douze vidéos de 400 Mo passent sous la limite ; sans la place, un refus clair."""
    connecter(client)
    assert main.IMPORT_MAX > len(main.VIDEOS) * main.VIDEO_MAX + len(main.SONS) * main.SON_MAX
    monkeypatch.setattr(main.shutil, "disk_usage", lambda d: type("D", (), {"free": 10})())
    r = client.post("/api/configuration/import", content=b"x" * 100)
    assert r.status_code == 507 and "place" in r.json()["detail"]
