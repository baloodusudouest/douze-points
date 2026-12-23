"""1.28 : l'hymne d'ouverture à l'écran (télé) : une finale de 26 pays (Big 5 et pays hôte regroupés à la fin du
défilé), le logo et la photo de l'apéro de la soirée, puis le mode d'emploi. Le faux contexte audio des tests ne
décode rien : l'image suit l'horloge de la page (aucun son)."""
from __future__ import annotations

import io

from PIL import Image

from tests.conftest import connecter
import json
import shutil
import subprocess

import pytest

from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PC, Ecran, navigateur, serveur, wav_de_demo  # noqa: F401
from tests.test_ecrans_ouverture_121 import PERSONNES, api, lieux, ouvrir_accueil  # noqa: F401

TELE = {"width": 1280, "height": 720}
FINALE = ["Australie", "Israël", "Arménie", "Chypre", "Finlande", "Estonie", "Ukraine", "Grèce", "Malte", "Lituanie",
          "Suède", "Norvège", "Pologne", "Serbie", "Croatie", "Portugal", "Suisse", "Pays-Bas", "Belgique", "Irlande",
          "Italie", "France", "Espagne", "Allemagne", "Royaume-Uni", "Autriche"]
STATUTS = {"Italie": "Big 5", "France": "Big 5", "Espagne": "Big 5", "Allemagne": "Big 5", "Royaume-Uni": "Big 5", "Autriche": "Hôte"}


def _jpeg(couleur, taille=(640, 480)):
    tampon = io.BytesIO()
    Image.new("RGB", taille, couleur).save(tampon, "JPEG")
    return tampon.getvalue()


def soiree_finale(api):
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2026, "emission": "finale",
                                         "nom": "Eurovision Song Contest Vienne 2026, finale"}).json()["id"]
    texte = "\n".join(f"{i + 1};{p};Artiste {i};Titre {i};;;;{STATUTS.get(p, '')}" for i, p in enumerate(FINALE))
    chansons = api.put(f"/api/soirees/{sid}/chansons", json={"texte": texte}).json()["chansons"]
    assert [c["statut"] for c in chansons].count("big5") == 5 and [c["statut"] for c in chansons].count("hote") == 1
    assert api.put(f"/api/soirees/{sid}/image/logo", content=_jpeg((40, 90, 200)),
                   headers={"Content-Type": "application/octet-stream"}).status_code in (200, 201)
    assert api.put(f"/api/soirees/{sid}/apero", content=_jpeg((200, 150, 60)),
                   headers={"Content-Type": "application/octet-stream"}).status_code == 200
    ids = [api.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"] for p in PERSONNES[:4]]
    gens = api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids}).json()["participants"]
    assert api.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
    jeton = api.get(f"/api/soirees/{sid}").json()["jeton_invite"]
    for g in gens:
        tel = api.post(f"/invite/{jeton}/api/prenom", json={"participation_id": g["id"]}).json()["jeton_telephone"]
        assert api.put(f"/invite/{jeton}/api/note", headers={"X-Telephone": tel},
                       json={"chanson_id": chansons[0]["id"], "valeur": 12, "commentaire": ""}).status_code == 200
    return sid


