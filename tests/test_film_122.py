"""1.22 : le film de l'ouverture, tourné sur le PC avant la soirée (serveur) : empreinte des données, dépôt en flux
(WebM seulement, 400 Mo au plus), lecture par plages d'octets, « à refaire » quand les données changent, retrait,
nettoyage à la suppression de la soirée. Personnes, lieux et fichiers inventés ; aucun réseau."""
from __future__ import annotations

import json

from app import main
from tests.conftest import connecter
from tests.test_ouverture_121 import WEBM, MP4, avec_carnet, soiree_avec  # noqa: F401  (fixture réutilisée)

REPERES = json.dumps({"zooms": 8.2, "convergence": 31.5, "plongee": 36.9, "autre": 4})


def deposer(c, sid, empreinte, contenu=WEBM, **plus):
    params = {"empreinte": empreinte, "duree": "39.4", "reperes": REPERES, **plus}
    return c.put(f"/api/soirees/{sid}/ouverture/film", params=params, content=contenu, headers={"Content-Type": "video/webm"})


def test_empreinte_stable_et_sensible(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    d = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert len(d["empreinte"]) == 20 and d["film"] == {"present": False, "a_jour": False, "raccord": False, "entier": None}
    assert c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"] == d["empreinte"]        # stable
    # ce qui change le film change l'empreinte : un invité de plus, puis la musique de la carte
    autre = dict(d, invites=d["invites"] + [{"id": 999, "prenom": "Ninon", "jury": False}])
    assert main.empreinte_film(autre) != d["empreinte"]
    assert main.empreinte_film(dict(d, son_carte_version=123)) != d["empreinte"]
    assert main.empreinte_film(dict(d, groupes=list(reversed(d["groupes"])))) != d["empreinte"] or len(d["groupes"]) < 2
    # ce qui ne se voit pas dans le film ne la change pas (l'état de la soirée, la version du générique)
    assert main.empreinte_film(dict(d, generique={"version": 42})) == d["empreinte"]


def test_depot_lecture_a_jour_puis_a_refaire(avec_carnet, tmp_path):
    c = avec_carnet
    sid = soiree_avec(c)
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    assert c.get(f"/api/soirees/{sid}/ouverture/film").status_code == 404
    r = deposer(c, sid, emp, incompletes="2")
    assert r.status_code == 200
    f = r.json()
    assert f["present"] and f["a_jour"] and f["duree"] == 39.4 and f["incompletes"] == 2
    assert f["reperes"] == {"zooms": 8.2, "convergence": 31.5, "plongee": 36.9}        # repère inconnu ignoré
    assert sorted(p.name for p in (tmp_path / "films").iterdir()) == [f"ouverture-{sid}.json", f"ouverture-{sid}.webm"]
    v = c.get(f"/api/soirees/{sid}/ouverture/film")
    assert v.status_code == 200 and v.content == WEBM and v.headers["content-type"] == "video/webm"
    partie = c.get(f"/api/soirees/{sid}/ouverture/film", headers={"Range": "bytes=0-3"})
    assert partie.status_code == 206 and partie.content == b"\x1a\x45\xdf\xa3"
    assert c.get(f"/api/soirees/{sid}/ouverture").json()["film"]["a_jour"] is True
    # un invité de plus : le film est « à refaire » (présent, plus à jour)
    nouveau = c.post("/api/invites", json={"prenom": "Ninon"}).json()["id"]
    attendus = [g["id"] for g in c.get(f"/api/soirees/{sid}/ouverture").json()["invites"]] + [nouveau]
    c.put(f"/api/soirees/{sid}/attendus", json={"invites": attendus})
    film = c.get(f"/api/soirees/{sid}/ouverture").json()["film"]
    assert film["present"] and film["a_jour"] is False
    # retiré
    assert c.delete(f"/api/soirees/{sid}/ouverture/film").json() == {"present": False, "a_jour": False}
    assert not any((tmp_path / "films").iterdir())


def test_depot_refuse(avec_carnet, tmp_path, monkeypatch):
    c = avec_carnet
    sid = soiree_avec(c)
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    assert deposer(c, sid, "pas-une-empreinte").status_code == 422
    assert deposer(c, sid, emp, duree="-1").status_code == 422
    assert deposer(c, sid, emp, duree="beaucoup").status_code == 422
    assert deposer(c, sid, emp, reperes="{pas du json").status_code == 422
    assert deposer(c, sid, emp, reperes=json.dumps({"zooms": 5000})).status_code == 422
    assert deposer(c, sid, emp, contenu=MP4).status_code == 415                     # le film est toujours un WebM
    assert deposer(c, 99999, emp).status_code == 404
    monkeypatch.setattr(main, "FILM_MAX", 300)
    assert deposer(c, sid, emp).status_code == 413

    def morceaux():                                                                  # sans longueur annoncée
        for i in range(0, len(WEBM), 64):
            yield WEBM[i:i + 64]
    assert c.put(f"/api/soirees/{sid}/ouverture/film", params={"empreinte": emp, "duree": "3", "reperes": "{}"},
                 content=morceaux()).status_code == 413
    films = tmp_path / "films"
    assert not films.exists() or not any(films.iterdir())                            # aucun fichier temporaire laissé


def test_film_reserve_a_l_hote(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    assert deposer(c, sid, emp).status_code == 200
    c.cookies.clear()
    assert deposer(c, sid, emp).status_code == 401
    assert c.get(f"/api/soirees/{sid}/ouverture/film").status_code == 401
    assert c.delete(f"/api/soirees/{sid}/ouverture/film").status_code == 401
    connecter(c)


def test_soiree_supprimee_film_supprime(avec_carnet, tmp_path):
    c = avec_carnet
    sid = soiree_avec(c)
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    deposer(c, sid, emp)
    assert c.request("DELETE", f"/api/soirees/{sid}", json={"confirmation": True}).status_code == 200
    assert not any((tmp_path / "films").iterdir())


def test_125_repere_du_tour_garde(avec_carnet):
    """1.25 : le repère du tour à 360° est gardé (la télécommande passe du vol des photos au tour, puis à la plongée)."""
    c = avec_carnet
    sid = soiree_avec(c)
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    r = deposer(c, sid, emp, reperes=json.dumps({"zooms": 8.2, "convergence": 31.5, "tour": 36.0, "plongee": 46.2}))
    assert r.status_code == 200
    assert r.json()["reperes"] == {"zooms": 8.2, "convergence": 31.5, "tour": 36.0, "plongee": 46.2}
