"""1.75 : « Habillage des émissions » (Réglages) : ce qui se joue pour chaque émission, d'où il vient, son calage quand la musique change, la
vidéo avant le dévoilement, l'essai à la télé, la reprise des fichiers et des réglages d'avant. Fichiers fabriqués pour les tests."""
import json
import zipfile
from io import BytesIO

import pytest

from app import main
from tests.conftest import Soiree, connecter
from tests.test_sons_111 import MP3

WEBM = b"\x1a\x45\xdf\xa3"


@pytest.fixture(autouse=True)
def leger(monkeypatch):
    monkeypatch.setattr(main.niveau, "disponible", lambda: False)
    monkeypatch.setattr(main.montage, "duree", lambda f: 34.0)
    monkeypatch.setattr(main.montage, "decrire", lambda f: {"duree": 34.0, "codec": "vp9", "largeur": 16, "hauteur": 9, "fps": 30, "son": True})
    monkeypatch.setattr(main, "_preparer_generique", lambda nom: None)


def son(client, nom, suite, titre="Mon son"):
    r = client.put(f"/api/sons/{nom}", params={"titre": titre}, content=MP3 + suite * 40)
    assert r.status_code == 200, r.text


def video(client, nom, titre="Ma vidéo"):
    r = client.put(f"/api/videos/{nom}", params={"titre": titre}, content=WEBM + nom.encode() * 9)
    assert r.status_code == 200, r.text


def onglet(client, cle):
    o = next(x for x in client.get("/api/emissions").json()["emissions"] if x["cle"] == cle)
    return o, {e["cle"]: e for e in o["elements"]}


def emission(s, quoi):
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission=? WHERE id=?", (quoi, s.id))


def test_d_ou_vient_chaque_element(client):
    connecter(client)
    o, e = onglet(client, "demi1")
    assert (o["emission"], o["nom"], o["prets"], o["total"]) == ("1re demi-finale", "Le rituel", 0, 7)
    assert list(e) == ["attente", "ouverture", "mode_emploi", "generique", "hymne", "avant", "devoilement"]
    assert [e[k]["etat"] for k in e] == ["appli", "appli", "vide", "vide", "vide", "appli", "vide"] and e["hymne"]["calage"] is None
    son(client, "attente", b"r", "Attente d'avant")
    son(client, "ouverture_demi1", b"s", "Sachet")
    video(client, "generique_demi1", "Générique rituel")
    o, e = onglet(client, "demi1")
    assert o["prets"] == 2 and [e[k]["etat"] for k in ("attente", "ouverture", "generique")] == ["repli", "propre", "propre"]
    assert (e["ouverture"]["fichier"]["titre"], e["ouverture"]["fichier"]["duree"]) == ("Sachet.mp3", 34.0)
    assert e["attente"]["fichier"]["titre"] == "Attente d'avant.mp3"
    assert onglet(client, "repli")[1]["attente"]["etat"] == "propre" and onglet(client, "finale")[0]["prets"] == 0
    # l'icône récupère le fichier déposé, sous son nom
    r = client.get(e["ouverture"]["fichiers"]["son"]["recuperer"])
    assert r.content == MP3 + b"s" * 40 and "Sachet.mp3" in r.headers["content-disposition"]
    r = client.get(e["generique"]["fichiers"]["video"]["recuperer"])
    assert r.content.startswith(WEBM) and "attachment" in r.headers["content-disposition"]


def test_le_nom_se_change(client):
    connecter(client)
    client.put("/api/reglages", json={"noms_habillages": {"demi1": "  La  forêt "}})
    client.put("/api/reglages", json={"noms_habillages": {"finale": "Le trône", "inconnu": "x"}})
    assert [onglet(client, k)[0]["nom"] for k in ("demi1", "demi2", "finale", "repli")] == ["La forêt", "La fièvre", "Le trône", "Classique"]
    client.put("/api/reglages", json={"noms_habillages": {"demi1": ""}})
    assert onglet(client, "demi1")[0]["nom"] == "Le rituel"
    assert client.put("/api/reglages", json={"noms_habillages": [1]}).status_code == 400


