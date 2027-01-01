"""1.75 : un son et un mode d'emploi par émission, chacun avec son calage ; « Tout le monde a voté » sur le téléphone de l'hôte ; la soirée
préremplie ; Eurovision Asia avec son classement. Personnes et artistes inventés."""
import json
import os

import pytest

from app import catalogue, main
from tests.conftest import Soiree, connecter
from tests.test_catalogue_173 import FauxGitHub, ecrire, github, ligne, soiree, video as cle_video  # noqa: F401
from tests.test_sons_111 import MP3

WEBM = b"\x1a\x45\xdf\xa3"


@pytest.fixture()
def sans_niveau(monkeypatch):
    monkeypatch.setattr(main.niveau, "disponible", lambda: False)


def emission(s, quoi):
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission=? WHERE id=?", (quoi, s.id))


def deposer(client, nom, suite=b"a"):
    r = client.put(f"/api/sons/{nom}", content=MP3 + suite * 40)
    assert r.status_code == 200, r.text


def ouverture(client, s):
    return client.get(f"/api/soirees/{s.id}/ouverture").json()


def test_les_trois_places_de_chaque_son(client, sans_niveau):
    connecter(client)
    sons = {x["nom"]: x for x in client.get("/api/sons").json()}
    for de in main.SONS_PAR_EMISSION:
        for e in main.EMISSIONS_A_PART:
            assert (sons[f"{de}_{e}"]["de"], sons[f"{de}_{e}"]["emission"]) == (de, e)
    assert "carte_demi1" not in sons and client.put("/api/sons/carte_demi1", content=MP3).status_code == 404
    for nom in (*main.SONS, *(f"mode_emploi{x}" for x in ("", "_demi1", "_demi2", "_finale"))):
        assert main.ECRAN_PERMIS["GET"].fullmatch(f"/api/sons/{nom}" if nom in main.SONS else f"/api/videos/{nom}"), nom
    deposer(client, "chant_demi2")
    assert "« On veut les notes ! », seconde demi-finale" in json.dumps(client.get("/api/journal").json(), ensure_ascii=False)
    assert ("sons/chant_demi2.mp3" in [n for n, _ in main._fichiers_config()])


def test_le_fichier_de_l_emission_sinon_le_repli(client, sans_niveau):
    s = Soiree(client, n=3)
    connecter(client)
    deposer(client, "hymne_demi1")
    emission(s, "demi1")
    o = ouverture(client, s)
    assert o["hymne"]["present"] and o["hymne_nom"] == "hymne_demi1"
    emission(s, "finale")
    assert ouverture(client, s)["hymne"]["present"] is False, "jamais celui d'une autre émission"
    deposer(client, "hymne", b"r")
    for e in ("demi2", "finale", "unique"):
        emission(s, e)
        assert ouverture(client, s)["hymne_nom"] == "hymne", e
    client.delete("/api/sons/hymne_demi1")
    emission(s, "demi1")
    assert ouverture(client, s)["hymne_nom"] == "hymne"


def test_l_hymne_manque_seulement_a_ses_emissions(client, sans_niveau, monkeypatch):
    import dataclasses
    connecter(client)
    monkeypatch.setitem(main.ETAT, "cfg", dataclasses.replace(main.cfg(), terre_en_choix=False))
    assert main._hymne_manquant()
    for e in ("demi1", "demi2"):
        deposer(client, f"hymne_{e}")
    assert main._hymne_manquant() and not main._hymne_manquant("demi1") and main._hymne_manquant("finale")
    deposer(client, "hymne_finale")
    assert not main._hymne_manquant() and main._hymne_manquant("unique")


