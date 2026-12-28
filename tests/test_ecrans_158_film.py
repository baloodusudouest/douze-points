"""1.58 à l'écran : le générique et l'ouverture en un seul film."""
from __future__ import annotations

import shutil

import pytest

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_hymne_128 import wav_de_demo
from tests.test_montage_158 import attendre, deposer, fabriquer, ouverture


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
def test_un_seul_film_du_generique_au_12(serveur, navigateur, api, tmp_path):
    s = Soiree(api, n=6)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    assert api.put("/api/videos/generique", content=fabriquer(tmp_path / "g.webm", 4, couleur="blue").read_bytes()).status_code == 200
    deposer(s, fabriquer(tmp_path / "f.webm", 6).read_bytes())
    entier = attendre(lambda: ouverture(s)["film"]["entier"])
    for x in PRENOMS:
        s.noter(x, {1: 12})
    geste = lambda a, **k: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a, **k}).status_code      # noqa: E731
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    etape = lambda: p.locator("[data-ouverture]").first.get_attribute("data-ouverture")                      # noqa: E731
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator("[data-veille]").wait_for()
        geste("aller", cible="accueil")
        p.get_by_alt_text("QR code du lien des invités").wait_for(timeout=9000)
        for a in ("maintenant", "passer", "maintenant"):
            assert geste(a) == 200, a
        p.locator("[data-film-entier] video").wait_for(state="attached", timeout=12000)
        assert etape() == "generique" and "entier=true" in p.evaluate("document.querySelector('video').src")
        p.evaluate("document.querySelector('video').marque = 1; window.arrets = 0; document.querySelector('video').addEventListener('pause', () => window.arrets++)")
        p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=12000)
        assert p.evaluate("document.querySelector('video').marque") == 1 and p.evaluate("window.arrets") == 0      # le même film, sans un arrêt
        assert p.evaluate("document.querySelector('video').currentTime") >= entier["decalage"] - 0.1
        p.locator("[data-emission]").wait_for(timeout=20000)                      # le film fini : la télé
        # « Passer l'étape » pendant le générique va au début de l'ouverture, dans le même film
        assert geste("reculer") == 200
        p.locator("[data-film-entier] video").wait_for(state="attached", timeout=12000)
        assert api.post("/api/tele", json={"action": "ouverture", "geste": "etape", "soiree_id": s.id}).status_code == 200
        p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=2500)
    finally:
        e.contexte.close()
        api.delete("/api/videos/generique")
        api.delete("/api/sons/hymne")
        api.put("/api/reglages", json={"ouverture_style": "terre"})