def test_une_musique_change_son_calage_est_a_refaire(client):
    connecter(client)
    calage = lambda: onglet(client, "demi1")[1]["hymne"]["calage"]  # noqa: E731
    son(client, "hymne", b"r")
    client.put("/api/reglages", json={"hymne_reperes": {"titre": 4000}})
    assert calage() == {"etat": "repli", "page": "#/habillage/calage"}
    son(client, "hymne_demi1", b"a")
    assert calage() == {"etat": "herite", "page": "#/habillage/calage_demi1"}
    client.put("/api/reglages", json={"hymne_reperes_demi1": {"titre": 5000}})
    assert calage()["etat"] == "fait"
    son(client, "hymne_demi1", b"a")
    assert calage()["etat"] == "fait", "le même fichier : rien ne change"
    # une autre musique : le calage du repli prend la place, et on le dit
    son(client, "hymne_demi1", b"b")
    assert calage()["etat"] == "a_refaire" and json.loads(main._calage("hymne_reperes", "hymne", "demi1")) == {"titre": 4000}
    # la première revient : son calage aussi
    ancienne = onglet(client, "demi1")[1]["hymne"]["gardes"][0]["id"]
    assert client.post(f"/api/sons/hymne_demi1/gardes/{ancienne}/choisir").status_code == 200
    assert calage()["etat"] == "fait" and json.loads(main._calage("hymne_reperes", "hymne", "demi1")) == {"titre": 5000}
    # caler la nouvelle : plus rien à refaire
    autre = onglet(client, "demi1")[1]["hymne"]["gardes"][0]["id"]
    client.post(f"/api/sons/hymne_demi1/gardes/{autre}/choisir")
    assert calage()["etat"] == "a_refaire"
    client.put("/api/reglages", json={"hymne_reperes_demi1": {"titre": 6000}})
    assert calage()["etat"] == "fait"
    # le repli n'a pas de repli : il garde ses repères en attendant
    son(client, "hymne", b"z")
    assert onglet(client, "repli")[1]["hymne"]["calage"]["etat"] == "a_refaire" and main._reglage_auto("hymne_reperes") == '{"titre":4000}'


def test_la_video_avant_le_devoilement(client):
    s = Soiree(client, n=3)
    connecter(client)
    emission(s, "demi1")
    assert main._avant_devoilement("demi1") is None
    video(client, "avant_devoilement")
    assert main._avant_devoilement("demi1")["nom"] == main._avant_devoilement("unique")["nom"] == "avant_devoilement"
    # le son de l'émission passe devant la vidéo du repli ; sa vidéo, devant son son
    son(client, "chant_demi1", b"c")
    assert main._avant_devoilement("demi1") is None and main._avant_devoilement("finale")["nom"] == "avant_devoilement"
    assert onglet(client, "demi1")[1]["avant"]["fichier"]["sorte"] == "son"
    video(client, "avant_devoilement_demi1")
    assert main._avant_devoilement("demi1")["nom"] == "avant_devoilement_demi1"
    e = onglet(client, "demi1")[1]["avant"]
    assert e["fichier"]["sorte"] == "video" and set(e["fichiers"]) == {"video", "son"} and onglet(client, "demi1")[0]["prets"] == 1
    assert main.ECRAN_PERMIS["GET"].fullmatch("/api/videos/avant_devoilement_demi1")


def test_une_video_illisible_n_entre_pas(client, monkeypatch):
    connecter(client)
    def casse(f):
        raise main.montage.MontageErreur("x")
    monkeypatch.setattr(main.montage, "decrire", casse)
    for nom in ("avant_devoilement_finale", "mode_emploi_demi2"):
        assert client.put(f"/api/videos/{nom}", content=WEBM * 9).status_code == 415
    assert client.get("/api/videos/avant_devoilement_finale").status_code == 404


def test_l_essai_a_la_tele(client):
    connecter(client)
    essai = lambda: client.get("/api/emissions").json()["essai"]  # noqa: E731
    assert essai() == {"possible": False, "raison": "L'écran de la télé n'est pas allumé.", "en_cours": ""}
    client.post("/api/tele", json={"action": "allumer", "onglet": "t"})
    client.get("/api/tele?onglet=t")
    assert essai()["possible"]
    assert client.post("/api/emissions/demi1/essai").status_code == 200 and client.post("/api/emissions/rien/essai").status_code == 404
    t = client.get("/api/tele?onglet=t").json()
    assert t["essai"]["emission"] == "demi1" and t["ecran"] == "veille" and t["soiree_id"] is None and essai()["en_cours"] == "demi1"
    client.post("/api/tele/essai-fini")
    assert client.get("/api/tele?onglet=t").json()["essai"] is None
    assert client.post("/api/emissions/repli/essai").status_code == 200
    assert client.get("/api/tele?onglet=t").json()["essai"]["emission"] == "unique"
    # une soirée ouverte : bloqué, avec la raison ; et l'essai en cours s'efface dès qu'elle prend la télé
    s = Soiree(client, n=3)
    assert "Une soirée est en cours" in essai()["raison"] and client.post("/api/emissions/demi1/essai").status_code == 409
    client.post("/api/tele", json={"action": "afficher", "ecran": "accueil", "soiree_id": s.id})
    assert client.get("/api/tele?onglet=t").json()["essai"] is None
    assert client.get("/api/soirees").json()[0]["id"] == s.id


