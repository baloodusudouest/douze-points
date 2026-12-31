"""1.21 : l'ouverture « tout le monde est là » (serveur) : lieux lus dans carnet ≥ 3.9 (jamais l'adresse écrite),
regroupement par adresse, séquence lancée une seule fois par soirée, étapes et sauts de la télécommande, vidéo du
générique (dépôt en flux, plages d'octets), essai. Personnes, lieux et fichiers inventés ; aucun réseau."""
from __future__ import annotations

import dataclasses
import json

import pytest

from app import carnet, main
from tests.conftest import connecter

# lieux inventés (aucune adresse réelle) ; deux personnes au même point = même adresse
LIEU_A = {"lat": 48.11111, "lon": -1.66666, "precision": "maison"}
LIEU_B = {"lat": 43.22222, "lon": 5.33333, "precision": "ville"}
CHEZ_MOI = {"lat": 44.5, "lon": 0.5, "precision": "maison"}
PERSONNES = [
    {"carnet_id": "C-1", "prenom": "Anouk", "nom": "Anouk ESSAI", "lieu": LIEU_A},
    {"carnet_id": "C-2", "prenom": "Basile", "nom": "Basile ESSAI", "lieu": LIEU_A},
    {"carnet_id": "C-3", "prenom": "Capucine", "nom": "Capucine ESSAI", "lieu": LIEU_B},
    {"carnet_id": "C-4", "prenom": "Dorian", "nom": "Dorian ESSAI", "lieu": None},
    {"carnet_id": "C-5", "prenom": "Edmée", "nom": "Edmée ESSAI", "lieu": {"lat": 999, "lon": 0}},      # point faux
    {"carnet_id": "C-9", "prenom": "", "nom": "Moi", "lieu": CHEZ_MOI, "moi": True},                    # « Ma fiche »
]
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200 + b"video-mp4-inventee" * 50
WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 200 + b"video-webm-inventee" * 50


@pytest.fixture()
def avec_carnet(client, monkeypatch):
    monkeypatch.setattr(carnet, "appeler", lambda url, jeton: json.loads(json.dumps(PERSONNES)))
    carnet.oublier()
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], carnet_url="http://carnet.exemple", carnet_jeton="jeton-de-test")
    yield client
    carnet.oublier()


def soiree_avec(client, carnet_ids=("C-1", "C-2", "C-3", "C-4", "C-5"), prenoms=("Zélie",), pays=("Suède", "Italie", "France", "Suède", "Pays inventé")):
    connecter(client)
    sid = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": "Essai"}).json()["id"]
    texte = "\n".join(f"{p}\tArtiste {i}\tTitre {i}" for i, p in enumerate(pays))
    client.put(f"/api/soirees/{sid}/chansons", json={"texte": texte})
    ids = [client.post("/api/invites", json={"carnet_id": c}).json()["id"] for c in carnet_ids]
    ids += [client.post("/api/invites", json={"prenom": p}).json()["id"] for p in prenoms]
    client.put(f"/api/soirees/{sid}/attendus", json={"invites": ids})
    assert client.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
    return sid


def test_carnet_lit_lieu_et_moi_sans_les_garder_dans_la_base(avec_carnet):
    p = {x["carnet_id"]: x for x in carnet.personnes(main.cfg())}
    assert p["C-1"]["lieu"] == LIEU_A and p["C-4"]["lieu"] is None
    assert p["C-5"]["lieu"] is None                                   # latitude hors bornes : refusée
    assert "C-9" not in p                                             # sans prénom : pas un invité possible
    assert carnet.moi(main.cfg()) == {"carnet_id": "C-9", "lieu": CHEZ_MOI}
    assert carnet._lieu({"lat": "44.1", "lon": "0.6", "precision": "toit"}) == {"lat": 44.1, "lon": 0.6, "precision": "ville"}
    assert carnet._lieu("n'importe") is None and carnet._lieu({"lat": None, "lon": 1}) is None
    # la recherche de la régie ne montre pas le lieu
    r = avec_carnet.get("/api/carnet/personnes", params={"q": "anouk"})
    connecter(avec_carnet)
    r = avec_carnet.get("/api/carnet/personnes", params={"q": "anouk"}).json()
    assert r["personnes"] and all("lieu" not in x for x in r["personnes"])


