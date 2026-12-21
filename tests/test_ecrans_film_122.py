"""1.22 : tests d'écran du film de l'ouverture. Sur PC : « Préparer la vidéo » tourne le film image par image dans le
navigateur (en petit : 320 × 180, 6 images par seconde, pour aller vite), avec la musique de la carte, l'envoie au
serveur ; puis l'accueil joue le film à la place de l'animation en direct ; « Passer › » saute aux repères ; un
invité de plus rend le film « à refaire » et l'ouverture revient à l'animation en direct.

Fond de carte remplacé par un style local vide (aucun réseau) ; carnet faux, lieux inventés.
"""
import json
import os
import shutil
import subprocess

import pytest

from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PC, Ecran, navigateur, serveur, wav_de_demo  # noqa: F401
from tests.test_ecrans_ouverture_121 import STYLE_VIDE, TELE, api, lieux, ouvrir_accueil, soiree_prete  # noqa: F401
from tests.conftest import connecter

PETIT = "window.__DOUZE_POINTS_TOURNAGE = " + os.environ.get("FILM_REGLAGE", "{ largeur: 320, hauteur: 180, fps: 6, debit: 300000 }")


def style_local(ecran):
    ecran.page.route("https://tiles.openfreemap.org/**", lambda r: r.fulfill(
        status=200, content_type="application/json", body=json.dumps(STYLE_VIDE)))


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="ffprobe absent")
def test_tourner_puis_jouer_le_film(serveur, navigateur, api, lieux, tmp_path):
    connecter(api)
    assert api.put("/api/sons/carte", content=wav_de_demo()).status_code == 200      # la musique de la carte
    sid = soiree_prete(api, "Film de l'ouverture")
    # 1.26 : le film d'essai sur le fond dessiné (le satellite est servi par les tests de l'ouverture en direct) ; une
    # minute pile à 6 images par seconde : 360 images
    assert api.put("/api/reglages", json={"fond_carte": "dessin"}).status_code == 200

    # ---------------- sur le PC : préparer la vidéo
    pc = Ecran(navigateur, PC)
    pc.contexte.add_init_script(FAUX_AUDIO)
    pc.contexte.add_init_script(PETIT)
    style_local(pc)
    p = pc.page
    p.goto(serveur + f"/#/soiree/{sid}")
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.locator('[data-film-ouverture-reglage="aucun"]').wait_for(timeout=10000)
    pc.verifier("film-1-aucun")
    p.locator("[data-preparer-film]").click()
    p.locator('[data-tournage="tournage"]').wait_for(state="attached", timeout=20000)
    p.wait_for_timeout(1500)
    pc.verifier("film-2-tournage")
    p.locator('[data-tournage="fini"]').wait_for(state="attached", timeout=300000)
    assert "Film prêt" in p.locator("[data-tournage-message]").inner_text()
    pc.verifier("film-3-fini")
    p.get_by_role("button", name="Fermer").click()
    p.locator('[data-film-ouverture-reglage="pret"]').wait_for(timeout=5000)
    film = api.get(f"/api/soirees/{sid}/ouverture").json()["film"]
    assert film["a_jour"] and film["duree"] > 15 and film["incompletes"] == 0
    r = film["reperes"]
    assert 0 < r["zooms"] < r["convergence"] < r["plongee"] < film["duree"]

    # le fichier : un vrai WebM, une piste vidéo à la taille demandée et une piste son (la musique de la carte)
    chemin = tmp_path / "film.webm"
    chemin.write_bytes(api.get(f"/api/soirees/{sid}/ouverture/film").content)
    if os.environ.get("CAPTURES"):
        shutil.copy(chemin, os.path.join(os.environ["CAPTURES"], "film.webm"))
    sonde = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(chemin)],
                                      check=True, capture_output=True, text=True).stdout)
    pistes = {s["codec_type"]: s for s in sonde["streams"]}
    assert pistes["video"]["codec_name"] in ("vp9", "vp8") and pistes["video"]["width"] in (320, 960)
    assert pistes["audio"]["codec_name"] == "opus"
    assert abs(float(sonde["format"]["duration"]) - film["duree"]) < 1.5

    # ---------------- sur la télé : l'ouverture joue le film
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO)
    style_local(tele)
    ouvrir_accueil(tele, serveur, sid)
    t = tele.page
    t.locator('[data-zooms-mode="film"][data-ouverture="carte"]').wait_for(state="attached", timeout=10000)
    t.wait_for_function("() => document.querySelector('[data-film-ouverture] video')?.currentTime > 0.5", timeout=10000)
    assert t.locator("[data-zooms]").count() == 0                     # pas de carte en ligne montée en direct
    assert "carte" not in t.evaluate("window.__DOUZE_POINTS_SONS || []")    # la musique est dans le film
    tele.verifier("film-4-joue")
    t.locator("[data-passer-etape]").click()                           # saute au repère des invités
    t.locator('[data-ouverture="zooms"]').wait_for(state="attached", timeout=5000)
    t.locator("[data-passer-etape]").click()                           # puis à chez nous
    t.locator('[data-ouverture="convergence"]').wait_for(state="attached", timeout=5000)
    tele.verifier("film-5-convergence")
    t.locator("[data-passer-etape]").click()                           # le tour
    t.locator("[data-passer-etape]").click()                           # 1.27 : le 12 doré, dans le film
    t.wait_for_timeout(1500)
    tele.verifier("film-5b-le-12")
    t.locator("[data-passer-etape]").click()                           # la fin du film : le mode d'emploi
    t.get_by_role("region", name="Mode d'emploi").wait_for(timeout=8000)
    tele.verifier("film-6-fin")
    tele.contexte.close()

    # ---------------- un invité de plus : « Vidéo à refaire », et l'ouverture revient au direct
    nouveau = api.post("/api/invites", json={"prenom": "Ninon"}).json()["id"]
    ids = [g["id"] for g in api.get(f"/api/soirees/{sid}/ouverture").json()["invites"]] + [nouveau]
    api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids})
    p.reload()
    p.locator("[data-film-a-refaire]").wait_for(timeout=10000)
    pc.verifier("film-7-a-refaire")
    pc.contexte.close()
    api.delete("/api/sons/carte")


def test_page_http_le_bouton_dit_pourquoi(serveur, navigateur, api, lieux):
    """1.33.2 : en http (page non sûre), même Chrome n'a pas VideoEncoder. « Préparer / Refaire la vidéo » n'est plus un
    bouton plein grisé muet : il reste en attente et, au toucher, dit d'ouvrir Douze points en https."""
    connecter(api)
    sid = soiree_prete(api, "Film en http")
    pc = Ecran(navigateur, PC)
    pc.contexte.add_init_script("Object.defineProperty(window, 'isSecureContext', { value: false });"
                                "try { delete window.VideoEncoder } catch (e) {}")
    style_local(pc)
    p = pc.page
    p.goto(serveur + f"/#/soiree/{sid}")
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.locator('[data-film-ouverture-reglage="aucun"]').wait_for(timeout=10000)
    assert "ouverte en http" in p.locator("[data-film-ouverture-reglage]").inner_text()
    bouton = p.locator("[data-preparer-film]")
    assert bouton.is_enabled() or bouton.get_attribute("aria-disabled") == "true"
    bouton.click(force=True)
    p.get_by_role("status").filter(has_text="https").first.wait_for(timeout=5000)
    assert p.locator('[data-tournage="tournage"]').count() == 0
