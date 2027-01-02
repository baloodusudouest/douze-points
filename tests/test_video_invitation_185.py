"""1.85 : la vidéo des écrans des invités, avec la musique d'attente de l'émission. De vrais petits fichiers, fabriqués ici."""
import shutil
import subprocess
from pathlib import Path

import pytest

from app import main
from tests.conftest import Soiree, connecter
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
LIVREES = Path(__file__).parent.parent / "frontend/public/invitation"


def decrire(octets, chemin):
    chemin.write_bytes(octets)
    return main.montage.decrire(chemin)


def test_la_musique_d_attente_s_ajoute(client, monkeypatch, tmp_path):
    connecter(client)
    s = Soiree(client, n=1, ouvrir=False)
    lien = f"/api/soirees/{s.id}/invitation/video"
    statique = main.cfg().static
    monkeypatch.setattr(main, "_affichage_note", lambda: "onglets")
    assert client.get(lien).status_code == 404
    (statique / "invitation").mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=108x192:r=30:d=4", "-pix_fmt", "yuv420p", str(statique / "invitation/onglets.mp4")], check=True)
    muette = client.get(lien)
    assert muette.status_code == 200 and not decrire(muette.content, tmp_path / "a.mp4")["son"]
    assert client.put("/api/sons/attente", content=wav_long(1.5)).status_code == 200          # plus court que la vidéo : il boucle
    r = client.get(lien)
    d = decrire(r.content, tmp_path / "b.mp4")
    assert d["son"] and abs(d["duree"] - 4) < 0.15 and (d["largeur"], d["hauteur"]) == (108, 192)
    assert "attachment" in r.headers["content-disposition"]
    assert client.get(lien).content == r.content, "gardée : rien ne se refait"


def test_une_video_par_ecran_de_note():
    assert {f.stem for f in LIVREES.glob("*.mp4")} == set(main.AFFICHAGES_NOTE)
    for f in LIVREES.glob("*.mp4"):
        d = main.montage.decrire(f)
        assert (d["largeur"], d["hauteur"]) == (1080, 1920) and 60 < d["duree"] < 130 and f.stat().st_size < 12_000_000


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_a_cote_de_l_invitation(serveur, navigateur, api, taille, tactile):  # noqa: F811
    connecter(api)
    s = Soiree(api, n=2, ouvrir=False)
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/soiree/{s.id}")
        p.get_by_role("button", name="Inviter").first.click()
        p.locator("[data-video-invitation=prete]").wait_for(timeout=30000)
        p.wait_for_function("document.querySelector('[data-video-invitation] video')?.videoHeight === 1920", timeout=15000)
        p.locator("[data-video-invitation]").scroll_into_view_if_needed()
        e.verifier(f"185-video-invitation-{taille['width']}")
        with p.expect_download() as d:
            p.locator("[data-telecharger-video]").click()
        assert d.value.suggested_filename == "12 points - sur ton telephone.mp4"
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")