def test_donnees_regroupement_ordre_couleurs_et_aucune_fuite(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    r = c.get(f"/api/soirees/{sid}/ouverture")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    d = r.json()
    par_prenom = {g["prenom"]: g for g in d["invites"]}
    assert d["chez_moi"] == CHEZ_MOI and d["notre_pays"] == "FR"
    # Anouk et Basile : même adresse → un seul groupe ; le plus loin de chez moi en premier (Rennes inventé < Marseille ?)
    groupes = [[next(g["prenom"] for g in d["invites"] if g["id"] == i) for i in gr["invites"]] for gr in d["groupes"]]
    assert sorted(map(sorted, groupes)) == [["Anouk", "Basile"], ["Capucine"]]
    distances = [main._distance_km(gr["lieu"], CHEZ_MOI) for gr in d["groupes"]]
    assert distances == sorted(distances, reverse=True)
    # sans lieu : fiche sans adresse, point faux, invité tapé à la main
    sans = {next(g["prenom"] for g in d["invites"] if g["id"] == i) for i in d["sans_lieu"]}
    assert sans == {"Dorian", "Edmée", "Zélie"}
    assert par_prenom["Zélie"]["lieu"] is None
    # un faisceau par pays (sans doublon, pays inconnu écarté), aux couleurs de drapeaux.json
    assert [p["code"] for p in d["pays"]] == ["SE", "IT", "FR"]
    assert d["pays"][0]["couleurs"] == main.lumieres.drapeau("SE")["couleurs"]
    assert d["generique"] == {"present": False, "version": 0, "nom": "generique"} and d["son_carte"] is False
    assert d["tuiles"].startswith("https://")
    # aucun point ailleurs : santé, page de la soirée, porte des invités
    for texte in (c.get("/health").text, c.get(f"/api/soirees/{sid}").text,
                  c.get(f"/invite/{c.get(f'/api/soirees/{sid}').json()['jeton_invite']}/api/etat").text):
        assert "48.11111" not in texte and "44.5" not in texte
    # sans session : refusé
    c.post("/api/deconnexion")
    c.cookies.clear()
    assert c.get(f"/api/soirees/{sid}/ouverture").status_code == 401


def test_un_invite_chez_moi_est_pose_a_l_arrivee(client):
    gens = [{"id": 1, "lieu": dict(CHEZ_MOI)}, {"id": 2, "lieu": dict(LIEU_B)}, {"id": 3, "lieu": None}]
    groupes, sans = main.grouper_lieux(gens, CHEZ_MOI)
    assert [g["invites"] for g in groupes] == [[2]] and sans == [1, 3]
    groupes, sans = main.grouper_lieux(gens, None)                    # pas de « Ma fiche » : rien n'est trié
    assert len(groupes) == 2 and sans == [3]
    # un groupe mélangé « ville » + « maison » au même point garde le zoom de la maison
    groupes, _ = main.grouper_lieux([{"id": 1, "lieu": {**LIEU_B}}, {"id": 2, "lieu": {**LIEU_B, "precision": "maison"}}], None)
    assert groupes[0]["lieu"]["precision"] == "maison"


def test_carnet_eteint_l_ouverture_se_joue_sans_lieu(client, monkeypatch):
    def panne(url, jeton):
        raise main.httpx.ConnectError("carnet éteint")
    monkeypatch.setattr(carnet, "appeler", lambda url, jeton: json.loads(json.dumps(PERSONNES)))
    carnet.oublier()
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], carnet_url="http://carnet.exemple", carnet_jeton="j")
    sid = soiree_avec(client)
    carnet.oublier()
    monkeypatch.setattr(carnet, "appeler", panne)
    d = client.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["groupes"] == [] and len(d["sans_lieu"]) == 6 and d["chez_moi"] is None
    carnet.oublier()


