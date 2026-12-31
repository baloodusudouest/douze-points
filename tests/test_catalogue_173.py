"""1.73 : les éditions de l'Eurovision lues sur GitHub (faux GitHub, artistes inventés) : import, liens, vrais votes, pannes."""
import csv
import io
import json

import pytest

from app import catalogue, main
from tests.conftest import connecter

COLONNES = ["id", "year", "to_country_id", "to_country", "performer", "song", "place_contest", "sf_num", "running_final", "running_sf", "place_final",
            "points_final", "place_sf", "points_sf", "points_tele_final", "points_jury_final", "points_tele_sf", "points_jury_sf", "composers",
            "lyricists", "youtube_url"]
CODES = [c for c in catalogue.NOMS if c not in ("YU", "CS", "BD", "BT", "KH", "KR", "LA", "MN", "MY", "NP", "PH", "TH", "VN", "KZ")]
YT = "https://www.youtube.com/watch?v="


def video(annee, code):
    return f"{annee}_{code}_xyz"[:11].ljust(11, "0")


def ligne(annee, code, i, passe=True, demi=""):
    p = i + 1
    return {"id": f"{annee}{code}", "year": annee, "to_country_id": code.lower(), "to_country": code, "performer": f"Artiste {code}", "song": f"Chanson; de {code}",
            "youtube_url": video(annee, code), **({"sf_num": demi, "running_final": p, "place_final": 27 - p, "points_jury_final": 200 - p,
                                                  "points_tele_final": 100 - p} if passe else {})}


def ecrire(lignes, colonnes=COLONNES):
    f = io.StringIO()
    w = csv.DictWriter(f, colonnes, extrasaction="ignore")
    w.writeheader()
    w.writerows(lignes)
    return f.getvalue().encode()


