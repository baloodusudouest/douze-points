"""1.71 : le mode d'emploi en chanson remplace le mode d'emploi et « Tout le monde est là » ; finie, le générique part. Personnes inventées."""
import subprocess

import pytest

from app import main
from tests.conftest import PRENOMS, Soiree, connecter
from tests.test_deroule_146 import allumer, arriver, attendre, commande, etat, geste, lire, temps  # noqa: F401


def video(chemin, secondes=20):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x3040c0:s=160x90:r=10:d={secondes}", "-f", "lavfi", "-i",
                    f"sine=frequency=330:duration={secondes}", "-c:v", "libvpx", "-b:v", "60k", "-c:a", "libopus", "-shortest", str(chemin)], check=True)
    return chemin.read_bytes()


@pytest.fixture()
def pret(client, temps, tmp_path):  # noqa: F811
    connecter(client)
    r = client.put("/api/videos/mode_emploi", content=video(tmp_path / "c.webm"))
    assert r.status_code == 200, r.text
    s = Soiree(client, n=3)
    allumer(s)
    commande(client, action="afficher", soiree_id=s.id, ecran="accueil")
    assert etat(s)["chanson"]["version"], "lue d'avance pendant les arrivées"
    arriver(s, *PRENOMS)
    lire(client, "pc")
    assert etat(s)["phase"] == "mode_emploi"
    return s


def dire(s, quoi, version=None):
    r = s.c.post(f"/api/soirees/{s.id}/deroule/chanson", json={"etat": quoi, "version": version or etat(s)["version"]})
    assert r.status_code == 200


def test_finie_le_generique_part_sans_decompte(pret, temps):  # noqa: F811
    s = pret
    assert 29000 <= etat(s)["reste_ms"] <= 31000
    dire(s, "finie", 999)                                         # une autre étape : sans effet
    attendre(s, temps, 30)
    assert etat(s)["phase"] == "mode_emploi", "la télé n'a pas fini"
    dire(s, "finie")
    lire(s.c, "pc")
    assert etat(s)["phase"] == "ouverture"


def test_finie_elle_attend_le_film(pret, temps, monkeypatch):  # noqa: F811
    s = pret
    monkeypatch.setattr(main, "_film_se_prepare", lambda i: {"etat": "tournage", "pourcent": 60, "mesures": []})
    attendre(s, temps, 31)
    dire(s, "finie")
    attendre(s, temps, 20)
    assert etat(s)["phase"] == "mode_emploi"
    attendre(s, temps, 12)                                       # trente secondes de plus, jamais davantage
    lire(s.c, "pc")
    assert etat(s)["phase"] == "ouverture"


def test_la_tele_ne_dit_rien(pret, temps):  # noqa: F811
    attendre(pret, temps, 62)
    lire(pret.c, "pc")
    assert etat(pret)["phase"] == "ouverture"


def test_panne_l_ancien_mode_d_emploi(pret, temps):  # noqa: F811
    s = pret
    dire(s, "panne")
    d = etat(s)
    assert d["phase"] == "mode_emploi" and d["chanson"] is None and d["reste_ms"] <= 30000
    attendre(s, temps, 30)
    lire(s.c, "pc")
    assert etat(s)["phase"] == "depart"


def test_passer_va_au_generique(pret):
    assert geste(pret, "passer")["phase"] == "ouverture"


def test_une_video_illisible_n_entre_pas(client):
    connecter(client)
    r = client.put("/api/videos/mode_emploi", content=b"\x1a\x45\xdf\xa3" + b"0" * 400)
    assert r.status_code == 415
    assert not [v for v in client.get("/api/videos").json() if v["fichier"]]
    assert client.get("/api/videos/mode_emploi").status_code == 404
