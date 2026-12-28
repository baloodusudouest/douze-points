"""1.46 à l'écran : la soirée menée du téléphone (frise en cinq étapes), du lancement à la fin. Personnes inventées."""
from __future__ import annotations

import httpx
import pytest

from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import entrer

TELE = {"width": 1920, "height": 1080}


@pytest.fixture()
def api(serveur):
    with httpx.Client(base_url=serveur, timeout=10) as c:
        yield c


def test_la_soiree_en_cinq_etapes(serveur, navigateur, api, monkeypatch):
    monkeypatch.setattr(main, "DEPART_S", 20.0)        # plus long que le sachet du dernier invité
    monkeypatch.setattr(main, "_hymne_manquant", lambda: True)            # pas de générique ici : du décompte à l'émission
    s = Soiree(api, n=6, ouvrir=False)
    monkeypatch.setattr(main, "MODE_EMPLOI_S", 28.0)      # 1.58 : il commence pendant le sachet (arrivés par leur note, sans carte)
    pc, tel = Ecran(navigateur, TELE), Ecran(navigateur, TELEPHONE, tactile=True)
    try:
        for e in (pc, tel):
            e.contexte.add_init_script(FAUX_AUDIO)
        entrer(pc.page, serveur + "/#/tele")
        pc.page.locator("[data-allumer]").click()
        entrer(tel.page, serveur + f"/#/soiree/{s.id}")
        p, t = tel.page, pc.page
        geste = lambda nom: p.locator(f'[data-geste="{nom}"]')            # noqa: E731
        p.locator('[data-frise="programmation"]').wait_for()
        tel.verifier("146-1-programmation")
        geste("lancer").click()
        t.locator("[data-preparation-tele]").wait_for(timeout=6000)
        geste("continuer").click()
        t.get_by_alt_text("QR code du lien des invités").wait_for(timeout=6000)
        for x in PRENOMS[:3]:
            s.noter(x, {1: 12})
        geste("commencer-sans").wait_for()
        assert PRENOMS[3] in geste("commencer-sans").inner_text()
        tel.verifier("146-2-on-attend")
        s.noter(PRENOMS[3], {1: 9})
        t.get_by_role("region", name="Mode d'emploi").wait_for(timeout=45000)      # après le sachet, le mode d'emploi
        assert t.locator("[data-depart]").count() == 0
        tel.verifier("146-25-mode-d-emploi")
        t.locator("[data-depart]").wait_for(timeout=45000)                # puis le décompte à la télé
        assert t.get_by_role("region", name="Mode d'emploi").count() == 0
        pc.verifier("146-3-decompte-tele")
        geste("attendre").click()
        t.get_by_text("le générique va commencer").wait_for(timeout=6000)
        tel.verifier("146-26-le-generique-attend")
        assert geste("attendre").count() == 0
        geste("maintenant").click()
        t.locator("[data-emission]").wait_for(timeout=12000)
        assert geste("devoiler").is_disabled()
        geste("devoiler-sans-demande").click()
        p.get_by_role("alertdialog").wait_for()
        tel.verifier("146-4-devoiler-sans")
        p.get_by_role("button", name="Attendre encore").click()
        # le téléphone perd la page et la télé aussi : tout revient à la même étape
        t.goto("about:blank")
        t.goto(serveur + "/#/tele")
        t.locator("[data-allumer]").click()
        t.locator("[data-emission]").wait_for(timeout=6000)
        assert t.get_by_role("region", name="Mode d'emploi").count() == 0
        for x in PRENOMS:
            s.noter(x, {i: 8 + i for i in range(1, 7)})
            s.envoyer(x)
        p.locator('[data-geste="devoiler"]:not([disabled])').click()
        t.locator("[data-preparation-tele]").wait_for(timeout=6000)
        tel.verifier("146-5-preparation-devoilement")
        geste("partir").click()
        t.locator('[data-ecran="devoilement"]').wait_for(state="attached", timeout=6000)
        assert api.post(f"/api/soirees/{s.id}/terminer").status_code == 200
        geste("fin").click()
        t.locator("[data-veille]").wait_for(timeout=6000)
        p.locator('[data-frise="conclusion"]').wait_for()
        tel.verifier("146-6-conclusion")
        p.locator("[data-ouvrir-telecommande]").click()
        p.locator("summary", has_text="Dépannage").click()
        tel.verifier("146-9-depannage")
        p.get_by_role("button", name="Fermer").click()
        # la régie sur PC : la même frise, les cinq noms écrits
        regie = pc.autre_page({"width": 1280, "height": 800})
        regie.page.goto(serveur + f"/#/soiree/{s.id}")
        regie.page.locator('[data-frise="conclusion"]').wait_for()
        regie.page.wait_for_timeout(3500)                                 # l'animation d'entrée de l'appli
        regie.verifier("146-7-pc")
    finally:
        pc.contexte.close()
        tel.contexte.close()