class FauxGitHub:
    def __init__(self):
        self.demandes, self.panne, self.json = [], False, {}
        vieilles = [ligne(1960 + n // 26, CODES[n % 26], n % 26) for n in range(26 * 60)]                # 1960 à 2019
        self.fichiers = {
            "main.csv": ecrire(vieilles),
            "mainCurrent.csv": ecrire([ligne(2027, c, i, passe=False) for i, c in enumerate(CODES[:35])]),
            "asia.csv": ecrire([{**ligne(2026, c, 0, passe=False), "song": "Air"} for c in ("BT", "KR")]),
            "contestInfo.csv": ecrire([{"year": a, "status": "held", "host_country_id": "at"} for a in range(1956, 2028)], ["year", "status", "host_country_id"]),
            "eurovision_with_uris.csv": ecrire([{"Year": 2019 - n // 26, "Song": f"Chanson; de {CODES[n % 26]}", "uri": "A" * 20 + f"{n % 26:02d}" if n < 26 else ""}
                                                for n in range(1300)], ["Year", "Song", "uri"]),
        }

    def __call__(self, adresse):
        assert adresse.startswith(("https://raw.githubusercontent.com/", "https://api.github.com/"))
        self.demandes.append(adresse)
        if self.panne:
            raise OSError("coupé")
        nom = adresse.rsplit("/", 1)[1]
        if nom in self.fichiers:
            return self.fichiers[nom]
        for fin, objet in self.json.items():
            if adresse.endswith(fin):
                return json.dumps(objet).encode()
        raise ValueError("404")


@pytest.fixture()
def github(monkeypatch):
    g = FauxGitHub()
    monkeypatch.setattr(main, "_lire_github", g)
    monkeypatch.setattr(main, "_en_fond", lambda f: f())
    monkeypatch.setattr(main, "_lire_oembed", lambda _: (200, {"title": "ESC, une vidéo", "author_name": "Chaîne"}))       # titre qui ne dit rien
    return g


def soiree(client, annee, emission="finale", concours="Eurovision"):
    return client.post("/api/soirees", json={"concours": concours, "annee": annee, "emission": emission, "ville": "Essai"}).json()["id"]


def test_importer_une_finale_passee(client, github):
    connecter(client)
    i = soiree(client, 2019)
    vu = client.get(f"/api/soirees/{i}/catalogue").json()
    assert (vu["etat"], vu["nombre"], vu["youtube"], vu["spotify"], vu["votes"], vu["panne"]) == ("liste", 26, 26, 26, 26, False)
    r = client.post(f"/api/soirees/{i}/catalogue")
    assert r.status_code == 200
    c = client.get(f"/api/soirees/{i}").json()["chansons"]
    assert [x["ordre"] for x in c] == list(range(1, 27)) and c[0]["code_pays"] == CODES[0] and c[0]["pays"] == catalogue.NOMS[CODES[0]]
    assert (c[0]["titre"], c[0]["officiel_jury"], c[0]["officiel_public"], c[0]["officiel_rang"]) == (f"Chanson; de {CODES[0]}", 199, 99, 26)
    assert c[0]["lien_youtube"] == YT + video(2019, CODES[0]) and c[0]["lien_spotify"].startswith("https://open.spotify.com/track/")
    par = {x["code_pays"]: x["statut"] for x in c}
    assert par["AT"] == "hote" and par["DE"] == "big5" and par["AL"] == ""
    n = len(github.demandes)                                                     # tout est frais : rien n'est redemandé
    client.get(f"/api/soirees/{i}/catalogue")
    assert len(github.demandes) == n == len(catalogue.FICHIERS)


def test_avant_2016_pas_de_jury_ni_de_public(client, github):
    connecter(client)
    i = soiree(client, 2000)
    client.post(f"/api/soirees/{i}/catalogue")
    c = client.get(f"/api/soirees/{i}").json()["chansons"][0]
    assert c["officiel_jury"] is None and c["officiel_public"] is None and c["officiel_rang"] == 26 and c["statut"] == ""


def test_avant_le_concours_les_liens_suivent_le_collage(client, github):
    connecter(client)
    i = soiree(client, 2027)
    vu = client.get(f"/api/soirees/{i}/catalogue").json()
    assert vu["etat"] == "sans_ordre" and vu["nombre"] == 35 and vu["votes"] == 0
    assert client.post(f"/api/soirees/{i}/catalogue").status_code == 409
    a, b, c = CODES[:3]
    mien = "https://youtu.be/dQw4w9WgXcQ"
    client.put(f"/api/soirees/{i}/chansons", json={"texte": f"{catalogue.NOMS[b]};Artiste {b};Chanson de {b}\n{catalogue.NOMS[a]};;\n{catalogue.NOMS[c]};Une autre;Rien à voir"})
    x = client.get(f"/api/soirees/{i}").json()["chansons"]
    assert [y["lien_youtube"] for y in x] == [YT + video(2027, b), YT + video(2027, a), None]          # autre chanson que celle du catalogue : pas de lien
    # un lien déjà là n'est pas remplacé (le titre de la vidéo est le bon)
    main._lire_oembed = lambda _: (200, {"title": f"Chanson de {b}"})
    client.put(f"/api/soirees/{i}/chansons", json={"texte": f"{catalogue.NOMS[b]};Artiste {b};Chanson de {b};;;;;{mien}"})
    assert client.get(f"/api/soirees/{i}").json()["chansons"][0]["lien_youtube"] == mien


def test_une_video_disparue_n_est_pas_posee(client, github, monkeypatch):
    connecter(client)
    monkeypatch.setattr(main, "_lire_oembed", lambda a: (404, None))
    i = soiree(client, 2019)
    client.post(f"/api/soirees/{i}/catalogue")
    assert all(c["lien_youtube"] is None for c in client.get(f"/api/soirees/{i}").json()["chansons"])
    monkeypatch.setattr(main, "_lire_oembed", lambda a: (401, None))              # incrustation refusée : la vidéo existe
    assert client.post(f"/api/soirees/{i}/catalogue/liens").json()["trouves"] == 52


def test_github_en_panne_ou_fichier_abime(client, github):
    connecter(client)
    i = soiree(client, 2019)
    github.panne = True
    vu = client.get(f"/api/soirees/{i}/catalogue").json()
    assert vu["etat"] == "absent" and vu["panne"] is True
    n = len(github.demandes)
    client.get(f"/api/soirees/{i}/catalogue")
    assert len(github.demandes) == n                                             # pas de nouvel essai avant cinq minutes
    assert client.put(f"/api/soirees/{i}/chansons", json={"texte": "France;A;B"}).status_code == 200       # le collage marche toujours
    github.panne = False
    c = main._catalogue()
    c.rafraichir(force=True)
    assert client.get(f"/api/soirees/{i}/catalogue").json()["etat"] == "liste"
    bons = dict(github.fichiers)
    for abime in (b"", b"<html>erreur</html>", b"\xff\xfe\x00", bons["main.csv"][:5000]):
        github.fichiers["main.csv"] = abime
        c.rafraichir(force=True)
        assert "historique" in c.echecs and len(c.liste("Eurovision", 2019, "finale")) == 26        # la copie d'avant sert


def test_vrais_votes_proposes_jamais_ecrits(client, github):
    connecter(client)
    i = soiree(client, 2019)
    client.put(f"/api/soirees/{i}/chansons", json={"texte": f"{catalogue.NOMS[CODES[1]]};x;y\nAtlantide;x;y"})
    c = client.get(f"/api/soirees/{i}").json()["chansons"]
    r = client.get(f"/api/soirees/{i}/officiel/catalogue").json()
    assert r["total"] == 2 and r["votes"] == {str(c[0]["id"]): {"jury": 198, "public": 98, "rang": 25, "qualifie": True}}
    assert client.get(f"/api/soirees/{i}").json()["chansons"][0]["officiel_jury"] is None


def test_votes_recents_par_l_autre_depot(client, github):
    connecter(client)
    a, b = CODES[:2]
    f = soiree(client, 2027)
    client.put(f"/api/soirees/{f}/chansons", json={"texte": f"{catalogue.NOMS[a]};x;y\n{catalogue.NOMS[b]};x;y"})
    assert client.get(f"/api/soirees/{f}/officiel/catalogue").json()["votes"] == {}                # pas encore publiés
    points = lambda j, p: [{"name": "total", "points": j + p}, {"name": "public", "points": p}, {"name": "jury", "points": j}]          # noqa: E731
    github.json = {"2027/contestants": [{"name": f"0_{a.lower()}"}, {"name": f"1_{b.lower()}"}, {"name": "lisezmoi"}],
                   "rounds/final.json": {"performances": [{"contestantId": 0, "place": 2, "scores": points(10, 5)}]},
                   "rounds/semifinal1.json": {"performances": [{"contestantId": 0, "place": 1, "scores": [{"name": "total", "points": 90}]},
                                                               {"contestantId": 1, "place": 12, "scores": [{"name": "total", "points": 3}]}]}}
    main._catalogue()._votes.clear()
    ca, cb = [str(c["id"]) for c in client.get(f"/api/soirees/{f}").json()["chansons"]]
    assert client.get(f"/api/soirees/{f}/officiel/catalogue").json()["votes"] == {ca: {"rang": 2, "jury": 10, "public": 5}}
    d = soiree(client, 2027, "demi1")
    client.put(f"/api/soirees/{d}/chansons", json={"texte": f"{catalogue.NOMS[a]};x;y\n{catalogue.NOMS[b]};x;y"})
    v = list(client.get(f"/api/soirees/{d}/officiel/catalogue").json()["votes"].values())
    assert [(x["public"], x["jury"], x["qualifie"]) for x in v] == [(90, None, True), (3, None, False)]


def test_concours_hors_catalogue_et_asie(client, github):
    connecter(client)
    client.post("/api/concours", json={"nom": "Intervision"})
    i = soiree(client, 2025, "unique", "Intervision")
    assert client.get(f"/api/soirees/{i}/catalogue").json()["etat"] == "hors" and github.demandes == []
    asie = soiree(client, 2026, "finale", "Eurovision Asia")
    assert client.get(f"/api/soirees/{asie}/catalogue").json()["etat"] == "sans_ordre"
    client.put(f"/api/soirees/{asie}/chansons", json={"texte": "Bhoutan;;Air"})
    assert client.get(f"/api/soirees/{asie}").json()["chansons"][0]["lien_youtube"] == YT + video(2026, "BT")


def test_soiree_ouverte_la_liste_ne_bouge_plus(client, github):
    from tests.conftest import Soiree
    s = Soiree(client, n=12)
    assert client.post(f"/api/soirees/{s.id}/catalogue").status_code == 409


def test_une_liste_a_trous_n_est_pas_proposee(tmp_path):
    g = FauxGitHub()
    c = catalogue.Catalogue(tmp_path, g)
    demi = [{**ligne(2027, k, n, passe=False), "sf_num": "1", "running_sf": n + 1} for n, k in enumerate(CODES[:15])]
    for lignes, n in ((demi, 15), (demi[:9], 0), (demi[:14] + [{**demi[14], "running_sf": 3}], 0), (demi[:3] + demi[8:], 0)):
        g.fichiers["mainCurrent.csv"] = ecrire(lignes)
        c.rafraichir(force=True)
        assert len(c.liste("Eurovision", 2027, "demi1")) == n and c.liste("Eurovision", 2027, "demi2") == []


def test_un_pays_disqualifie_ne_concourt_pas(tmp_path):
    g = FauxGitHub()
    lignes = [ligne(2027, k, n) for n, k in enumerate(CODES[:26])]
    lignes[4].update(place_final="", points_jury_final="", points_tele_final="")
    g.fichiers["mainCurrent.csv"] = ecrire(lignes)
    c = catalogue.Catalogue(tmp_path, g)
    c.rafraichir()
    assert [x["code"] for x in c.liste("Eurovision", 2027, "finale")] == CODES[:4] + CODES[5:26]


def test_acces_reserve_a_la_regie(client):
    assert client.get("/api/soirees/1/catalogue").status_code == 401 and client.post("/api/soirees/1/catalogue").status_code == 401


def test_fiche_connexion(client, github):
    connecter(client)
    r = client.post("/api/maison/services/catalogue-eurovision/verifier").json()
    assert r["etat"] == "repond" and "1960 à 2027" in r["detail"], r
