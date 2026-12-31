"""1.72 : un générique par émission et un de repli ; la vidéo du dévoilement dans l'album, avec sa musique ; le générique part dès la
fin de la chanson. Personnes inventées."""
import dataclasses
import json
import shutil

import httpx
import pytest

from app import immich, main, montage
from tests.conftest import Soiree
from tests.test_chanson_171 import dire, pret, video  # noqa: F401
from tests.test_deroule_146 import temps  # noqa: F401
from tests.test_montage_158 import attendre, deposer, fabriquer, ouverture

ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
WEBM = b"\x1a\x45\xdf\xa3"


def emission(s, quoi):
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission=? WHERE id=?", (quoi, s.id))


def test_chaque_emission_a_son_generique(client, monkeypatch):
    monkeypatch.setattr(main, "_preparer_generique", lambda nom: None)
    s = Soiree(client, n=3)
    assert [v["nom"] for v in client.get("/api/videos").json()] == ["generique_demi1", "generique_demi2", "generique_finale", "generique",
                                                                     "mode_emploi_demi1", "mode_emploi_demi2", "mode_emploi_finale", "mode_emploi",
                                                                     "avant_devoilement_demi1", "avant_devoilement_demi2", "avant_devoilement_finale", "avant_devoilement"]
    assert ouverture(s)["generique"] == {"present": False, "version": 0, "nom": "generique"}
    assert client.get("/api/videos/generique").status_code == 404
    client.put("/api/videos/generique_demi1", content=WEBM + b"demi1" * 9)
    assert client.get("/api/videos/generique").content.startswith(WEBM), "de quoi amorcer le lecteur de la télé"
    emission(s, "finale")
    assert ouverture(s)["generique"]["present"] is False, "jamais celui d'une autre émission"
    client.put("/api/videos/generique", content=WEBM + b"repli" * 9)
    vu = {}
    for e in ("demi1", "demi2", "finale", "unique"):
        emission(s, e)
        g = ouverture(s)["generique"]
        assert g["present"]
        vu[e] = g["nom"]
        assert client.get(f"/api/videos/{g['nom']}").status_code == 200
    assert vu == {"demi1": "generique_demi1", "demi2": "generique", "finale": "generique", "unique": "generique"}
    client.delete("/api/videos/generique_demi1")
    emission(s, "demi1")
    assert ouverture(s)["generique"]["nom"] == "generique"
    assert client.put("/api/videos/generique_autre", content=WEBM * 9).status_code == 404


def test_l_ecran_du_pc_lit_les_quatre():
    for nom in main.VIDEOS:
        assert main.ECRAN_PERMIS["GET"].fullmatch(f"/api/videos/{nom}"), nom


@ffmpeg
def test_changer_un_generique_ne_defait_que_ses_soirees(client, tmp_path):
    a = Soiree(client, n=3)
    b = Soiree(client, n=3)
    emission(a, "finale")
    emission(b, "demi1")
    film = fabriquer(tmp_path / "f.webm", 2).read_bytes()
    client.put("/api/videos/generique_finale", content=fabriquer(tmp_path / "g1.webm", 1, couleur="blue").read_bytes())
    client.put("/api/videos/generique", content=fabriquer(tmp_path / "g2.webm", 2, couleur="green").read_bytes())
    for s, duree in ((a, 1), (b, 2)):
        deposer(s, film)
        main._film_en_fond(s.id)
        assert abs(attendre(lambda s=s: ouverture(s)["film"]["entier"])["decalage"] - duree) < 0.15
    assert len(list((main.cfg().data / "montage").glob("*320x180*"))) == 2, "les deux restent prêts"
    client.put("/api/videos/generique", content=fabriquer(tmp_path / "g3.webm", 1, couleur="red").read_bytes())
    assert ouverture(a)["film"]["entier"] and ouverture(b)["film"]["entier"] is None


def test_la_chanson_finie_fait_partir_le_generique_tout_de_suite(pret, monkeypatch):  # noqa: F811
    s = pret
    vus = []
    monkeypatch.setattr(main, "_entrer_ouverture", lambda sid, sans: vus.append(sid))
    dire(s, "finie")
    assert vus == [s.id], "sans attendre que la télé relise"


def test_le_journal_dit_que_le_generique_attend(pret, monkeypatch):  # noqa: F811
    s = pret
    monkeypatch.setattr(main, "_film_se_prepare", lambda i: {"etat": "montage", "pourcent": 100})
    dire(s, "finie")
    assert "attend son film (collage" in s.c.get("/api/journal").text


# ---------------------------------------------------------------- la vidéo du dévoilement dans l'album