def test_chaque_musique_a_son_calage(client, sans_niveau):
    s = Soiree(client, n=3)
    connecter(client)
    deposer(client, "devoilement", b"r")
    deposer(client, "devoilement_demi1")
    assert client.put("/api/reglages", json={"devoilement_reperes": {"public": 20000}}).status_code == 200
    assert main.reperes_devoilement("demi1")["public"] == 20000, "pas calée : le calage du repli"
    assert client.put("/api/reglages", json={"devoilement_reperes_demi1": {"public": 24000}}).status_code == 200
    assert main.reperes_devoilement("demi1")["public"] == 24000
    assert main.reperes_devoilement("finale")["public"] == main.reperes_devoilement("unique")["public"] == main.reperes_devoilement()["public"] == 20000
    # calée comme l'appli : gardée, sinon elle reprendrait le calage du repli
    client.put("/api/reglages", json={"devoilement_reperes_demi1": dict(main.REPERES_DEVOILEMENT)})
    assert main.reperes_devoilement("demi1") == main.REPERES_DEVOILEMENT
    client.put("/api/reglages", json={"devoilement_reperes_demi1": ""})
    assert main.reperes_devoilement("demi1")["public"] == 20000
    assert client.put("/api/reglages", json={"devoilement_reperes_demi1": {"public": 1}}).status_code == 400
    # le dévoilement de cette soirée suit ce calage, jusqu'à la durée de chaque pas
    client.put("/api/reglages", json={"devoilement_reperes_demi1": {"jury": 12000, "public": 26000}})
    emission(s, "demi1")
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    d = client.get(f"/api/soirees/{s.id}/devoilement").json()
    assert d["emission"] == "demi1" and d["bords"]["reperes"]["jury"] == 12000 and d["bords"]["debuts"][1] == 12.0
    assert d["auto"]["duree"] == 12000
    # le fichier retiré : le repli et son calage
    client.delete("/api/sons/devoilement_demi1")
    assert main.reperes_devoilement("demi1")["public"] == 20000


def test_le_decalage_ne_touche_pas_un_hymne_cale_pour_lui_meme(client, sans_niveau):
    s = Soiree(client, n=3)
    connecter(client)
    deposer(client, "hymne", b"r")
    deposer(client, "hymne_finale")
    client.put("/api/reglages", json={"hymne_decalage_ms": 300, "hymne_reperes": {"titre": 4000}})
    emission(s, "finale")
    h = ouverture(client, s)["hymne"]
    assert (h["decalage_ms"], h["reperes"]) == (300, {"titre": 4000})
    client.put("/api/reglages", json={"hymne_reperes_finale": {"titre": 5000}})
    h = ouverture(client, s)["hymne"]
    assert (h["decalage_ms"], h["reperes"]) == (0, {"titre": 5000})


def test_changer_un_hymne_ne_refait_que_ses_films(client, sans_niveau):
    a, b = Soiree(client, n=3), Soiree(client, n=3)
    connecter(client)
    deposer(client, "hymne", b"r")
    emission(a, "demi1")
    emission(b, "finale")
    avant = ouverture(client, a)["empreinte"], ouverture(client, b)["empreinte"]
    deposer(client, "hymne_demi1")
    f = main._fichier_son("hymne_demi1")
    os.utime(f, (f.stat().st_atime, f.stat().st_mtime + 5))
    apres = ouverture(client, a)["empreinte"], ouverture(client, b)["empreinte"]
    assert apres[0] != avant[0] and apres[1] == avant[1]


def test_la_video_de_l_album_prend_la_musique_de_sa_soiree(client, sans_niveau, monkeypatch):
    s = Soiree(client, n=3)
    connecter(client)
    deposer(client, "devoilement", b"r")
    deposer(client, "devoilement_demi2")
    vu = []
    monkeypatch.setattr(main.montage, "sonoriser", lambda video, musique, sortie, piste: vu.append(musique.name))
    f = main._fichiers_video(s.id)[0]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(WEBM)
    for e in ("demi2", "finale"):
        emission(s, e)
        main._video_sonorisee(s.id)
    assert vu == ["devoilement_demi2.mp3", "devoilement.mp3"]


def test_un_mode_d_emploi_par_emission(client, monkeypatch):
    s = Soiree(client, n=3)
    connecter(client)
    monkeypatch.setattr(main.montage, "decrire", lambda f: {"duree": 40.0 if "demi1" in f.name else 30.0})
    client.put("/api/videos/mode_emploi_demi1", content=WEBM + b"1" * 40)
    emission(s, "finale")
    assert main._chanson(s.id) is None, "jamais celui d'une autre émission"
    client.put("/api/videos/mode_emploi", content=WEBM + b"r" * 40)
    vu = {}
    for e in ("demi1", "demi2", "finale", "unique"):
        emission(s, e)
        c = main._chanson(s.id)
        vu[e] = (c["nom"], c["duree"])
    assert vu == {"demi1": ("mode_emploi_demi1", 40.0), **{e: ("mode_emploi", 30.0) for e in ("demi2", "finale", "unique")}}


