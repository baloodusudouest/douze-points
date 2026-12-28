"""1.57 : les soirées datées, lues par Registre (GET /externe/calendrier, jeton commun)."""
from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_cloture_19 import JETON, commun  # noqa: F401


def _dater(soiree_id, jour, heure=None):
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET date=?, heure=? WHERE id=?", (jour, heure, soiree_id))


def _lire(client):
    r = client.get("/externe/calendrier", headers=JETON)
    assert r.status_code == 200, r.text
    return r.json()["soirees"]


def test_soiree_a_venir_tous_les_attendus(client, commun):  # noqa: F811
    s = Soiree(client, n=3, ouvrir=False)
    _dater(s.id, None)
    assert _lire(client) == []                                             # sans date : rien à placer
    _dater(s.id, "2027-05-15", "21:00")
    lue, = _lire(client)
    assert (lue["id"], lue["date"], lue["heure"], lue["etat"]) == (s.id, "2027-05-15", "21:00", "brouillon")
    assert {i["prenom"] for i in lue["invites"]} == set(PRENOMS)
    assert set(lue) == {"id", "nom", "concours", "annee", "emission", "date", "heure", "etat", "invites"}
    assert all(set(i) == {"prenom", "personne_id"} for i in lue["invites"])     # ni note, ni vote, ni lien d'invité


def test_soiree_passee_seulement_les_venus(client, commun):  # noqa: F811
    s = Soiree(client, n=3)
    s.entrer(PRENOMS[0])
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET date=NULL, etat='devoilee', devoilee_le='2027-05-15T22:40:00' WHERE id=?", (s.id,))
        cx.execute("UPDATE participation SET papier=1 WHERE id=?", (s.part[PRENOMS[1]],))
        cx.execute("UPDATE participation SET etat='ecarte', arrive_le='x' WHERE id=?", (s.part[PRENOMS[2]],))
    lue, = _lire(client)
    assert lue["date"] == "2027-05-15"                                     # sans date écrite : le soir du dévoilement
    assert {i["prenom"] for i in lue["invites"]} == {PRENOMS[0], PRENOMS[1]}


def test_ni_soiree_test_ni_soiree_supprimee(client, commun):  # noqa: F811
    s = Soiree(client, n=3, ouvrir=False)
    _dater(s.id, "2027-05-15")
    test = client.post(f"/api/soirees/{s.id}/test").json()["id"]
    _dater(test, "2027-05-15")
    assert [x["id"] for x in _lire(client)] == [s.id]
    assert client.request("DELETE", f"/api/soirees/{s.id}", json={"confirmation": True}).status_code == 200
    assert _lire(client) == []


def test_identifiant_retrouve_chez_carnet_et_panne(client, commun, monkeypatch):  # noqa: F811
    s = Soiree(client, n=3, ouvrir=False)
    _dater(s.id, "2027-05-15")
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE invite SET carnet_id='c-1', personne_id=NULL WHERE prenom=?", (PRENOMS[0],))
    monkeypatch.setattr(main.carnet, "regle", lambda c: True)
    monkeypatch.setattr(main.carnet, "personnes", lambda c, frais=False: [{"carnet_id": "c-1", "personne_id": "p-1"}])
    ids = {i["prenom"]: i["personne_id"] for i in _lire(client)[0]["invites"]}
    assert ids[PRENOMS[0]] == "p-1" and ids[PRENOMS[1]] == ""

    def panne(c, frais=False):
        raise RuntimeError("carnet arrêté")
    monkeypatch.setattr(main.carnet, "personnes", panne)
    assert {i["prenom"] for i in _lire(client)[0]["invites"]} == set(PRENOMS)


def test_porte_fermee_sans_jeton(client, commun):  # noqa: F811
    assert client.get("/externe/calendrier").status_code == 404