def test_la_ligne_de_la_soiree(client):
    s = Soiree(client, n=2, ouvrir=False)
    connecter(client)
    son(client, "attente_demi2", b"a")
    for e, attendu in (("demi2", ("demi2", "La fièvre", 1)), ("unique", ("repli", "Classique", 0))):
        emission(s, e)
        h = client.get(f"/api/soirees/{s.id}/deroule").json()["habillage_emission"]
        assert (h["cle"], h["nom"], h["prets"], h["total"]) == (*attendu, 7)


def test_reprise_de_l_existant(client, tmp_path):
    """Une installation en 1.72 : ses fichiers et ses calages sont repris tels quels, dans l'onglet du repli et des génériques."""
    connecter(client)
    (tmp_path / "sons").mkdir(exist_ok=True)
    (tmp_path / "videos").mkdir(exist_ok=True)
    for nom in ("attente", "hymne", "devoilement"):
        (tmp_path / "sons" / f"{nom}.mp3").write_bytes(MP3 + nom.encode() * 9)
    for nom in ("generique", "generique_finale", "mode_emploi"):
        (tmp_path / "videos" / f"{nom}.webm").write_bytes(WEBM + nom.encode() * 9)
    main.ETAT["reglages"].changer({"hymne_reperes": '{"titre":4100}', "devoilement_reperes": '{"public":20000}'})
    o, e = onglet(client, "repli")
    assert o["prets"] == 5 and e["hymne"]["calage"]["etat"] == e["devoilement"]["calage"]["etat"] == "fait"
    assert e["attente"]["fichier"]["titre"] == "Mon fichier.mp3" and e["generique"]["fichier"]["titre"] == "Vidéo.webm"
    o, e = onglet(client, "finale")
    assert o["prets"] == 1 and e["generique"]["etat"] == "propre" and e["hymne"]["calage"]["etat"] == "repli"
    assert main.reperes_devoilement("finale")["public"] == 20000


def test_tout_entre_dans_l_export_et_revient(client):
    connecter(client)
    son(client, "hymne", b"r", "Hymne d'avant")
    son(client, "hymne_demi1", b"a", "Hymne rituel")
    client.put("/api/reglages", json={"hymne_reperes_demi1": {"titre": 5000}, "noms_habillages": {"demi1": "La forêt"}})
    video(client, "avant_devoilement_demi1", "Notes")
    avant = onglet(client, "demi1")
    zip_ = client.get("/api/configuration/export").content
    dedans = zipfile.ZipFile(BytesIO(zip_)).namelist()
    assert "videos/avant_devoilement_demi1.webm" in dedans and "sons/hymne_demi1.mp3" in dedans
    # ailleurs, tout vide
    for nom in ("hymne", "hymne_demi1"):
        client.delete(f"/api/sons/{nom}")
    client.delete("/api/videos/avant_devoilement_demi1")
    client.put("/api/reglages", json={"hymne_reperes_demi1": "", "noms_habillages": "", "titres_fichiers": "", "calages_musiques": ""})
    r = client.post("/api/configuration/import", content=zip_)
    assert r.status_code == 200, r.text
    assert client.post(f"/api/configuration/import/{r.json()['jeton']}").json()["erreurs"] == []
    apres = onglet(client, "demi1")
    assert apres[0]["nom"] == "La forêt" and apres[0]["prets"] == avant[0]["prets"] == 2 and apres[1]["hymne"]["calage"]["etat"] == "fait"
    assert [apres[1][k]["fichier"]["titre"] for k in ("hymne", "avant")] == ["Hymne rituel.mp3", "Notes.webm"]
    assert set(main.tous_reglages(None)) >= {"noms_habillages", "titres_fichiers", "calages_a_refaire", "calages_musiques"}
