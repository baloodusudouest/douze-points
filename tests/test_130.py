"""1.30 : l'hymne seule ouverture (« La Terre la nuit » en sommeil, DOUZE_POINTS_TERRE_EN_CHOIX) et l'export / import
de la configuration (réglages, sons, police, vidéo du générique). Aucun réseau, fichiers inventés."""
from __future__ import annotations

import dataclasses
import io
import json
import zipfile

import pytest

from app import main
from tests.conftest import Soiree, connecter

MP3 = b"ID3" + b"\x00" * 200          # reconnu aux premiers octets (pas lu comme un son)


def wav() -> bytes:
    """Une seconde de la 440 Hz, inventée ici (le niveau la lit avec ffmpeg)."""
    import math
    import struct
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / 22050))) for i in range(22050)))
    return b.getvalue()
TTF = b"\x00\x01\x00\x00" + b"\x00" * 200
MP4 = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 500


def sans_terre():
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], terre_en_choix=False)


def test_130_sans_hymne_pas_d_ouverture(client):
    sans_terre()
    s = Soiree(client)
    assert client.get("/api/session").json()["terre_en_choix"] is False
    client.put("/api/reglages", json={"ouverture_style": "terre"})        # ancien réglage : ignoré
    d = client.get(f"/api/soirees/{s.id}/ouverture").json()
    assert d["ouverture_style"] == "hymne" and d["terre_en_choix"] is False
    r = client.post(f"/api/soirees/{s.id}/ouverture/lancer", json={}).json()
    assert r == {"lancer": False, "version": r["version"], "manque": "hymne"}
    assert client.get("/api/a-traiter").json()["hymne_manquant"] is True
    # l'hymne déposé : l'ouverture part (une fois), plus d'avertissement
    main.ETAT["cfg"].data.joinpath("sons").mkdir(exist_ok=True)
    main.ETAT["cfg"].data.joinpath("sons", "hymne.mp3").write_bytes(MP3)
    assert client.post(f"/api/soirees/{s.id}/ouverture/lancer", json={}).json()["lancer"] is True
    assert client.get("/api/a-traiter").json()["hymne_manquant"] is False


def test_130_terre_en_choix_garde_l_ancien_comportement(client):
    s = Soiree(client)
    assert client.get("/api/session").json()["terre_en_choix"] is True
    assert client.get(f"/api/soirees/{s.id}/ouverture").json()["ouverture_style"] == "terre"
    assert client.post(f"/api/soirees/{s.id}/ouverture/lancer", json={}).json()["lancer"] is True
    assert client.get("/api/a-traiter").json()["hymne_manquant"] is False


def deposer_tout(client):
    data = main.ETAT["cfg"].data
    for d in ("sons", "polices", "videos"):
        (data / d).mkdir(exist_ok=True)
    (data / "sons" / "hymne.wav").write_bytes(wav())
    (data / "polices" / "hymne.ttf").write_bytes(TTF)
    (data / "videos" / "generique.mp4").write_bytes(MP4)
    assert client.put("/api/reglages", json={"volume_sons": 25, "hymne_tag": "fete", "ha_webhook": "http://ha.exemple/w"}).status_code == 200


def test_130_export(client):
    connecter(client)
    deposer_tout(client)
    r = client.get("/api/configuration/export")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    assert "douze-points-configuration-" in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert sorted(z.namelist()) == ["configuration.json", "polices/hymne.ttf", "sons/hymne.wav", "videos/generique.mp4"]
    entete = json.loads(z.read("configuration.json"))
    assert entete["appli"] == "douze-points" and entete["reglages"]["volume_sons"] == 25
    assert entete["reglages"]["hymne_tag"] == "fete" and "ha_webhook" not in entete["reglages"]
    assert z.read("videos/generique.mp4") == MP4
    assert not list(main.ETAT["cfg"].data.glob(".export-*"))           # le zip préparé est effacé après l'envoi


def test_130_import_voir_puis_appliquer(client, tmp_path):
    connecter(client)
    deposer_tout(client)
    zip_ = client.get("/api/configuration/export").content
    # une autre installation, vide (le bac à sable)
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], data=tmp_path / "autre")
    (tmp_path / "autre").mkdir()
    with type(client)(main.app) as c2:
        connecter(c2)
        vu = c2.post("/api/configuration/import", content=zip_).json()
        assert {d["cle"] for d in vu["differences"]} >= {"volume_sons", "hymne_tag"}
        assert {(f["sorte"], f["etat"]) for f in vu["fichiers"]} == {("sons", "nouveau"), ("polices", "nouveau"), ("videos", "nouveau")}
        assert c2.get("/api/reglages").json()["reglages"]["volume_sons"] == 70                    # rien d'appliqué encore
        fait = c2.post(f"/api/configuration/import/{vu['jeton']}").json()
        assert fait["erreurs"] == [] and len(fait["fichiers"]) == 3
        r = c2.get("/api/reglages").json()["reglages"]
        assert r["volume_sons"] == 25 and r["hymne_tag"] == "fete" and r["ha_webhook"] == {"regle": False, "fin": ""}
        assert c2.get("/api/polices").json()["hymne"]["fichier"] is True
        assert c2.get("/api/videos/generique").content == MP4
        assert any(x["nom"] == "hymne" and x["fichier"] for x in c2.get("/api/sons").json())
        assert c2.post(f"/api/configuration/import/{vu['jeton']}").status_code == 410       # une seule fois
        assert not list((tmp_path / "autre").glob(".import-*"))


