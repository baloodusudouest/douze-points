"""1.72.1 : la vidéo du dévoilement dans l'album, avec la cloche des points et le feutre. Personnes inventées."""
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

from app import bruitages, immich, main, montage
from tests.conftest import Soiree
from tests.test_generiques_172 import album, ffmpeg, filmer  # noqa: F401
from tests.test_montage_158 import fabriquer

FRONT = Path(__file__).resolve().parent.parent / "frontend/src"


def devoilement(s):
    with main.lecture(main.cfg().data) as cx:
        return main._devoilement(cx, main._soiree(cx, s.id))


def test_memes_instants_qu_a_la_tele(client):
    assert f"TOTAL_POSE = {round(bruitages.POSE_S * 1000)}" in (FRONT / "pages/Devoilement.svelte").read_text(encoding="utf-8")
    cloches = re.search(r"const CLOCHE = \[(.*)\]", (FRONT / "lib/sons.js").read_text(encoding="utf-8")).group(1)
    assert len(cloches.split(",")) == bruitages.CLOCHES
    s = Soiree(client, n=12)
    s.tout_le_monde()
    client.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True})
    d = devoilement(s)
    m, public = bruitages.moments(d), d["marche"]["public"]
    assert m[0] == (0.0, "feutre")
    assert len([x for x in m if x[1] not in ("feutre", "cloche-douze")]) == len(public) - 1, "une par pays, sauf le dernier vote"
    assert m[1][0] == pytest.approx(d["bords"]["debuts"][2 if d["marche"]["jures"] else 1] + 1.35)
    assert all((bruitages.DOSSIER / f"{nom}.ogg").is_file() for _, nom in m)
    assert bruitages.nom_cloche(0) == "cloche-vide" and bruitages.nom_cloche(1) == "cloche-1" and bruitages.nom_cloche(200) == "cloche-6"


def ecouter(f):
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True).stdout
    return np.abs(np.frombuffer(brut, np.int16).astype(float))


@ffmpeg
def test_ils_s_entendent_au_bon_moment(tmp_path):
    video, piste = fabriquer(tmp_path / "v.webm", 6, son=False), tmp_path / "b.wav"
    muet = tmp_path / "m.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "9", str(muet)], check=True)
    bruitages.piste([(1.0, "cloche-3"), (4.0, "cloche-douze"), (5.9, "feutre"), (99, "cloche-1")], 6, piste)
    montage.sonoriser(video, muet, tmp_path / "s.webm", piste)
    son = ecouter(tmp_path / "s.webm")
    assert abs(len(son) / 48000 - 6) < 0.15, "la longueur de la vidéo"
    assert son[:int(0.9 * 48000)].max() < 60 and son[int(3.2 * 48000):int(3.9 * 48000)].max() < 60
    assert son[int(1.0 * 48000):int(1.1 * 48000)].max() > 12000 and son[int(4.2 * 48000):int(4.8 * 48000)].max() > 6000


@ffmpeg
def test_sans_bruitages_la_musique_part_quand_meme(client, tmp_path, monkeypatch):
    s = Soiree(client, n=3)
    filmer(s, fabriquer(tmp_path / "v.webm", 2, son=False).read_bytes())
    musique = fabriquer(tmp_path / "m.webm", 5)
    monkeypatch.setattr(main, "_fichier_son", lambda nom: musique)
    monkeypatch.setattr(bruitages, "piste", lambda *a: (_ for _ in ()).throw(ValueError("essai")))
    f, _ = main._video_sonorisee(s.id)
    assert montage.decrire(f)["son"]


@pytest.mark.parametrize("refus", (False, True))
def test_celle_sans_bruitages_est_remplacee_une_fois(client, album, monkeypatch, refus):  # noqa: F811
    s = Soiree(client, n=3)
    filmer(s)
    monkeypatch.setattr(main, "_fichier_son", lambda nom: main._fichiers_video(s.id)[0])
    retires = []

    def retirer(_c, alb, ids):
        if refus:
            raise immich.ImmichErreur("Immich a dit non")
        retires.append((alb, ids))
    monkeypatch.setattr(immich, "retirer_album", retirer)
    main._video_vers_album(s.id)
    main.envoyer_photos()
    main._videos_oubliees()
    main.envoyer_photos()
    assert len(album["videos"]) == 1, "déjà avec ses bruitages : elle ne repart pas"
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE video_immich SET bruitages=0")                    # envoyée par la 1.72.0
    main._videos_oubliees()
    r = main.envoyer_photos()
    assert len(album["videos"]) == 2 and r["en_attente"] == 0
    assert retires == ([] if refus else [("album-1", ["film-1"])])
    assert ("pas voulu retirer" if refus else "remplacée dans l'album") in client.get("/api/journal").text
    main._videos_oubliees()
    main.envoyer_photos()
    assert len(album["videos"]) == 2
