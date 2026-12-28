"""1.46 à l'écran : le serveur lance l'hymne sur la télé ; rechargée en plein milieu, elle le reprend ; « Passer » le ferme."""
from __future__ import annotations

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_hymne_128 import wav_de_demo


def test_le_generique_mene_par_le_serveur(serveur, navigateur, api):
    s = Soiree(api, n=6)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    for x in PRENOMS:
        s.noter(x, {1: 12})
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    phase = lambda: api.get(f"/api/soirees/{s.id}/deroule").json()["phase"]            # noqa: E731
    geste = lambda a: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a}).status_code      # noqa: E731
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator("[data-veille]").wait_for()
        api.post(f"/api/soirees/{s.id}/deroule", json={"action": "aller", "cible": "accueil"})
        p.get_by_alt_text("QR code du lien des invités").wait_for(timeout=6000)
        p.wait_for_timeout(4000)
        assert phase() == "accueil" and p.locator("[data-ouverture]").count() == 0      # l'écran ne décide plus tout seul
        assert geste("maintenant") == 200
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=9000)             # 1.58 : le mode d'emploi, puis le décompte
        p.wait_for_timeout(1500)
        e.verifier("146-10-mode-d-emploi")
        assert geste("passer") == 200
        p.locator("[data-depart]").wait_for(timeout=6000)
        assert geste("maintenant") == 200
        p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=10000)
        assert phase() == "ouverture"
        p.goto("about:blank")
        p.goto(serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=12000)    # reprise du début, pas d'écran figé
        p.wait_for_timeout(1500)
        assert geste("passer") == 200
        p.locator("[data-emission]").wait_for(timeout=6000)
        assert p.locator("[data-ouverture]").count() == 0 and phase() == "emission"
    finally:
        e.contexte.close()