@pytest.fixture()
def album(client, monkeypatch):
    recu = {"videos": [], "tags": [], "descriptions": []}

    def faux(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/assets" and req.method == "POST":
            recu["videos"].append(req.content)
            return httpx.Response(201, json={"id": f"film-{len(recu['videos'])}", "status": "created"})
        if req.url.path.startswith("/api/assets/") and req.method == "PUT":
            recu["descriptions"].append(json.loads(req.content).get("description", ""))
        if req.url.path == "/api/albums" and req.method == "POST":
            return httpx.Response(201, json={"id": "album-1"})
        if req.url.path == "/api/tags" and req.method == "PUT":
            recu["tags"] += json.loads(req.content)["tags"]
            return httpx.Response(200, json=[{"id": "t", "value": json.loads(req.content)["tags"][0]}])
        return httpx.Response(200, json=[] if "assets" in req.url.path else {})
    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    monkeypatch.setattr(main, "_envoyer_photos_sans_erreur", lambda: None)
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], immich_url="http://immich.exemple", immich_cle="cle-de-test")
    return recu


def filmer(s, octets=WEBM + b"0" * 300, **meta):
    f, m = main._fichiers_video(s.id)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(octets)
    m.write_text(json.dumps({"empreinte": "x", "duree": 2, **meta}))


def test_a_la_cloture_la_video_part_une_fois(client, album):
    s = Soiree(client, n=3)
    assert main._video_vers_album(s.id) == ""                               # en direct : rien
    filmer(s, jouee=False)
    assert main._video_vers_album(s.id) == "", "elle ne montre pas les vrais points"
    filmer(s, jouee=True)
    assert "envoyée" in main._video_vers_album(s.id) and "déjà" in main._video_vers_album(s.id)
    r = main.envoyer_photos()
    assert r["erreur"] == "" and r["en_attente"] == 0
    assert len(album["videos"]) == 1 and any("dévoilement" in d for d in album["descriptions"])
    assert main.TAG_DEVOILEMENT in album["tags"] and main.TAG_FILM not in album["tags"]
    assert main._fichiers_video(s.id)[0].is_file(), "elle reste sur le NAS"


def test_immich_en_panne_elle_attend(client, album, monkeypatch):
    s = Soiree(client, n=3)
    filmer(s)
    main._video_vers_album(s.id)

    def panne(*_a):
        raise immich.ImmichErreur("Immich a dit non")
    vrai = immich.envoyer_image
    monkeypatch.setattr(immich, "envoyer_image", panne)
    assert main.envoyer_photos()["en_attente"] == 1
    monkeypatch.setattr(immich, "envoyer_image", vrai)
    assert main.envoyer_photos()["en_attente"] == 0


def test_au_demarrage_les_soirees_deja_cloturees(client, album):
    close, ouverte, essai = Soiree(client, n=3), Soiree(client, n=3), Soiree(client, n=3)
    for s in (close, ouverte, essai):
        filmer(s)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET cloturee_le='2026-12-31T10:00:00' WHERE id IN (?,?)", (close.id, essai.id))
        cx.execute("UPDATE soiree SET test=1 WHERE id=?", (essai.id,))
    main._videos_oubliees()
    main._videos_oubliees()
    with main.lecture(main.cfg().data) as cx:
        assert [r[0] for r in cx.execute("SELECT soiree_id FROM video_immich")] == [close.id]


def test_au_lancement_on_note_si_elle_montre_les_vrais_points(client):
    s = Soiree(client, n=3)
    s.ouvrir() if hasattr(s, "ouvrir") else None
    filmer(s)
    main._noter_video_jouee(s.id)
    assert main._video_meta(s.id)["jouee"] is False
    with main.lecture(main.cfg().data) as cx:
        so = main._soiree(cx, s.id)
        juste = main._empreinte_video(cx, s.id, main._devoilement(cx, so))
    filmer(s, empreinte=juste)
    main._noter_video_jouee(s.id)
    assert main._video_meta(s.id)["jouee"] is True


@ffmpeg
def test_elle_part_avec_sa_musique(client, tmp_path, monkeypatch):
    s = Soiree(client, n=3)
    filmer(s, fabriquer(tmp_path / "v.webm", 2, son=False).read_bytes())
    musique = fabriquer(tmp_path / "m.webm", 5)
    monkeypatch.setattr(main, "_fichier_son", lambda nom: musique)
    f, a_effacer = main._video_sonorisee(s.id)
    d = montage.decrire(f)
    assert f == a_effacer and d["son"] and abs(d["duree"] - 2) < 0.2
    monkeypatch.setattr(main, "_fichier_son", lambda nom: tmp_path / "absente.mp3")
    assert main._video_sonorisee(s.id) == (main._fichiers_video(s.id)[0], None), "sans musique : muette, mais envoyée"
