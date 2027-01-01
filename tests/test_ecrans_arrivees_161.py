"""1.61 à l'écran : « Le Coffre » et « La Coulée » jouées par la vraie télé, le sachet en secours, et le choix des photos dans la régie."""
from __future__ import annotations

import io
import os
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app import immich, main
from tests.conftest import Soiree
from tests.test_ecrans import CAPTURES, FAUX_AUDIO, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401

TELE = {"width": 1280, "height": 720}


def visage(fond=(30, 80, 110)) -> bytes:
    """Un visage dessiné (personne inventée), ou une image d'essai donnée par ARRIVEE_ESSAI."""
    if os.environ.get("ARRIVEE_ESSAI"):
        return Path(os.environ["ARRIVEE_ESSAI"]).read_bytes()
    im = Image.new("RGB", (900, 900), fond)
    d = ImageDraw.Draw(im)
    d.ellipse((250, 180, 650, 720), fill=(225, 170, 135))
    for x in (350, 550):
        d.ellipse((x - 28, 390, x + 28, 430), fill=(30, 20, 15))
    d.arc((340, 440, 560, 620), 20, 160, fill=(150, 40, 40), width=22)
    t = io.BytesIO()
    im.save(t, "JPEG", quality=90)
    return t.getvalue()


class Reprise:
    """Le serveur des tests garde ses invités d'un test à l'autre : un prénom déjà là est repris au lieu d'être refusé."""

    def __init__(self, api):
        self.api = api

    def __getattr__(self, nom):
        return getattr(self.api, nom)

    def post(self, chemin, **kw):
        if chemin == "/api/invites":
            deja = next((i for i in self.api.get("/api/invites").json() if i["prenom"] == kw["json"]["prenom"]), None)
            if deja:
                return type("Deja", (), {"json": lambda _: deja})()
        return self.api.post(chemin, **kw)


def preparer(api, genre):
    assert api.put("/api/reglages", json={"carte_arrivee": genre}).status_code == 200
    s = Soiree(Reprise(api), n=4, ouvrir=False)
    for i in api.get("/api/invites").json():
        api.put(f"/api/invites/{i['id']}", json={"jury": i["prenom"] == "Aglaé"})
    assert api.post(f"/api/soirees/{s.id}/deroule", json={"action": "lancer"}).status_code == 200
    return s


def tele(navigateur, serveur, essai):
    e = Ecran(navigateur, TELE)
    e.contexte.add_init_script(FAUX_AUDIO)
    e.contexte.add_init_script(f"window.__DOUZE_POINTS_ARRIVEE = {essai}")
    entrer(e.page, serveur + "/#/tele")
    e.page.locator("[data-allumer]").click()
    return e


def arrive(api, s, prenom):
    assert api.put(s.url("arrivee"), headers=s.entrer(prenom), content=visage()).status_code == 200


@pytest.mark.parametrize("genre", ["coffre", "coulee"])
def test_une_arrivee_en_grand_spectacle(serveur, navigateur, api, genre):  # noqa: F811
    s = preparer(api, genre)
    e = tele(navigateur, serveur, "{ largeur: 640 }")
    p = e.page
    try:
        api.post(f"/api/soirees/{s.id}/deroule", json={"action": "continuer"})
        p.locator("[data-album]").wait_for(timeout=20000)
        p.wait_for_timeout(3500)                                  # la salle est lue : personne n'est encore là
        for prenom in ("Aglaé", "Barnabé"):
            arrive(api, s, prenom)
        scene = p.locator(f"[data-arrivee-spectacle={genre}].pret")
        scene.wait_for(timeout=15000)
        assert p.locator("[data-sachet]").count() == 0
        with p.expect_request(lambda r: "/api/tele?" in r.url and "joue=1" in r.url, timeout=5000):         # 1.62 : le film attend
            pass
        assert p.locator("[data-qr-arrivee] img").is_visible()
        p.wait_for_timeout(2500)
        # 1.64 : mesuré avant les captures ; sur une machine lente, l'arrivée finissait pendant qu'on les prenait
        assert "Aglaé" in scene.get_attribute("aria-label") and "Barnabé" in scene.get_attribute("aria-label")
        nom, qr = (p.locator(x).bounding_box() for x in ("[data-nom-arrivee]", "[data-qr-arrivee]"))
        assert nom["height"] > 100 and nom["y"] + nom["height"] < qr["y"]             # grand, et loin du QR code
        for k, t in enumerate((1500, 5400, 3300)):
            p.wait_for_timeout(t)
            e.verifier(f"161-{genre}-{k}")
        scene.wait_for(state="detached", timeout=30000)
        assert p.locator(".case.pleine").count() == 2
        e.verifier(f"161-{genre}-fin")
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"carte_arrivee": "photo"})
        api.delete(f"/api/soirees/{s.id}")