def faux_zip(entrees: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for nom, contenu in entrees.items():
            z.writestr(nom, contenu)
    return b.getvalue()


@pytest.mark.parametrize("entrees, code", [
    ({"configuration.json": json.dumps({"appli": "douze-points", "reglages": {}}), "../evade.mp3": MP3}, 415),
    ({"configuration.json": json.dumps({"appli": "douze-points", "reglages": {}}), "sons/inconnu.mp3": MP3}, 415),
    ({"configuration.json": json.dumps({"appli": "douze-points", "reglages": {}}), "sons/hymne.mp3": b"pas un son"}, 415),
    ({"configuration.json": json.dumps({"appli": "carnet", "reglages": {}})}, 415),
    ({"autre.txt": "x"}, 415),
])
def test_130_import_refuse(client, entrees, code):
    connecter(client)
    assert client.post("/api/configuration/import", content=faux_zip(entrees)).status_code == code
    assert client.post("/api/configuration/import", content=b"pas un zip").status_code == 415
    assert not list(main.ETAT["cfg"].data.glob(".import-*"))


def test_130_import_reglage_faux_rien_d_applique(client):
    connecter(client)
    z = faux_zip({"configuration.json": json.dumps({"appli": "douze-points", "reglages": {"volume_sons": 25, "hymne_decalage_ms": 99999}})})
    vu = client.post("/api/configuration/import", content=z).json()
    assert client.post(f"/api/configuration/import/{vu['jeton']}").status_code == 400
    assert client.get("/api/reglages").json()["reglages"]["volume_sons"] == 70


def test_130_export_et_import_demandent_une_session(client):
    assert client.get("/api/configuration/export").status_code == 401
    assert client.post("/api/configuration/import", content=b"x").status_code == 401


# ---------------------------------------------------------------- photos « carte postale » et visages du film
import httpx  # noqa: E402

from app import carnet, immich  # noqa: E402
from tests.test_ouverture_121 import PERSONNES, avec_carnet, soiree_avec  # noqa: E402,F401


def test_130_cartes_postales_seul_d_abord(client, monkeypatch):
    """Les photos où la personne est seule d'abord, puis les plus petits groupes : toujours 4 s'il y en a 4."""
    tirage = [{"id": "groupe-5", "people": [{}] * 5}, {"id": "seul-1", "people": [{}]}, {"id": "groupe-2", "people": [{}] * 2},
              {"id": "seul-2", "people": [{}]}, {"id": "groupe-3", "people": [{}] * 3}, {"id": "sans-liste"}]

    def faux(req: httpx.Request) -> httpx.Response:
        corps = json.loads(req.content)
        assert corps["withPeople"] is True and corps["size"] == immich.TIRAGE
        return httpx.Response(200, json=tirage)

    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    c = dataclasses.replace(main.ETAT["cfg"], immich_url="http://immich.exemple", immich_cle="cle")
    assert immich.au_hasard(c, "p", "t", 4) == ["seul-1", "seul-2", "sans-liste", "groupe-2"]


def test_130_visages_des_presents_sur_le_film(avec_carnet, monkeypatch):
    c = avec_carnet
    liees = [dict(p, immich_id=f"personne-{p['carnet_id']}") for p in PERSONNES]
    monkeypatch.setattr(carnet, "appeler", lambda url, jeton: json.loads(json.dumps(liees)))
    carnet.oublier()
    poses = []

    def faux(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/assets" and req.method == "POST":
            return httpx.Response(201, json={"id": "film-1", "status": "created"})
        if req.url.path == "/api/albums" and req.method == "POST":
            return httpx.Response(201, json={"id": "album-1"})
        if req.url.path == "/api/tags" and req.method == "PUT":
            return httpx.Response(200, json=[{"id": "t", "value": json.loads(req.content)["tags"][0]}])
        if req.url.path == "/api/faces" and req.method == "GET":
            assert req.url.params["id"] == "film-1"
            return httpx.Response(200, json=[{"id": "f", "person": {"id": "personne-C-2"}}])     # déjà reconnue
        if req.url.path == "/api/faces" and req.method == "POST":
            poses.append(json.loads(req.content))
            return httpx.Response(201, json={})
        return httpx.Response(200, json=[] if "assets" in req.url.path else {})

    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], immich_url="http://immich.exemple", immich_cle="cle-de-test")
    sid = soiree_avec(c, carnet_ids=("C-1", "C-2", "C-3", "C-4"))
    gens = {g["prenom"]: g["id"] for g in c.get(f"/api/soirees/{sid}").json()["participants"]}
    with main.base(main.cfg().data) as cx:            # présents : Anouk et Basile arrivés, Capucine sur papier
        cx.execute("UPDATE participation SET arrive_le='2027-05-15T21:00:00+02:00' WHERE id IN (?, ?)", (gens["Anouk"], gens["Basile"]))
        cx.execute("UPDATE participation SET papier=1 WHERE id=?", (gens["Capucine"],))
    film, meta = main._fichiers_film(sid)
    film.parent.mkdir(parents=True, exist_ok=True)
    film.write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" * 500)
    meta.write_text(json.dumps({"empreinte": main._donnees_ouverture(sid)["empreinte"], "duree": 60, "reperes": {}}))
    monkeypatch.setattr(main, "_envoyer_photos_sans_erreur", lambda: None)
    assert "envoyé" in main._film_vers_album(sid)
    assert main.envoyer_photos()["erreur"] == ""
    # Dorian n'est pas venu ; Basile a déjà son visage : on pose Anouk et Capucine, dans des cases différentes
    assert sorted(p["personId"] for p in poses) == ["personne-C-1", "personne-C-3"]
    assert len({(p["x"], p["y"]) for p in poses}) == 2 and all(p["assetId"] == "film-1" for p in poses)
    main.envoyer_photos()
    assert len(poses) == 2                                 # une seule fois