def test_lancee_une_seule_fois_puis_rejouee(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    r1 = c.post(f"/api/soirees/{sid}/ouverture/lancer", json={}).json()
    assert r1["lancer"] is True and r1["version"] == 1
    assert c.get(f"/api/soirees/{sid}").json()["ouverture_le"]
    # deuxième écran (ou invité parti puis revenu) : pas relancée
    assert c.post(f"/api/soirees/{sid}/ouverture/lancer", json={}).json() == {"lancer": False, "version": 1}
    # l'écran qui la joue annonce ses étapes ; une version périmée est ignorée
    assert c.post(f"/api/soirees/{sid}/ouverture/etape", json={"version": 1, "etape": "carte"}).json()["etape"] == "carte"
    assert c.post(f"/api/soirees/{sid}/ouverture/etape", json={"version": 0, "etape": "douze"}).json()["etape"] == "carte"
    assert c.post(f"/api/soirees/{sid}/ouverture/etape", json={"version": 1, "etape": "danse"}).status_code == 422
    # « redémarrer » : rejouée, nouvelle version
    r2 = c.post(f"/api/soirees/{sid}/ouverture/lancer", json={"rejouer": True}).json()
    assert r2 == {"lancer": True, "version": 2}
    assert c.get(f"/api/soirees/{sid}/ouverture").json()["etat"] == {"version": 2, "etape": "generique", "saut": 0, "geste": ""}
    from tests.journal_aide import lignes
    journal = lignes(c)
    assert journal and all("Anouk" not in json.dumps(x) for x in journal)


def test_jamais_apres_le_devoilement(avec_carnet):
    from tests.conftest import Soiree
    s = Soiree(avec_carnet, n=3)
    s.tout_le_monde()
    assert avec_carnet.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert avec_carnet.post(f"/api/soirees/{s.id}/ouverture/lancer", json={"rejouer": True}).json()["lancer"] is False


def test_telecommande_saute_et_rejoue(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    # rien en cours : 409
    assert c.post("/api/tele", json={"action": "ouverture", "soiree_id": sid, "geste": "etape"}).status_code == 409
    assert c.post("/api/tele", json={"action": "ouverture", "soiree_id": sid, "geste": "danse"}).status_code == 422
    c.post("/api/tele", json={"action": "afficher", "soiree_id": sid, "ecran": "accueil"})
    # « Jouer l'ouverture maintenant » : nouvelle version à l'étape « generique », lue par l'écran télé
    e = c.post("/api/tele", json={"action": "ouverture", "soiree_id": sid, "geste": "rejouer"}).json()
    assert e["ouverture"]["etape"] == "generique" and e["ouverture"]["version"] == 1
    e = c.post("/api/tele", json={"action": "ouverture", "soiree_id": sid, "geste": "etape"}).json()
    assert e["ouverture"]["saut"] == 1 and e["ouverture"]["geste"] == "etape"
    e = c.post("/api/tele", json={"action": "ouverture", "soiree_id": sid, "geste": "tout"}).json()
    assert e["ouverture"]["saut"] == 2 and e["ouverture"]["geste"] == "tout"
    assert c.get("/api/tele").json()["ouverture"]["saut"] == 2
    c.post(f"/api/soirees/{sid}/ouverture/etape", json={"version": 1, "etape": "fini"})
    assert c.post("/api/tele", json={"action": "ouverture", "soiree_id": sid, "geste": "tout"}).status_code == 409


def test_essai_invente_et_essai_d_une_soiree(avec_carnet):
    c = avec_carnet
    connecter(c)
    d = c.get("/api/ouverture/essai").json()
    assert d["essai"] is True and d["soiree_id"] == 0 and len(d["invites"]) == len(main.ESSAI_INVITES)
    assert any(len(gr["invites"]) == 2 for gr in d["groupes"])          # deux invités inventés à la même adresse
    assert d["sans_lieu"] and d["pays"]
    sid = soiree_avec(c)
    d = c.get(f"/api/ouverture/essai?soiree_id={sid}").json()
    assert d["essai"] is True and d["chez_moi"] == CHEZ_MOI and len(d["groupes"]) == 2
    assert c.get(f"/api/soirees/{sid}").json()["ouverture_le"] is None    # l'essai n'écrit rien


def test_video_du_generique(client, tmp_path):
    connecter(client)
    assert client.get("/api/videos").json() == [{"nom": n, "fichier": False, "taille": 0, "format": "", "version": 0} for n in main.VIDEOS]
    assert client.get("/api/videos/generique").status_code == 404
    assert client.put("/api/videos/autre", content=MP4).status_code == 404
    r = client.put("/api/videos/generique", content=b"pas une video du tout", headers={"Content-Type": "video/mp4"})
    assert r.status_code == 415
    assert client.put("/api/videos/generique", content=b"court").status_code == 415
    r = client.put("/api/videos/generique", content=MP4, headers={"Content-Type": "video/mp4"})
    assert r.status_code == 200 and r.json()["format"] == "mp4" and r.json()["taille"] == len(MP4)
    v = client.get("/api/videos/generique")
    assert v.status_code == 200 and v.content == MP4 and v.headers["content-type"] == "video/mp4"
    assert v.headers.get("accept-ranges") == "bytes"
    partie = client.get("/api/videos/generique", headers={"Range": "bytes=4-11"})
    assert partie.status_code == 206 and partie.content == b"ftypmp42"
    # remplacée par une webm : une seule vidéo
    assert client.put("/api/videos/generique", content=WEBM).json()["format"] == "webm"
    dossier = tmp_path / "videos"
    assert sorted(p.name for p in dossier.iterdir()) == ["generique.webm"]          # aucun fichier temporaire laissé
    d = next(v for v in client.get("/api/videos").json() if v["nom"] == "generique")
    assert d["fichier"] and d["format"] == "webm" and d["version"] > 0
    assert client.delete("/api/videos/generique").json()["fichier"] is False
    assert not any(dossier.iterdir())


def test_video_trop_lourde(client, tmp_path, monkeypatch):
    connecter(client)
    monkeypatch.setattr(main, "VIDEO_MAX", 300)
    r = client.put("/api/videos/generique", content=MP4)          # annoncée trop lourde
    assert r.status_code == 413

    def morceaux():                                               # sans longueur annoncée : arrêtée au fil de l'envoi
        for i in range(0, len(MP4), 64):
            yield MP4[i:i + 64]
    r = client.put("/api/videos/generique", content=morceaux())
    assert r.status_code == 413
    assert not (tmp_path / "videos").exists() or not any((tmp_path / "videos").iterdir())


def test_son_carte_dans_la_liste(client):
    connecter(client)
    assert "carte" in [s["nom"] for s in client.get("/api/sons").json()]