def test_hymne_d_ouverture(serveur, navigateur, api, lieux):
    sid = soiree_finale(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    d = api.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["ouverture_style"] == "hymne" and d["hymne"]["present"] and d["logo"] and d["apero"]
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO)
    try:
        ouvrir_accueil(tele, serveur, sid)
        p = tele.page
        p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=8000)
        # 26 pays, 22 mesures : Big 5 et hôte en deux cartons de trois, à la fin du défilé
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=10000)
        assert p.locator("[data-zooms]").count() == 0 and p.locator("[data-carte-globe]").count() == 0
        p.wait_for_timeout(1200)
        tele.verifier("hymne-1-ce-soir")
        p.wait_for_timeout(7000)
        tele.verifier("hymne-2-nom-de-la-soiree")
        p.wait_for_timeout(5000)
        tele.verifier("hymne-3-logo")
        p.locator("[data-passer-etape]").click()            # au défilé
        p.wait_for_timeout(2000)
        tele.verifier("hymne-4-defile")
        p.locator("[data-passer-etape]").click()            # aux invités
        p.locator('[data-ouverture="zooms"]').wait_for(state="attached", timeout=8000)
        p.wait_for_timeout(1500)
        tele.verifier("hymne-5-les-invites")
        p.wait_for_timeout(6500)
        tele.verifier("hymne-6-un-invite")
        p.locator("[data-passer-etape]").click()            # tous ensemble
        p.locator('[data-ouverture="convergence"]').wait_for(state="attached", timeout=5000)
        p.wait_for_timeout(1500)
        tele.verifier("hymne-7-tous-ensemble")
        p.locator("[data-passer-etape]").click()            # le 12
        p.wait_for_timeout(3200)
        tele.verifier("hymne-8-le-12")
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=10000)
        assert api.get(f"/api/soirees/{sid}/ouverture").json()["etat"]["etape"] == "fini"
    finally:
        tele.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


def test_hymne_fin_du_defile_regroupee(serveur, navigateur, api, lieux):
    """1.40 : le dernier écran du défilé : les Big 5 et le pays hôte ensemble, deux mesures (20 pays avant)."""
    sid = soiree_finale(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO + "\nwindow.__DOUZE_POINTS_HYMNE_DEPART = 51900")
    try:
        ouvrir_accueil(tele, serveur, sid)
        p = tele.page
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=10000)
        p.wait_for_timeout(600)
        tele.verifier("hymne-4b-big5-et-hote")
        p.wait_for_timeout(1700)
        tele.verifier("hymne-4c-big5-et-hote")
    finally:
        tele.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


def test_hymne_en_competition_ce_soir(serveur, navigateur, api, lieux):
    """1.29.1 : le logo à 10,5 s, puis « En compétition ce soir » sur le coup de 13,02 s, jusqu'au drop."""
    sid = soiree_finale(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO + "\nwindow.__DOUZE_POINTS_HYMNE_DEPART = 11800")
    try:
        ouvrir_accueil(tele, serveur, sid)
        p = tele.page
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=10000)
        p.wait_for_timeout(300)
        tele.verifier("hymne-1d-logo")
        p.wait_for_timeout(1900)
        tele.verifier("hymne-1e-en-competition")
    finally:
        tele.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="ffprobe absent")
def test_hymne_dans_le_film(serveur, navigateur, api, lieux, tmp_path):
    """Le film de l'hymne : 99,6 s (26 pays : la musique n'est pas touchée), repères des invités, de « tous ensemble »
    et du 12 ; joué ensuite à la place du direct."""
    sid = soiree_finale(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    pc = Ecran(navigateur, PC)
    pc.contexte.add_init_script(FAUX_AUDIO)
    pc.contexte.add_init_script("window.__DOUZE_POINTS_TOURNAGE = { largeur: 320, hauteur: 180, fps: 4, debit: 300000 }")
    try:
        p = pc.page
        p.goto(serveur + f"/#/soiree/{sid}")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("[data-preparer-film]").click()
        p.locator('[data-tournage="fini"]').wait_for(state="attached", timeout=300000)
        assert "hymne" in p.locator("[data-tournage-message]").inner_text()
        film = api.get(f"/api/soirees/{sid}/ouverture").json()["film"]
        assert film["a_jour"] and abs(film["duree"] - 99.6) < 0.3
        r = film["reperes"]
        assert 54 < r["zooms"] < r["convergence"] < r["plongee"] < film["duree"]
        chemin = tmp_path / "film.webm"
        chemin.write_bytes(api.get(f"/api/soirees/{sid}/ouverture/film").content)
        sonde = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-of", "json", str(chemin)],
                                          check=True, capture_output=True, text=True).stdout)
        assert abs(float(sonde["format"]["duration"]) - film["duree"]) < 1.5
    finally:
        pc.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")