def test_130_visages_sans_permission_le_film_part_quand_meme(avec_carnet, monkeypatch):
    c = avec_carnet
    monkeypatch.setattr(carnet, "appeler", lambda url, jeton: [dict(p, immich_id="personne-x") for p in PERSONNES])
    carnet.oublier()

    def faux(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/assets" and req.method == "POST":
            return httpx.Response(201, json={"id": "film-1", "status": "created"})
        if req.url.path == "/api/albums" and req.method == "POST":
            return httpx.Response(201, json={"id": "album-1"})
        if req.url.path == "/api/tags" and req.method == "PUT":
            return httpx.Response(200, json=[{"id": "t", "value": json.loads(req.content)["tags"][0]}])
        if req.url.path == "/api/faces":
            return httpx.Response(403, json={"message": "Missing required permission: face.read"})
        return httpx.Response(200, json=[] if "assets" in req.url.path else {})

    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], immich_url="http://immich.exemple", immich_cle="cle-de-test")
    sid = soiree_avec(c, carnet_ids=("C-1",))
    gens = c.get(f"/api/soirees/{sid}").json()["participants"]
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE participation SET papier=1 WHERE id=?", (gens[0]["id"],))
    film, meta = main._fichiers_film(sid)
    film.parent.mkdir(parents=True, exist_ok=True)
    film.write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" * 500)
    meta.write_text(json.dumps({"empreinte": main._donnees_ouverture(sid)["empreinte"], "duree": 60, "reperes": {}}))
    monkeypatch.setattr(main, "_envoyer_photos_sans_erreur", lambda: None)
    main._film_vers_album(sid)
    assert main.envoyer_photos()["erreur"] == ""
    with main.lecture(main.cfg().data) as cx:
        assert cx.execute("SELECT envoye_le FROM film_immich WHERE soiree_id=?", (sid,)).fetchone()[0]
        pass
    from tests.journal_aide import lignes
    j = next(x for x in lignes(c) if "Visages reconnus" in x["phrase"])
    assert "face.create" in json.dumps(j)


def test_1411_import_d_un_export_avec_des_sons_retires(client):
    """1.41.1 : un export d'avant porte encore la fanfare ou les points : ils sont sautés, le reste s'importe."""
    connecter(client)
    z = faux_zip({"configuration.json": json.dumps({"appli": "douze-points", "reglages": {"volume_sons": 25}}),
                  "sons/fanfare.mp3": MP3, "sons/point.wav": MP3})
    vu = client.post("/api/configuration/import", content=z)
    assert vu.status_code == 200 and vu.json()["fichiers"] == []
    r = client.post(f"/api/configuration/import/{vu.json()['jeton']}").json()
    assert r["reglages"] == ["volume_sons"] and r["fichiers"] == [] and r["erreurs"] == []
