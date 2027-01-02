"""1.50 à l'écran : le mot des voisines sur l'écran de notation, la musique d'attente pendant le mode d'emploi puis « Place à l'émission »."""
from __future__ import annotations

from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401

LONG = "Le refrain reste en tête, la tenue est incroyable, mais le début traîne un peu et la fin arrive trop vite."



def test_le_mot_des_voisines_puis_la_musique_d_attente(serveur, navigateur, api, monkeypatch):
    monkeypatch.setattr(main, "MODE_EMPLOI_S", 40.0)
    s = Soiree(api, n=5, ouvrir=False)
    geste = lambda a: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a}).status_code      # noqa: E731
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    demandes = lambda: p.evaluate("window.__DOUZE_POINTS_SONS").count("attente")                     # noqa: E731
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        assert geste("lancer") == 200
        p.locator("[data-preparation-tele]").wait_for(timeout=6000)
        assert geste("continuer") == 200
        s.noter(PRENOMS[0], {1: 12.75, 2: 10}, commentaire=LONG)
        for largeur, hauteur in ((375, 667), (390, 844)):
            f = Ecran(navigateur, {"width": largeur, "height": hauteur}, tactile=True)
            f.contexte.add_init_script(f"localStorage.setItem('douze-points:{s.jeton}', '{s.tel[PRENOMS[0]]['X-Telephone']}')")
            t = f.page
            t.goto(f"{serveur}/invite/{s.jeton}")
            t.get_by_role("button", name="Pays 3").click()
            t.get_by_label("Note sur 20").fill("12")
            fiche = t.get_by_role("dialog")
            mots = fiche.locator("[data-mot]")
            assert mots.count() == 2 and LONG in mots.nth(0).text_content()
            assert fiche.get_by_text("de tes 3 chansons").count() == 0
            t.wait_for_timeout(1500)
            f.verifier(f"150-notation-{hauteur}")
            assert fiche.evaluate("(n) => n.scrollHeight - n.clientHeight") <= 0            # tout tient, boutons compris
            if hauteur == 844:                                   # 1.54.0 : tout au doigt : même note, à note égale, et sans mot
                def poser(pays, valeur, mot=None):
                    t.get_by_role("button", name=pays).click()
                    t.get_by_label("Note sur 20").fill(valeur)
                    if mot:
                        t.get_by_label("Un mot sur cette chanson").fill(mot)
                    t.get_by_role("button", name="Retour à la liste").click()
                    fiche.wait_for(state="detached")
                t.reload()
                poser("Pays 3", "15")
                poser("Pays 4", "15", "Quelle énergie")
                poser("Pays 5", "10")
                t.get_by_role("button", name="Pays 2").click()
                note = t.get_by_label("Note sur 20")
                note.fill("14")
                assert "Quelle énergie" in fiche.locator('[data-voisine="dessus"]').inner_text()           # la voisine dont on a dit quelque chose
                assert LONG[:20] in fiche.locator('[data-voisine="dessous"]').inner_text()
                f.verifier("1540-voisines")
                note.fill("15")
                assert "égalité" in fiche.locator('[data-voisine="dessous"]').inner_text()          # la même note (1.83 : l'ordre du classement)
                note.fill("11")
                assert "pas écrit de mot" in fiche.locator('[data-voisine="dessous"]').inner_text()
                assert fiche.evaluate("(n) => n.scrollHeight - n.clientHeight") <= 0
            f.contexte.close()
        for x in PRENOMS[1:]:
            s.noter(x, {1: 12})
        for _ in range(100):
            if api.get(f"/api/soirees/{s.id}/deroule").json()["phase"] == "mode_emploi":
                break
            p.wait_for_timeout(500)
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=60000)
        geste("passer")
        p.locator("[data-depart]").wait_for(timeout=9000)
        p.wait_for_timeout(1500)
        avant = demandes()
        p.wait_for_timeout(3500)
        assert demandes() == avant                                        # 1.58 : la même musique du mode d'emploi au décompte, sans repartir
        geste("maintenant")
        p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=60000)
        assert geste("passer") == 200
        p.locator("[data-emission]").wait_for(timeout=15000)
        p.wait_for_timeout(2500)
        assert demandes() == avant                                        # sans Home Assistant, l'émission se met à la main : silence
    finally:
        e.contexte.close()
