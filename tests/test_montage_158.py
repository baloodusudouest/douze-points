"""1.58 : le générique déposé et l'ouverture en un seul film (vrai ffmpeg, petites images), et un film gardé par habillage."""
import json
import shutil
import subprocess
import time

import pytest

from app import main, montage
from tests.conftest import Soiree

ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")


def fabriquer(fichier, secondes, *, son=True, codec="libvpx-vp9", taille="320x180", couleur="red"):
    entree = ["-f", "lavfi", "-i", f"color={couleur}:s={taille}:r=30:d={secondes}"] + (["-f", "lavfi", "-i", f"sine=440:d={secondes}"] if son else [])
    sortie = ["-c:v", codec, *(["-deadline", "realtime", "-cpu-used", "8"] if "vpx" in codec else ["-pix_fmt", "yuv420p"]),
              *(["-c:a", "libopus" if fichier.suffix == ".webm" else "aac", "-ar", "48000", "-ac", "2"] if son else [])]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *entree, *sortie, str(fichier)], check=True)
    return fichier


def couleur_a(fichier, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(fichier), "-frames:v", "1", "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True)
    return tuple(r.stdout[:3])


@ffmpeg
@pytest.mark.parametrize("son,codec", [(True, "libvpx-vp9"), (False, "libvpx-vp9"), (True, "libvpx")])
def test_le_generique_puis_l_ouverture(tmp_path, son, codec):
    source = fabriquer(tmp_path / "generique.webm", 2, son=son, taille="200x200", couleur="blue")       # un autre format que le film
    film = fabriquer(tmp_path / "film.webm", 3, codec=codec)
    f = montage.decrire(film)
    montage.mettre_au_format(source, tmp_path / "pret.webm", f)
    r = montage.coller(tmp_path / "pret.webm", film, tmp_path / "entier.webm")
    d = montage.decrire(tmp_path / "entier.webm")
    assert (d["codec"], d["largeur"], d["hauteur"], d["fps"], d["son"]) == (f["codec"], 320, 180, 30, True)
    assert abs(r["decalage"] - 2) < 0.15 and abs(r["duree"] - 5) < 0.3
    avant, apres = couleur_a(tmp_path / "entier.webm", 1), couleur_a(tmp_path / "entier.webm", r["decalage"] + 0.5)
    assert avant[2] > avant[0] and apres[0] > 200 > apres[2]
    assert sorted(x.name for x in tmp_path.iterdir()) == ["entier.webm", "film.webm", "generique.webm", "pret.webm"]


@ffmpeg
def test_une_video_illisible_ou_d_un_autre_format(tmp_path):
    (tmp_path / "x.webm").write_bytes(b"\x1a\x45\xdf\xa3 rien")
    with pytest.raises(montage.MontageErreur):
        montage.decrire(tmp_path / "x.webm")
    a, b = fabriquer(tmp_path / "a.webm", 1), fabriquer(tmp_path / "b.webm", 1, taille="160x90")
    with pytest.raises(montage.MontageErreur):
        montage.coller(a, b, tmp_path / "c.webm")
    assert not (tmp_path / "c.webm").exists()


def attendre(condition, delai=60):
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        if (r := condition()):
            return r
        time.sleep(0.1)
    raise AssertionError("trop long")


def ouverture(s):
    return s.c.get(f"/api/soirees/{s.id}/ouverture").json()


def deposer(s, octets):
    d = ouverture(s)
    r = s.c.put(f"/api/soirees/{s.id}/ouverture/film", params={"empreinte": d["empreinte"], "base_film": d["empreinte_base"], "duree": "2", "reperes": "{}"}, content=octets)
    assert r.status_code == 200, r.text


@ffmpeg
def test_le_nas_colle_les_deux_puis_suit_un_nouveau_generique(client, tmp_path):
    s = Soiree(client, n=3)
    film = fabriquer(tmp_path / "f.webm", 2).read_bytes()
    generique = fabriquer(tmp_path / "g.webm", 1, couleur="blue").read_bytes()
    deposer(s, film)
    assert ouverture(s)["film"]["a_jour"] and ouverture(s)["film"]["entier"] is None          # pas de générique : rien à coller
    assert client.put("/api/videos/generique", content=generique).status_code == 200
    main._film_en_fond(s.id)                                                                  # ce que fait le lancement de la soirée
    e = attendre(lambda: ouverture(s)["film"]["entier"])
    assert abs(e["decalage"] - 1) < 0.15 and abs(e["duree"] - 3) < 0.3
    r = client.get(f"/api/soirees/{s.id}/ouverture/film", params={"entier": True}, headers={"Range": "bytes=0-3"})
    assert r.status_code == 206 and r.content == b"\x1a\x45\xdf\xa3"
    client.put("/api/videos/generique", content=fabriquer(tmp_path / "g2.webm", 2, couleur="green").read_bytes())
    assert ouverture(s)["film"]["entier"] is None                                             # l'ancien n'est plus proposé
    main._film_en_fond(s.id)
    assert abs(attendre(lambda: ouverture(s)["film"]["entier"])["decalage"] - 2) < 0.15
    assert len(list((main.cfg().data / "montage").glob("*320x180*"))) == 1                     # le générique d'avant est effacé
    client.delete(f"/api/soirees/{s.id}/ouverture/film")
    assert not list((main.cfg().data / "films").iterdir())


def test_un_film_garde_par_habillage(client, monkeypatch):
    monkeypatch.setattr(main, "_monter_en_fond", lambda _i: None)
    s = Soiree(client, n=3)

    def habiller(x):
        with main.base(main.cfg().data) as cx:
            cx.execute("UPDATE soiree SET habillage=? WHERE id=?", (x, s.id))
    corps = {x: b"\x1a\x45\xdf\xa3" + (x or "coeurs").encode() for x in ("", "2010-oslo", "2012-bakou", "2014-copenhague")}
    lu = lambda: client.get(f"/api/soirees/{s.id}/ouverture/film").content        # noqa: E731
    for x in ("", "2010-oslo", "2012-bakou"):
        habiller(x)
        assert ouverture(s)["film"]["a_jour"] is False
        deposer(s, corps[x])
    for x in ("", "2012-bakou", "2010-oslo", ""):                                              # revenir ne refait rien
        habiller(x)
        assert ouverture(s)["film"]["a_jour"] is True and lu() == corps[x], x
    habiller("2014-copenhague")
    deposer(s, corps["2014-copenhague"])
    films = [json.loads(m.read_text())["habillage"] for m in (main.cfg().data / "films").glob("*.json")]
    assert len(films) == 3 and "2014-copenhague" in films                                      # trois au plus
    client.delete(f"/api/soirees/{s.id}/ouverture/film")
    assert not list((main.cfg().data / "films").iterdir())


def test_le_lancement_demande_le_film_une_seule_fois(client, monkeypatch):
    s = Soiree(client, n=3)
    monkeypatch.setattr(main, "_style_ouverture", lambda: "hymne")
    monkeypatch.setattr(main, "_fichier_son", lambda nom: main.Path(__file__) if nom == "hymne" else None)
    demande = lambda: main._film_a_tourner().get("demande")                      # noqa: E731
    assert demande() is None and main._film_se_prepare(s.id) is None
    main._film_en_fond(s.id)
    premiere = attendre(demande)
    main._film_en_fond(s.id)
    time.sleep(0.4)
    assert demande() == premiere                                                 # un tournage commencé n'est pas relancé
    assert main._film_se_prepare(s.id) is None                                   # personne ne tourne : on n'attend pas
    r = client.post(f"/api/soirees/{s.id}/ouverture/film/tournage", json={"action": "prendre", "onglet": "pc"})
    assert r.json()["continuer"] is True and main._film_se_prepare(s.id)["etat"] == "tournage" and main._film_se_prepare(s.id)["pourcent"] == 0
