"""1.58 : explorer la soirée après le dévoilement (toutes les notes, tous les mots) et les villes depuis 2010."""
from app import main
from tests.conftest import PRENOMS, Soiree


def devoilee(s):
    for p in s.tel:
        assert s.c.post(s.url("envoyer"), headers=s.tel[p]).status_code == 200
    r = s.c.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True})
    assert r.status_code == 200, r.text
    assert s.c.get(s.url("notes")).status_code == 409                  # pendant la révélation : rien
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='devoilee' WHERE id=?", (s.id,))


def test_toutes_les_notes_seulement_une_fois_le_devoilement_fini(client):
    s = Soiree(client, n=14)
    s.noter(PRENOMS[0], {i: 20 - i for i in range(1, 15)}, "Mot d'Aglaé")
    s.noter(PRENOMS[1], {3: 4.25})
    s.entrer(PRENOMS[2])                                               # présente, n'a rien noté
    r = client.get(s.url("notes"), headers=s.tel[PRENOMS[0]])
    assert r.status_code == 409 and "Mot" not in r.text
    client.post(s.url("envoyer"), headers=s.tel[PRENOMS[2]])
    del s.tel[PRENOMS[2]]
    devoilee(s)
    client.cookies.clear()
    gens = client.get(s.url("notes")).json()
    assert [g["prenom"] for g in gens] == ["Aglaé", "Barnabé"]
    a, b = gens
    assert len(a["notes"]) == 14                                       # les quatre pays sans point aussi, que « resultats » ne rend pas
    assert [n["note"] for n in a["notes"]] == [20 - i for i in range(1, 15)]
    assert [n["points"] for n in a["notes"]] == [12, 10, 8, 7, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0]
    assert all(n["commentaire"] == "Mot d'Aglaé" for n in a["notes"])
    assert b["notes"] == [{"chanson": s.chansons[2], "note": 4.25, "points": 12, "commentaire": ""}]
    assert set(a) == {"id", "prenom", "jury", "notes"}                 # rien d'autre sur la personne
    assert client.get("/invite/inconnu/api/notes").status_code == 404


def test_les_autres_villes(client):
    s = Soiree(client, n=3)
    client.cookies.clear()
    villes = client.get(s.url("decors")).json()
    assert len(villes) == len(main.CLINS) - 1 and villes[0]["annee"] == 2027 and villes[-1]["id"] == "2010-oslo"
    assert client.get("/invite/inconnu/api/decors").status_code == 404
