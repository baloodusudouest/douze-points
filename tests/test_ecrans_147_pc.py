"""1.47 à l'écran : le PC ouvre l'écran de la télé par son billet, sans mot de passe ni clic ; Réglages montre son état."""
from __future__ import annotations

import re

from app import main, pc
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import FAUX_AUDIO, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


def test_l_ecran_s_ouvre_seul(serveur, navigateur, api, monkeypatch):
    monkeypatch.setattr(main, "adresse", lambda: serveur)
    s = Soiree(api, n=6, ouvrir=False)
    tel, tele = Ecran(navigateur, TELEPHONE, tactile=True), Ecran(navigateur, {"width": 1920, "height": 1080})
    refus = []
    tele.page.on("response", lambda r: refus.append((r.status, r.url)) if r.status in (401, 403) else None)
    try:
        for e in (tel, tele):
            e.contexte.add_init_script(FAUX_AUDIO)
        p, t = tel.page, tele.page
        entrer(p, serveur + "/#/reglages")
        with p.expect_download() as d:
            p.locator("[data-pc-telecharger]").click()
        assert d.value.suggested_filename == "douze-points-pc.cmd"
        cle = re.search(r"\$Jeton = '([^']+)'", open(d.value.path(), encoding="utf-8", newline="").read())[1]
        tour = lambda n=0, e="", **x: api.post("/ha/pc", headers={"X-Jeton-PC": cle}, json={"version": pc.VERSION, "numero": n, "etat": e, **x}).json()  # noqa: E731,E501
        tour()
        p.locator("[data-pc-etat]").get_by_text("prêt").wait_for(timeout=5000)
        p.locator("[data-pc-etat]").scroll_into_view_if_needed()
        tel.verifier("147-01-reglages")
        p.goto("about:blank")
        p.goto(serveur + f"/#/soiree/{s.id}")
        tour()
        p.locator('[data-geste="lancer"]').click()
        p.get_by_text("Le PC ouvre l'écran et lance AirParrot").wait_for(timeout=5000)
        o = tour()
        tour(o["numero"], "en_cours")
        tel.verifier("147-02-pc-au-travail")
        t.goto(serveur + "/ha/pc/ecran/" + o["billet"])
        t.locator("[data-preparation-tele]").wait_for(timeout=8000)          # allumé sans clic ni mot de passe
        tour(o["numero"], "echec", detail="La fenêtre d'AirParrot n'est pas passée devant : rien n'a été envoyé.")
        p.locator('[data-pc="echec"]').wait_for(timeout=5000)
        tel.verifier("147-03-pc-echec")
        with p.expect_response(lambda r: r.request.method == "POST" and "/api/" in r.url):        # l'ordre n'existe qu'une fois le geste reçu
            p.locator('[data-geste="relancer"]').click()
        assert tour(o["numero"], "echec")["ordre"] == "recopier"
        p.locator('[data-geste="continuer"]').click()
        t.locator('[data-ecran="accueil"]').wait_for(state="attached", timeout=6000)
        for x in PRENOMS:
            s.noter(x, {i: 8 + i for i in range(1, 7)})
            s.envoyer(x)
        t.wait_for_timeout(1500)
        t.reload()                                                            # F5 : l'écran revient seul
        t.locator('[data-ecran="accueil"]').wait_for(state="attached", timeout=8000)
        assert api.post(f"/api/soirees/{s.id}/deroule", json={"action": "aller", "cible": "emission"}).status_code == 200
        assert api.post(f"/api/soirees/{s.id}/deroule", json={"action": "devoiler"}).status_code == 200
        t.locator("[data-preparation-tele]").wait_for(timeout=6000)
        assert api.post(f"/api/soirees/{s.id}/deroule", json={"action": "partir"}).status_code == 200
        t.locator('[data-ecran="devoilement"]').wait_for(state="attached", timeout=6000)
        t.wait_for_timeout(6000)
        tele.verifier("147-04-devoilement-kiosque")
        assert refus == []
        # « Dépannage » : revenir en arrière, avec un second geste
        p.locator("[data-ouvrir-telecommande]").click()
        p.locator("summary", has_text="Dépannage").click()
        p.locator("[data-reculer-pas]").wait_for(timeout=5000)
        p.locator("[data-reculer]").scroll_into_view_if_needed()
        tel.verifier("147-05-revenir-en-arriere")
        p.locator("[data-reculer-pas]").click()
        p.locator("[data-reculer-oui]").click()
        t.locator("[data-emission]").wait_for(timeout=6000)
        p.locator("[data-reculer-debut]").click()
        p.locator("[data-reculer-oui]").click()
        t.locator("[data-veille]").wait_for(timeout=6000)
        assert api.get(f"/api/soirees/{s.id}").json()["etat"] == "brouillon"
    finally:
        tel.contexte.close()
        tele.contexte.close()