def test_le_sachet_prend_la_suite(serveur, navigateur, api):  # noqa: F811
    s = preparer(api, "alterne")
    e = tele(navigateur, serveur, "{ sans: true }")
    p = e.page
    try:
        api.post(f"/api/soirees/{s.id}/deroule", json={"action": "continuer"})
        p.locator("[data-album]").wait_for(timeout=20000)
        p.wait_for_timeout(3500)
        arrive(api, s, "Aglaé")
        p.locator("[data-sachet]").wait_for(timeout=15000)
        assert p.locator("[data-arrivee-spectacle]").count() == 0
        p.locator("[data-sachet]").wait_for(state="detached", timeout=30000)
        assert p.locator(".case.pleine").count() == 1
        e.verifier("161-secours")
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"carte_arrivee": "photo"})
        api.delete(f"/api/soirees/{s.id}")


@pytest.mark.parametrize("taille, nom", [(TELE, "pc"), (TELEPHONE, "iphone")])
def test_choisir_la_photo_dans_la_regie(serveur, navigateur, api, monkeypatch, taille, nom):  # noqa: F811
    monkeypatch.setattr(main, "_immich_de", lambda i: ({"photo_arrivee": None, "id": i, "prenom": "Aglaé", "carnet_id": "C-1"}, "im-1"))
    monkeypatch.setattr(immich, "pour_arrivee", lambda cfg, p, tag=None, n=12: {"reconnues": 5, "plafond": False, "taguees": 1, "photos": [
        {"id": f"ph-{k}", "cadre": (0.25, 0.2, 0.75, 0.8), "seul": k != 2, "annee": str(2026 - k), "note": 1, "tag": k == 4} for k in range(5)]})
    monkeypatch.setattr(main, "_carnet", lambda f: [])
    poses = []
    monkeypatch.setattr(immich, "tag_id", lambda cfg, n: "tag-1")
    monkeypatch.setattr(immich, "taguer", lambda cfg, n, ids: poses.append(ids[0]))
    monkeypatch.setattr(immich, "homonymes", lambda *a: 0)
    monkeypatch.setattr(immich, "vignette", lambda cfg, a: (visage((40 * int(a[-1]) + 20, 60, 100)), "image/jpeg"))
    s = Soiree(Reprise(api), n=3, ouvrir=False)
    e = Ecran(navigateur, taille, tactile=nom == "iphone")
    p = e.page
    try:
        entrer(p, f"{serveur}/#/soiree/{s.id}")
        p.locator("[data-photos-arrivee]").click()
        p.locator("[data-photo-proposee]").nth(4).wait_for(timeout=8000)
        p.locator("[data-photo-proposee]").nth(1).click()
        p.get_by_text("Photo choisie pour Aglaé").wait_for(timeout=8000)
        assert p.locator("[data-photo-proposee]").nth(1).get_attribute("aria-pressed") == "true"
        assert "que sur 5 photos" in p.locator("[data-conseils-photos]").inner_text()
        p.locator("[data-generique=non]").first.click()
        p.get_by_text("ajoutée au générique").wait_for(timeout=8000)
        assert poses == ["ph-1", "ph-0"] and p.locator("[data-generique=oui]").count() == 3
        assert p.locator("[data-compte-generique]").inner_text().startswith("3 photos au générique")
        p.wait_for_timeout(500)
        e.verifier(f"161-photos-{nom}")
        p.locator("[data-sans-photo]").click()
        p.get_by_text("arrivera avec la photo de son téléphone").wait_for(timeout=8000)
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")


def test_essayer_dans_les_reglages(serveur, navigateur, api):  # noqa: F811
    e = Ecran(navigateur, TELE)
    e.contexte.add_init_script("window.__DOUZE_POINTS_ARRIVEE = { largeur: 480, vitesse: 3 }")
    p = e.page
    try:
        entrer(p, serveur + "/#/habillage/decors")
        for genre in ("coffre", "coulee"):
            p.locator("[data-carte-arrivee]").select_option(genre)
            p.get_by_role("button", name="Essayer l'arrivée").click()
            p.locator(f"[data-arrivee-spectacle={genre}].pret").wait_for(timeout=15000)
            p.locator("[data-arrivee-spectacle]").wait_for(state="detached", timeout=20000)
        e.verifier("161-reglages")
        assert api.get("/api/reglages").json()["reglages"]["carte_arrivee"] == "photo"       # essayé, pas enregistré
    finally:
        e.contexte.close()
