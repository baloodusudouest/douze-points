"""1.70 : au dernier vote, la page de l'hôte ouverte sur le PC filme le dévoilement toute seule ; la télé joue la vidéo ; quand elle ne se lit
pas, l'écran en direct prend la suite. Personnes inventées."""
import os
import time

import pytest

from tests.conftest import connecter
from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_ouverture_121 import TELE, api  # noqa: F401

PETIT = "window.__DOUZE_POINTS_TOURNAGE = " + os.environ.get("FILM_REGLAGE", "{ largeur: 320, hauteur: 180, fps: 3, debit: 300000 }")
SANS_FILM = "try { delete window.VideoEncoder } catch (e) {}"          # seul le PC filme : un vrai téléphone ne le peut pas
OUVERTES = []
PAYS = ["Suède", "Italie", "Ukraine", "Grèce", "Suisse"]


def page(serveur, navigateur, chemin, taille, *scripts):  # noqa: F811
    e = Ecran(navigateur, taille)
    OUVERTES.append(e)
    for s in (FAUX_AUDIO, *scripts):
        e.contexte.add_init_script(s)
    e.page.goto(serveur + chemin)
    e.page.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    e.page.get_by_role("button", name="Se connecter").click()
    return e


def en_emission(api, nom):  # noqa: F811
    """Une soirée test (invités sans téléphone) à l'étape de l'émission."""
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2026, "emission": "finale", "nom": nom}).json()["id"]
    api.put(f"/api/soirees/{sid}/chansons", json={"texte": "\n".join(f"{i + 1};{p};Artiste {i};Titre {i}" for i, p in enumerate(PAYS))})
    gens = [api.post("/api/invites", json={"prenom": p}).json()["id"] for p in (f"Aglaé {nom[-9:]}", f"Barnabé {nom[-9:]}")]
    r = api.put(f"/api/soirees/{sid}/attendus", json={"invites": gens})
    assert r.status_code == 200, r.text
    return api.post(f"/api/soirees/{sid}/test").json()["id"]


@pytest.fixture(autouse=True)
def fermer():
    """Une page laissée ouverte par le test d'avant prendrait le tournage du suivant."""
    OUVERTES.clear()
    yield
    for e in OUVERTES:
        e.contexte.close()


@pytest.mark.parametrize("casse", [False, True], ids=["la-video", "elle-ne-se-lit-pas"])
def test_filmer_puis_jouer(serveur, navigateur, api, casse):  # noqa: F811
    sid = en_emission(api, "Vidéo du dévoilement" + (" (cassée)" if casse else ""))
    tele = page(serveur, navigateur, "/#/tele", TELE, SANS_FILM)
    t = tele.page
    api.post("/api/tele", json={"action": "accueil", "soiree_id": sid})
    t.locator("[data-allumer]").click()
    tel = page(serveur, navigateur, f"/#/soiree/{sid}", TELEPHONE, SANS_FILM)
    r = api.post(f"/api/soirees/{sid}/deroule", json={"action": "etape", "cible": "emission"})
    assert r.status_code == 200, r.text
    tel.page.locator('[data-pilote="emission"] [data-video-etat="attente"]').wait_for(timeout=10000)
    pc = page(serveur, navigateur, "/#/", PC, PETIT)
    assert api.post(f"/api/soirees/{sid}/test/voter").status_code == 200
    tel.page.locator('[data-video-etat="tournage"]').wait_for(timeout=30000)
    texte = pc.page.locator("[data-film-auto]").inner_text()
    assert "Vidéo du dévoilement" in texte and not any(p in texte for p in PAYS)
    tel.page.locator('[data-video-etat="prete"]').wait_for(timeout=400000)
    tel.verifier("video-prete")
    if casse:
        t.route("**/devoilement/film*", lambda r: r.fulfill(status=200, content_type="video/webm", body=b"rien"))
        v = api.get(f"/api/soirees/{sid}/devoilement/apercu").json()["empreinte"]
        with t.expect_request("**/devoilement/film*", timeout=20000):              # la télé relit la nouvelle version d'avance
            api.put(f"/api/soirees/{sid}/devoilement/film?empreinte={v}&duree=60", content=b"\x1a\x45\xdf\xa3" + b"0" * 64)
    time.sleep(2)                                                     # la télé la lit d'avance
    tel.page.locator('[data-geste="devoiler"]').click()
    partir = tel.page.locator('[data-geste="partir"]')
    try:
        partir.click(timeout=3000)
    except Exception:  # noqa: BLE001 — sans la maison, le dévoilement part tout de suite
        pass
    t.locator("[data-tele-devoilement]").wait_for(timeout=20000)
    if casse:
        t.locator('[data-tele-devoilement] [data-coeurs="devoilement"]').first.wait_for(state="attached", timeout=15000)
        assert t.locator("[data-video-devoilement]").count() == 0
        return
    t.locator('[data-video-devoilement="joue"]').wait_for(timeout=20000)
    a = t.evaluate("document.querySelector('[data-video-devoilement]').currentTime")
    t.wait_for_timeout(3000)
    b = t.evaluate("document.querySelector('[data-video-devoilement]').currentTime")
    assert 2 < b - a < 4.5
    tele.verifier("video-joue")
    # « Suivant » à la télécommande : la vidéo suit la musique
    api.post(f"/api/soirees/{sid}/pas", json={"action": "suivant"})
    t.wait_for_function("(b) => document.querySelector('[data-video-devoilement]').currentTime > b + 3", arg=b, timeout=10000)
    assert t.locator('[data-video-devoilement="joue"]').count() == 1
    api.post(f"/api/soirees/{sid}/terminer")