def test_tout_le_monde_a_vote_une_seule_fois(client, monkeypatch):
    dits = []
    monkeypatch.setattr(main, "_maison_dire", lambda quoi, **k: dits.append((quoi, k)) or True)
    s = Soiree(client, n=3)
    s.tout_le_monde()
    assert len(dits) == 1 and dits[0][0] == "rappel" and dits[0][1]["titre"] == "Tout le monde a voté"
    # quelqu'un reprend ses notes et les renvoie : pas de seconde notification
    prenom = next(iter(s.tel))
    assert client.post(s.url("modifier"), headers=s.tel[prenom]).status_code == 200
    assert client.post(s.url("envoyer"), headers=s.tel[prenom]).status_code == 200
    assert len(dits) == 1


def test_pas_de_notification_pour_une_soiree_test(client, monkeypatch):
    dits = []
    monkeypatch.setattr(main, "_maison_dire", lambda quoi, **k: dits.append(quoi) or True)
    s = Soiree(client, n=3)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET test=1 WHERE id=?", (s.id,))
    s.tout_le_monde()
    assert dits == []


COL = ["year", "status", "host_country_id", "host_city", "sf1_date", "sf2_date", "final_date"]


def test_la_soiree_preremplie(client, github):
    connecter(client)
    lignes = [{"year": a, "status": "held", "host_country_id": "se", "host_city": "Malmö", "final_date": f"{a}-05-10"} for a in range(1956, 2026) if a != 2020]
    lignes += [{"year": 2020, "status": "cancelled", "host_country_id": "nl", "host_city": "Rotterdam"},
               {"year": 2026, "status": "held", "host_country_id": "at", "host_city": "Vienna", "sf1_date": "2026-05-12", "sf2_date": "x", "final_date": "2026-05-16"}]
    github.fichiers["contestInfo.csv"] = ecrire(lignes, COL)
    lire = lambda a, c="Eurovision": client.get(f"/api/editions/{a}", params={"concours": c}).json()  # noqa: E731
    assert lire(2026) == {"ville": "Vienne", "pays_hote": "AT", "dates": {"demi1": "2026-05-12", "finale": "2026-05-16"}}
    assert lire(2020)["ville"] == "" and lire(1900)["dates"] == {}
    assert lire(2026, "Eurovision Asia") == {"ville": "Bangkok", "pays_hote": "TH", "dates": {"finale": "2026-11-14"}}          # 1.81
    assert lire(2027)["pays_hote"] == main.HOTES.get(2027, "")


def test_asie_complete_avec_son_classement(client, github):
    connecter(client)
    codes = ("TH", "BT", "KR")
    github.fichiers["asia.csv"] = ecrire([{**ligne(2026, c, 0, passe=False), "song": f"Air {c}"} for c in codes])
    github.fichiers["esca.json"] = json.dumps({"2026": {c: {"GF": str(n)} for n, c in enumerate(codes, 1)}}).encode()
    i = soiree(client, 2026, "unique", "Eurovision Asia")
    r = client.get(f"/api/soirees/{i}/catalogue").json()
    assert (r["etat"], r["nombre"], r["votes"], r["sans_passage"]) == ("liste", 3, 3, True)
    assert client.post(f"/api/soirees/{i}/catalogue").status_code == 200
    chansons = client.get(f"/api/soirees/{i}").json()["chansons"]
    assert [c["pays"] for c in chansons] == [catalogue.NOMS[c] for c in ("BT", "KR", "TH")]
    assert chansons[0]["lien_youtube"].endswith(cle_video(2026, "BT"))
    v = client.get(f"/api/soirees/{i}/officiel/catalogue").json()
    assert v["source"] == "esc-json" and sorted(x["rang"] for x in v["votes"].values()) == [1, 2, 3]
    # un classement à trous (concours en cours) : pas de liste
    github.fichiers["esca.json"] = json.dumps({"2026": {"TH": {"GF": "1"}}}).encode()
    main._catalogue()._relire("asie_rangs", True)
    assert client.get(f"/api/soirees/{i}/catalogue").json()["etat"] == "sans_ordre"
