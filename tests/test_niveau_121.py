"""1.21 : les sons de l'hôte mis au même niveau (ffmpeg, deux passes loudnorm, −16 LUFS, crête ≤ −1 dBTP).
Les sons d'essai sont fabriqués par ffmpeg (aucun fichier son dans le dépôt). Sans ffmpeg : sauté."""
from __future__ import annotations

import shutil
import subprocess

import pytest

from app import main
from app import sons as niveau
from tests.conftest import connecter

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")


def fabriquer(chemin, volume_db, duree=4.0, freq=440, sorte="mp3"):
    """Un son d'essai : une sinusoïde modulée (pas un signal plat), au volume voulu."""
    codecs = {"mp3": ["-c:a", "libmp3lame", "-b:a", "128k"], "wav": [], "ogg": ["-c:a", "libvorbis"], "m4a": ["-c:a", "aac"]}
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i",
                    f"sine=frequency={freq}:duration={duree}:sample_rate=44100",
                    "-af", f"tremolo=f=3:d=0.5,volume={volume_db}dB", *codecs[sorte], str(chemin)],
                   check=True, capture_output=True)
    return chemin.read_bytes()


def crete_vraie(chemin):
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", str(chemin), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    lignes = [l for l in r.stderr.splitlines() if "Peak:" in l]
    return float(lignes[-1].split("Peak:")[1].split()[0])


def test_deux_niveaux_tres_differents_ressortent_au_meme_niveau(client, tmp_path):
    connecter(client)
    fort = fabriquer(tmp_path / "fort.mp3", -1)
    doux = fabriquer(tmp_path / "doux.wav", -32, sorte="wav")
    assert abs(niveau.mesure_i(tmp_path / "fort.mp3") - niveau.mesure_i(tmp_path / "doux.wav")) > 20
    for nom, contenu in (("ouverture", fort), ("carte", doux)):
        r = client.put(f"/api/sons/{nom}", content=contenu)
        assert r.status_code == 200, r.text
        assert r.json()["nivele"] is True
    for nom in ("ouverture", "carte"):
        f = tmp_path / "sons" / f"{nom}.m4a"
        assert f.is_file()
        assert abs(niveau.mesure_i(f) - niveau.CIBLE_I) <= 1.0, nom
        assert crete_vraie(f) <= -1.0 + 0.2, nom
    # l'original est gardé tel quel, à côté
    assert (tmp_path / "sons" / "originaux" / "ouverture.mp3").read_bytes() == fort
    assert (tmp_path / "sons" / "originaux" / "carte.wav").read_bytes() == doux
    liste = {x["nom"]: x for x in client.get("/api/sons").json()}
    assert liste["ouverture"]["nivele"] is True and liste["attente"]["nivele"] is False
    assert client.get("/api/sons/ouverture").headers["content-type"].startswith("audio/mp4")
    # « Revenir au son de l'appli » : son et original partent
    client.delete("/api/sons/ouverture")
    assert not list((tmp_path / "sons").glob("ouverture.*")) and not list((tmp_path / "sons" / "originaux").glob("ouverture.*"))


def test_son_tres_court_gain_de_crete(client, tmp_path):
    connecter(client)
    court = fabriquer(tmp_path / "court.wav", -20, duree=0.3, sorte="wav")
    r = client.put("/api/sons/attente", content=court)
    assert r.status_code == 200 and r.json()["nivele"] is True
    assert -7.0 <= crete_vraie(tmp_path / "sons" / "attente.m4a") <= -1.0        # crête visée −3 dBFS (AAC : ±3 dB sur 0,3 s)


@pytest.mark.parametrize("duree", [0.45, 1.0, 2.3, 3.2])
def test_son_court_sans_le_filtre_loudnorm(tmp_path, monkeypatch, duree):
    """1.34.2 : sur le NAS, la correction `loudnorm` d'un son de moins de 3 s échoue ; elle n'est plus demandée."""
    vrai = niveau._ffmpeg

    def ffmpeg_du_nas(*args):
        if any("measured_I" in a for a in args):
            return subprocess.CompletedProcess(args, 1, "", "panne simulée")
        return vrai(*args)
    monkeypatch.setattr(niveau, "_ffmpeg", ffmpeg_du_nas)
    fabriquer(tmp_path / "court.mp3", -25, duree=duree)
    sortie = tmp_path / "sortie.m4a"
    assert niveau.niveler(tmp_path / "court.mp3", sortie)["methode"] == "gain"
    assert crete_vraie(sortie) <= -0.5
    if duree >= 1:
        assert abs(niveau.mesure_i(sortie) - niveau.CIBLE_I) <= 1.5


def test_loudnorm_en_panne_le_gain_simple_prend_le_relais(tmp_path, monkeypatch):
    vrai = niveau._ffmpeg
    monkeypatch.setattr(niveau, "_ffmpeg", lambda *a: subprocess.CompletedProcess(a, 1, "", "panne simulée")
                        if any("measured_I" in x for x in a) else vrai(*a))
    fabriquer(tmp_path / "long.mp3", -25, duree=5)
    assert niveau.niveler(tmp_path / "long.mp3", tmp_path / "s.m4a")["methode"] == "gain"
    assert abs(niveau.mesure_i(tmp_path / "s.m4a") - niveau.CIBLE_I) <= 1.0


def test_silence_ou_illisible_rien_n_est_remplace(client, tmp_path):
    connecter(client)
    bon = fabriquer(tmp_path / "bon.mp3", -10)
    assert client.put("/api/sons/devoilement", content=bon).status_code == 200
    avant = (tmp_path / "sons" / "devoilement.m4a").read_bytes()
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "3",
                    str(tmp_path / "silence.wav")], check=True, capture_output=True)
    for contenu in ((tmp_path / "silence.wav").read_bytes(), b"ID3" + b"\x00" * 400):
        r = client.put("/api/sons/devoilement", content=contenu)
        assert r.status_code == 400 and "Rien n'est remplacé" in r.json()["detail"]
    assert (tmp_path / "sons" / "devoilement.m4a").read_bytes() == avant
    assert sorted(p.name for p in (tmp_path / "sons").iterdir()) == ["devoilement.m4a", "originaux"]      # aucun temporaire
    assert sorted(p.name for p in (tmp_path / "sons" / "originaux").iterdir()) == ["devoilement.mp3"]


def test_anciens_sons_mis_au_niveau_une_seule_fois(tmp_path):
    dossier = tmp_path / "sons"
    dossier.mkdir()
    fabriquer(dossier / "attente.ogg", -28, sorte="ogg")
    (dossier / "hymne.mp3").write_bytes(b"ID3" + b"\x00" * 300)          # illisible : laissé tel quel
    faits = niveau.niveler_anciens(dossier, main.SONS, main.TYPES_SON)
    assert faits == ["attente"]
    assert (dossier / "attente.m4a").is_file() and not (dossier / "attente.ogg").exists()
    assert (dossier / "originaux" / "attente.ogg").is_file()
    assert (dossier / "hymne.mp3").is_file() and not (dossier / "originaux" / "hymne.mp3").exists()
    assert abs(niveau.mesure_i(dossier / "attente.m4a") - niveau.CIBLE_I) <= 1.0
    assert niveau.niveler_anciens(dossier, main.SONS, main.TYPES_SON) == []      # pas deux fois
