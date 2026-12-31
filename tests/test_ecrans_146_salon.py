"""Partie 2 à l'écran : un faux Home Assistant répond ; l'accueil et la bascule s'enchaînent sans toucher ; le dévoilement attend l'hôte (1.72)."""
from __future__ import annotations

from app import lumieres, main
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, TELEPHONE, Ecran, navigateur, serveur, sons_demandes  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


def test_le_salon_repond(serveur, navigateur, api, monkeypatch):
    ordres = []
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=lambda u, m: ordres.append(m) or 200))
    s = Soiree(api, n=6, ouvrir=False)
    assert api.put("/api/reglages", json={"ha_webhook": "http://ha.exemple/api/webhook/essai"}).status_code == 200
    salon = lambda: [m for m in ordres if m["contrat"] == 3]                                     # noqa: E731

    def repondre(quoi, ok):
        """L'ordre part dans un autre fil, après le geste : on l'attend, puis Home Assistant répond une fois."""
        for _ in range(80):
            if salon() and salon()[-1]["salon"] == quoi:
                break
            pc.page.wait_for_timeout(50)
        assert salon()[-1]["salon"] == quoi
        return api.post("/ha/salon/" + salon()[-1]["retour"].rsplit("/", 1)[1], json={"ok": ok}).status_code
    pc, tel = Ecran(navigateur, {"width": 1920, "height": 1080}), Ecran(navigateur, TELEPHONE, tactile=True)
    try:
        for e in (pc, tel):
            e.contexte.add_init_script(FAUX_AUDIO)
        entrer(pc.page, serveur + "/#/tele")
        pc.page.locator("[data-allumer]").click()
        entrer(tel.page, serveur + f"/#/soiree/{s.id}")
        p, t = tel.page, pc.page
        geste = lambda nom: p.locator(f'[data-geste="{nom}"]')                                    # noqa: E731
        p.get_by_label("Émission", exact=True).select_option("CANAL+")
        tel.verifier("146-20-programmation")
        geste("lancer").click()
        geste("continuer").wait_for()
        assert repondre("lancement", False) == 200 and salon()[-1]["appli"] == "CANAL+"
        p.locator('[data-salon="refus"]').wait_for(timeout=4000)
        tel.verifier("146-21-recopie-absente")
        geste("continuer").click()
        for x in PRENOMS:
            s.noter(x, {i: 8 + i for i in range(1, 7)})
            s.envoyer(x)
        assert api.post(f"/api/soirees/{s.id}/deroule", json={"action": "aller", "cible": "emission"}).status_code == 200
        geste("tele").click()
        assert repondre("emission", True) == 200
        p.get_by_text("CANAL+ est ouvert : choisis le direct.").wait_for(timeout=4000)
        tel.verifier("146-22-emission")
        p.locator('[data-geste="devoiler"]:not([disabled])').click()
        t.locator("[data-preparation-tele]").wait_for(timeout=6000)
        assert repondre("preparation", True) == 200
        # 1.72 : prêt, et pourtant rien ne part : l'écran fait taper des mains, le chant tourne, l'hôte lance quand il veut
        t.locator("[data-chant]").wait_for(timeout=4000)
        t.wait_for_timeout(3000)
        assert t.locator('[data-ecran="preparation"]').count() == 1 and "Tapez dans vos mains" in t.locator("[data-chant]").inner_text()
        assert sons_demandes(t).count("chant") == 1
        pc.verifier("172-on-veut-les-notes")
        tel.verifier("172-telecommande-chant")
        geste("partir").click()
        t.locator('[data-ecran="devoilement"]').wait_for(state="attached", timeout=6000)
        # la bascule : le décompte à la télé et au téléphone
        with main.DEROULE_VERROU, main.base(main.cfg().data) as cx:
            cx.execute("UPDATE soiree SET etat='ouverte' WHERE id=?", (s.id,))
        main._deroule_poser(s.id, "bascule", prendre=True)
        t.get_by_text("Place au direct").wait_for(timeout=4000)
        assert api.put(f"/api/soirees/{s.id}/emission", json={"appli": "Plex"}).status_code == 200      # 1.48.1
        t.get_by_text("Plex s'ouvre dans").wait_for(timeout=4000)
        p.get_by_text("Il te restera à choisir la vidéo.").wait_for(timeout=4000)
        geste("rester").wait_for(timeout=4000)
        pc.verifier("146-23-bascule-tele")
        tel.verifier("146-24-bascule")
    finally:
        pc.contexte.close()
        tel.contexte.close()
